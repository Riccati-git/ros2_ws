#!/usr/bin/env python3


import rclpy
from rclpy.node import Node
from std_msgs.msg import String, Float32, Bool  # Импортируем тип сообщения

'''
1.4.1. Запуск узла temperature_sensor приводит к аварийному завершению
student@0a7cf251b8b0:~/ros2_ws$ ros2 run my_robot_controller temperature_sensor
[INFO] [1784223924.287598904] [temperature_sensor]: Temperature sensor started!
python3: ./.obj-x86_64-linux-gnu/rosidl_generator_py/std_msgs/msg/_float32_s.c:58: std_msgs__msg__float32__convert_from_py: Assertion `PyFloat_Check(field)' failed.
[ros2run]: Aborted
'''

class TemperatureSensor(Node):
    
    def __init__(self):
        super().__init__('temperature_sensor')
        self.is_moving = False
        self.temp = 25

        self.motor_sub = self.create_subscription(Bool, '/motor_state', self.motor_callback, 10)
        self.publisher = self.create_publisher(Float32, '/temperature', 10)

        # Таймер для публикации каждые 2 секунды
        self.timer = self.create_timer(2, self.publish_temp)

        self.get_logger().info('Temperature sensor started!')
        self.count = 0

    def motor_callback(self, msg):
        """Получаем состояние моторов."""
        self.is_moving = msg.data
    
    def publish_temp(self):
        if self.is_moving:
            if self.temp < 80:
                self.temp += 2
        else:
            if self.temp > 25:
                self.temp -= 1
        # Создаём сообщение
        msg = Float32()
        msg.data = self.temp
        self.publisher.publish(msg)
        if self.temp > 70:
            self.get_logger().warn(f'Перегрев!: {msg.data}')
        else:
            self.get_logger().info(f'Температура: {msg.data}')


def main(args=None):
    rclpy.init(args=args)
    node = TemperatureSensor()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()