"""Simulador de mentira com a ponte de verdade: um humanoide pontual, um botão e uma câmera sintética.

python3 bridge/fake_sim.py --port 7200 [--mode realtime --speed 0.3]
O botão ("button") é apertado quando o braço direito passa de 0,5 rad com o robô a menos de 0,6 m dele.
"""
import argparse
import math
import threading
import time

from robodroid_bridge import Bridge, NoPath

DT = 0.02
SIZES = {"left_arm": 7, "right_arm": 7, "left_hand": 7, "right_hand": 7, "waist": 3}
PLACES = {"start": [0.0, 0.0, 0.0], "button": [2.0, 1.0, math.pi / 2], "table": [2.0, -1.0, -math.pi / 2]}


class FakeSim:
    def __init__(self, port=0, mode="lockstep", speed=1.0, wall=None, button="button", segments=None,
                 turn_center=(0.0, 0.0), lag=0.0):
        self.lag, self.moving = lag, (0.0, 0.0, 0.0)  # lag: constante de tempo (s) da velocidade, a inércia do robô
        self.speed, self.wall = speed, wall          # wall: x a partir do qual o robô não anda
        self.segments = segments                     # paredes [((x, y), (x, y))]: liga o lidar e barra o robô pontual
        self.turn_center = turn_center               # ponto do corpo que fica parado num giro
        self.lidar_on = True                         # False: o lidar congela na última leitura
        self.button = button                         # nome do lugar do botão neste mundo
        self.places = {button if k == "button" else k: v for k, v in PLACES.items()}
        self.pose, self.t, self.pressed, self.frozen = [0.0, 0.0, 0.0], 0.0, False, False
        self.held = {"height": 0.74, "joints": {g: [0.0] * n for g, n in SIZES.items()}}
        self.commands = []                           # (base, postura) aplicados, na ordem
        groups = {g: {"joints": [f"{g}_{i}" for i in range(n)], "lower": [-3.0] * n, "upper": [3.0] * n}
                  for g, n in SIZES.items()}
        self.bridge = Bridge(
            {"control_hz": 1 / DT, "places": self.places,
             "cameras": {"head": {"width_px": 640, "height_px": 480, "hfov_deg": 132.5}},
             "action_spec": {"embodiment": "g1_dex3", "groups": groups, "height": [0.4, 0.8]},
             "supports": [*(["core.sensing.range"] if segments is not None else []), "core.localization", "core.navigation", "core.sensing.camera", "ext.places",
                          "ext.state.joints", "ext.action.whole_body", "x.sim.oracle"]},
            port=port, mode=mode,
            handlers={"plan": self.plan, "image": self.image, "judge": self.judge, "reset": self.reset})
        self.port = self.bridge.port
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    # ---------------------------------------------------- pedidos
    def plan(self, start, goal, extra):
        if math.hypot(goal[0], goal[1]) > 20:
            raise NoPath("fora do mapa")
        return [goal]

    def image(self, name):
        shade = int(self.t * 50) % 256
        return {"height": 480, "width": 640}, bytes([shade]) * (480 * 640 * 3)

    def judge(self, **_):
        return {"done": {self.button: self.pressed}, "pose": self.pose, "t": self.t, "steps": self.bridge.steps, "fell": False}

    def reset(self, **_):
        return {}

    # ---------------------------------------------------- mundo
    def lidar(self, beams=240, mount=0.20):
        px, py, yaw = self.pose
        ox, oy = px + mount * math.cos(yaw), py + mount * math.sin(yaw)
        ranges = []
        for i in range(beams):
            a = yaw - math.pi + i * 2 * math.pi / beams
            dx, dy, best = math.cos(a), math.sin(a), math.inf
            for (x1, y1), (x2, y2) in self.segments:
                ex, ey = x2 - x1, y2 - y1
                den = dx * ey - dy * ex
                if abs(den) > 1e-12:
                    r = ((x1 - ox) * ey - (y1 - oy) * ex) / den
                    u = ((x1 - ox) * dy - (y1 - oy) * dx) / den
                    if r > 0 and 0 <= u <= 1:
                        best = min(best, r)
            ranges.append(best if best < 12 else 0.0)
        return {"angle_min": -math.pi, "angle_increment": 2 * math.pi / beams, "ranges": ranges, "t": self.t}

    def state(self):
        if self.segments is not None and self.lidar_on:
            self.scan = self.lidar()
        scans = {"scans": {"lidar": self.scan}} if self.segments is not None else {}
        return {**scans, "t": self.t, "pose": list(self.pose), "oracle": {self.button: self.pressed},
                "joints": {"measured": self.held["joints"], "commanded": self.held["joints"], "height": self.held["height"]}}

    def apply(self, command):
        vx, vy, wz = command["base"]
        self.commands.append((tuple(command["base"]), command["posture"]))
        if self.lag:
            k = min(1.0, DT / self.lag)
            vx, vy, wz = self.moving = tuple(m + k * (c - m) for m, c in zip(self.moving, (vx, vy, wz)))
        x, y, a = self.pose
        cx, cy = self.turn_center
        x += cx * (math.cos(a) - math.cos(a + wz * DT)) - cy * (math.sin(a) - math.sin(a + wz * DT))
        y += cx * (math.sin(a) - math.sin(a + wz * DT)) + cy * (math.cos(a) - math.cos(a + wz * DT))
        a += wz * DT
        x += (vx * math.cos(a) - vy * math.sin(a)) * DT
        y += (vx * math.sin(a) + vy * math.cos(a)) * DT
        if self.wall is not None:
            x = min(x, self.wall)
        self.pose = [x, y, math.atan2(math.sin(a), math.cos(a))]
        if command["posture"]:
            self.held = {"height": command["posture"]["height"] or self.held["height"],
                         "joints": {**self.held["joints"], **command["posture"]["joints"]}}
        b = PLACES["button"]
        near = math.hypot(b[0] - self.pose[0], b[1] - self.pose[1]) < 0.6
        self.pressed |= near and self.held["joints"]["right_arm"][0] > 0.5
        self.t += DT

    def loop(self):
        while (command := self.bridge.tick(self.state())) is not None:
            self.apply(command)
            if self.bridge.mode == "realtime":
                time.sleep(DT / self.speed)
            while self.frozen:
                time.sleep(0.01)

    def close(self):
        self.bridge.close()
        self.thread.join(timeout=2)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=7200)
    p.add_argument("--mode", default="lockstep", choices=["lockstep", "realtime"])
    p.add_argument("--speed", type=float, default=1.0)
    a = p.parse_args()
    sim = FakeSim(a.port, a.mode, a.speed)
    print(f"simulador de mentira na porta {sim.port} ({a.mode})", flush=True)
    sim.thread.join()
