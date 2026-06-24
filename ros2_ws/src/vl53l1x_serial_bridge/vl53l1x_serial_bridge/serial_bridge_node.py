#!/usr/bin/env python3
"""Read VL53L1X distance lines from an ESP32 over serial and publish Range."""

import threading
import time

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Range

try:
    import serial
except ImportError:
    serial = None


class SerialBridgeNode(Node):
    def __init__(self):
        super().__init__('vl53l1x_serial_bridge')

        self.declare_parameter('serial_port', '/dev/ttyUSB0')
        self.declare_parameter('baudrate', 115200)
        self.declare_parameter('frame_id', 'tof_link')
        self.declare_parameter('publish_rate', 20.0)
        self.declare_parameter('field_of_view', 0.47)   # ~27 deg, VL53L1X default ROI
        self.declare_parameter('min_range', 0.04)        # meters
        self.declare_parameter('max_range', 2.0)         # meters (Long mode)
        self.declare_parameter('reconnect_period', 2.0)  # seconds

        self.serial_port = self.get_parameter('serial_port').value
        self.baudrate = int(self.get_parameter('baudrate').value)
        self.frame_id = self.get_parameter('frame_id').value
        self.publish_rate = float(self.get_parameter('publish_rate').value)
        self.field_of_view = float(self.get_parameter('field_of_view').value)
        self.min_range = float(self.get_parameter('min_range').value)
        self.max_range = float(self.get_parameter('max_range').value)
        self.reconnect_period = float(self.get_parameter('reconnect_period').value)

        if serial is None:
            self.get_logger().fatal('pyserial not installed. Run: pip install pyserial')
            raise RuntimeError('pyserial missing')

        self.pub = self.create_publisher(Range, '/tof/range', 10)

        self._ser = None
        self._latest_range = None
        self._lock = threading.Lock()
        self._running = True

        self._reader = threading.Thread(target=self._reader_loop, daemon=True)
        self._reader.start()

        self.timer = self.create_timer(1.0 / self.publish_rate, self._publish_latest)
        self.get_logger().info(
            f'VL53L1X serial bridge on {self.serial_port} @ {self.baudrate} baud')

    # ---- serial handling -------------------------------------------------
    def _open_serial(self):
        try:
            self._ser = serial.Serial(self.serial_port, self.baudrate, timeout=1.0)
            self.get_logger().info(f'Opened serial port {self.serial_port}')
            return True
        except (serial.SerialException, OSError) as exc:
            self.get_logger().warn(f'Could not open {self.serial_port}: {exc}')
            self._ser = None
            return False

    def _close_serial(self):
        if self._ser is not None:
            try:
                self._ser.close()
            except Exception:
                pass
        self._ser = None

    def _reader_loop(self):
        while self._running:
            if self._ser is None:
                if not self._open_serial():
                    self._interruptible_sleep(self.reconnect_period)
                    continue
            try:
                raw = self._ser.readline()
                if not raw:
                    continue
                self._handle_line(raw.decode('ascii', errors='ignore').strip())
            except (serial.SerialException, OSError) as exc:
                self.get_logger().warn(f'Serial error: {exc}. Reconnecting...')
                self._close_serial()
                self._interruptible_sleep(self.reconnect_period)

    def _handle_line(self, line):
        if not line:
            return
        if line.startswith('DISTANCE:'):
            try:
                mm = float(line.split(':', 1)[1].strip())
            except ValueError:
                self.get_logger().debug(f'Bad distance line: {line}')
                return
            with self._lock:
                self._latest_range = mm / 1000.0
        elif line.startswith('ERROR:'):
            self.get_logger().warn(f'ESP32: {line}')
            with self._lock:
                self._latest_range = None
        else:
            self.get_logger().debug(f'Ignoring: {line}')

    # ---- publishing ------------------------------------------------------
    def _publish_latest(self):
        with self._lock:
            r = self._latest_range

        msg = Range()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame_id
        msg.radiation_type = Range.INFRARED
        msg.field_of_view = self.field_of_view
        msg.min_range = self.min_range
        msg.max_range = self.max_range
        msg.range = float('inf') if r is None else r   # inf = no valid return
        self.pub.publish(msg)

    def _interruptible_sleep(self, seconds):
        end = time.time() + seconds
        while self._running and time.time() < end:
            time.sleep(0.05)

    def destroy_node(self):
        self._running = False
        self._close_serial()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = SerialBridgeNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()