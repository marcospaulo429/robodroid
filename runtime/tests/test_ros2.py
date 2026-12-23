"""Adaptador ROS 2 contra o robô de mentira em ROS. Pulado se o ROS 2 não estiver carregado."""
import math
import os
import pathlib
import signal
import subprocess
import sys
import time
import unittest

from robod import config
from robod.app import Runtime
from robodroid_sdk import Robot

HERE = pathlib.Path(__file__).parent
TB3 = HERE.parents[1] / "spec/examples/robots/turtlebot3-burger.robot.yaml"

try:
    import rclpy
except ImportError:
    rclpy = None


@unittest.skipUnless(rclpy, "ROS 2 não carregado (source /opt/ros/<distro>/setup.bash)")
class Ros2(unittest.TestCase):
    def setUp(self):
        saved = {k: os.environ.get(k) for k in ("ROS_DOMAIN_ID", "ROS_LOCALHOST_ONLY")}
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else
                                 os.environ.__setitem__(k, v) for k, v in saved.items()])
        os.environ.update(ROS_DOMAIN_ID="93", ROS_LOCALHOST_ONLY="1")   # isolado da rede
        self.fake = self.spawn(str(HERE / "fake_ros_robot.py"))

    def spawn(self, *args):
        p = subprocess.Popen([sys.executable, *args])
        self.addCleanup(p.wait)
        self.addCleanup(p.terminate)
        return p

    def test_closing_robod_while_moving_stops_the_base(self):
        from nav_msgs.msg import Odometry
        from rclpy.qos import qos_profile_sensor_data
        robod = self.spawn("-m", "robod", str(TB3), "--listen", "127.0.0.1:50993",
                           "--no-estop-endpoint")
        time.sleep(3)
        with Robot("127.0.0.1:50993") as robot:
            robot.drive(vx=0.2)
            time.sleep(0.2)
            robod.send_signal(signal.SIGINT)
            self.assertEqual(robod.wait(timeout=10), 0)
        rclpy.init()
        self.addCleanup(rclpy.shutdown)
        node, got = rclpy.create_node("probe"), []
        self.addCleanup(node.destroy_node)
        node.create_subscription(Odometry, "/odom", got.append, qos_profile_sensor_data)
        deadline = time.monotonic() + 5
        while len(got) < 5:
            self.assertLess(time.monotonic(), deadline, "sem /odom")
            rclpy.spin_once(node, timeout_sec=0.1)
        self.assertEqual(got[-1].twist.twist.linear.x, 0.0)

    def test_drive_turn_scan_and_dead_robot_stops(self):
        run = Runtime(config.load(TB3), address="127.0.0.1:0", token="op", require_estop=False)
        self.addCleanup(run.close)
        deadline = time.monotonic() + 10
        while (run.adapter.odometry() is None or run.adapter.range_scan("lds") is None):
            self.assertLess(time.monotonic(), deadline, "sem /odom ou /scan")
            time.sleep(0.05)
        with Robot(f"127.0.0.1:{run.port}") as robot:
            self.assertEqual(len(robot.scan().ranges_m), 360)
            robot.advance(0.2)
            robot.turn(90)
            time.sleep(0.3)
            o = run.adapter.odometry()
            self.assertAlmostEqual(o.x, 0.2, delta=0.08)
            self.assertAlmostEqual(o.theta, math.pi / 2, delta=0.12)
            robot.drive(vx=0.2, validity=0.3)
            time.sleep(1.0)
            self.assertAlmostEqual(run.adapter.odometry().vx, 0.0, places=3)
            self.fake.terminate()              # sensores somem: não pode aceitar movimento
            time.sleep(1.0)
            self.assertEqual(run.guardian.blocked(), "SAFETY_BLOCKED")


if __name__ == "__main__":
    unittest.main()
