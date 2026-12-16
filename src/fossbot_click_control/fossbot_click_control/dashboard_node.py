from collections import deque
import threading
import time

from geometry_msgs.msg import Twist
import matplotlib
from nav_msgs.msg import Odometry
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions

matplotlib.use('TkAgg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.animation import FuncAnimation  # noqa: E402


class Dashboard(Node):
    """Plots commanded vs measured linear velocity and the robot path in real time."""

    def __init__(self):
        super().__init__('dashboard')
        self.declare_parameter('window_seconds', 30.0)
        self.declare_parameter('odom_topic', '/odom')
        self.declare_parameter('cmd_vel_topic', '/cmd_vel')
        self.window = float(self.get_parameter('window_seconds').value)

        self._lock = threading.Lock()
        self._t0 = time.monotonic()
        self._cmd = deque()
        self._vel = deque()
        self._path = deque(maxlen=5000)
        self._last_cmd = 0.0

        self.create_subscription(Twist, self.get_parameter('cmd_vel_topic').value,
                                 self._on_cmd, 10)
        self.create_subscription(Odometry, self.get_parameter('odom_topic').value,
                                 self._on_odom, 10)

    def _now(self):
        return time.monotonic() - self._t0

    def _on_cmd(self, msg):
        with self._lock:
            self._last_cmd = msg.linear.x

    def _on_odom(self, msg):
        t = self._now()
        with self._lock:
            self._cmd.append((t, self._last_cmd))
            self._vel.append((t, msg.twist.twist.linear.x))
            self._path.append((msg.pose.pose.position.x, msg.pose.pose.position.y))
            while self._cmd and self._cmd[0][0] < t - self.window:
                self._cmd.popleft()
                self._vel.popleft()

    def snapshot(self):
        with self._lock:
            return list(self._cmd), list(self._vel), list(self._path)


def main(args=None):
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = Dashboard()
    spin = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin.start()

    fig, (ax_v, ax_p) = plt.subplots(1, 2, figsize=(11, 4.5))
    fig.canvas.manager.set_window_title('FOSSBot dashboard')
    (line_cmd,) = ax_v.plot([], [], label='commanded (/cmd_vel)')
    (line_vel,) = ax_v.plot([], [], label='measured (/odom)')
    ax_v.set(title='Linear velocity', xlabel='time [s]', ylabel='m/s')
    ax_v.legend(loc='upper left')
    ax_v.grid(True)
    (line_path,) = ax_p.plot([], [])
    (dot,) = ax_p.plot([], [], 'ro')
    ax_p.set(title='Position (odom frame)', xlabel='x [m]', ylabel='y [m]', aspect='equal')
    ax_p.grid(True)

    def update(_):
        cmd, vel, path = node.snapshot()
        if not vel:
            return line_cmd, line_vel, line_path, dot
        line_cmd.set_data(*zip(*cmd))
        line_vel.set_data(*zip(*vel))
        t = vel[-1][0]
        ax_v.set_xlim(max(0.0, t - node.window), max(t, 1.0))
        top = max(0.3, max(abs(v) for _, v in vel + cmd) * 1.2)
        ax_v.set_ylim(-top, top)
        xs, ys = zip(*path)
        line_path.set_data(xs, ys)
        dot.set_data([xs[-1]], [ys[-1]])
        ax_p.set_xlim(min(xs) - 0.5, max(xs) + 0.5)
        ax_p.set_ylim(min(ys) - 0.5, max(ys) + 0.5)
        return line_cmd, line_vel, line_path, dot

    anim = FuncAnimation(fig, update, interval=100, cache_frame_data=False)
    try:
        plt.show()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        del anim
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
