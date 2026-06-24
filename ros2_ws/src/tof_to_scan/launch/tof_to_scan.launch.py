from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    angle_min = LaunchConfiguration('angle_min')
    angle_max = LaunchConfiguration('angle_max')
    num_rays = LaunchConfiguration('num_rays')

    return LaunchDescription([
        DeclareLaunchArgument('angle_min', default_value='-0.15'),
        DeclareLaunchArgument('angle_max', default_value='0.15'),
        DeclareLaunchArgument('num_rays', default_value='31'),
        Node(
            package='tof_to_scan',
            executable='tof_to_scan',
            name='tof_to_scan',
            output='screen',
            parameters=[{
                'angle_min': ParameterValue(angle_min, value_type=float),
                'angle_max': ParameterValue(angle_max, value_type=float),
                'num_rays': ParameterValue(num_rays, value_type=int),
            }],
        ),
    ])