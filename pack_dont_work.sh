#!/bin/bash

cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash