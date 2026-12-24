"""robod + ponte de verdade + simulador de mentira: relógio, navegação, corpo inteiro, sub-lease e skills."""
import math
import os
import pathlib
import threading
import time
import unittest

import robo_check
import yaml
from fake_sim import FakeSim
from robod import config
from robod.app import Runtime
from robodroid.v1 import common_pb2 as c
from robodroid_sdk import Robot, RobotError

ROOT = pathlib.Path(__file__).resolve().parents[2]
G1 = ROOT / "robots/g1-weg.robot.yaml"
APPS = ROOT / "runtime/tests/apps"


class Sim(unittest.TestCase):
    MODE, SPEED = "lockstep", 1.0

    def boot(self, speed=None, **kw):
        self.sim = FakeSim(mode=self.MODE, speed=speed or self.SPEED, **kw)
        self.addCleanup(self.sim.close)
        os.environ["ROBODROID_BRIDGE"] = f"127.0.0.1:{self.sim.port}"
        self.run_ = Runtime(config.load(G1), address="127.0.0.1:0", token="op", require_estop=False, skill_dirs=[APPS])
        self.addCleanup(self.run_.close)
        return Robot(f"127.0.0.1:{self.run_.port}", "teste", resource="robot")

    def until(self, fn, timeout=5):
        end = time.time() + timeout
        while time.time() < end:
            if fn():
                return True
            time.sleep(0.01)
        return False


class Lockstep(Sim):
    def test_time_only_advances_with_commands(self):
        with self.boot() as robot:
            time.sleep(0.3)
            self.assertEqual(self.sim.t, 0.0)
            robot.advance(0.5)
            self.assertTrue(self.until(lambda: self.run_.guardian.pending() is False))
            t = self.sim.t
            time.sleep(0.3)
            self.assertEqual(self.sim.t, t)
            self.assertAlmostEqual(self.sim.pose[0], 0.5, delta=0.1)

    def test_runs_are_identical(self):
        logs = []
        for _ in range(2):
            with self.boot() as robot:
                robot.advance(0.4)
                robot.turn(90)
                robot.go_to("table")
            logs.append(list(self.sim.commands))
        self.assertGreater(len(logs[0]), 100)
        self.assertEqual(logs[0], logs[1])

    def test_maneuver_ends_stopped_even_with_inertia_B4_B5(self):
        still = [((0.0, 0.0, 0.0), None, {})] * 60
        with self.boot(lag=0.35) as robot:
            robot.advance(1.0)
            robot.send_chunk(still, 0.02)              # o que ainda deslizar aparece aqui
            x, y, a = self.sim.pose
            self.assertAlmostEqual(x, 1.0, delta=0.10)
            robot.turn(90)
            robot.send_chunk(still, 0.02)
            self.assertAlmostEqual(self.sim.pose[2], math.pi / 2, delta=0.09)
            self.assertLess(math.hypot(self.sim.pose[0] - x, self.sim.pose[1] - y), 0.05)

    def test_swaying_at_the_edge_of_the_tolerance_ends(self):
        from robod.activities import Failed, Goal, Maneuver
        from types import SimpleNamespace
        env, t = config.load(G1).envelope, [0.0]
        for edge in (0.8, 1.0):                        # onde entra e onde sai
            start = SimpleNamespace(x=0.0, y=0.0, theta=0.0)
            man = Maneuver(env, "turn_by", 1.0, 0.0, start, lambda: t[0])
            goal, ended = Goal("turn_by", 1, man), False
            for n in range(1000):                      # 20 s
                t[0] += 0.02
                theta = 1.0 - env.tol_theta * edge + (0.001 if n // 5 % 2 else -0.001)
                try:
                    ended = man.tick(goal, SimpleNamespace(x=0.0, y=0.0, theta=theta)) is None
                except Failed:
                    ended = True
                if ended:
                    break
            self.assertTrue(ended, edge)

    def test_go_to_place_N1(self):
        with self.boot() as robot:
            robot.go_to("button")
            x, y, a = robot.pose()
        self.assertLess(math.hypot(x - 2, y - 1), 0.11)
        self.assertLess(abs(a - math.pi / 2), math.radians(7))

    def test_unreachable_N2_and_blocked(self):
        with self.boot(wall=1.0) as robot:
            with self.assertRaises(RobotError) as e:
                robot.go_to((50.0, 0.0, 0.0))
            self.assertEqual(e.exception.code, "GOAL_UNREACHABLE")
            with self.assertRaises(RobotError) as e:      # parede no caminho: replaneja duas vezes e desiste
                robot.go_to("button")
            self.assertEqual(e.exception.code, "GOAL_UNREACHABLE")

    def test_chunk_is_applied_verbatim_and_time_waits_between_chunks(self):
        chunk = [((0.01 * i, 0.0, 0.02 * i), 0.7, {"right_arm": [0.001 * i] * 7}) for i in range(40)]
        with self.boot() as robot:
            robot.send_chunk(chunk, 0.02)
            time.sleep(0.2)                               # "inferência": o mundo não anda
            self.assertEqual(len(self.sim.commands), 40)
            robot.send_chunk(chunk, 0.02)
            self.assertEqual(len(self.sim.commands), 80)
        for (base, posture), (b, h, j) in zip(self.sim.commands, chunk + chunk):
            self.assertEqual(base, b)
            self.assertEqual(posture, {"height": h, "joints": j})

    def test_app_dies_between_chunks_and_base_stops(self):
        robot = self.boot().__enter__()
        robot.send_chunk([((0.5, 0.0, 0.0), None, {"left_arm": [0.3] * 7})] * 5, 0.02)
        robot._quit.set()
        self.assertTrue(self.until(lambda: self.sim.commands[-1][0] == (0.0, 0.0, 0.0)))
        self.assertIsNone(self.sim.commands[-1][1])       # postura mantida, não zerada
        self.assertEqual(self.sim.held["joints"]["left_arm"], [0.3] * 7)

    def test_bad_chunks_are_refused_and_limits_reported(self):
        with self.boot() as robot:
            for steps, dt in (([((float("nan"), 0, 0), None, {})], 0.02), ([((0, 0, 0), None, {"tail": [0.0]})], 0.02),
                              ([((0, 0, 0), None, {"left_arm": [0.0] * 6})], 0.02), ([((0, 0, 0), None, {})], 0.1), ([], 0.02)):
                with self.assertRaises(RobotError) as e:
                    robot.send_chunk(steps, dt)
                self.assertEqual(e.exception.code, "INVALID_ARGUMENT")
            self.assertEqual(self.sim.commands, [])
            r = robot.send_chunk([((0, 0, 0), None, {"left_arm": [9.0] * 7}), ((0, 0, 0), None, {"left_arm": [1.0] * 7})], 0.02)
            self.assertEqual(r.steps_limited, 1)
            self.assertEqual(self.sim.commands[0][1]["joints"]["left_arm"], [3.0] * 7)

    def test_whole_body_needs_robot_lease(self):
        self.boot()
        with Robot(f"127.0.0.1:{self.run_.port}") as base_only:
            with self.assertRaises(RobotError) as e:
                base_only.send_chunk([((0, 0, 0), None, {})], 0.02)
            self.assertEqual(e.exception.code, "LEASE_NOT_OWNER")

    def test_handlers_run_on_the_sim_thread(self):
        seen = []
        with self.boot() as robot:
            self.sim.bridge.handlers["image"] = lambda name: seen.append(threading.current_thread()) or self.sim.image(name)
            self.assertEqual(robot.image()[:2], (480, 640))
        self.assertEqual(seen, [self.sim.thread])

    def test_sim_dies(self):
        with self.boot() as robot:
            self.sim.close()
            with self.assertRaises(RobotError):
                robot.advance(0.3)
            with self.assertRaises(RobotError) as e:
                robot.drive(vx=0.1)
            self.assertEqual(e.exception.code, "UNAVAILABLE")


class Skill(Sim):
    def test_catalog_only_has_what_fits_the_robot(self):
        with self.boot() as robot:
            skills = {s.name: s for s in robot.skills()}
        self.assertEqual(set(skills), {"press", "hang", "crash"})          # wrong_robot foi recusada
        self.assertEqual(list(skills["press"].targets), ["button"])        # "nowhere" não é lugar deste robô
        self.assertTrue(skills["press"].uses_oracle)

    def test_success_needs_dock_and_is_not_repeated(self):
        with self.boot() as robot:
            with self.assertRaises(RobotError) as e:
                robot.run_skill("press", "button")
            self.assertEqual(e.exception.code, "FAILED_PRECONDITION")
            robot.go_to("button")
            r = robot.run_skill("press", "button")
            self.assertEqual(r.message, "button feito")
            self.assertTrue(self.sim.pressed)
            robot.advance(-0.2)                                            # o controle voltou
            robot.go_to("button")
            with self.assertRaisesRegex(RobotError, "já foi feito"):
                robot.run_skill("press", "button")

    def test_policy_fails_then_attempts_run_out(self):
        os.environ["TEST_ARM"] = "0.1"
        self.addCleanup(os.environ.pop, "TEST_ARM")
        with self.boot() as robot:
            robot.go_to("button")
            for _ in range(2):
                with self.assertRaisesRegex(RobotError, "não terminou em 120 passos"):
                    robot.run_skill("press", "button")
            with self.assertRaisesRegex(RobotError, "tentado 2 vezes"):
                robot.run_skill("press", "button")

    def stopped_and_returned(self, robot):
        self.assertTrue(self.until(lambda: self.sim.commands[-1][0] == (0.0, 0.0, 0.0)))
        self.assertEqual(self.sim.held["joints"]["left_arm"], [0.2] * 7)
        robot.advance(0.2)

    def test_crash_and_hang_give_the_robot_back(self):
        with self.boot() as robot:
            for name, why in (("crash", "código 3"), ("hang", "2 s sem comandar")):
                with self.assertRaisesRegex(RobotError, why):
                    robot.run_skill(name)
                self.stopped_and_returned(robot)

    def test_owner_is_locked_out_while_lent_and_can_cancel(self):
        from robodroid.ext.v1 import skill_pb2 as sk
        with self.boot() as robot:
            r = robot.skills_.StartSkill(sk.StartSkillRequest(lease=robot._lease(), name="hang"))
            self.assertTrue(self.until(lambda: len(self.sim.commands) >= 10))
            with self.assertRaises(RobotError) as e:
                robot.drive(vx=0.1)
            self.assertEqual(e.exception.code, "LEASE_LENT")
            robot.skills_.CancelSkill(sk.CancelSkillRequest(lease=robot.use, goal_id=r.goal_id))
            self.stopped_and_returned(robot)

    def test_owner_dies_and_the_skill_dies_too(self):
        from robodroid.ext.v1 import skill_pb2 as sk
        robot = self.boot().__enter__()
        r = robot.skills_.StartSkill(sk.StartSkillRequest(lease=robot._lease(), name="hang"))
        self.assertTrue(self.until(lambda: len(self.sim.commands) >= 10))
        robot._quit.set()
        run = self.run_.skills.runs[r.goal_id.id]
        self.assertTrue(run.done.wait(3))
        self.assertEqual((run.state, run.error), ("PREEMPTED", "LEASE_STALE"))
        self.assertTrue(self.until(lambda: self.sim.commands[-1][0] == (0.0, 0.0, 0.0)))
        self.assertIsNotNone(run.process.wait(2))


class Realtime(Sim):
    MODE = "realtime"

    def test_same_motion_at_any_speed(self):
        for speed in (0.3, 1.0, 3.0):
            with self.boot(speed=speed) as robot:
                robot.advance(0.5)
                robot.turn(90)
            x, _, a = self.sim.pose
            self.assertAlmostEqual(x, 0.5, delta=0.12, msg=f"{speed}x")
            self.assertAlmostEqual(a, math.pi / 2, delta=0.12, msg=f"{speed}x")

    def test_dead_app_stops_the_robot(self):
        robot = self.boot().__enter__()
        robot.drive(vx=0.3)
        robot._quit.set()
        time.sleep(1.0)
        x = self.sim.pose[0]
        time.sleep(0.3)
        self.assertEqual(self.sim.pose[0], x)

    def test_world_moves_while_the_app_thinks(self):
        with self.boot() as robot:
            t = self.sim.t
            time.sleep(0.3)
            self.assertGreater(self.sim.t, t + 0.2)
            robot.send_chunk([((0.3, 0.0, 0.0), None, {"left_arm": [0.2] * 7})] * 10, 0.02)
            time.sleep(0.2)
            self.assertEqual(self.sim.commands[-1][0], (0.0, 0.0, 0.0))    # sem próximo bloco: para, mantém a postura
            self.assertEqual(self.sim.held["joints"]["left_arm"], [0.2] * 7)


class Manifests(unittest.TestCase):
    def test_vla_app_fits_the_g1_and_not_a_wheeled_robot(self):
        profiles = robo_check.load_profiles(ROOT / "spec/profiles")
        app = yaml.safe_load((ROOT / "apps/vla_g1factory/app.yaml").read_text())
        g1 = yaml.safe_load(G1.read_text())
        self.assertEqual(robo_check.check(app, g1, profiles)[:2], ("COMPATIBLE", []))
        tb3 = yaml.safe_load((ROOT / "spec/examples/robots/turtlebot3-burger.robot.yaml").read_text())
        verdict, findings, _ = robo_check.check(app, tb3, profiles)
        self.assertEqual(verdict, "INCOMPATIBLE")
        self.assertIn("ext.action.whole_body: o app exige", " ".join(f["message"] for f in findings))


if __name__ == "__main__":
    unittest.main()
