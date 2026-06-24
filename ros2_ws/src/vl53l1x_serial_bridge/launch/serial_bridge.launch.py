from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    serial_port = LaunchConfiguration('serial_port')
    baudrate = LaunchConfiguration('baudrate')
    frame_id = LaunchConfiguration('frame_id')
    publish_rate = LaunchConfiguration('publish_rate')

    return LaunchDescription([
        DeclareLaunchArgument('serial_port', default_value='/dev/ttyUSB0'),
        DeclareLaunchArgument('baudrate', default_value='115200'),
        DeclareLaunchArgument('frame_id', default_value='tof_link'),
        DeclareLaunchArgument('publish_rate', default_value='20.0'),
        Node(
            package='vl53l1x_serial_bridge',
            executable='serial_bridge',
            name='vl53l1x_serial_bridge',
            output='screen',
            parameters=[{
                'serial_port': serial_port,
                'baudrate': ParameterValue(baudrate, value_type=int),
                'frame_id': frame_id,
                'publish_rate': ParameterValue(publish_rate, value_type=float),
            }],
        ),
    ])