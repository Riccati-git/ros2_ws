#!/bin/bash

cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash

ros2 run my_robot_controller battery_node
ros2 run my_robot_controller motor_simulator
ros2 run my_robot_controller system_monitor
ros2 run my_robot_controller temperature_sensor

ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 1.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.5}}"
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

ros2 launch my_robot_controller robot_simulation.launch.py

ros2 run foxglove_bridge foxglove_bridge --ros-args -p port:=8765 -p address:=0.0.0.0