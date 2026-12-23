"""Adaptador = única parte que conhece o hardware. Só o guardião chama `send`."""
import dataclasses
import math
import time

BASE = ("core.safety", "core.motion.base", "core.sensing.range")


class AdapterLost(RuntimeError):
    """O robô (ou o simulador) sumiu: nada mais pode ser comandado."""


@dataclasses.dataclass
class Odom:
    x: float
    y: float
    theta: float
    vx: float
    vy: float
    wz: float
    received: float          # relógio do robô (Adapter.clock) na chegada


@dataclasses.dataclass
class Scan:
    angle_min: float
    angle_increment: float
    ranges: list
    received: float
    frame: str = ""


@dataclasses.dataclass
class Posture:
    """Alvo de corpo inteiro. height None e grupo ausente = manter o que estava."""
    height: float | None = None
    joints: dict = dataclasses.field(default_factory=dict)   # grupo -> [rad]


class NoPath(Exception):
    pass


class Adapter:
    supports = BASE          # capacidades que este adaptador consegue cumprir
    lockstep = False         # True: o tempo do robô só avança quando o guardião envia um comando
    control_hz = 50.0

    def clock(self):
        """Relógio do robô, em segundos. No simulador, o tempo simulado."""
        return time.monotonic()

    def send(self, base, posture=None):
        """Um ciclo de controle: velocidade da base e, se o corpo tiver, postura."""
        self.send_velocity(*base)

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

    # ---------------------------------------------------- localização e navegação
    def map_pose(self):
        """(x, y, theta) em "map", ou None se não localizado."""
        return None

    def places(self):
        """nome -> (x, y, theta) em "map"."""
        return {}

    def plan(self, start, goal, extra=0.0):
        """Pontos (x, y, theta) até `goal`, inclusive. `extra`: folga a mais. Levanta NoPath."""
        return [goal]

    # ---------------------------------------------------- corpo inteiro
    def action_spec(self):
        """{"embodiment", "groups": {nome: {"joints", "lower", "upper", "max_rate"}}, "height": [min, max]}"""
        return None

    def joints(self):
        """{"measured": {grupo: [..]}, "commanded": {grupo: [..]}, "height": m} ou None."""
        return None

    def cameras(self):
        """nome -> {"width_px", "height_px", "hfov_deg"}"""
        return {}

    def image(self, name):
        """(altura, largura, bytes RGB8) do quadro mais recente, ou None."""
        return None

    # ---------------------------------------------------- só simulador
    def oracle(self, target):
        """O juiz do simulador diz que `target` foi feito. Nunca é exposto a apps."""
        return False


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def create(kind, cfg):
    if kind == "fake":
        from .fake import FakeAdapter
        return FakeAdapter(cfg)
    if kind == "ros2":
        from .ros2 import Ros2Adapter
        return Ros2Adapter(cfg)
    if kind in ("sim", "custom"):
        options = cfg.robot["binding"].get("options") or {}
        if kind == "sim" or options.get("kind") == "sim":
            from .sim import SimAdapter
            return SimAdapter(cfg, options)
    raise SystemExit(f"adaptador '{kind}' não implementado (há: ros2, fake, sim)")
