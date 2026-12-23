"""Lê o robot.yaml e deriva o que o runtime precisa: envelope efetivo e tempos de segurança."""
import dataclasses
import pathlib

import yaml

import robo_check

from . import obstacles

# Só anunciamos o que o robod executa de verdade. Anunciar mais daria falso "compatível".
# Além disso, `restrict` tira o que o adaptador do robô não cumpre.
IMPLEMENTED = ("core.safety", "core.motion.base", "core.sensing.range", "core.localization", "core.navigation",
               "core.sensing.camera", "ext.places", "ext.state.joints", "ext.action.whole_body", "ext.skill")


@dataclasses.dataclass
class Envelope:
    locomotion: str
    holonomic: bool
    can_rotate_in_place: bool
    min_turn_radius_m: float
    max_vx: float
    max_reverse_vx: float
    max_vy: float
    max_wz: float
    max_accel: float
    max_alpha: float
    tol_xy: float
    tol_theta: float
    max_speed: float = float("inf")


@dataclasses.dataclass
class Config:
    robot: dict              # manifesto filtrado (só o que é implementado)
    envelope: Envelope
    lease_timeout_s: float
    command_validity_s: float
    stop_category: int
    sensor_staleness_s: dict
    range_sensors: list
    skipped: list            # capacidades declaradas e não implementadas
    nav_speed: float = 0.0
    body: object = None      # obstacles.Body, se o manifesto pede parada por obstáculo

    def restrict(self, supports):
        """Mantém só o que o adaptador cumpre. ext.skill depende das skills carregadas, não do adaptador."""
        caps = self.robot["capabilities"]
        lost = [k for k in caps if k not in supports and k != "ext.skill"]
        self.robot = dict(self.robot, capabilities={k: v for k, v in caps.items() if k not in lost})
        self.skipped = sorted(set(self.skipped) | set(lost))
        robo_check.validate_robot(self.robot)

    def drop(self, capability):
        self.robot = dict(self.robot, capabilities={k: v for k, v in self.robot["capabilities"].items()
                                                    if k != capability})


def load(path):
    return from_dict(yaml.safe_load(pathlib.Path(path).read_text()))


def from_dict(robot):
    robo_check.validate_robot(robot)
    safety = robot["safety"]
    for key in ("lease_timeout_s", "command_validity_s"):
        if not 0 < float(safety[key]) <= 2:
            raise robo_check.Invalid(f"safety.{key} deve estar em (0, 2]")
    caps = robot["capabilities"]
    if "core.motion.base" not in caps:
        raise robo_check.Invalid("robod exige core.motion.base")
    base = caps["core.motion.base"]
    limits = safety.get("limits") or {}
    lin = float(limits.get("max_speed_mps", float("inf")))
    ang = float(limits.get("max_angular_radps", float("inf")))
    holonomic = bool(base["holonomic"])
    env = Envelope(
        locomotion=base["locomotion"],
        holonomic=holonomic,
        can_rotate_in_place=bool(base["can_rotate_in_place"]),
        min_turn_radius_m=float(base["min_turn_radius_m"]),
        max_vx=min(float(base["max_vx_mps"]), lin),
        max_reverse_vx=min(float(base["max_reverse_vx_mps"]), lin),
        max_vy=min(float(base.get("max_vy_mps", 0)), lin) if holonomic else 0.0,
        max_wz=min(float(base["max_wz_radps"]), ang),
        max_accel=float(base["max_linear_accel_mps2"]),
        max_alpha=float(base["max_angular_accel_radps2"]),
        tol_xy=float(base["l1_tolerance_xy_m"]),
        tol_theta=float(base["l1_tolerance_theta_rad"]),
        max_speed=lin,
    )
    filtered = dict(robot, capabilities={k: v for k, v in caps.items() if k in IMPLEMENTED})
    try:
        body = obstacles.from_manifest(robot)
    except (TypeError, ValueError) as e:
        raise robo_check.Invalid(str(e)) from None
    return Config(
        robot=filtered,
        envelope=env,
        lease_timeout_s=float(safety["lease_timeout_s"]),
        command_validity_s=float(safety["command_validity_s"]),
        stop_category=int(safety["default_stop_category"]),
        sensor_staleness_s=dict(safety.get("sensor_staleness_s") or {}),
        range_sensors=list(caps.get("core.sensing.range") or []),
        skipped=sorted(k for k in caps if k not in IMPLEMENTED),
        nav_speed=min(float((caps.get("core.navigation") or {}).get("max_speed_mps", 0)), env.max_vx),
        body=body,
    )
