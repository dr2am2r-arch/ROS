import sys
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan

from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QVBoxLayout, QTextEdit, QLabel
from threading import Thread

class TurtleBotController(Node):
    def __init__(self):
        super().__init__('turtlebot_gui_controller')
        self.publisher = self.create_publisher(Twist, '/cmd_vel', 10)
        self.subscriber = self.create_subscription(LaserScan, '/scan', self.laser_callback, 10)

        self.twist = Twist()
        self.gui_log = None  # GUI의 로그창 연결용

    def move(self, linear=0.0, angular=0.0):
        self.twist.linear.x = linear
        self.twist.angular.z = angular
        self.publisher.publish(self.twist)
        msg = f'🚀 Move: linear={linear}, angular={angular}'
        self.get_logger().info(msg)
        if self.gui_log:
            self.gui_log.append(f"[ROS] {msg}")

    def laser_callback(self, msg: LaserScan):
        # 앞쪽 10도 영역 데이터만 확인
        front_ranges = msg.ranges[0:10] + msg.ranges[-10:]
        min_dist = min(front_ranges)

        if min_dist < 0.3:  # 30cm 이내 장애물
            warn_msg = f"⚠️ 장애물 감지! (거리: {min_dist:.2f} m)"
            self.get_logger().warn(warn_msg)
            if self.gui_log:
                self.gui_log.append(f"[WARN] {warn_msg}")


class TurtleBotGUI(QWidget):
    def __init__(self, ros_node):
        super().__init__()
        self.node = ros_node
        self.node.gui_log = None  # 나중에 연결할 로그창

        self.setWindowTitle("TurtleBot GUI Controller")
        self.setGeometry(300, 300, 400, 400)

        # 로그창
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.node.gui_log = self.log  # ROS 노드가 로그창에 메시지 쓸 수 있도록 연결

        self.label = QLabel("터틀봇 제어 버튼")

        # 버튼
        btn_forward = QPushButton("앞으로")
        btn_back = QPushButton("뒤로")
        btn_left = QPushButton("좌회전")
        btn_right = QPushButton("우회전")
        btn_stop = QPushButton("정지")

        # 버튼 이벤트
        btn_forward.clicked.connect(lambda: self.control_robot(0.2, 0.0, "앞으로"))
        btn_back.clicked.connect(lambda: self.control_robot(-0.2, 0.0, "뒤로"))
        btn_left.clicked.connect(lambda: self.control_robot(0.0, 0.5, "좌회전"))
        btn_right.clicked.connect(lambda: self.control_robot(0.0, -0.5, "우회전"))
        btn_stop.clicked.connect(lambda: self.control_robot(0.0, 0.0, "정지"))

        # 레이아웃
        layout = QVBoxLayout()
        layout.addWidget(self.label)
        layout.addWidget(btn_forward)
        layout.addWidget(btn_back)
        layout.addWidget(btn_left)
        layout.addWidget(btn_right)
        layout.addWidget(btn_stop)
        layout.addWidget(QLabel("로그"))
        layout.addWidget(self.log)

        self.setLayout(layout)

    def control_robot(self, linear, angular, action_name):
        self.node.move(linear, angular)
        self.log.append(f"[GUI] {action_name} 명령 전송")


def main(args=None):
    rclpy.init(args=args)

    node = TurtleBotController()

    app = QApplication(sys.argv)
    gui = TurtleBotGUI(node)
    gui.show()

    # ROS2 스핀을 별도 스레드에서 실행
    ros_spin_thread = Thread(target=rclpy.spin, args=(node,), daemon=True)
    ros_spin_thread.start()

    sys.exit(app.exec_())

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
