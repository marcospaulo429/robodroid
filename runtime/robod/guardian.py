"""Guardião: o ÚNICO ponto que escreve no atuador (core.safety 1.0, item 1)."""
import collections
import logging
import math
import queue
import threading
import time

from . import obstacles
from .adapters import AdapterLost, Posture

log = logging.getLogger("robod.guardian")
ZERO = (0.0, 0.0, 0.0)
EPS = 1e-6

Event = collections.namedtuple("Event", "stamp cause category resource holder detail")


def project(env, vx, vy, wz):
    """Projeta o pedido no envelope (core.motion.base, L0). -> (vx, vy, wz, motivos)"""
    reasons = []
    if not env.holonomic and abs(vy) > EPS:
        vy = 0.0
        reasons.append("NON_HOLONOMIC")

    def radius(vx, vy, wz):
        if env.can_rotate_in_place or env.min_turn_radius_m <= 0 or abs(wz) <= EPS:
            return wz
        if abs(vx) <= EPS:
            reasons.append("NO_ROTATE_IN_PLACE")
            return 0.0
        limit = abs(vx) / env.min_turn_radius_m
        if abs(wz) > limit + EPS:
            reasons.append("TURN_RADIUS")
            return math.copysign(limit, wz)
        return wz

    wz = radius(vx, vy, wz)
    if vx < 0 and env.max_reverse_vx <= 0:
        vx = 0.0
        reasons.append("NO_REVERSE")
    # Um fator único nas três componentes preserva a trajetória (e o raio de curva).
    over = [1.0]
    if vx > 0:
        over.append(vx / env.max_vx if env.max_vx > 0 else math.inf)
    if vx < 0:
        over.append(-vx / env.max_reverse_vx)
    if abs(vy) > EPS:
        over.append(abs(vy) / env.max_vy if env.max_vy > 0 else math.inf)
    if math.hypot(vx, vy) > EPS:
        over.append(math.hypot(vx, vy) / env.max_speed)
    if abs(wz) > EPS:
        over.append(abs(wz) / env.max_wz if env.max_wz > 0 else math.inf)
    k = max(over)
    if k > 1 + EPS:
        reasons.append("SPEED")
        vx, vy, wz = (0.0, 0.0, 0.0) if math.isinf(k) else (vx / k, vy / k, wz / k)
    wz = radius(vx, vy, wz)
    return vx, vy, wz, list(dict.fromkeys(reasons))


def limit_posture(spec, wanted, current, dt):
    """Corta a postura nos limites declarados. -> (Posture, motivos). Grupo ou altura ausente = manter."""
    reasons, joints = [], {}
    for name, q in wanted.joints.items():
        g = spec["groups"][name]
        lo, hi, rate = g.get("lower"), g.get("upper"), g.get("max_rate") or 0.0
        out = list(q)
        if lo and hi:
            out = [min(max(v, a), b) for v, a, b in zip(out, lo, hi)]
            if out != list(q):
                reasons.append("SAFETY")
        prev = current.joints.get(name)
        if rate > 0 and prev:
            ramped = [_ramp(p, v, rate * dt) for p, v in zip(prev, out)]
            if ramped != out:
                reasons.append("SPEED")
            out = ramped
        joints[name] = out
    height = wanted.height
    if height is not None and spec.get("height"):
        height = min(max(height, spec["height"][0]), spec["height"][1])
        if height != wanted.height:
            reasons.append("SAFETY")
    return Posture(height, joints), list(dict.fromkeys(reasons))


def _ramp(cur, tgt, step):
    return cur + max(-step, min(step, tgt - cur))


class Guardian:
    """Dois relógios: o do robô (adapter.clock) para comando, sensor e rampa; o de parede para lease e e-stop,
    que servem para perceber que um cliente morreu mesmo com o simulador parado."""

    def __init__(self, cfg, adapter, leases, estop):
        self.cfg, self.adapter, self.leases, self.estop = cfg, adapter, leases, estop
        self.clock = clock = adapter.clock
        self.activities = None               # ligado por app.py
        self.after_tick = lambda: None       # skills: juiz do simulador e fim de skill
        self.spec = adapter.action_spec()
        self.posture = None                  # alvo de corpo inteiro deste ciclo (None = manter)
        self.held = Posture()                # último alvo enviado
        self.waiting = False                 # lockstep: bloco acabou, o próximo está sendo pensado
        self.event = threading.Condition()
        self.lost = False
        self.lock = threading.RLock()
        self.target, self.expires, self.epoch = ZERO, 0.0, 0
        self.output = ZERO
        self.last_tick = clock()
        self.subscribers = []
        self.was_stopped = False
        self.was_stale_sensor = False
        self.body = cfg.body                 # None = o manifesto não pede parada por obstáculo
        self.contact = obstacles.Contact()
        self.power_cut = False
        self._run = False

    # ------------------------------------------------------------ eventos
    def subscribe(self):
        q = queue.Queue(maxsize=100)
        with self.lock:
            self.subscribers.append(q)
        return q

    def unsubscribe(self, q):
        with self.lock:
            if q in self.subscribers:
                self.subscribers.remove(q)

    def emit(self, cause, category, resource="base", holder="", detail=""):
        log.warning("parada: %s cat=%s %s %s", cause, category, holder, detail)
        ev = Event(time.time(), cause, category, resource, holder, detail)
        with self.lock:
            for q in self.subscribers:
                if not q.full():
                    q.put(ev)

    # ------------------------------------------------------------ bloqueios
    def stale_sensors(self):
        limit = self.cfg.sensor_staleness_s.get("core.sensing.range")
        if not limit:
            return []
        now = self.clock()
        out = []
        for s in self.cfg.range_sensors:
            scan = self.adapter.range_scan(s["name"])
            if scan is None or now - scan.received > limit:
                out.append(s["name"])
        return out

    def blocked(self):
        """None se pode mover; senão o ErrorCode (sem prefixo)."""
        if self.lost:
            return "UNAVAILABLE"
        if self.estop.status()[0] or self.adapter.hardware_estop():
            return "ESTOPPED"
        if self.stale_sensors():
            return "SAFETY_BLOCKED"
        return None

    def clear(self, v):
        """Parada por obstáculo. -> (fator de velocidade, motivo); 0 = não pode."""
        if self.body is None or max(map(abs, v)) <= EPS:
            return 1.0, ""
        points, oldest, now = [], 0.0, self.clock()
        for s in self.cfg.range_sensors:
            scan = self.adapter.range_scan(s["name"])
            if scan is None:
                return 0.0, f"sensor {s['name']} sem leitura"
            mount = tuple(float(s.get(k, 0.0)) for k in ("mount_x_m", "mount_y_m", "mount_yaw_rad"))
            points += obstacles.scan_points(scan, mount)
            oldest = max(oldest, now - scan.received)
        return obstacles.check(points, *v, oldest, self.body)

    # ------------------------------------------------------------ comandos
    def command(self, lease_epoch, vx, vy, wz, validity_s, posture=None):
        """Chamado depois de o lease ser autorizado. -> (erro | None, aplicado, motivos)"""
        err = self.blocked()
        if err:
            return err, ZERO, []
        vx, vy, wz, reasons = project(self.cfg.envelope, vx, vy, wz)
        scale, why = self.clear((vx, vy, wz))
        if scale == 0:
            self.emit("OBSTACLE", 2, detail=why)
            self.stop()
            return "SAFETY_BLOCKED", ZERO, ["SAFETY"]
        if scale < 1:
            reasons = reasons + ["SAFETY"]
        max_validity = self.cfg.command_validity_s
        validity = min(validity_s, max_validity) if validity_s > 0 else max_validity
        if posture is not None:
            posture, more = limit_posture(self.spec, posture, self.held, 1.0 / self.adapter.control_hz)
            reasons = reasons + more
        with self.lock:
            self.target = (vx, vy, wz)
            self.expires = self.clock() + validity
            self.epoch = lease_epoch
            self.posture = posture
            self.waiting = False
        self.wake()
        return None, (vx * scale, vy * scale, wz * scale), reasons

    def stop(self):
        """Base parada; a postura fica como está (num humanoide, juntas em zero seriam um movimento)."""
        with self.lock:
            self.target, self.expires, self.epoch = ZERO, 0.0, 0
            self.posture, self.waiting = None, False
        self.wake()

    def halt(self, error):
        """Parada por segurança: a ação em curso falha com `error`."""
        if self.activities is not None:
            self.activities.preempt("FAILED", error)
        self.stop()

    def await_next(self):
        """Fim de bloco: base a zero no próximo ciclo; no lockstep, o próximo ciclo espera o próximo comando."""
        with self.lock:
            self.target, self.expires, self.posture = ZERO, 0.0, None
            self.waiting = self.adapter.lockstep

    def wake(self):
        with self.event:
            self.event.notify_all()

    def pending(self):
        """No lockstep, só há ciclo quando existe algo a executar (inclusive terminar de parar)."""
        if self.waiting:
            return False
        return (self.activities is not None and self.activities.current is not None) or self.target != ZERO \
            or self.output != ZERO

    # ------------------------------------------------------------ laço
    def tick(self):
        self.watch_leases()
        if self.activities is not None and not self.estop.status()[0] and not self.adapter.hardware_estop():
            self.activities.step()
        now = self.clock()
        if self.adapter.lockstep:
            dt = 1.0 / self.adapter.control_hz       # cada envio é exatamente um ciclo
        else:
            dt = min(now - self.last_tick, 0.1)
        self.last_tick = now

        hw = self.adapter.hardware_estop()
        stopped, category, causes = self.estop.status()
        if hw:
            stopped, category, causes = True, 0, ["HARDWARE_ESTOP"]
        if stopped and not self.was_stopped:
            for cause in causes:
                self.emit(cause, category, "robot")
            if self.activities is not None:
                self.activities.preempt(error="ESTOPPED")
        self.was_stopped = stopped

        stale = self.stale_sensors()
        with self.lock:
            wanted = self.target
        # Um comando vale vários ciclos: o obstáculo é conferido em todos, com a leitura mais nova.
        scale, why = (1.0, "") if stopped or stale else self.clear(wanted)
        if scale == 0:
            self.emit("OBSTACLE", 2, detail=why)
            self.halt("SAFETY_BLOCKED")
        with self.lock:
            moving = self.target != ZERO
            if stale and moving and not self.was_stale_sensor:
                self.emit("SENSOR_STALE", 2, detail=",".join(stale))
            self.was_stale_sensor = bool(stale)
            if stopped or stale:
                self.stop()          # liberar o e-stop nunca religa o movimento sozinho
            elif moving:
                if not self.leases.alive(self.epoch):
                    self.stop()      # lease devolvido, tomado ou vencido
                elif now >= self.expires:
                    self.emit("COMMAND_EXPIRED", 2)
                    self.stop()
            if stopped and category == 0:
                self.output = ZERO   # sem rampa
            else:
                e = self.cfg.envelope
                t = tuple(v * scale for v in self.target)
                self.output = (_ramp(self.output[0], t[0], e.max_accel * dt),
                               _ramp(self.output[1], t[1], e.max_accel * dt),
                               _ramp(self.output[2], t[2], e.max_alpha * dt))
            out, posture = self.output, self.posture
            if posture is not None:
                self.held = Posture(posture.height if posture.height is not None else self.held.height,
                                    {**self.held.joints, **posture.joints})
        self.adapter.send(out, posture)
        if self.activities is not None:
            self.activities.sent()
        if self.body is not None:
            stuck = self.contact.update(self.clock(), self.adapter.odometry(), out, dt)
            if stuck:
                self.emit("CONTACT", 2, detail=stuck)
                self.halt("SAFETY_BLOCKED")
        # Cat. 0 corta já; Cat. 1 corta depois de parado.
        cut = stopped and (category == 0 or (category == 1 and out == ZERO))
        if cut != self.power_cut:
            self.power_cut = cut
            self.adapter.set_power(not cut)
        self.after_tick()

    def watch_leases(self):
        for lease in self.leases.expire():
            self.emit("LEASE_STALE", 2, lease.resource, lease.holder)
            if lease.epoch == self.epoch or self.waiting:
                self.stop()

    def start(self, hz=None):
        self._run = True
        hz = hz or self.adapter.control_hz

        def loop():
            while self._run:
                try:
                    if self.adapter.lockstep and not self.pending():
                        self.watch_leases()
                        self.after_tick()
                        with self.event:
                            if not self.pending():
                                self.event.wait(0.02)
                        continue
                    self.tick()
                except AdapterLost as e:
                    log.error("robô perdido: %s", e)
                    self.lost = True
                    self.activities.preempt("FAILED", "UNAVAILABLE")
                    self.after_tick()
                    return
                except Exception:            # falha interna = parar, nunca seguir andando
                    log.exception("guardião")
                    self.stop()
                    self.output = ZERO
                    try:
                        self.adapter.send(ZERO)
                    except Exception:
                        log.exception("atuador")
                if not self.adapter.lockstep:
                    time.sleep(1 / hz)

        self.thread = threading.Thread(target=loop, daemon=True, name="guardian")
        self.thread.start()

    def shutdown(self):
        self._run = False
        if getattr(self, "thread", None):
            self.thread.join(timeout=1)
        self.stop()
        if not self.lost and not self.adapter.lockstep:
            self.adapter.send(ZERO)
