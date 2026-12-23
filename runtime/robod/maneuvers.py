"""Manobras L1 em malha fechada sobre a odometria. Saem pelo guardião, como qualquer comando."""
import math
import secrets
import threading
import time

ODOM_MAX_AGE = 0.5
STALL_S = 5.0


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


class Goal:
    def __init__(self, kind, value, max_speed, epoch):
        self.id = secrets.token_hex(8)
        self.kind, self.value, self.max_speed, self.epoch = kind, value, max_speed, epoch
        self.state = "RUNNING"
        self.strategy = "UNSPECIFIED"
        self.progress = 0.0
        self.remaining = (0.0, 0.0, 0.0)
        self.error = None
        self.done = threading.Event()


class Maneuvers:
    def __init__(self, cfg, adapter, guardian, leases, clock=time.monotonic):
        self.cfg, self.adapter, self.guardian, self.leases = cfg, adapter, guardian, leases
        self.clock = clock
        self.lock = threading.RLock()
        self.current = None
        self.goals = {}

    def _odom(self):
        o = self.adapter.odometry()
        return o if o and self.clock() - o.received <= ODOM_MAX_AGE else None

    def start(self, kind, value, max_speed, epoch):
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
        if not self._odom():
            return "UNAVAILABLE", None
        goal = Goal(kind, value, max_speed, epoch)
        if kind == "advance":
            goal.strategy = "UNSPECIFIED"
        else:
            goal.strategy = "IN_PLACE" if env.can_rotate_in_place else "ARC"
        with self.lock:
            self.preempt()
            self.current = goal
            self.goals[goal.id] = goal
            while len(self.goals) > 50:
                self.goals.pop(next(iter(self.goals)))
        threading.Thread(target=self._run, args=(goal,), daemon=True).start()
        return None, goal

    def _finish(self, goal, state, error=None):
        with self.lock:
            if goal.done.is_set():
                return
            goal.state, goal.error = state, error
            if self.current is goal:
                self.current = None
                self.guardian.stop()
            goal.done.set()

    def preempt(self, state="PREEMPTED"):
        with self.lock:
            if self.current:
                self._finish(self.current, state)

    def cancel(self, goal_id):
        with self.lock:
            goal = self.goals.get(goal_id)
            if not goal:
                return False
            self._finish(goal, "CANCELLED")
            return True

    def _run(self, goal):
        env = self.cfg.envelope
        start = self._odom()
        if not start:
            return self._finish(goal, "FAILED", "UNAVAILABLE")
        if goal.kind == "turn_by":
            total = goal.value
        elif goal.kind == "turn_to":
            total = wrap(goal.value - start.theta)
        else:
            total = goal.value
        tol = env.tol_xy if goal.kind == "advance" else env.tol_theta
        turned, last_theta = 0.0, start.theta
        best, best_at = abs(total), self.clock()
        while not goal.done.is_set():
            o = self._odom()
            if not o:
                return self._finish(goal, "FAILED", "UNAVAILABLE")
            if not self.leases.alive(goal.epoch):
                return self._finish(goal, "PREEMPTED", "LEASE_STALE")
            turned += wrap(o.theta - last_theta)
            last_theta = o.theta
            if goal.kind == "advance":
                done = ((o.x - start.x) * math.cos(start.theta)
                        + (o.y - start.y) * math.sin(start.theta))
            else:
                done = turned
            rem = total - done
            goal.progress = min(1.0, max(0.0, 1 - abs(rem) / abs(total))) if total else 1.0
            goal.remaining = (rem, 0.0, 0.0) if goal.kind == "advance" else (0.0, 0.0, rem)
            if abs(rem) <= tol * 0.8:
                goal.progress = 1.0
                return self._finish(goal, "SUCCEEDED")
            if abs(rem) < best - tol * 0.2:
                best, best_at = abs(rem), self.clock()
            elif self.clock() - best_at > STALL_S:
                return self._finish(goal, "FAILED", "TIMEOUT")
            vx, wz = self._velocity(goal, rem, wrap(start.theta - o.theta))
            with self.lock:
                if goal.done.is_set():
                    return
                err, _, _ = self.guardian.command(goal.epoch, vx, 0.0, wz,
                                                  self.cfg.command_validity_s)
            if err:
                return self._finish(goal, "PREEMPTED", err)
            time.sleep(0.02)

    def _velocity(self, goal, rem, heading_error):
        env = self.cfg.envelope
        sign = math.copysign(1.0, rem)
        if goal.kind == "advance":
            top = env.max_vx if rem > 0 else env.max_reverse_vx
            if goal.max_speed > 0:
                top = min(top, goal.max_speed)
            v = min(top, max(0.02, math.sqrt(env.max_accel * abs(rem))))   # freia a tempo
            return sign * v, max(-0.5, min(0.5, 1.5 * heading_error))
        w = min(env.max_wz, max(0.1, math.sqrt(env.max_alpha * abs(rem))))
        if env.can_rotate_in_place:
            return 0.0, sign * w
        radius = max(env.min_turn_radius_m, 0.01)       # arco: anda para a frente virando
        v = min(env.max_vx, w * radius)
        return v, sign * v / radius
