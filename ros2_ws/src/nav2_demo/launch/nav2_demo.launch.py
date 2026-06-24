import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    demo_pkg = get_package_share_directory('nav2_demo')
    nav2_bringup = get_package_share_directory('nav2_bringup')
    params_file = os.path.join(demo_pkg, 'config', 'nav2_params.yaml')

    return LaunchDescription([
        # base_link -> tof_link
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='base_to_tof',
            arguments=['0.2', '0.0', '0.1', '0', '0', '0', 'base_link', 'tof_link'],
        ),
        # Bench-test only: fake the localization/odometry TF chain.
        # Remove these two when you have real odom + map -> odom (AMCL).
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='fake_map_to_odom',
            arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
        ),
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='fake_odom_to_base',
            arguments=['0', '0', '0', '0', '0', '0', 'odom', 'base_link'],
        ),
        Node(
            package='vl53l1x_serial_bridge',
            executable='serial_bridge',
            name='vl53l1x_serial_bridge',
            output='screen',
            parameters=[{
                'serial_port': '/dev/ttyUSB0',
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
            parameters=[{'angle_min': -0.15, 'angle_max': 0.15, 'num_rays': 31}],
        ),

        # Bring up the Nav2 navigation stack with our params.
        # NOTE: requires map -> odom -> base_link TF from your localization
        # / odometry (AMCL, robot_localization, sim, etc.) to be running.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(nav2_bringup, 'launch', 'navigation_launch.py')),
            launch_arguments={'params_file': params_file,
                              'use_sim_time': 'false'}.items(),
        ),
    ])