"""Parada por obstáculo (safety.obstacle_stop) e contato, com o manifesto do Mobi e o lidar do simulador de mentira."""
import copy
import math
import os
import random
import time
import unittest

import robo_check
import yaml
from fake_sim import FakeSim
from robod import config, obstacles
from robod.app import Runtime
from robodroid_sdk import Robot, RobotError
from test_sim import ROOT, Sim

MOBI = ROOT / "robots/mobi.robot.yaml"


def box(x0, y0, x1, y1):
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return list(zip(c, c[1:] + c[:1]))


class Manifest(unittest.TestCase):
    def test_incomplete_manifests_are_refused(self):
        good = yaml.safe_load(MOBI.read_text())
        self.assertIsNotNone(config.from_dict(good).body)
        for breaks in (lambda r: r.pop("geometry"), lambda r: r["safety"].pop("sensor_staleness_s"),
                       lambda r: r["capabilities"].pop("core.sensing.range"),
                       lambda r: r["geometry"]["footprint_m"].append([1, 1])):
            bad = copy.deepcopy(good)
            breaks(bad)
            with self.assertRaises(robo_check.Invalid):
                config.from_dict(bad)


class Guard(Sim):
    def boot(self, **kw):
        self.body = config.load(MOBI).body
        self.sim = FakeSim(mode=self.MODE, turn_center=self.body.center, **kw)
        self.addCleanup(self.sim.close)
        os.environ["ROBODROID_BRIDGE"] = f"127.0.0.1:{self.sim.port}"
        self.run_ = Runtime(config.load(MOBI), address="127.0.0.1:0", token="op", require_estop=False)
        self.addCleanup(self.run_.close)
        self.events = self.run_.guardian.subscribe()
        return Robot(f"127.0.0.1:{self.run_.port}", "teste")

    def causes(self):
        return [self.events.get_nowait().cause for _ in range(self.events.qsize())]

    def body_gap(self):
        """Menor distância do corpo a uma parede, medida no mundo (não pelo sensor)."""
        b, (px, py, yaw) = self.body, self.sim.pose
        best = math.inf
        for (x1, y1), (x2, y2) in self.sim.segments:
            for i in range(101):
                x, y = x1 + (x2 - x1) * i / 100 - px, y1 + (y2 - y1) * i / 100 - py
                x, y = x * math.cos(yaw) + y * math.sin(yaw), -x * math.sin(yaw) + y * math.cos(yaw)
                best = min(best, math.hypot(max(b.x[0] - x, x - b.x[1], 0), max(b.y[0] - y, y - b.y[1], 0)))
        return best

    def test_stops_before_the_wall_and_can_leave(self):
        with self.boot(segments=box(-3, -2, 1.5, 2)) as robot:
            with self.assertRaises(RobotError) as e:
                robot.advance(3.0)
            self.assertEqual(e.exception.code, "SAFETY_BLOCKED")
            self.assertIn("OBSTACLE", self.causes())
            self.assertGreater(self.body_gap(), 0.05)
            with self.assertRaises(RobotError):
                robot.drive(vx=0.3)
            robot.advance(-0.5)                       # para longe, pode

    def test_turn_is_blocked_only_towards_the_obstacle(self):
        """O giro é em torno do eixo das rodas, à frente do centro: quem varre longe é a traseira."""
        post = box(-0.09, 0.39, -0.06, 0.42)          # ao lado, à esquerda: a quina traseira esquerda bate girando à direita
        with self.boot(segments=post) as robot:
            with self.assertRaises(RobotError) as e:
                robot.turn(-90)
            self.assertEqual(e.exception.code, "SAFETY_BLOCKED")
            self.assertGreater(self.body_gap(), 0.0)
        with self.boot(segments=post) as robot:
            robot.turn(90)
            self.assertGreater(self.body_gap(), 0.0)

    def test_frozen_lidar_stops_S5(self):
        with self.boot(segments=box(-9, -9, 9, 9)) as robot:
            robot.advance(0.3)
            self.sim.lidar_on = False
            with self.assertRaises(RobotError):
                robot.advance(5.0)
            self.assertLess(self.sim.pose[0], 0.3 + 0.1 + 0.3 * 0.5 + 0.15)

    def test_contact_with_what_the_lidar_does_not_see(self):
        with self.boot(segments=box(-9, -9, 9, 9), wall=0.5) as robot:
            t = time.time()
            with self.assertRaises(RobotError) as e:
                robot.advance(2.0)
            self.assertEqual(e.exception.code, "SAFETY_BLOCKED")
            self.assertIn("CONTACT", self.causes())
            self.assertLess(time.time() - t, 20)

    def test_twenty_random_poses_never_touch(self):
        """Poses sorteadas, inclusive ruins: as que já nascem encostadas ficam só na conta de "não piorou"."""
        rng = random.Random(7)
        room = box(-2, -2, 2, 2) + box(0.4, 0.3, 0.9, 0.9)
        with self.boot(segments=room) as robot:
            blocked = 0
            for _ in range(20):
                while True:
                    self.sim.pose = [rng.uniform(-1.9, 1.9), rng.uniform(-1.9, 1.9), rng.uniform(-math.pi, math.pi)]
                    if self.body_gap() > 0.01:
                        break
                before = self.body_gap()
                self.run_.guardian.adapter.send((0.0, 0.0, 0.0))          # o robod vê a pose nova
                for _ in range(3):
                    try:
                        rng.choice([robot.advance, lambda d: robot.turn(d * 60)])(rng.choice([-1.5, -0.7, 0.7, 1.5]))
                    except RobotError as e:
                        self.assertEqual(e.code, "SAFETY_BLOCKED")
                        blocked += 1
                    self.assertGreater(self.body_gap(), min(before, 0.03) - 0.011)
            self.assertGreater(blocked, 5)


if __name__ == "__main__":
    unittest.main()
