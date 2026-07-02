
import rclpy
from rclpy.node import Node


class MyFirstNode(Node):
    """Мой второй узел ROS 2"""
    
    def __init__(self):
        super().__init__('my_second_node')
#        self.get_logger().info('Привет из ROS 2!')
        
        self.counter = 0
        self.create_timer(2, self.timer_callback)
    
    def timer_callback(self):
        self.counter += 1
        self.get_logger().info(f'Node 2 is alive!')


def main(args=None):
    rclpy.init(args=args)
    node = MyFirstNode()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()