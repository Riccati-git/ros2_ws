#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String  # Импортируем тип сообщения


class TrafficLight(Node):
    
    def __init__(self):
        super().__init__('traffig_light')
        self.publisher_ = self.create_publisher(
            String,           # тип сообщения
            'traffic_light',     # имя топика
            10                # размер очереди
        )
        
        # Таймер для публикации каждые 3 секунды
        self.timer = self.create_timer(3, self.publish_news)
        self.get_logger().info('Traffic light started!')
        self.count = 0
        self.lights = ['RED', 'YELLOW', 'GREEN']
    
    def publish_news(self):
        # Создаём сообщение
        msg = String()
        msg.data = f'{self.lights[self.count % 3]}'
        self.publisher_.publish(msg)
        self.get_logger().info(f'Публикую: "{msg.data}"')
        self.count += 1


def main(args=None):
    rclpy.init(args=args)
    node = TrafficLight()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()