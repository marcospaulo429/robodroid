"""Imita um robô ROS 2: lê /cmd_vel e publica /odom e /scan. Só para teste do adaptador.

Use um ROS_DOMAIN_ID isolado para nunca falar com um robô de verdade.
"""
import math

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


class FakeRobot(Node):
    def __init__(self):
        super().__init__("fake_robot")
        self.x = self.y = self.th = self.vx = self.wz = 0.0
        self.odom = self.create_publisher(Odometry, "/odom", qos_profile_sensor_data)
        self.scan = self.create_publisher(LaserScan, "/scan", qos_profile_sensor_data)
        self.create_subscription(Twist, "/cmd_vel", self.cmd, 10)
        self.create_timer(0.02, self.step)
        self.create_timer(0.1, self.publish_scan)

    def cmd(self, m):
        self.vx, self.wz = m.linear.x, m.angular.z

    def step(self):
        self.x += self.vx * math.cos(self.th) * 0.02
        self.y += self.vx * math.sin(self.th) * 0.02
        self.th += self.wz * 0.02
        m = Odometry()
        m.pose.pose.position.x, m.pose.pose.position.y = self.x, self.y
        m.pose.pose.orientation.z = math.sin(self.th / 2)
        m.pose.pose.orientation.w = math.cos(self.th / 2)
        m.twist.twist.linear.x, m.twist.twist.angular.z = self.vx, self.wz
        self.odom.publish(m)

    def publish_scan(self):
        m = LaserScan(angle_min=-math.pi, angle_increment=math.tau / 360,
                      range_min=0.12, range_max=3.5, ranges=[2.0] * 360)
        m.header.frame_id = "base_scan"
        self.scan.publish(m)


if __name__ == "__main__":
    rclpy.init()
    try:
        rclpy.spin(FakeRobot())
    except (KeyboardInterrupt, Exception):      # encerrado pelo teste
        pass
