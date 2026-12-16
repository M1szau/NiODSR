from glob import glob
import os

from setuptools import find_packages, setup

package_name = 'fossbot_click_control'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='TODO',
    maintainer_email='todo@todo.com',
    description='Click-to-drive interface for the FOSSBot robot (/cmd_vel).',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'click_control = fossbot_click_control.click_control_node:main',
            'dashboard = fossbot_click_control.dashboard_node:main',
        ],
    },
)
