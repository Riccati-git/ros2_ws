from setuptools import setup
import os
from glob import glob

package_name = 'voice_control'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='walker',
    maintainer_email='walker@example.com',
    description='Voice control system for ROS 2 using Yandex SpeechKit',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'asr_node = voice_control.asr_node:main',
            'tts_node = voice_control.tts_node:main',
            'command_processor = voice_control.command_processor:main',
            'mission_controller = voice_control.mission_controller:main',
        ],
    },
)
