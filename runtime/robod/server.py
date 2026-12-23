"""Liga o contrato robodroid.v1 (gRPC) ao núcleo."""
import logging
import queue
import time
from concurrent import futures

import grpc
import yaml

import robo_check
from robodroid.v1 import (common_pb2 as c, motion_base_pb2 as mb, motion_base_pb2_grpc as mbg,
                          runtime_pb2 as rt, runtime_pb2_grpc as rtg, safety_pb2 as sf,
                          safety_pb2_grpc as sfg, sensing_range_pb2 as sr,
                          sensing_range_pb2_grpc as srg)

log = logging.getLogger("robod.server")
SPEC = __import__("pathlib").Path(robo_check.__file__).resolve().parents[1]


def error(code=None, message=""):
    return c.Error(code=getattr(c, "ERROR_CODE_" + (code or "OK")), message=message)


def lease_error(status):
    return {"STALE": "LEASE_STALE", "OLDER": "LEASE_OUTDATED", "WRONG_EPOCH": "LEASE_OUTDATED",
            "REVOKED": "LEASE_NOT_OWNER", "INVALID_RESOURCE": "INVALID_ARGUMENT"}[status]


def lease_status(name):
    return getattr(sf, "LEASE_STATUS_" + name)


def holder(context):
    return dict(context.invocation_metadata()).get("x-app-id") or context.peer()


def enum(module, prefix, name):
    return getattr(module, prefix + name)


def stamp(msg, seconds=None):
    msg.FromNanoseconds(int((seconds or time.time()) * 1e9))


class Core:
    def __init__(self, cfg, adapter, leases, estop, guardian, maneuvers, operator_token):
        self.cfg, self.adapter, self.leases, self.estop = cfg, adapter, leases, estop
        self.guardian, self.maneuvers, self.token = guardian, maneuvers, operator_token

    def is_operator(self, context):
        md = dict(context.invocation_metadata())
        return bool(self.token) and md.get("x-operator-token") == self.token

    def motion(self, use):
        """Autoriza um comando de movimento. -> (erro | None, lease)"""
        if not use.token:
            return "LEASE_REQUIRED", None
        status, lease = self.leases.authorize(use)
        return (None, lease) if status == "OK" else (lease_error(status), None)

    def grant(self, lease):
        g = sf.LeaseGrant(holder=lease.holder,
                          lease=c.LeaseUse(resource=lease.resource, epoch=lease.epoch,
                                           token=lease.token))
        g.lease_timeout.FromNanoseconds(int(self.cfg.lease_timeout_s * 1e9))
        return g


class LeaseService(sfg.LeaseServiceServicer):
    def __init__(self, core):
        self.core = core

    def AcquireLease(self, req, ctx):
        status, lease, current = self.core.leases.acquire(req.resource, holder(ctx))
        out = sf.AcquireLeaseResponse(status=lease_status(status), current_holder=current)
        if lease:
            out.grant.CopyFrom(self.core.grant(lease))
        return out

    def TakeLease(self, req, ctx):
        if not self.core.is_operator(ctx):
            return sf.TakeLeaseResponse(status=sf.LEASE_STATUS_NOT_AUTHORIZED)
        log.warning("TakeLease %s por %s: %s", req.resource, holder(ctx), req.reason)
        status, lease = self.core.leases.take(req.resource, holder(ctx))
        out = sf.TakeLeaseResponse(status=lease_status(status))
        if lease:
            self.core.maneuvers.preempt()
            self.core.guardian.stop()
            out.grant.CopyFrom(self.core.grant(lease))
        return out

    def RetainLease(self, req, ctx):
        return sf.RetainLeaseResponse(status=lease_status(self.core.leases.retain(req.lease)))

    def ReturnLease(self, req, ctx):
        status = self.core.leases.give_back(req.lease)
        if status == "OK":
            self.core.maneuvers.preempt()
            self.core.guardian.stop()
        return sf.ReturnLeaseResponse(status=lease_status(status))

    def ListLeases(self, req, ctx):
        out = sf.ListLeasesResponse()
        for l in self.core.leases.snapshot():
            info = out.leases.add(resource=l.resource, holder=l.holder, epoch=l.epoch,
                                  stale=l.stale)
            stamp(info.last_retain, l.last_retain_wall)
        return out


class EstopService(sfg.EstopServiceServicer):
    def __init__(self, core):
        self.core = core

    def RegisterEndpoint(self, req, ctx):
        if not self.core.is_operator(ctx):
            return sf.RegisterEndpointResponse(error=error("SAFETY_BLOCKED", "só o operador"))
        cfg = req.config
        category = {sf.STOP_CATEGORY_0: 0, sf.STOP_CATEGORY_1: 1,
                    sf.STOP_CATEGORY_2: 2}.get(cfg.category, self.core.cfg.stop_category)
        eid, challenge = self.core.estop.register(
            cfg.name or "operator", cfg.timeout.ToNanoseconds() / 1e9, category)
        return sf.RegisterEndpointResponse(error=error(), endpoint_id=eid,
                                           first_challenge=challenge)

    def EstopCheckIn(self, req, ctx):
        release = req.level == sf.ESTOP_LEVEL_NONE
        if release and not self.core.is_operator(ctx):
            return sf.EstopCheckInResponse(error=error("SAFETY_BLOCKED", "só o operador libera"))
        ok, nxt = self.core.estop.checkin(req.endpoint_id, req.challenge, req.response, release)
        err = error() if ok else error("INVALID_ARGUMENT", "endpoint ou resposta inválida")
        return sf.EstopCheckInResponse(error=err, next_challenge=nxt)

    def GetEstopStatus(self, req, ctx):
        stopped, category, causes = self.core.estop.status()
        if self.core.adapter.hardware_estop():
            stopped, category, causes = True, 0, ["HARDWARE_ESTOP"]
        out = sf.GetEstopStatusResponse(
            stopped=stopped,
            hardware_estop_present=self.core.cfg.robot["safety"]["hardware_estop"]["present"])
        if stopped:
            out.category = enum(sf, "STOP_CATEGORY_", str(category))
            out.causes.extend(enum(sf, "STOP_CAUSE_", x) for x in causes)
        return out


class GuardianService(sfg.GuardianServiceServicer):
    def __init__(self, core):
        self.core = core

    def WatchSafetyEvents(self, req, ctx):
        q = self.core.guardian.subscribe()
        try:
            while ctx.is_active():
                try:
                    ev = q.get(timeout=0.2)
                except queue.Empty:
                    continue
                out = sf.SafetyEvent(cause=enum(sf, "STOP_CAUSE_", ev.cause),
                                     category=enum(sf, "STOP_CATEGORY_", str(ev.category)),
                                     resource=ev.resource, holder=ev.holder, detail=ev.detail)
                stamp(out.stamp, ev.stamp)
                yield sf.WatchSafetyEventsResponse(event=out)
        finally:
            self.core.guardian.unsubscribe(q)


class MotionService(mbg.MotionBaseServiceServicer):
    def __init__(self, core):
        self.core = core

    def GetEnvelope(self, req, ctx):
        e = self.core.cfg.envelope
        env = mb.MotionEnvelope(
            holonomic=e.holonomic, can_rotate_in_place=e.can_rotate_in_place,
            min_turn_radius_m=e.min_turn_radius_m, max_vx_mps=e.max_vx,
            max_reverse_vx_mps=e.max_reverse_vx, max_vy_mps=e.max_vy, max_wz_radps=e.max_wz,
            max_linear_accel_mps2=e.max_accel, max_angular_accel_radps2=e.max_alpha,
            l1_tolerance=c.PoseTolerance(xy_m=e.tol_xy, theta_rad=e.tol_theta),
            locomotion=enum(mb, "LOCOMOTION_", e.locomotion.upper()))
        env.max_command_validity.FromNanoseconds(int(self.core.cfg.command_validity_s * 1e9))
        return mb.GetEnvelopeResponse(envelope=env)

    def SetVelocity(self, req, ctx):
        v = req.velocity
        if not all(map(__import__("math").isfinite, (v.vx_mps, v.vy_mps, v.wz_radps))):
            return mb.SetVelocityResponse(error=error("INVALID_ARGUMENT", "NaN ou infinito"))
        err, lease = self.core.motion(req.lease)
        if err:
            return mb.SetVelocityResponse(error=error(err))
        self.core.maneuvers.preempt()
        err, applied, reasons = self.core.guardian.command(
            lease.epoch, v.vx_mps, v.vy_mps, v.wz_radps, req.validity.ToNanoseconds() / 1e9)
        if err:
            return mb.SetVelocityResponse(error=error(err))
        return mb.SetVelocityResponse(
            error=error(), limited=bool(reasons),
            applied=c.Twist2D(vx_mps=applied[0], vy_mps=applied[1], wz_radps=applied[2]),
            reasons=[enum(mb, "LIMIT_REASON_", r) for r in reasons or ["NONE"]])

    def Stop(self, req, ctx):
        self.core.maneuvers.preempt()
        self.core.guardian.stop()
        return mb.StopResponse(error=error())

    def StartManeuver(self, req, ctx):
        err, lease = self.core.motion(req.lease)
        if err:
            return mb.StartManeuverResponse(error=error(err))
        kind = req.WhichOneof("maneuver")
        value = speed = 0.0
        if kind == "turn_by":
            value = req.turn_by.angle_rad
        elif kind == "turn_to":
            value = req.turn_to.heading_rad
        elif kind == "advance":
            value, speed = req.advance.distance_m, req.advance.max_speed_mps
        err, goal = self.core.maneuvers.start(kind, value, speed, lease.epoch)
        if err:
            return mb.StartManeuverResponse(error=error(err))
        return mb.StartManeuverResponse(error=error(), goal_id=c.GoalId(id=goal.id))

    def WatchManeuver(self, req, ctx):
        goal = self.core.maneuvers.goals.get(req.goal_id.id)
        if not goal:
            ctx.abort(grpc.StatusCode.NOT_FOUND, "goal desconhecido")
        while ctx.is_active():
            final = goal.done.wait(0.1)
            yield mb.WatchManeuverResponse(
                goal_id=req.goal_id, state=enum(c, "GOAL_STATE_", goal.state),
                strategy=enum(mb, "MANEUVER_STRATEGY_", goal.strategy), progress=goal.progress,
                remaining=c.Pose2D(x_m=goal.remaining[0], theta_rad=goal.remaining[2]),
                error=error(goal.error) if goal.error else None)
            if final:
                return

    def CancelManeuver(self, req, ctx):
        err, _ = self.core.motion(req.lease)
        if err:
            return mb.CancelManeuverResponse(error=error(err))
        if not self.core.maneuvers.cancel(req.goal_id.id):
            return mb.CancelManeuverResponse(error=error("INVALID_ARGUMENT", "goal desconhecido"))
        return mb.CancelManeuverResponse(error=error())

    def WatchOdometry(self, req, ctx):
        period = 1 / min(req.max_rate_hz or 20, 50)
        while ctx.is_active():
            o = self.core.adapter.odometry()
            if o and time.monotonic() - o.received < 0.5:
                odom = mb.Odometry(
                    header=c.Header(frame_id="odom"),
                    pose=c.Pose2D(x_m=o.x, y_m=o.y, theta_rad=o.theta),
                    velocity=c.Twist2D(vx_mps=o.vx, vy_mps=o.vy, wz_radps=o.wz))
                stamp(odom.header.stamp, time.time() - (time.monotonic() - o.received))
                yield mb.WatchOdometryResponse(odometry=odom)
            time.sleep(period)


class RangeService(srg.RangeSensingServiceServicer):
    def __init__(self, core):
        self.core = core

    def ListRangeSensors(self, req, ctx):
        return sr.ListRangeSensorsResponse(sensors=[
            sr.RangeSensorInfo(
                name=s["name"], kind=enum(sr, "RANGE_KIND_", s["kind"].upper()),
                frame_id=s["frame"], fov_deg=s["fov_deg"], min_range_m=s["min_range_m"],
                max_range_m=s["max_range_m"], beams=int(s["beams"]), rate_hz=s["rate_hz"])
            for s in self.core.cfg.range_sensors])

    def WatchRange(self, req, ctx):
        sensors = self.core.cfg.range_sensors
        name = req.name or (sensors[0]["name"] if sensors else "")
        if name not in [s["name"] for s in sensors]:
            ctx.abort(grpc.StatusCode.NOT_FOUND, f"sensor '{name}' não existe")
        period = 1 / min(req.max_rate_hz or 20, 50)
        last = None
        while ctx.is_active():
            scan = self.core.adapter.range_scan(name)
            if scan and scan.received != last:
                last = scan.received
                msg = sr.RangeScan(header=c.Header(frame_id=scan.frame),
                                   angle_min_rad=scan.angle_min,
                                   angle_increment_rad=scan.angle_increment,
                                   ranges_m=scan.ranges)
                stamp(msg.header.stamp, time.time() - (time.monotonic() - scan.received))
                yield sr.WatchRangeResponse(scan=msg)
            time.sleep(period)


class RuntimeService(rtg.RuntimeServiceServicer):
    def __init__(self, core):
        self.core = core
        self.profiles = robo_check.load_profiles(SPEC / "profiles")

    def GetRobotInfo(self, req, ctx):
        robot = self.core.cfg.robot
        ident = robot["identity"]
        out = rt.GetRobotInfoResponse(
            identity=rt.RobotIdentity(manufacturer=ident["manufacturer"], model=ident["model"],
                                      firmware_version=ident.get("firmware_version", "")),
            contract_version=c.Version(major=1, minor=0))
        for name, val in robot["capabilities"].items():
            for inst in val if isinstance(val, list) else [val]:
                major, minor = str(inst["version"]).split(".")
                d = out.capabilities.add(
                    id=c.CapabilityId(name=name,
                                      version=c.Version(major=int(major), minor=int(minor))),
                    instance=inst.get("name", ""), features=inst.get("features") or [])
                for k, v in inst.items():
                    if k in ("version", "name", "features"):
                        continue
                    if isinstance(v, bool):
                        d.params[k].flag = v
                    elif isinstance(v, (int, float)):
                        d.params[k].number = v
                    else:
                        d.params[k].text = str(v)
        for pid in sorted(self.profiles):
            app = {"schema": "robodroid.org/app/v1", "id": "probe", "version": "0",
                   "entrypoint": {}, "profile": pid}
            if robo_check.check(app, robot, self.profiles)[0] == "COMPATIBLE":
                out.profiles.append(pid)
        return out

    def CheckCompatibility(self, req, ctx):
        try:
            app = yaml.safe_load(req.app_manifest)
            if not isinstance(app, dict):
                raise robo_check.Invalid("app.yaml vazio ou inválido")
            verdict, findings, _ = robo_check.check(app, self.core.cfg.robot, self.profiles)
        except Exception as e:                      # manifesto vem de fora
            verdict, findings = "INVALID_MANIFEST", [{"message": str(e)}]
        out = rt.CheckCompatibilityResponse(verdict=enum(rt, "CHECK_VERDICT_", verdict))
        for f in findings:
            out.findings.add(capability=f.get("capability", ""), param=f.get("param", ""),
                             actual=str(f.get("actual", "")), optional=f.get("optional", False),
                             message=f.get("message", ""))
        return out


def serve(core, address):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=32),
                         maximum_concurrent_rpcs=32)
    sfg.add_LeaseServiceServicer_to_server(LeaseService(core), server)
    sfg.add_EstopServiceServicer_to_server(EstopService(core), server)
    sfg.add_GuardianServiceServicer_to_server(GuardianService(core), server)
    mbg.add_MotionBaseServiceServicer_to_server(MotionService(core), server)
    srg.add_RangeSensingServiceServicer_to_server(RangeService(core), server)
    rtg.add_RuntimeServiceServicer_to_server(RuntimeService(core), server)
    port = server.add_insecure_port(address)
    if not port:
        raise SystemExit(f"não consegui abrir {address}")
    server.start()
    return server, port
