"""SDK mínimo para apps. Uso:

    from robodroid_sdk import Robot
    with Robot(app_id="meu.app") as robot:
        robot.advance(0.5)
        robot.turn(90)
"""
import json
import math
import os
import pathlib
import sys
import threading
import time

_GEN = pathlib.Path(__file__).resolve().parents[2] / "runtime" / "gen"
if str(_GEN) not in sys.path:
    sys.path.insert(0, str(_GEN))

import grpc  # noqa: E402
from robodroid.ext.v1 import (joints_pb2 as jt, joints_pb2_grpc as jtg, places_pb2 as pl,  # noqa: E402
                              places_pb2_grpc as plg, skill_pb2 as sk, skill_pb2_grpc as skg,
                              whole_body_pb2 as wb, whole_body_pb2_grpc as wbg)
from robodroid.v1 import (common_pb2 as c, localization_pb2 as lo, localization_pb2_grpc as log_,  # noqa: E402
                          navigation_pb2 as nv, navigation_pb2_grpc as nvg, runtime_pb2 as rt,
                          runtime_pb2_grpc as rtg, sensing_camera_pb2 as cam,
                          sensing_camera_pb2_grpc as camg)
from robodroid.v1 import (common_pb2 as c, motion_base_pb2 as mb,  # noqa: E402
                          motion_base_pb2_grpc as mbg, safety_pb2 as sf, safety_pb2_grpc as sfg,
                          sensing_range_pb2 as sr, sensing_range_pb2_grpc as srg)


class RobotError(RuntimeError):
    """`code`: nome do ErrorCode (sem prefixo) ou do estado final da ação. `retryable` fica com quem chama."""

    def __init__(self, message, code=""):
        super().__init__(message)
        self.code = code


def _check(err):
    if err.code != c.ERROR_CODE_OK:
        code = c.ErrorCode.Name(err.code)[11:]
        raise RobotError(f"{code} {err.message}".strip(), code)


class Robot:
    def __init__(self, address=None, app_id="app", resource="base"):
        address = address or os.environ.get("ROBODROID_ADDRESS", "127.0.0.1:50051")
        self.resource = resource
        self.channel = grpc.insecure_channel(address, options=[("grpc.max_receive_message_length", 64 << 20)])
        self.md = [("x-app-id", app_id)]
        self.leases = sfg.LeaseServiceStub(self.channel)
        self.motion = mbg.MotionBaseServiceStub(self.channel)
        self.ranges = srg.RangeSensingServiceStub(self.channel)
        self.runtime = rtg.RuntimeServiceStub(self.channel)
        self.nav = nvg.NavigationServiceStub(self.channel)
        self.loc = log_.LocalizationServiceStub(self.channel)
        self.cameras = camg.CameraServiceStub(self.channel)
        self.places_ = plg.PlacesServiceStub(self.channel)
        self.joints_ = jtg.JointStateServiceStub(self.channel)
        self.body = wbg.WholeBodyActionServiceStub(self.channel)
        self.skills_ = skg.SkillServiceStub(self.channel)
        self.use, self.sequence, self.lost = None, 0, None
        self._quit = threading.Event()

    def __enter__(self):
        r = self.leases.AcquireLease(sf.AcquireLeaseRequest(resource=self.resource),
                                     metadata=self.md, timeout=3)
        if r.status != sf.LEASE_STATUS_OK:
            raise RobotError(f"lease: {sf.LeaseStatus.Name(r.status)[13:]} {r.current_holder}")
        self.use = r.grant.lease
        self._keep(r.grant.lease_timeout.ToNanoseconds() / 1e9)
        return self

    def _keep(self, timeout_s):
        self.timeout = timeout_s
        self.thread = threading.Thread(target=self._retain, daemon=True)
        self.thread.start()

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
            raise RobotError(f"perdi o controle do robô: {self.lost}", "LEASE_" + self.lost)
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
        return self._wait(self.motion.WatchManeuver(mb.WatchManeuverRequest(goal_id=r.goal_id)), "manobra")

    def _wait(self, stream, what):
        last = None
        for last in stream:
            pass
        if last is None or last.state != c.GOAL_STATE_SUCCEEDED:
            state = c.GoalState.Name(last.state)[11:] if last else "UNAVAILABLE"
            why = c.ErrorCode.Name(last.error.code)[11:] if last and last.error.code else ""
            detail = getattr(last, "message", "")
            raise RobotError(f"{what}: {state} {why} {detail}".strip(), why or state)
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

    # ------------------------------------------------------------ o que o robô sabe fazer
    def capabilities(self):
        """nome -> parâmetros (a última instância, se houver várias)."""
        info = self.runtime.GetRobotInfo(rt.GetRobotInfoRequest(), timeout=5)
        out = {}
        for cap in info.capabilities:
            out[cap.id.name] = {k: getattr(v, v.WhichOneof("kind")) for k, v in cap.params.items()}
        return out

    # ------------------------------------------------------------ mapa e navegação
    def pose(self):
        """(x, y, theta) em "map", ou None se o robô não está localizado."""
        stream = self.loc.WatchPose(lo.WatchPoseRequest(), timeout=5)
        try:
            p = next(iter(stream)).pose
        finally:
            stream.cancel()
        return (p.pose.x_m, p.pose.y_m, p.pose.theta_rad) if p.localized else None

    def places(self):
        return {p.name: (p.pose.x_m, p.pose.y_m, p.pose.theta_rad)
                for p in self.places_.ListPlaces(pl.ListPlacesRequest(), timeout=5).places}

    def go_to(self, target, max_speed=0.0):
        """`target`: nome de um lugar ou (x, y, theta) em "map"."""
        if isinstance(target, str):
            places = self.places()
            if target not in places:
                raise RobotError(f"lugar desconhecido: {target}", "INVALID_ARGUMENT")
            target = places[target]
        x, y, theta = target
        r = self.nav.StartGoTo(nv.StartGoToRequest(lease=self._lease(), max_speed_mps=max_speed,
                                                   target=c.Pose2D(x_m=x, y_m=y, theta_rad=theta)), timeout=30)
        _check(r.error)
        return self._wait(self.nav.WatchNavigation(nv.WatchNavigationRequest(goal_id=r.goal_id)), "navegação")

    # ------------------------------------------------------------ corpo inteiro
    def image(self, name=""):
        """(altura, largura, bytes RGB8)."""
        r = self.cameras.GetImage(cam.GetImageRequest(name=name), timeout=30)
        _check(r.error)
        return r.height_px, r.width_px, r.data

    def joints(self):
        """(medido, comandado, altura comandada da base): grupo -> [rad]."""
        r = self.joints_.GetJointState(jt.GetJointStateRequest(), timeout=5)
        _check(r.error)
        return ({g.group: list(g.position_rad) for g in r.groups},
                {g.group: list(g.commanded_rad) for g in r.groups if g.commanded_rad}, r.commanded_base_height_m)

    def action_spec(self):
        return self.body.GetActionSpec(wb.GetActionSpecRequest(), timeout=5)

    def send_chunk(self, steps, dt):
        """Executa um bloco e volta quando ele termina. steps: [((vx, vy, wz), altura | None, {grupo: [rad]})]"""
        req = wb.SendActionChunkRequest(lease=self._lease(), step_dt_s=dt)
        for (vx, vy, wz), height, joints in steps:
            s = req.steps.add(base=c.Twist2D(vx_mps=vx, vy_mps=vy, wz_radps=wz), base_height_m=height or 0.0)
            for group, q in joints.items():
                s.joints.add(group=group, position_rad=q)
        r = self.body.SendActionChunk(req, timeout=10)
        _check(r.error)
        return self._wait(self.body.WatchChunk(wb.WatchChunkRequest(chunk_id=r.chunk_id)), "bloco")

    # ------------------------------------------------------------ skills
    def skills(self):
        return list(self.skills_.ListSkills(sk.ListSkillsRequest(), timeout=5).skills)

    def run_skill(self, name, target=""):
        r = self.skills_.StartSkill(sk.StartSkillRequest(lease=self._lease(), name=name, target=target), timeout=30)
        _check(r.error)
        return self._wait(self.skills_.WatchSkill(sk.WatchSkillRequest(goal_id=r.goal_id)), "skill")


class SkillRobot(Robot):
    """O robô visto de dentro de um app de skill: usa o lease emprestado pelo runtime.

        with SkillRobot() as robot:
            robot.send_chunk(...)
            robot.finish(True, "feito")
    """

    def __init__(self):
        info = json.loads(os.environ["ROBODROID_SKILL"])
        super().__init__(app_id="skill", resource=info["resource"])
        self.goal, self.target, self.instruction = info["goal"], info["target"], info["instruction"]
        self.use = c.LeaseUse(resource=info["resource"], epoch=info["epoch"], token=info["token"])
        self._lease_timeout = info["lease_timeout_s"]

    def __enter__(self):
        self._keep(self._lease_timeout)
        return self

    def __exit__(self, *exc):
        self._quit.set()
        self.channel.close()                # quem encerra o empréstimo é o runtime

    def finish(self, success, message=""):
        self.skills_.ReportSkill(sk.ReportSkillRequest(lease=self.use, success=success, message=message,
                                                       goal_id=c.GoalId(id=self.goal)), timeout=5)


def run_vla(policy, start_posture=None, settle_steps=0, settle_ramp=0, max_steps=1000, camera=""):
    """Laço comum dos apps VLA: observa, pede um bloco à política, executa, repete.

    policy(image, joints, instruction, first) -> [((vx, vy, wz), altura, {grupo: [rad]})]
      image: (altura, largura, bytes RGB8); joints: grupo -> [rad] medidos.
    start_posture: (altura, {grupo: [rad]}); vai até ela em `settle_ramp` passos e espera até `settle_steps`.
    O fim por sucesso é do runtime (x.sim.oracle) ou de quem estender este laço; aqui só acaba por tempo.
    """
    with SkillRobot() as robot:
        dt = 1.0 / robot.action_spec().rate_hz
        if start_posture and settle_steps:
            goal_h, goal = start_posture
            _, held, held_h = robot.joints()
            steps = []
            for n in range(1, settle_steps + 1):
                k = min(1.0, n / (settle_ramp or settle_steps))
                joints = {g: [(1 - k) * a + k * b for a, b in zip(held.get(g, q), q)] for g, q in goal.items()}
                steps.append(((0.0, 0.0, 0.0), (1 - k) * (held_h or goal_h) + k * goal_h, joints))
            robot.send_chunk(steps, dt)
        done, first = 0, True
        while done < max_steps:
            chunk = policy(robot.image(camera), robot.joints()[0], robot.instruction, first)[:max_steps - done]
            robot.send_chunk(chunk, dt)
            done, first = done + len(chunk), False
        robot.finish(False, f"não terminou em {max_steps} passos")
