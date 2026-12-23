"""VLA de mentira: sobe o braço direito em blocos de 40 passos. ARM=0 faz a política falhar."""
import os

from robodroid_sdk import run_vla

GOAL = float(os.environ.get("TEST_ARM", "0.8"))
arm = [0.0]


def policy(image, joints, instruction, first):
    assert instruction == "Press the button" and len(image[2]) == 480 * 640 * 3
    start = joints["right_arm"][0]
    return [((0.0, 0.0, 0.0), 0.74, {"right_arm": [start + (GOAL - start) * (i + 1) / 40] + [0.0] * 6}) for i in range(40)]


run_vla(policy, (0.74, {"right_arm": [0.0] * 7}), settle_steps=50, settle_ramp=30, max_steps=120)
