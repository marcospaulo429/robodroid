"""Robô de mentira: integra a velocidade recebida. Para testar sem hardware."""
import math
import threading
import time

from . import BASE, Adapter, Odom, Scan


class FakeAdapter(Adapter):
    supports = BASE + ("core.localization", "core.navigation", "ext.places")

    def __init__(self, cfg, clock=time.monotonic):
        self.cfg, self.clock = cfg, clock
        self.lock = threading.Lock()
        self.x = self.y = self.theta = 0.0
        self.cmd = (0.0, 0.0, 0.0)
        self.t = clock()
        self.sensors_frozen_at = None
        self.powered = True

    def _integrate(self):
        now = self.clock()
        dt, self.t = now - self.t, now
        vx, vy, wz = self.cmd
        c, s = math.cos(self.theta), math.sin(self.theta)
        self.x += (vx * c - vy * s) * dt
        self.y += (vx * s + vy * c) * dt
        self.theta = math.atan2(math.sin(self.theta + wz * dt), math.cos(self.theta + wz * dt))

    def send_velocity(self, vx, vy, wz):
        with self.lock:
            self._integrate()
            self.cmd = (vx, vy, wz)

    def odometry(self):
        with self.lock:
            self._integrate()
            return Odom(self.x, self.y, self.theta, *self.cmd, self.t)

    def range_scan(self, name):
        for s in self.cfg.range_sensors:
            if s["name"] == name:
                n, fov = int(s["beams"]), math.radians(s["fov_deg"])
                when = self.sensors_frozen_at or self.clock()
                return Scan(-fov / 2, fov / n, [2.0] * n, when, s["frame"])
        return None

    def map_pose(self):
        o = self.odometry()
        return o.x, o.y, o.theta

    def places(self):
        options = self.cfg.robot["binding"].get("options") or {}
        return {k: tuple(v) for k, v in (options.get("places") or {}).items()}

    def set_power(self, on):
        self.powered = on
