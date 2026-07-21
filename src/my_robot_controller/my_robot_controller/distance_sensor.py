#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32
import random

class DistanceSensor(Node):
  
    def __init__(self):
        super().__init__('distance_sensor')
        
        # Publisher для дистанции
        self.distance_publisher = self.create_publisher(Float32, '/distance', 10)
        
        # Таймер (каждые 1 секунды)
        self.timer = self.create_timer(1.0, self.update_distace)
        
        self.get_logger().info('Battery Node started - Initial charge: 100%')
    
    def update_distace(self):
        """
        Обновление Дистанции
        """
        distance = random.uniform(0.5, 5)
               
        # Публикуем 
        msg = Float32()
        msg.data = distance
        self.distance_publisher.publish(msg)
        

def main(args=None):
    rclpy.init(args=args)
    node = DistanceSensor()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()