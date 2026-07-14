#!/usr/bin/env python3

import re
from enum import Enum

class CommandAction(Enum):
    FIND_OBJECT = "find_object"
    NAVIGATE_TO = "navigate_to"
    FOLLOW = "follow"
    STOP = "stop"
    GO_HOME = "go_home"
    UNKNOWN = "unknown"

class CommandParser:
    def __init__(self):
        # Словари ключевых слов
        self.action_keywords = {
            CommandAction.FIND_OBJECT: ['найди', 'найти', 'покажи', 'где'],
            CommandAction.NAVIGATE_TO: ['подъедь', 'поезжай', 'иди', 'езжай'],
            CommandAction.FOLLOW: ['следуй', 'иди за', 'следи'],
            CommandAction.STOP: ['стоп', 'останов', 'хватит'],
            CommandAction.GO_HOME: ['домой', 'назад', 'верн']
        }

        self.colors = {
            'красный': 'red',
            'синий': 'blue',
            'зелёный': 'green',
            'зеленый': 'green',
            'жёлтый': 'yellow',
            'желтый': 'yellow',
            'белый': 'white',
            'чёрный': 'black',
            'черный': 'black'
        }

        self.objects = {
            'куб': 'cube',
            'кубик': 'cube',
            'кружка': 'cup',
            'чашка': 'cup',
            'бутылка': 'bottle',
            'коробка': 'box',
            'человек': 'person',
            'стул': 'chair',
            'стол': 'table'
        }

    def parse(self, text):
        """Парсинг команды"""
        text_lower = text.lower().strip()

        # 1. Определение действия
        action = self._detect_action(text_lower)

        # 2. Извлечение параметров
        params = {}

        if action == CommandAction.FIND_OBJECT:
            params = self._extract_object_params(text_lower)
        elif action == CommandAction.NAVIGATE_TO:
            params = self._extract_location_params(text_lower)
        elif action == CommandAction.FOLLOW:
            params = self._extract_object_params(text_lower)

        return {
            'action': action.value,
            'params': params,
            'raw_text': text
        }

    def _detect_action(self, text):
        """Определение действия по ключевым словам"""
        for action, keywords in self.action_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    return action

        return CommandAction.UNKNOWN

    def _extract_object_params(self, text):
        """Извлечение цвета и объекта"""
        params = {}

        # Поиск цвета
        for ru_color, en_color in self.colors.items():
            if ru_color in text:
                params['color'] = en_color
                break

        # Поиск объекта
        for ru_object, en_object in self.objects.items():
            if ru_object in text:
                params['object'] = en_object
                break

        return params

    def _extract_location_params(self, text):
        """Извлечение локации"""
        # Простая реализация - можно расширить
        locations = {
            'кухня': 'kitchen',
            'гостиная': 'living_room',
            'спальня': 'bedroom',
            'коридор': 'corridor'
        }

        for ru_loc, en_loc in locations.items():
            if ru_loc in text:
                return {'location': en_loc}

        return {}
