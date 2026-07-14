import rclpy
from rclpy.node import Node
import time


class MyFirstNode(Node):
    """Мой второй узел ROS 2"""
    
    def __init__(self):
        super().__init__('my_second_node')
        self.get_logger().info('Привет из ROS 2!')
        
        self.counter = 0
        self.create_timer(2, self.timer_callback)
    
    def timer_callback(self):
        current_time = time.time()
        self.get_logger().info(f'Время: {current_time}')


def main(args=None):
    rclpy.init(args=args)
    node = MyFirstNode()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()