#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from geometry_msgs.msg import PoseStamped
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
import json
from enum import Enum

class RobotState(Enum):
    IDLE = "idle"
    SEARCHING = "searching"
    NAVIGATING = "navigating"
    FOLLOWING = "following"

class MissionController(Node):
    def __init__(self):
        super().__init__('mission_controller')

        # Текущее состояние
        self.state = RobotState.IDLE
        self.current_command = None

        # Subscriber на команды
        self.command_sub = self.create_subscription(
            String,
            'robot/command',
            self.command_callback,
            10
        )

        # Publisher для ответов
        self.response_pub = self.create_publisher(
            String,
            'voice/text_to_speak',
            10
        )

        # Action client для навигации
        self.nav_client = ActionClient(
            self,
            NavigateToPose,
            'navigate_to_pose'
        )

        # Publisher для целевого объекта (для YOLO)
        self.target_pub = self.create_publisher(
            String,
            'vision/target_object',
            10
        )

        self.get_logger().info('Mission Controller started')

    def command_callback(self, msg):
        """Обработка команды"""
        try:
            command = json.loads(msg.data)
            self.current_command = command

            action = command['action']
            params = command['params']

            self.get_logger().info(f'Executing: {action} with {params}')

            if action == 'find_object':
                self.execute_find_object(params)
            elif action == 'navigate_to':
                self.execute_navigate_to(params)
            elif action == 'stop':
                self.execute_stop()
            elif action == 'go_home':
                self.execute_go_home()

        except json.JSONDecodeError as e:
            self.get_logger().error(f'Invalid command format: {e}')

    def execute_find_object(self, params):
        """Поиск объекта"""
        self.state = RobotState.SEARCHING

        # Формируем целевой объект для YOLO
        target = {
            'class': params.get('object', ''),
            'color': params.get('color', '')
        }

        # Публикуем цель
        msg = String()
        msg.data = json.dumps(target)
        self.target_pub.publish(msg)

        self.get_logger().info(f'Searching for: {target}')

    def execute_navigate_to(self, params):
        """Навигация к цели"""
        self.state = RobotState.NAVIGATING

        # Получаем координаты цели
        # (в реальности из занятия 16 - локализация объекта)
        goal_pose = self.get_goal_pose(params)

        if goal_pose:
            self.send_navigation_goal(goal_pose)
        else:
            self.speak("Не могу определить цель навигации")

    def execute_stop(self):
        """Остановка"""
        self.state = RobotState.IDLE

        # Отмена текущей навигации
        if self.nav_client.server_is_ready():
            # Здесь можно отменить goal
            pass

        self.get_logger().info('Stopped')

    def execute_go_home(self):
        """Возврат на базу"""
        self.state = RobotState.NAVIGATING

        # Координаты базы (0, 0)
        goal_pose = PoseStamped()
        goal_pose.header.frame_id = 'map'
        goal_pose.header.stamp = self.get_clock().now().to_msg()
        goal_pose.pose.position.x = 0.0
        goal_pose.pose.position.y = 0.0
        goal_pose.pose.orientation.w = 1.0

        self.send_navigation_goal(goal_pose)

    def get_goal_pose(self, params):
        """Получение координат цели"""
        # Здесь интеграция с занятием 16
        # Пока заглушка
        return None

    def send_navigation_goal(self, pose):
        """Отправка цели в Nav2"""
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose = pose

        self.nav_client.wait_for_server()

        future = self.nav_client.send_goal_async(
            goal_msg,
            feedback_callback=self.nav_feedback_callback
        )

        future.add_done_callback(self.nav_goal_response_callback)

    def nav_goal_response_callback(self, future):
        """Обработка ответа от Nav2"""
        goal_handle = future.result()

        if not goal_handle.accepted:
            self.get_logger().warn('Navigation goal rejected')
            self.speak("Не могу построить путь к цели")
            return

        self.get_logger().info('Navigation goal accepted')

        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.nav_result_callback)

    def nav_feedback_callback(self, feedback_msg):
        """Обработка прогресса навигации"""
        feedback = feedback_msg.feedback
        # Можно логировать прогресс
        pass

    def nav_result_callback(self, future):
        """Обработка результата навигации"""
        result = future.result().result

        if result:
            self.get_logger().info('Navigation succeeded')
            self.speak("Цель достигнута")
        else:
            self.get_logger().warn('Navigation failed')
            self.speak("Не удалось достичь цели")

        self.state = RobotState.IDLE

    def speak(self, text):
        """Синтез речи"""
        msg = String()
        msg.data = text
        self.response_pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = MissionController()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
