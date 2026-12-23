"""Adaptador ROS 2. Tópicos vêm de robot.yaml → binding.ros2.mapping.

Chaves: cmd_vel, cmd_vel_type (Twist | TwistStamped), odom, hardware_estop (std_msgs/Bool)
e um tópico por sensor de distância, com a chave igual ao `name` do sensor (`scan` serve de
padrão para lidar_2d). lidar_2d usa LaserScan; sonar, tof e infrared usam Range.
"""
import math
import threading
import time

from . import Adapter, Odom, Scan


class Ros2Adapter(Adapter):
    def __init__(self, cfg):
        try:
            import rclpy
            from geometry_msgs.msg import Twist, TwistStamped
            from nav_msgs.msg import Odometry
            from rclpy.executors import SingleThreadedExecutor
            from rclpy.qos import qos_profile_sensor_data
            from rclpy.signals import SignalHandlerOptions
            from sensor_msgs.msg import LaserScan, Range
            from std_msgs.msg import Bool
        except ImportError as e:
            raise SystemExit(f"ROS 2 indisponível ({e}). Faça 'source /opt/ros/<distro>/setup.bash' "
                             "e recrie o ambiente com ./setup.sh")
        ros = cfg.robot["binding"].get("ros2") or {}
        topics = ros.get("mapping") or {}
        self.lock = threading.Lock()
        self._odom, self._scans, self._hw = None, {}, False
        # Sem os tratadores de sinal do rclpy: com eles, o Ctrl+C derruba o ROS antes de o
        # guardião conseguir publicar a velocidade zero final.
        rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
        self.rclpy = rclpy
        self.node = rclpy.create_node("robod", namespace=ros.get("namespace", ""))
        self.stamped = topics.get("cmd_vel_type") == "TwistStamped"
        self.Twist, self.TwistStamped = Twist, TwistStamped
        self.pub = self.node.create_publisher(TwistStamped if self.stamped else Twist,
                                              topics.get("cmd_vel", "cmd_vel"), 10)
        self.node.create_subscription(Odometry, topics.get("odom", "odom"), self._on_odom,
                                      qos_profile_sensor_data)
        for s in cfg.range_sensors:
            lidar = s["kind"] == "lidar_2d"
            topic = topics.get(s["name"]) or (topics.get("scan", "scan") if lidar else s["name"])
            self.node.create_subscription(
                LaserScan if lidar else Range, topic,
                lambda msg, n=s["name"], l=lidar: self._on_range(n, l, msg),
                qos_profile_sensor_data)
        if "hardware_estop" in topics:
            self._hw = True          # parado até o primeiro aviso do botão
            self.node.create_subscription(Bool, topics["hardware_estop"], self._on_estop, 10)
        self.executor = SingleThreadedExecutor()
        self.executor.add_node(self.node)
        self.thread = threading.Thread(target=self.executor.spin, daemon=True)
        self.thread.start()

    def _on_odom(self, m):
        q, p, t = m.pose.pose.orientation, m.pose.pose.position, m.twist.twist
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        with self.lock:
            self._odom = Odom(p.x, p.y, yaw, t.linear.x, t.linear.y, t.angular.z,
                              time.monotonic())

    def _on_range(self, name, lidar, m):
        if lidar:
            scan = Scan(m.angle_min, m.angle_increment, list(m.ranges), time.monotonic(),
                        m.header.frame_id)
        else:
            scan = Scan(0.0, 0.0, [m.range], time.monotonic(), m.header.frame_id)
        with self.lock:
            self._scans[name] = scan

    def _on_estop(self, m):
        self._hw = bool(m.data)

    def send_velocity(self, vx, vy, wz):
        msg = self.Twist()
        msg.linear.x, msg.linear.y, msg.angular.z = float(vx), float(vy), float(wz)
        if self.stamped:
            out = self.TwistStamped()
            out.header.stamp = self.node.get_clock().now().to_msg()
            out.header.frame_id = "base_link"
            out.twist = msg
            msg = out
        self.pub.publish(msg)

    def odometry(self):
        with self.lock:
            return self._odom

    def range_scan(self, name):
        with self.lock:
            return self._scans.get(name)

    def hardware_estop(self):
        return self._hw

    def close(self):
        self.executor.shutdown()
        time.sleep(0.1)              # deixa a última velocidade zero sair
        self.node.destroy_node()
        self.rclpy.shutdown()
