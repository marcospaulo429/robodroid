"""Release do IHS: 60 passos até a postura inicial (mãos abertas, braços baixos) e 10 parado."""
from robodroid_sdk import SkillRobot

HEIGHT, RAMP, STEPS = 0.74, 60, 70


def main():
    with SkillRobot() as robot:
        spec = robot.action_spec()
        _, held, held_h = robot.joints()
        steps = []
        for n in range(1, STEPS + 1):
            k = min(1.0, n / RAMP)
            joints = {g.group: [(1 - k) * q for q in held.get(g.group, [0.0] * len(g.joints))] for g in spec.groups}
            steps.append(((0.0, 0.0, 0.0), (1 - k) * (held_h or HEIGHT) + k * HEIGHT, joints))
        robot.send_chunk(steps, 1.0 / spec.rate_hz)
        robot.finish(True, "mãos abertas")


if __name__ == "__main__":
    main()
