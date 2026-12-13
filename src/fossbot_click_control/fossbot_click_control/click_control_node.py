import threading
import time

import cv2
from fossbot_click_control.click_logic import (
    blank_frame, draw_overlay, image_to_bgr, OverlayState, speed_from_click, STOP)
from geometry_msgs.msg import Twist
import rclpy
from rclpy.executors import ExternalShutdownException, SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import Image
from std_srvs.srv import SetBool


class ClickControl(Node):
    """Turns mouse clicks in a camera window into ``/cmd_vel`` commands."""

    def __init__(self, **kwargs):
        super().__init__('click_control', **kwargs)

        self.declare_parameter('image_topic', '/camera/image_raw')
        self.declare_parameter('cmd_vel_topic', '/cmd_vel')
        self.declare_parameter('linear_speed', 0.2)
        self.declare_parameter('proportional_speed', False)
        self.declare_parameter('dead_zone', 0.05)
        self.declare_parameter('move_duration', 0.0)
        self.declare_parameter('publish_rate', 10.0)
        self.declare_parameter('image_timeout', 1.0)
        self.declare_parameter('window_name', 'FOSSBot click control')
        self.declare_parameter('canvas_width', 640)
        self.declare_parameter('canvas_height', 480)
        self.declare_parameter('enable_motors_on_start', True)

        p = self.get_parameter
        self.image_topic = p('image_topic').value
        self.cmd_vel_topic = p('cmd_vel_topic').value
        self.linear_speed = abs(float(p('linear_speed').value))
        self.proportional = bool(p('proportional_speed').value)
        self.dead_zone = min(max(float(p('dead_zone').value), 0.0), 0.9)
        self.move_duration = max(float(p('move_duration').value), 0.0)
        self.image_timeout = float(p('image_timeout').value)
        self.window_name = p('window_name').value
        self.canvas_size = (int(p('canvas_width').value), int(p('canvas_height').value))
        publish_rate = max(float(p('publish_rate').value), 1.0)

        # State shared between the GUI thread and the ROS executor thread
        self._lock = threading.Lock()
        self._linear_x = 0.0
        self._direction = STOP
        self._move_until = None          # time.monotonic() deadline or None
        self._last_click = None
        self._frame = None
        self._frame_stamp = None         # time.monotonic() of the last image
        self._frame_size = (self.canvas_size[1], self.canvas_size[0])  # (h, w)

        self.cmd_pub = self.create_publisher(Twist, self.cmd_vel_topic, 10)
        self.create_subscription(Image, self.image_topic, self._on_image,
                                 qos_profile_sensor_data)
        self.create_timer(1.0 / publish_rate, self._publish_cmd)

        # The real robot starts with the motors disabled; the simulator
        # offers the same service (motors already enabled there).
        self._enable_client = None
        if p('enable_motors_on_start').value:
            self._enable_client = self.create_client(SetBool, '/fossbot/enable_motors')
            self._enable_deadline = time.monotonic() + 15.0
            self._enable_timer = self.create_timer(1.0, self._try_enable_motors)

        self.get_logger().info(
            f'Click control ready: image="{self.image_topic}", '
            f'cmd_vel="{self.cmd_vel_topic}", speed={self.linear_speed:.2f} m/s, '
            f'move_duration={self.move_duration:.1f} s (0 = until next click)')

    # ------------------------------------------------------------ ROS side
    def _on_image(self, msg):
        frame = image_to_bgr(msg.encoding, msg.height, msg.width, msg.step, msg.data)
        if frame is None:
            self.get_logger().warn(
                f'Unsupported image encoding "{msg.encoding}"', throttle_duration_sec=5.0)
            return
        with self._lock:
            self._frame = frame
            self._frame_stamp = time.monotonic()

    def _publish_cmd(self):
        with self._lock:
            if self._move_until is not None and time.monotonic() >= self._move_until:
                self._set_command(0.0, STOP)
                self.get_logger().info('move_duration elapsed -> STOP')
            linear_x = self._linear_x
        msg = Twist()
        msg.linear.x = linear_x
        self.cmd_pub.publish(msg)

    def _try_enable_motors(self):
        if self._enable_client.service_is_ready():
            future = self._enable_client.call_async(SetBool.Request(data=True))
            future.add_done_callback(self._on_motors_enabled)
            self._enable_timer.cancel()
        elif time.monotonic() > self._enable_deadline:
            self.get_logger().warn(
                '/fossbot/enable_motors is not available - continuing without it')
            self._enable_timer.cancel()

    def _on_motors_enabled(self, future):
        try:
            self.get_logger().info(f'Motors enabled: {future.result().message}')
        except Exception as exc:
            self.get_logger().warn(f'Enabling motors failed: {exc}')

    # ------------------------------------------------------------ commands
    def _set_command(self, linear_x, direction):
        """Set the active command. Caller must hold ``self._lock``."""
        self._linear_x = linear_x
        self._direction = direction
        if direction != STOP and self.move_duration > 0.0:
            self._move_until = time.monotonic() + self.move_duration
        else:
            self._move_until = None

    def handle_click(self, x, y):
        """Process a left click at pixel ``(x, y)`` of the displayed image."""
        with self._lock:
            height = self._frame_size[0]
            linear_x, direction = speed_from_click(
                y, height, self.linear_speed, self.dead_zone, self.proportional)
            self._set_command(linear_x, direction)
            self._last_click = (int(x), int(y))
        self.get_logger().info(
            f'Click ({x}, {y}) in {height}px high window -> {direction} '
            f'(linear.x = {linear_x:+.2f} m/s)')

    def stop(self, reason='stop requested'):
        """Stop the robot (the next published command is zero)."""
        with self._lock:
            self._set_command(0.0, STOP)
        self.get_logger().info(f'STOP ({reason})')

    def publish_stop(self, repeat=3):
        """Publish zero velocity a few times - used when shutting down."""
        for _ in range(repeat):
            self.cmd_pub.publish(Twist())
            time.sleep(0.02)

    # ------------------------------------------------------------ GUI side
    def compose_frame(self):
        """Return the image to display: camera frame (or placeholder) + overlay."""
        now = time.monotonic()
        with self._lock:
            frame = self._frame
            stamp = self._frame_stamp
            state = OverlayState(
                linear_x=self._linear_x,
                direction=self._direction,
                dead_zone=self.dead_zone,
                last_click=self._last_click,
                time_left=(max(0.0, self._move_until - now)
                           if self._move_until is not None else None))

        if frame is None:
            frame = blank_frame(self.canvas_size[0], self.canvas_size[1],
                                f'No image on {self.image_topic} yet - clicks still work')
        elif now - stamp > self.image_timeout:
            state.image_status = f'camera image is {now - stamp:.0f} s old'

        with self._lock:
            self._frame_size = frame.shape[:2]
        return draw_overlay(frame, state)

    def _on_mouse(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.handle_click(x, y)
        elif event == cv2.EVENT_RBUTTONDOWN:
            self.stop('right mouse button')

    def run_gui(self):
        """Show the window and process events until the user closes it."""
        cv2.namedWindow(self.window_name, cv2.WINDOW_AUTOSIZE | cv2.WINDOW_GUI_NORMAL)
        cv2.setMouseCallback(self.window_name, self._on_mouse)
        was_visible = False     # some backends report -1 = 'unknown' - never quit on that
        while rclpy.ok():
            cv2.imshow(self.window_name, self.compose_frame())
            key = cv2.waitKey(30) & 0xFF
            if key in (ord('q'), ord('Q'), 27):
                self.get_logger().info('Quit requested from the window')
                break
            if key in (ord(' '), ord('s'), ord('S')):
                self.stop('keyboard')
            try:
                visible = cv2.getWindowProperty(self.window_name, cv2.WND_PROP_VISIBLE) >= 1
            except cv2.error:   # Qt backend raises once the window is destroyed
                visible = False
                was_visible = True
            if was_visible and not visible:
                self.get_logger().info('Window closed')
                break
            was_visible = was_visible or visible
        cv2.destroyAllWindows()


def main(args=None):
    # Ctrl+C is handled here, so the node can still publish a final stop.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = ClickControl()
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    spin_thread = threading.Thread(target=executor.spin, daemon=True)
    spin_thread.start()
    try:
        node.run_gui()      # OpenCV must run in the main thread
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.stop('shutdown')
        executor.shutdown(timeout_sec=1.0)
        spin_thread.join(timeout=1.0)
        if rclpy.ok():
            node.publish_stop()
        node.destroy_node()
        rclpy.try_shutdown()
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
