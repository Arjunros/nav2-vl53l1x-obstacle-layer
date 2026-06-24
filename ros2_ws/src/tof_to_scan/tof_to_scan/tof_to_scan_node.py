#!/usr/bin/env python3
"""Convert a single-beam Range into a narrow fan-shaped LaserScan."""

import math

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan, Range


class TofToScanNode(Node):
    def __init__(self):
        super().__init__('tof_to_scan')

        self.declare_parameter('angle_min', -0.15)      # rad
        self.declare_parameter('angle_max', 0.15)       # rad
        self.declare_parameter('num_rays', 81)
        self.declare_parameter('range_min', 0.04)       # m
        self.declare_parameter('range_max', 2.0)        # m
        self.declare_parameter('scan_rate', 20.0)       # Hz
        self.declare_parameter('frame_id', '')          # '' -> inherit from Range
        self.declare_parameter('input_topic', '/tof/range')
        self.declare_parameter('output_topic', '/tof_scan')

        self.angle_min = float(self.get_parameter('angle_min').value)
        self.angle_max = float(self.get_parameter('angle_max').value)
        self.num_rays = max(1, int(self.get_parameter('num_rays').value))
        self.range_min = float(self.get_parameter('range_min').value)
        self.range_max = float(self.get_parameter('range_max').value)
        self.scan_rate = float(self.get_parameter('scan_rate').value)
        self.frame_id_override = self.get_parameter('frame_id').value
        in_topic = self.get_parameter('input_topic').value
        out_topic = self.get_parameter('output_topic').value

        self._latest_range = None
        self._latest_frame = 'tof_link'

        self.sub = self.create_subscription(Range, in_topic, self._range_cb, 10)
        self.pub = self.create_publisher(LaserScan, out_topic, 10)
        self.timer = self.create_timer(1.0 / self.scan_rate, self._publish_scan)

        self.get_logger().info(
            f'{in_topic} -> {out_topic}: {self.num_rays} rays over '
            f'[{self.angle_min:.3f}, {self.angle_max:.3f}] rad')

    def _range_cb(self, msg: Range):
        self._latest_range = msg.range
        if msg.header.frame_id:
            self._latest_frame = msg.header.frame_id

    def _publish_scan(self):
        scan = LaserScan()
        scan.header.stamp = self.get_clock().now().to_msg()
        scan.header.frame_id = self.frame_id_override or self._latest_frame
        scan.angle_min = self.angle_min
        scan.angle_max = self.angle_max
        scan.angle_increment = (
            (self.angle_max - self.angle_min) / (self.num_rays - 1)
            if self.num_rays > 1 else 0.0)
        scan.time_increment = 0.0
        scan.scan_time = 1.0 / self.scan_rate
        scan.range_min = self.range_min
        scan.range_max = self.range_max

        r = self._latest_range
        valid = (r is not None and not math.isinf(r) and not math.isnan(r)
                 and self.range_min <= r <= self.range_max)
        fill = float(r) if valid else float('inf')   # inf -> no obstacle in beam

        scan.ranges = [fill] * self.num_rays
        scan.intensities = []
        self.pub.publish(scan)


def main(args=None):
    rclpy.init(args=args)
    node = TofToScanNode()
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