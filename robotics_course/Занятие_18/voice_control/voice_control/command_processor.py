#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json

from voice_control.command_parser import CommandParser, CommandAction

class CommandProcessor(Node):
    def __init__(self):
        super().__init__('command_processor')

        # Парсер команд
        self.parser = CommandParser()

        # Subscriber на распознанный текст
        self.text_sub = self.create_subscription(
            String,
            'voice/recognized_text',
            self.text_callback,
            10
        )

        # Publisher для структурированных команд
        self.command_pub = self.create_publisher(
            String,
            'robot/command',
            10
        )

        # Publisher для ответов робота
        self.response_pub = self.create_publisher(
            String,
            'voice/text_to_speak',
            10
        )

        self.get_logger().info('Command Processor started')

    def text_callback(self, msg):
        """Обработка распознанного текста"""
        text = msg.data

        self.get_logger().info(f'Processing: "{text}"')

        # Парсинг команды
        command = self.parser.parse(text)

        if command['action'] == CommandAction.UNKNOWN.value:
            self.get_logger().warn(f'Unknown command: {text}')
            self.speak("Не понял команду. Повторите пожалуйста.")
            return

        # Валидация параметров
        if not self.validate_command(command):
            self.speak("Команда неполная. Уточните параметры.")
            return

        # Публикация команды
        cmd_msg = String()
        cmd_msg.data = json.dumps(command)
        self.command_pub.publish(cmd_msg)

        # Ответ пользователю
        response = self.generate_response(command)
        self.speak(response)

    def validate_command(self, command):
        """Проверка корректности команды"""
        action = command['action']
        params = command['params']

        if action == 'find_object':
            return 'object' in params
        elif action == 'navigate_to':
            return 'location' in params or 'object' in params
        elif action in ['stop', 'go_home']:
            return True

        return False

    def generate_response(self, command):
        """Генерация ответа робота"""
        action = command['action']
        params = command['params']

        if action == 'find_object':
            obj = params.get('object', 'объект')
            color = params.get('color', '')
            if color:
                color_ru = self.get_russian_color(color)
                obj_ru = self.get_russian_object(obj)
                return f"Ищу {color_ru} {obj_ru}"
            else:
                obj_ru = self.get_russian_object(obj)
                return f"Ищу {obj_ru}"

        elif action == 'navigate_to':
            location = params.get('location', 'цель')
            return f"Еду к {location}"

        elif action == 'follow':
            obj = params.get('object', 'объект')
            obj_ru = self.get_russian_object(obj)
            return f"Следую за {obj_ru}"

        elif action == 'stop':
            return "Останавливаюсь"

        elif action == 'go_home':
            return "Возвращаюсь на базу"

        return "Команда принята"

    def get_russian_color(self, en_color):
        """Перевод цвета на русский"""
        colors = {
            'red': 'красный',
            'blue': 'синий',
            'green': 'зелёный',
            'yellow': 'жёлтый',
            'white': 'белый',
            'black': 'чёрный'
        }
        return colors.get(en_color, en_color)

    def get_russian_object(self, en_object):
        """Перевод объекта на русский"""
        objects = {
            'cube': 'куб',
            'cup': 'кружку',
            'bottle': 'бутылку',
            'box': 'коробку',
            'person': 'человеком',
            'chair': 'стулом',
            'table': 'столом'
        }
        return objects.get(en_object, en_object)

    def speak(self, text):
        """Отправка текста на синтез речи"""
        msg = String()
        msg.data = text
        self.response_pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = CommandProcessor()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
