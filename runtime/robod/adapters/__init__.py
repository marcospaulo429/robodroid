"""Adaptador = única parte que conhece o hardware. Só o guardião chama send_velocity."""
import dataclasses


@dataclasses.dataclass
class Odom:
    x: float
    y: float
    theta: float
    vx: float
    vy: float
    wz: float
    received: float          # time.monotonic() da chegada


@dataclasses.dataclass
class Scan:
    angle_min: float
    angle_increment: float
    ranges: list
    received: float
    frame: str = ""


class Adapter:
    def send_velocity(self, vx, vy, wz):
        raise NotImplementedError

    def odometry(self):
        """Odom mais recente, ou None."""
        return None

    def range_scan(self, name):
        """Scan mais recente do sensor `name` do manifesto, ou None."""
        return None

    def hardware_estop(self):
        return False

    def set_power(self, on):
        """Cortar energia (paradas Cat. 0/1). Sem implementação = só velocidade zero."""

    def close(self):
        pass


def create(kind, cfg, clock):
    if kind == "fake":
        from .fake import FakeAdapter
        return FakeAdapter(cfg, clock)
    if kind == "ros2":
        from .ros2 import Ros2Adapter
        return Ros2Adapter(cfg)
    raise SystemExit(f"adaptador '{kind}' não implementado (há: ros2, fake)")
