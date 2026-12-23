"""Testes de ponta a ponta (gRPC real, robô de mentira). IDs S*/B* = fichas em spec/capabilities."""
import math
import pathlib
import time
import unittest

import grpc
import yaml

import robo_check
from robod import config, estop as estop_mod
from robod.app import Runtime
from robodroid_sdk import Robot, RobotError
from robodroid.v1 import (common_pb2 as c, motion_base_pb2 as mb, runtime_pb2 as rt,
                          runtime_pb2_grpc as rtg, safety_pb2 as sf, safety_pb2_grpc as sfg)

SPEC = pathlib.Path(__file__).resolve().parents[2] / "spec"
TB3 = SPEC / "examples/robots/turtlebot3-burger.robot.yaml"
ACK = SPEC / "examples/robots/ackermann-racer.robot.yaml"


class Base(unittest.TestCase):
    ROBOT = TB3
    REQUIRE_ESTOP = False

    def setUp(self):
        self.run_ = Runtime(config.load(self.ROBOT), adapter_kind="fake", address="127.0.0.1:0",
                            token="op", require_estop=self.REQUIRE_ESTOP)
        self.addr = f"127.0.0.1:{self.run_.port}"
        self.addCleanup(self.run_.close)

    def speed(self):
        return self.run_.adapter.cmd


class Motion(Base):
    def test_speed_is_capped_B3_S8(self):
        with Robot(self.addr) as robot:
            r = robot.drive(vx=1.0)
            self.assertAlmostEqual(r.applied.vx_mps, 0.22)
            self.assertTrue(r.limited)
            time.sleep(0.2)
            self.assertLessEqual(self.speed()[0], 0.22 + 1e-9)

    def test_no_strafe_on_differential_B1(self):
        with Robot(self.addr) as robot:
            r = robot.drive(vy=0.2)
            self.assertEqual(r.applied.vy_mps, 0)
            self.assertIn(mb.LIMIT_REASON_NON_HOLONOMIC, r.reasons)

    def test_command_expires_S4(self):
        with Robot(self.addr) as robot:
            robot.drive(vx=0.2, validity=0.2)
            time.sleep(0.1)
            self.assertGreater(self.speed()[0], 0)
            time.sleep(0.8)
            self.assertEqual(self.speed(), (0, 0, 0))

    def test_turn_and_advance_B4_B5(self):
        with Robot(self.addr) as robot:
            robot.turn(90)
            robot.advance(0.3)
        time.sleep(0.3)
        o = self.run_.adapter.odometry()
        self.assertAlmostEqual(o.theta, math.pi / 2, delta=0.08)
        self.assertAlmostEqual(o.y, 0.3, delta=0.07)

    def test_nan_rejected(self):
        with Robot(self.addr) as robot:
            with self.assertRaises(RobotError):
                robot.drive(vx=float("nan"))


class Leases(Base):
    def test_one_owner(self):
        with Robot(self.addr, "a"):
            with self.assertRaisesRegex(RobotError, "ALREADY_CLAIMED"):
                with Robot(self.addr, "b"):
                    pass

    def test_app_dies_robot_stops_and_stale_is_rejected_S1_S3(self):
        robot = Robot(self.addr).__enter__()
        robot._quit.set()                      # o app "morre": para de enviar Retain
        robot.drive(vx=0.2)
        time.sleep(1.2)
        self.assertEqual(self.speed(), (0, 0, 0))
        with self.assertRaisesRegex(RobotError, "LEASE_STALE"):
            robot.drive(vx=0.2)

    def test_old_owner_rejected_S2(self):
        old = Robot(self.addr, "a").__enter__()
        old._quit.set()
        time.sleep(0.7)
        with Robot(self.addr, "b"):
            with self.assertRaisesRegex(RobotError, "LEASE_NOT_OWNER"):
                old.drive(vx=0.1)

    def test_take_needs_operator(self):
        stub = sfg.LeaseServiceStub(grpc.insecure_channel(self.addr))
        req = sf.TakeLeaseRequest(resource="base")
        self.assertEqual(stub.TakeLease(req).status, sf.LEASE_STATUS_NOT_AUTHORIZED)
        r = stub.TakeLease(req, metadata=[("x-operator-token", "op")])
        self.assertEqual(r.status, sf.LEASE_STATUS_OK)


class Safety(Base):
    REQUIRE_ESTOP = True
    MD = [("x-operator-token", "op")]

    def endpoint(self):
        self.estop = sfg.EstopServiceStub(grpc.insecure_channel(self.addr))
        cfg = sf.EstopEndpointConfig(name="t")
        cfg.timeout.FromMilliseconds(500)
        self.reg = self.estop.RegisterEndpoint(sf.RegisterEndpointRequest(config=cfg),
                                               metadata=self.MD)
        self.challenge = self.reg.first_challenge

    def checkin(self, level=sf.ESTOP_LEVEL_NONE, md=MD):
        r = self.estop.EstopCheckIn(sf.EstopCheckInRequest(
            endpoint_id=self.reg.endpoint_id, challenge=self.challenge,
            response=estop_mod.answer(self.challenge), level=level), metadata=md)
        self.challenge = r.next_challenge or self.challenge
        return r

    def test_no_operator_no_motion(self):
        with Robot(self.addr) as robot:
            with self.assertRaisesRegex(RobotError, "ESTOPPED"):
                robot.drive(vx=0.1)

    def test_endpoint_vanishes_S6_and_release_needs_operator_S9(self):
        self.endpoint()
        self.assertEqual(self.checkin(md=[]).error.code, c.ERROR_CODE_SAFETY_BLOCKED)
        self.checkin()
        with Robot(self.addr) as robot:
            robot.drive(vx=0.2, validity=0.5)
            time.sleep(1.0)                    # sem check-in
            self.assertEqual(self.speed(), (0, 0, 0))
            with self.assertRaisesRegex(RobotError, "ESTOPPED"):
                robot.drive(vx=0.2)
            self.checkin()
            self.assertEqual(self.speed(), (0, 0, 0))    # liberar não religa sozinho
            robot.drive(vx=0.1)


class FrozenSensor(Base):
    def test_stale_sensor_stops_S5(self):
        with Robot(self.addr) as robot:
            robot.drive(vx=0.2)
            self.run_.adapter.sensors_frozen_at = time.monotonic() - 10
            time.sleep(0.8)
            self.assertEqual(self.speed(), (0, 0, 0))
            with self.assertRaisesRegex(RobotError, "SAFETY_BLOCKED"):
                robot.drive(vx=0.2)


class Ackermann(Base):
    ROBOT = ACK

    def test_no_rotate_in_place_B2(self):
        with Robot(self.addr) as robot:
            r = robot.drive(wz=1.0)
            self.assertEqual(r.applied.wz_radps, 0)
            self.assertIn(mb.LIMIT_REASON_NO_ROTATE_IN_PLACE, r.reasons)

    def test_turn_uses_arc_B4(self):
        with Robot(self.addr) as robot:
            last = robot.turn(90)
        self.assertEqual(last.strategy, mb.MANEUVER_STRATEGY_ARC)


class Check(Base):
    ROBOT = SPEC / "examples/robots/mecanum-amr.robot.yaml"

    def test_never_advertises_what_is_not_implemented(self):
        stub = rtg.RuntimeServiceStub(grpc.insecure_channel(self.addr))
        info = stub.GetRobotInfo(rt.GetRobotInfoRequest())
        names = {d.id.name for d in info.capabilities}
        self.assertNotIn("ext.audio.speech", names)
        app = "\n".join(["schema: robodroid.org/app/v1", "id: a.b", "version: 0.0.1", "entrypoint: {}",
                         "requires: {ext.audio.speech: '>=1.0'}"])
        r = stub.CheckCompatibility(rt.CheckCompatibilityRequest(app_manifest=app))
        self.assertEqual(r.verdict, rt.CHECK_VERDICT_INCOMPATIBLE)
        self.assertEqual(r.findings[0].required, ">=1.0")
        self.assertIn("ext.audio.speech", r.findings[0].message)


if __name__ == "__main__":
    unittest.main()
