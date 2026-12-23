"""Guardião: o ÚNICO ponto que escreve no atuador (core.safety 1.0, item 1)."""
import collections
import logging
import math
import queue
import threading
import time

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


def _ramp(cur, tgt, step):
    return cur + max(-step, min(step, tgt - cur))


class Guardian:
    def __init__(self, cfg, adapter, leases, estop, clock=time.monotonic):
        self.cfg, self.adapter, self.leases, self.estop = cfg, adapter, leases, estop
        self.clock = clock
        self.lock = threading.RLock()
        self.target, self.expires, self.epoch = ZERO, 0.0, 0
        self.output = ZERO
        self.last_tick = clock()
        self.subscribers = []
        self.was_stopped = False
        self.was_stale_sensor = False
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
        if self.estop.status()[0] or self.adapter.hardware_estop():
            return "ESTOPPED"
        if self.stale_sensors():
            return "SAFETY_BLOCKED"
        return None

    # ------------------------------------------------------------ comandos
    def command(self, lease_epoch, vx, vy, wz, validity_s):
        """Chamado depois de o lease ser autorizado. -> (erro | None, aplicado, motivos)"""
        err = self.blocked()
        if err:
            return err, ZERO, []
        vx, vy, wz, reasons = project(self.cfg.envelope, vx, vy, wz)
        max_validity = self.cfg.command_validity_s
        validity = min(validity_s, max_validity) if validity_s > 0 else max_validity
        with self.lock:
            self.target = (vx, vy, wz)
            self.expires = self.clock() + validity
            self.epoch = lease_epoch
        return None, (vx, vy, wz), reasons

    def stop(self):
        with self.lock:
            self.target, self.expires, self.epoch = ZERO, 0.0, 0

    # ------------------------------------------------------------ laço
    def tick(self):
        now = self.clock()
        dt, self.last_tick = min(now - self.last_tick, 0.1), now
        for lease in self.leases.expire():
            self.emit("LEASE_STALE", 2, lease.resource, lease.holder)
            if lease.epoch == self.epoch:
                self.stop()

        hw = self.adapter.hardware_estop()
        stopped, category, causes = self.estop.status()
        if hw:
            stopped, category, causes = True, 0, ["HARDWARE_ESTOP"]
        if stopped and not self.was_stopped:
            for cause in causes:
                self.emit(cause, category, "robot")
        self.was_stopped = stopped

        stale = self.stale_sensors()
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
                t = self.target
                self.output = (_ramp(self.output[0], t[0], e.max_accel * dt),
                               _ramp(self.output[1], t[1], e.max_accel * dt),
                               _ramp(self.output[2], t[2], e.max_alpha * dt))
            out = self.output
        self.adapter.send_velocity(*out)
        # Cat. 0 corta já; Cat. 1 corta depois de parado.
        cut = stopped and (category == 0 or (category == 1 and out == ZERO))
        if cut != self.power_cut:
            self.power_cut = cut
            self.adapter.set_power(not cut)

    def start(self, hz=50):
        self._run = True

        def loop():
            while self._run:
                try:
                    self.tick()
                except Exception:            # falha interna = parar, nunca seguir andando
                    log.exception("guardião")
                    self.stop()
                    self.output = ZERO
                    try:
                        self.adapter.send_velocity(*ZERO)
                    except Exception:
                        log.exception("atuador")
                time.sleep(1 / hz)

        self.thread = threading.Thread(target=loop, daemon=True, name="guardian")
        self.thread.start()

    def shutdown(self):
        self._run = False
        if getattr(self, "thread", None):
            self.thread.join(timeout=1)
        self.stop()
        self.adapter.send_velocity(*ZERO)
