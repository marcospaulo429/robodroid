"""Manda um bloco andando e trava."""
import time

from robodroid_sdk import SkillRobot

with SkillRobot() as robot:
    robot.send_chunk([((0.3, 0.0, 0.0), None, {"left_arm": [0.2] * 7})] * 10, 0.02)
    time.sleep(60)
