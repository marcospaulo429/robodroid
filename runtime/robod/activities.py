"""Ações longas: manobras (L1), navegação (L2) e blocos de ação de corpo inteiro.

Uma por vez. Nada aqui tem thread: o guardião chama `step()` uma vez por ciclo, no relógio do robô, e o
resultado sai por ele como qualquer comando. Assim o comportamento não depende da velocidade do simulador.
"""
import math
import secrets
import threading

from .adapters import NoPath, Posture, wrap

ODOM_MAX_AGE = 0.5
STALL_S = 5.0
SETTLE_S = 0.3
POS_GAIN, YAW_GAIN = 1.2, 2.0      # os do NavController do IHS


class Goal:
    def __init__(self, kind, epoch, controller, strategy="UNSPECIFIED"):
        self.id = secrets.token_hex(8)
        self.kind, self.epoch, self.controller, self.strategy = kind, epoch, controller, strategy
        self.state = "RUNNING"
        self.progress = 0.0
        self.remaining = (0.0, 0.0, 0.0)
        self.recoveries = 0
        self.steps_done = self.steps_limited = 0
        self.error = None
        self.done = threading.Event()


class Failed(Exception):
    def __init__(self, code):
        self.code = code


# ---------------------------------------------------------------- L1
class Maneuver:
    """Malha fechada na odometria. tick() -> (vx, vy, wz), ou None quando chegou.

    Freia antes do alvo e só termina depois de SETTLE_S parada dentro da tolerância: um robô com inércia (um
    humanoide a 1 m/s desliza uns 35 cm) não pode dizer "cheguei" em movimento.
    """

    def __init__(self, env, kind, value, max_speed, start, clock):
        self.env, self.kind, self.max_speed, self.start, self.clock = env, kind, max_speed, start, clock
        self.total = wrap(value - start.theta) if kind == "turn_to" else value
        self.tol = env.tol_xy if kind == "advance" else env.tol_theta
        self.turned, self.last_theta = 0.0, start.theta
        self.best, self.best_at = abs(self.total), clock()
        self.inside_since = self.still = None            # still: (quanto faltava, quando)

    def tick(self, goal, o):
        s = self.start
        self.turned += wrap(o.theta - self.last_theta)
        self.last_theta = o.theta
        if self.kind == "advance":
            done = (o.x - s.x) * math.cos(s.theta) + (o.y - s.y) * math.sin(s.theta)
        else:
            done = self.turned
        rem = self.total - done
        goal.progress = min(1.0, max(0.0, 1 - abs(rem) / abs(self.total))) if self.total else 1.0
        goal.remaining = (rem, 0.0, 0.0) if self.kind == "advance" else (0.0, 0.0, rem)
        now = self.clock()
        # Entra com 0,8 da tolerância e só sai com ela inteira: sem essa folga, um corpo que balança na borda entra e
        # sai para sempre. O relógio de travamento não zera aqui, então tudo isto tem fim.
        if abs(rem) <= self.tol * (0.8 if self.inside_since is None else 1.0):
            goal.progress = 1.0
            if self.inside_since is None:
                self.inside_since = now
            if self.still is None or abs(rem - self.still[0]) > self.tol * 0.2:     # ainda desliza: conta de novo
                self.still = (rem, now)
            settled = now - self.still[1] >= SETTLE_S or now - self.inside_since >= 10 * SETTLE_S  # balanço sem fim
            return None if settled else (0.0, 0.0, 0.0)
        self.inside_since = self.still = None
        if abs(rem) < self.best - self.tol * 0.2:
            self.best, self.best_at = abs(rem), now
        elif now - self.best_at > STALL_S:
            raise Failed("TIMEOUT")
        side = (o.x - s.x) * math.sin(s.theta) - (o.y - s.y) * math.cos(s.theta)    # quanto falta para voltar à reta
        return self._velocity(rem, wrap(s.theta - o.theta), side)

    def _velocity(self, rem, heading_error, side):
        env = self.env
        sign = math.copysign(1.0, rem)
        if self.kind == "advance":
            top = env.max_vx if rem > 0 else env.max_reverse_vx
            if self.max_speed > 0:
                top = min(top, self.max_speed)
            v = min(top, max(0.02, min(math.sqrt(env.max_accel * abs(rem)), POS_GAIN * abs(rem))))   # freia a tempo
            vy = max(-0.3, min(0.3, POS_GAIN * side)) if env.holonomic else 0.0
            return sign * v, vy, max(-0.5, min(0.5, 1.5 * heading_error))
        w = min(env.max_wz, max(0.1, min(math.sqrt(env.max_alpha * abs(rem)), YAW_GAIN * abs(rem))))
        if env.can_rotate_in_place:
            return 0.0, 0.0, sign * w
        radius = max(env.min_turn_radius_m, 0.01)       # arco: anda para a frente virando
        v = min(env.max_vx, w * radius)
        return v, 0.0, sign * v / radius


# ---------------------------------------------------------------- L2
YAW_RATE_MAX, YAW_DEADZONE = 1.0, 0.01


def yaw_rate(err):
    return 0.0 if abs(err) < YAW_DEADZONE else max(-YAW_RATE_MAX, min(YAW_RATE_MAX, YAW_GAIN * err))


class Leg:
    """Um trecho reto até `target`. Mesma lei de controle do NavController do IHS (harness_skills/locomotion.py)."""

    def __init__(self, target, prev, vmax, hz, holonomic, pos_tol=0.10, yaw_tol=math.radians(6), near=0.6, settle=15,
                 position_only=False):
        self.target, self.vmax, self.hz, self.holonomic = target, vmax, hz, holonomic
        self.pos_tol, self.near, self.settle = pos_tol, near, settle
        self.yaw_tol = math.inf if position_only else yaw_tol
        d = math.hypot(target[0] - prev[0], target[1] - prev[1])
        self.max_ticks = int(hz * (d / max(0.6 * vmax, 0.05) + 6.0)) + int(3 * hz)
        self.blocked_ticks = int(4 * hz)
        self.n = self.settled = self.best_n = 0
        self.best = math.inf

    def errors(self, p):
        return math.hypot(self.target[0] - p[0], self.target[1] - p[1]), wrap(self.target[2] - p[2])

    def tick(self, p):
        """-> ((vx, vy, wz), running | done | timeout | blocked)"""
        self.n += 1
        dist, dyaw = self.errors(p)
        if dist < self.best - 0.05:
            self.best, self.best_n = dist, self.n
        if dist <= self.pos_tol and abs(dyaw) <= self.yaw_tol:
            self.settled += 1
            return (0.0, 0.0, 0.0), "done" if self.settled >= self.settle else "running"
        self.settled = 0
        if self.n > self.max_ticks:
            return (0.0, 0.0, 0.0), "timeout"
        if dist > self.pos_tol and self.n - self.best_n > self.blocked_ticks:
            return (0.0, 0.0, 0.0), "blocked"
        if dist <= self.pos_tol:                         # só falta o rumo
            return (0.0, 0.0, yaw_rate(dyaw)), "running"
        heading = math.atan2(self.target[1] - p[1], self.target[0] - p[0])
        off = wrap(heading - p[2])
        speed = max(0.08, min(self.vmax, 1.2 * dist))
        if not self.holonomic:                           # vira para o ponto antes de andar
            return (speed * max(0.0, math.cos(off)) if abs(off) < math.radians(20) else 0.0, 0.0, yaw_rate(off)), "running"
        aim = off if dist > self.near else dyaw
        if dist > self.near and abs(off) > math.radians(35):
            speed = 0.08
        vx, vy = math.cos(off) * speed, math.sin(off) * speed
        return (vx, max(-0.3, min(0.3, vy)), yaw_rate(aim)), "running"


class Navigation:
    """Segue os pontos do planejador do adaptador; se travar, replaneja com mais folga."""

    def __init__(self, adapter, env, target, vmax, hz):
        self.adapter, self.env, self.target, self.vmax, self.hz = adapter, env, target, vmax, hz
        self._plan(0.0)

    def _plan(self, extra):
        start = self.adapter.map_pose()
        if start is None:
            raise Failed("NOT_LOCALIZED")
        points = self.adapter.plan(start, self.target, extra)      # pode levantar NoPath
        self.legs, prev = [], start
        for i, p in enumerate(points):
            last = i == len(points) - 1
            self.legs.append(Leg(p, prev, self.vmax, self.hz, self.env.holonomic) if last else
                             Leg(p, prev, self.vmax, self.hz, self.env.holonomic, pos_tol=0.25, near=0.0, settle=1,
                                 position_only=True))
            prev = p

    def tick(self, goal, _odom):
        p = self.adapter.map_pose()
        if p is None:
            raise Failed("NOT_LOCALIZED")
        while True:
            cmd, status = self.legs[0].tick(p)
            goal.remaining = (math.hypot(self.target[0] - p[0], self.target[1] - p[1]), 0.0, wrap(self.target[2] - p[2]))
            if status == "done":
                if len(self.legs) == 1:
                    return None
                self.legs.pop(0)
                continue
            if status == "blocked" and goal.recoveries < 2:
                goal.recoveries += 1
                try:
                    self._plan(0.08 * goal.recoveries)
                    return 0.0, 0.0, 0.0
                except NoPath:
                    raise Failed("GOAL_UNREACHABLE") from None
            if status in ("blocked", "timeout"):
                raise Failed("GOAL_UNREACHABLE" if status == "blocked" else "TIMEOUT")
            return cmd


# ---------------------------------------------------------------- corpo inteiro
class Chunk:
    """Bloco de passos [(base, Posture)]: um por ciclo de controle."""

    def __init__(self, steps):
        self.steps, self.i = steps, 0

    def tick(self, goal, _odom):
        step = self.steps[self.i]
        self.i += 1
        goal.steps_done = self.i
        goal.progress = self.i / len(self.steps)
        return step


class Activities:
    def __init__(self, cfg, adapter, guardian, leases):
        self.cfg, self.adapter, self.guardian, self.leases = cfg, adapter, guardian, leases
        self.lock = threading.RLock()
        self.current = None
        self.goals = {}
        self.on_chunk = lambda goal: None                # skills: conta passos

    # ------------------------------------------------------------ início
    def _begin(self, goal):
        with self.lock:
            self.preempt()
            self.guardian.waiting = False                # há o que executar: o tempo volta a andar
            self.current = goal
            self.goals[goal.id] = goal
            while len(self.goals) > 200:
                self.goals.pop(next(iter(self.goals)))
        self.guardian.wake()
        return None, goal

    def _odom(self):
        o = self.adapter.odometry()
        return o if o and self.adapter.clock() - o.received <= ODOM_MAX_AGE else None

    def start_maneuver(self, kind, value, max_speed, epoch):
        """-> (erro | None, goal | None)"""
        env = self.cfg.envelope
        if kind not in ("turn_by", "turn_to", "advance"):
            return "UNSUPPORTED", None
        if not math.isfinite(value) or not math.isfinite(max_speed):
            return "INVALID_ARGUMENT", None
        if kind == "advance" and value < 0 and env.max_reverse_vx <= 0:
            return "UNSUPPORTED", None
        blocked = self.guardian.blocked()
        if blocked:
            return blocked, None
        odom = self._odom()
        if not odom:
            return "UNAVAILABLE", None
        if kind == "advance" and max_speed <= 0:
            max_speed = self.cfg.nav_speed               # sem pedido explícito, a velocidade de cruzeiro do robô (0 = máx.)
        strategy = "UNSPECIFIED"
        if kind != "advance":
            strategy = "IN_PLACE" if env.can_rotate_in_place else "ARC"
        return self._begin(Goal(kind, epoch, Maneuver(env, kind, value, max_speed, odom, self.adapter.clock), strategy))

    def start_navigation(self, target, max_speed, epoch):
        if not all(map(math.isfinite, (*target, max_speed))):
            return "INVALID_ARGUMENT", None
        blocked = self.guardian.blocked()
        if blocked:
            return blocked, None
        top = self.cfg.nav_speed
        vmax = min(top, max_speed) if max_speed > 0 else top
        try:
            nav = Navigation(self.adapter, self.cfg.envelope, target, vmax, self.adapter.control_hz)
        except NoPath:
            return "GOAL_UNREACHABLE", None
        except Failed as e:
            return e.code, None
        return self._begin(Goal("go_to", epoch, nav))

    def start_chunk(self, steps, epoch):
        blocked = self.guardian.blocked()
        if blocked:
            return blocked, None
        return self._begin(Goal("chunk", epoch, Chunk(steps)))

    # ------------------------------------------------------------ fim
    def _finish(self, goal, state, error=None):
        with self.lock:
            if goal.done.is_set():
                return
            goal.state, goal.error = state, error
            if self.current is goal:
                self.current = None
                # Bloco terminado: no lockstep o tempo para até o próximo bloco (o VLA está pensando).
                if goal.kind == "chunk" and state == "SUCCEEDED":
                    self.guardian.await_next()
                else:
                    self.guardian.stop()
            if goal.kind == "chunk":
                self.on_chunk(goal)
            goal.done.set()

    def preempt(self, state="PREEMPTED", error=None):
        with self.lock:
            if self.current:
                self._finish(self.current, state, error)

    def cancel(self, goal_id):
        with self.lock:
            goal = self.goals.get(goal_id)
            if not goal:
                return False
            self._finish(goal, "CANCELLED")
            return True

    # ------------------------------------------------------------ um ciclo (chamado pelo guardião)
    def step(self):
        with self.lock:
            goal = self.current
            if goal is None:
                return
            if not self.leases.alive(goal.epoch):
                return self._finish(goal, "PREEMPTED", "LEASE_STALE")
            odom = self._odom()
            if not odom:
                return self._finish(goal, "FAILED", "UNAVAILABLE")
            try:
                cmd = goal.controller.tick(goal, odom)
            except Failed as e:
                return self._finish(goal, "FAILED", e.code)
            if cmd is None:
                return self._finish(goal, "SUCCEEDED")
            base, posture = cmd if isinstance(cmd[1], Posture) else (cmd, None)
            err, _, reasons = self.guardian.command(goal.epoch, *base, self.cfg.command_validity_s, posture)
            goal.steps_limited += bool(reasons)
            if err:
                return self._finish(goal, "FAILED" if err == "SAFETY_BLOCKED" else "PREEMPTED", err)

    def sent(self):
        """Depois do envio: um bloco termina junto com o seu último passo, sem gastar um ciclo a mais."""
        with self.lock:
            goal = self.current
            if goal is not None and goal.kind == "chunk" and goal.controller.i >= len(goal.controller.steps):
                self._finish(goal, "SUCCEEDED")
