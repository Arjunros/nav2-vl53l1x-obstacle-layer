import os
from glob import glob
from setuptools import setup

package_name = 'vl53l1x_serial_bridge'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools', 'pyserial'],
    zip_safe=True,
    maintainer='Arjun R',
    maintainer_email='itsrarjun@gmail.com',
    description='VL53L1X USB-serial bridge publishing sensor_msgs/Range.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'serial_bridge = vl53l1x_serial_bridge.serial_bridge_node:main',
        ],
    },
)