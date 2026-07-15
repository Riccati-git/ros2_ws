from setuptools import find_packages, setup

package_name = 'my_robot_controller'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='student',
    maintainer_email='student@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
        'my_first_node = my_robot_controller.my_first_node:main',
        'my_second_node = my_robot_controller.my_second_node:main',
        'robot_news_station = my_robot_controller.robot_news_station:main',
        'smartphone = my_robot_controller.smartphone:main',
        'traffic_light = my_robot_controller.traffic_light:main',        
        'car = my_robot_controller.car:main',        
        ],
    },
)
