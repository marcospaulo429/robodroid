"""SDK mínimo para apps. Uso:

    from robodroid_sdk import Robot
    with Robot(app_id="meu.app") as robot:
        robot.advance(0.5)
        robot.turn(90)
"""
import math
import pathlib
import sys
import threading
import time

_GEN = pathlib.Path(__file__).resolve().parents[2] / "runtime" / "gen"
if str(_GEN) not in sys.path:
    sys.path.insert(0, str(_GEN))

import grpc  # noqa: E402
from robodroid.v1 import (common_pb2 as c, motion_base_pb2 as mb,  # noqa: E402
                          motion_base_pb2_grpc as mbg, safety_pb2 as sf, safety_pb2_grpc as sfg,
                          sensing_range_pb2 as sr, sensing_range_pb2_grpc as srg)


class RobotError(RuntimeError):
    pass


def _check(err):
    if err.code != c.ERROR_CODE_OK:
        raise RobotError(f"{c.ErrorCode.Name(err.code)[11:]} {err.message}".strip())


class Robot:
    def __init__(self, address="127.0.0.1:50051", app_id="app"):
        self.channel = grpc.insecure_channel(address)
        self.md = [("x-app-id", app_id)]
        self.leases = sfg.LeaseServiceStub(self.channel)
        self.motion = mbg.MotionBaseServiceStub(self.channel)
        self.ranges = srg.RangeSensingServiceStub(self.channel)
        self.use, self.sequence, self.lost = None, 0, None
        self._quit = threading.Event()

    def __enter__(self):
        r = self.leases.AcquireLease(sf.AcquireLeaseRequest(resource="base"),
                                     metadata=self.md, timeout=3)
        if r.status != sf.LEASE_STATUS_OK:
            raise RobotError(f"lease: {sf.LeaseStatus.Name(r.status)[13:]} {r.current_holder}")
        self.use = r.grant.lease
        self.timeout = r.grant.lease_timeout.ToNanoseconds() / 1e9
        self.thread = threading.Thread(target=self._retain, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self._quit.set()
        self.thread.join(timeout=1)
        try:
            self.leases.ReturnLease(sf.ReturnLeaseRequest(lease=self.use), timeout=1)
        except grpc.RpcError:
            pass                        # o robô para sozinho quando o lease vence
        self.channel.close()

    def _retain(self):
        last = time.monotonic()
        while not self._quit.wait(self.timeout / 3):
            # Se o prazo já passou, NÃO reativar sozinho: o app precisa saber (core.safety 5).
            if time.monotonic() - last > self.timeout:
                self.lost = "STALE"
                return
            try:
                r = self.leases.RetainLease(sf.RetainLeaseRequest(lease=self.use),
                                            timeout=self.timeout / 3)
            except grpc.RpcError:
                continue
            if r.status != sf.LEASE_STATUS_OK:
                self.lost = sf.LeaseStatus.Name(r.status)[13:]
                return
            last = time.monotonic()

    def _lease(self):
        if self.lost:
            raise RobotError(f"perdi o controle do robô: {self.lost}")
        self.sequence += 1
        use = c.LeaseUse()
        use.CopyFrom(self.use)
        use.sequence = self.sequence
        return use

    def drive(self, vx=0.0, wz=0.0, vy=0.0, validity=0.5):
        """Velocidade (m/s, rad/s). Precisa ser renovada antes de `validity` segundos."""
        req = mb.SetVelocityRequest(lease=self._lease(),
                                    velocity=c.Twist2D(vx_mps=vx, vy_mps=vy, wz_radps=wz))
        req.validity.FromNanoseconds(int(validity * 1e9))
        r = self.motion.SetVelocity(req, timeout=1)
        _check(r.error)
        return r

    def stop(self):
        _check(self.motion.Stop(mb.StopRequest(), timeout=1).error)

    def _maneuver(self, **kw):
        r = self.motion.StartManeuver(mb.StartManeuverRequest(lease=self._lease(), **kw),
                                      timeout=2)
        _check(r.error)
        for u in self.motion.WatchManeuver(mb.WatchManeuverRequest(goal_id=r.goal_id)):
            last = u
        if last.state != c.GOAL_STATE_SUCCEEDED:
            why = c.ErrorCode.Name(last.error.code)[11:] if last.error.code else ""
            raise RobotError(f"manobra: {c.GoalState.Name(last.state)[11:]} {why}".strip())
        return last

    def turn(self, degrees):
        return self._maneuver(turn_by=mb.TurnBy(angle_rad=math.radians(degrees)))

    def advance(self, meters, max_speed=0.0):
        return self._maneuver(advance=mb.Advance(distance_m=meters, max_speed_mps=max_speed))

    def scan(self, name=""):
        """Próxima leitura do sensor de distância (metros)."""
        stream = self.ranges.WatchRange(sr.WatchRangeRequest(name=name), timeout=2)
        try:
            return next(iter(stream)).scan
        finally:
            stream.cancel()
