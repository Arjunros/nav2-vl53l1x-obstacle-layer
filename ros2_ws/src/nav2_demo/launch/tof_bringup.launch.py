import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg = get_package_share_directory('nav2_demo')
    serial_port = LaunchConfiguration('serial_port')
    rviz_cfg = os.path.join(pkg, 'rviz', 'tof_demo.rviz')

    return LaunchDescription([
        DeclareLaunchArgument('serial_port', default_value='/dev/ttyUSB0'),

        # Mount point of the sensor on the robot: base_link -> tof_link
        # args: x y z yaw pitch roll parent child
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='base_to_tof',
            arguments=['0.2', '0.0', '0.1', '0', '0', '0', 'base_link', 'tof_link'],
        ),

        Node(
            package='vl53l1x_serial_bridge',
            executable='serial_bridge',
            name='vl53l1x_serial_bridge',
            output='screen',
            parameters=[{
                'serial_port': serial_port,
                'baudrate': 115200,
                'frame_id': 'tof_link',
                'publish_rate': 20.0,
            }],
        ),

        Node(
            package='tof_to_scan',
            executable='tof_to_scan',
            name='tof_to_scan',
            output='screen',
            parameters=[{
                'angle_min': -0.15,
                'angle_max': 0.15,
                'num_rays': 31,
            }],
        ),

        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', rviz_cfg],
        ),
    ])