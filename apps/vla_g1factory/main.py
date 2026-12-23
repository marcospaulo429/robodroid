"""GR00T N1.7 do G1-Factory como skill do robodroid. As mesmas regras da RunSkill do IHS (harness_skills/g1f_skills.py):
50 passos até a postura inicial do Arena (rampa de 30), blocos de 40 passos em malha aberta, 1000 passos no máximo."""
import os

import numpy as np

from gr00t_client import Gr00tClient
from robodroid_sdk import run_vla

HEIGHT = 0.74
SIZES = {"left_arm": 7, "right_arm": 7, "left_hand": 7, "right_hand": 7, "waist": 3}
START = (HEIGHT, {g: [0.0] * n for g, n in SIZES.items()})


def to_steps(chunk):
    """Bloco do GR00T {chave: (40, d)} -> passos do contrato."""
    steps = []
    for i in range(len(chunk["navigate_command"])):
        joints = {g: [float(v) for v in chunk[g][i]] for g in ("left_arm", "right_arm", "left_hand", "right_hand")}
        joints["waist"] = [0.0, 0.0, 0.0]               # a política não comanda a cintura
        base = tuple(float(v) for v in chunk["navigate_command"][i][:3])
        steps.append((base, float(chunk["base_height_command"][i][0]), joints))
    return steps


class Policy:
    def __init__(self, address):
        host, port = address.rsplit(":", 1)
        self.client = Gr00tClient(host, int(port))

    def __call__(self, image, joints, instruction, first):
        if first:
            self.client.reset()
        h, w, data = image
        rgb = np.frombuffer(data, dtype=np.uint8).reshape(h, w, 3)
        state = {g: np.asarray(joints[g], dtype=np.float32)[None, None] for g in SIZES}
        out = self.client.get_action(rgb, state, instruction)
        return to_steps({k: np.asarray(v)[0] for k, v in out.items()})


if __name__ == "__main__":
    run_vla(Policy(os.environ.get("GR00T_ADDRESS", "127.0.0.1:5555")), START, settle_steps=50, settle_ramp=30)
