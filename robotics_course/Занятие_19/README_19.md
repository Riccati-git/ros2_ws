# Занятие 19: Финальная интеграция — подготовка к хакатону

## Цели занятия

### Обучающие:
- Повторить и систематизировать все ключевые концепции курса
- Освоить шаблон конечного автомата для многозадачного автономного робота
- Научиться собирать ROS 2 пакет с нуля по архитектурному описанию
- Разобрать интеграцию espeak-ng, HOG-детектора и OccupancyGrid в единую систему

### Развивающие:
- Сформировать системное мышление: «один узел — одна ответственность»
- Развить навык чтения архитектурных схем и перевода их в код
- Освоить командную работу над одним ROS 2 пакетом

### Воспитательные:
- Показать, что весь курс был подготовкой к одной реальной задаче
- Сформировать уверенность в собственных силах перед хакатоном
- Воспитать ответственность за MVP и умение расставлять приоритеты

---

## Введение: 18 занятий — один робот

**Где мы сейчас:**

```
┌─────────────────────────────────────────────────────────────────┐
│                       КАРТА КУРСА                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ✅ Модуль 1: Основы ROS 2 (занятия 1–6)                       │
│     Узлы · Топики · Сервисы · Параметры · TF2 · Docker         │
│                                                                 │
│  ✅ Модуль 2: Навигация (занятия 7–12)                         │
│     Одометрия · LiDAR · SLAM · Локализация · Nav2 · Frontier   │
│                                                                 │
│  ✅ Модуль 3: Компьютерное зрение (занятия 13–16)              │
│     OpenCV · YOLO · Калибровка · Локализация объектов          │
│                                                                 │
│  ✅ Занятие 17: Интеграция CV + Nav2                           │
│     YOLO → координаты → NavigateToPose goal                    │
│                                                                 │
│  ✅ Занятие 18: Речь и голосовые команды                       │
│     Yandex SpeechKit · Streaming ASR · espeak-ng · NLP         │
│                                                                 │
│  🔵 Занятие 19: Финальная интеграция       ← МЫ ЗДЕСЬ         │
│     ┌───────────────────────────────────┐                      │
│     │  FSM + espeak-ng + HOG + Nav2 +   │                      │
│     │  OccupancyGrid → yandex_workshop_ │                      │
│     │  robot                            │                      │
│     └───────────────────────────────────┘                      │
│                                                                 │
│  🏁 Хакатон 16–17 мая: Полностью автономный робот              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Задача урока:**

За прошлые 18 занятий мы изучили много технологий **по отдельности**. Сегодня мы их ОБЪЕДИНИМ в один пакет `yandex_workshop_robot`:

```
┌─────────────────────────────────────────────────────────────────┐
│                   ЧТО МЫ СОЕДИНЯЕМ                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Речь (зан. 18)          CV (зан. 14–16)                       │
│  espeak-ng  ────┐    ┌── HOG / YOLO                            │
│  /voice_cmd ────┤    │   /person_detected                      │
│                 ↓    ↓                                          │
│             ┌─────────────────┐                                 │
│             │   FSM-диспетчер │  ← НОВОЕ СЕГОДНЯ               │
│             │   robot_node    │                                 │
│             └────────┬────────┘                                 │
│                      │                                          │
│          ┌───────────┼───────────┐                             │
│          ↓           ↓           ↓                             │
│   Nav2 (зан. 12)  OccupancyGrid  Батарея                       │
│   NavigateToPose  /map           /hardware/battery              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Структура занятия (90 минут)

| Время | Этап | Описание |
|-------|------|----------|
| 0–10 мин | Обзор курса | Карта 18 занятий: что знаем и умеем |
| 10–25 мин | Теория 1 | FSM для автономного робота: паттерн «диспетчер» |
| 25–50 мин | Практика 1 | Scaffold пакета + espeak-ng + voice_cmd |
| 50–65 мин | Теория 2 | Frontier exploration, HOG, battery topic |
| 65–85 мин | Практика 2 | Интеграция: cooldown, battery subscriber, HOG |
| 85–90 мин | Итоги | Роли в команде, план дня хакатона |

---

## Часть 1: Конечный автомат (FSM) для автономного робота

### Зачем нужен FSM?

Автономный робот должен делать несколько вещей **одновременно** и правильно **переключаться** между ними:
- Исследовать пространство (ехать к случайным или frontier-целям)
- Здороваться с людьми, если они появились в поле зрения
- Ехать домой заряжаться, если батарея садится

Наивный подход — ставить условия прямо в callback'ах:

```python
# ПЛОХО: состояние разбросано по callback'ам
def _image_callback(self, msg):
    persons = self._detect_persons(msg)
    if persons:
        self._navigate_to_person(persons[0])   # А вдруг уже едем домой?
        self.say('Привет!')                     # Нет cooldown!
        # Race condition при одновременных событиях
```

**Проблемы этого подхода:**
1. Нет единого места, где принимаются решения
2. Callback'и могут конфликтовать (батарея и детекция одновременно)
3. Сложно добавить cooldown, приоритеты, переходы

**Правильный подход — паттерн «диспетчер»:**

```
┌─────────────────────────────────────────────────────────────────┐
│                  ПАТТЕРН «ДИСПЕТЧЕР»                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Callback'и только УСТАНАВЛИВАЮТ ФЛАГИ:                        │
│                                                                 │
│  _image_callback()    → self._person_detected = True           │
│  _battery_callback()  → self._battery_low = True               │
│  _voice_callback()    → self._voice_command = msg.data         │
│                                                                 │
│  Один таймер (10 Гц) ПРИНИМАЕТ ВСЕ РЕШЕНИЯ:                   │
│                                                                 │
│  _dispatch() → проверяет флаги → вызывает _enter_X() или      │
│                                  _tick_X()                     │
│                                                                 │
│  ПРАВИЛО: callback = флаг, решение = диспетчер                 │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Три состояния робота

```
                  ┌─────────────────────────────┐
                  │           FSM               │
                  └─────────────────────────────┘

         ┌──────────────────────────────────────────┐
         │                                          │
         ▼                                          │
   ┌───────────┐   person detected           ┌─────────┐
   │ EXPLORING │ ─────────────────────────→  │GREETING │
   │           │ ←───────────────────────── │         │
   └───────────┘     greeting done           └─────────┘
         │
         │  battery < 20%
         ▼
   ┌─────────────┐
   │ GOING_HOME  │
   └─────────────┘

  Приоритеты:
  1. GOING_HOME (если батарея < 20%) — не прерывается ничем
  2. GREETING   (если человек в кадре + не cooldown)
  3. EXPLORING  (всегда, если ничего важнее)
```

### Реализация диспетчера

```python
from enum import Enum, auto
import time

class State(Enum):
    EXPLORING  = auto()
    GOING_HOME = auto()
    GREETING   = auto()

class RobotNode(Node):
    def __init__(self):
        super().__init__('robot_node')
        self.state = State.EXPLORING

        # Флаги (устанавливаются callback'ами)
        self._battery_level   = 1.0
        self._battery_low     = False
        self._person_detected = False
        self._person_offset_x = 0.0

        # Cooldown
        self._last_greeting_time    = 0.0
        self._greeting_cooldown_sec = 30.0

        # Диспетчер — единственное место принятия решений
        self.create_timer(0.1, self._dispatch)   # 10 Гц

    # ─── ДИСПЕТЧЕР ─────────────────────────────────────────────
    def _dispatch(self):
        # Приоритет 1: батарея
        if self._battery_low and self.state != State.GOING_HOME:
            self._enter_going_home()
            return

        # Приоритет 2: человек рядом
        if (self._person_detected
                and not self._in_cooldown()
                and self.state == State.EXPLORING):
            self._enter_greeting()
            return

        # Поведение текущего состояния
        if   self.state == State.EXPLORING:    self._tick_exploring()
        elif self.state == State.GOING_HOME:   self._tick_going_home()
        elif self.state == State.GREETING:     self._tick_greeting()

    # ─── ПЕРЕХОДЫ ──────────────────────────────────────────────
    def _enter_exploring(self):
        self.state = State.EXPLORING
        self.get_logger().info('State: EXPLORING')

    def _enter_going_home(self):
        self._cancel_current_nav()
        self.state = State.GOING_HOME
        self.get_logger().info('State: GOING_HOME')
        self.say('Батарея разряжена, еду домой')
        self._send_nav_goal(0.0, 0.0)    # база = начало координат

    def _enter_greeting(self):
        self._person_detected = False
        self._last_greeting_time = time.time()
        self.state = State.GREETING
        self.get_logger().info('State: GREETING')

    # ─── COOLDOWN ──────────────────────────────────────────────
    def _in_cooldown(self) -> bool:
        return (time.time() - self._last_greeting_time) < self._greeting_cooldown_sec
```

**Почему cooldown важен:**

Без cooldown при нахождении человека в кадре `_dispatch()` вызывается 10 раз в секунду и робот будет запускать GREETING на каждом тике. Cooldown 30 секунд гарантирует, что после одного приветствия следующее будет не раньше чем через полминуты.

---

## Часть 2: Синтез речи через espeak-ng

### Блокирующий vs неблокирующий вызов

**Критически важно:** `say()` не должна блокировать поток!

```python
# ПЛОХО — subprocess.run() блокирует executor на ~2 сек
def say(text: str) -> None:
    subprocess.run(['espeak-ng', '-v', 'ru', text])
    # Пока говорим — ROS 2 не обрабатывает никакие callback'и!

# ХОРОШО — subprocess.Popen() возвращает управление сразу
def say(text: str, wait: bool = False) -> None:
    proc = subprocess.Popen(
        ['espeak-ng', '-v', 'ru', '-s', '130', text],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if wait:
        proc.wait()
```

**Зачем это важно:**

```
┌───────────────────────────────────────────────────────────────┐
│         Поток ROS 2 executor                                  │
├───────────────────────────────────────────────────────────────┤
│                                                               │
│  С subprocess.run():                                         │
│  timer ──→ say() ──→ [2 секунды молчания] ──→ timer         │
│                         НИКАКИЕ callbacks не работают        │
│                                                               │
│  С subprocess.Popen():                                       │
│  timer ──→ say() ──→ возврат немедленно                     │
│                        ↓                                      │
│              ┌─────────────────────┐                         │
│              │  отдельный процесс  │  espeak-ng говорит     │
│              └─────────────────────┘                         │
│  timer ──→ image_cb ──→ voice_cb ──→ timer                   │
│                  работают нормально                          │
│                                                               │
└───────────────────────────────────────────────────────────────┘
```

### Полная реализация с проверкой состояния

```python
import subprocess

_speech_proc: subprocess.Popen | None = None

def say(text: str) -> None:
    global _speech_proc
    # Если уже говорим — прерваться (или можно проигнорировать новый)
    if _speech_proc and _speech_proc.poll() is None:
        _speech_proc.terminate()
    _speech_proc = subprocess.Popen(
        ['espeak-ng', '-v', 'ru', '-s', '130', text],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

def _is_speaking() -> bool:
    """Возвращает True, если espeak-ng ещё говорит."""
    return _speech_proc is not None and _speech_proc.poll() is None
```

### Подписка на /voice_cmd

```python
from std_msgs.msg import String

class RobotNode(Node):
    def __init__(self):
        ...
        self.create_subscription(
            String, '/voice_cmd',
            self._voice_callback, 10)

    def _voice_callback(self, msg: String) -> None:
        text = msg.data.lower()
        if 'робот' in text:
            say(f'Слушаю вас! Вы сказали: {msg.data}')
```

---

## Часть 3: Scaffold пакета

### Структура пакета

```
yandex_workshop_robot/
├── yandex_workshop_robot/
│   ├── __init__.py
│   ├── robot_node.py            # FSM + TTS + /voice_cmd
│   └── person_detector_node.py  # HOG detector
├── launch/
│   └── robot_bringup.launch.py
├── package.xml
└── setup.py
```

### Создание через CLI

```bash
cd ~/ros2_ws/src
ros2 pkg create yandex_workshop_robot \
    --build-type ament_python \
    --dependencies rclpy std_msgs sensor_msgs \
                   geometry_msgs nav2_msgs nav_msgs cv_bridge
```

### setup.py — entry_points и launch-файлы

```python
from setuptools import setup
import os
from glob import glob

package_name = 'yandex_workshop_robot'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # Регистрируем launch-файлы
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    entry_points={
        'console_scripts': [
            # имя_команды = пакет.модуль:функция
            'robot_node      = yandex_workshop_robot.robot_node:main',
            'person_detector = yandex_workshop_robot.person_detector_node:main',
        ],
    },
)
```

**Важно:** папку `launch/` нужно создать вручную — `ros2 pkg create` её не создаёт:

```bash
mkdir -p ~/ros2_ws/src/yandex_workshop_robot/launch
touch ~/ros2_ws/src/yandex_workshop_robot/launch/robot_bringup.launch.py
```

### Launch-файл

```python
# launch/robot_bringup.launch.py
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='yandex_workshop_robot',
            executable='robot_node',
            name='robot_node',
            output='screen',
        ),
        Node(
            package='yandex_workshop_robot',
            executable='person_detector',
            name='person_detector',
            output='screen',
        ),
    ])
```

---

## Часть 4: HOG-детектор людей

### Почему HOG, а не YOLO?

```
┌─────────────────────────────────────────────────────────────────┐
│              HOG vs YOLO для хакатона                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  HOG (Histogram of Oriented Gradients):                        │
│  + Работает без GPU (Raspberry Pi 5)                           │
│  + Встроен в OpenCV — никаких дополнительных моделей           │
│  + Стабильный FPS при масштабе × 0.5                           │
│  - Только люди, хуже точность                                  │
│                                                                 │
│  YOLO:                                                         │
│  + Много классов объектов, высокая точность                    │
│  - Требует GPU или долгий инференс на CPU                      │
│  - Нужна модель (~50–200 МБ)                                   │
│                                                                 │
│  На хакатоне Raspberry Pi 5 без GPU → HOG                      │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Оптимизация по скорости

```
┌─────────────────────────────────────────────────────────────────┐
│            Влияние масштаба на скорость HOG                     │
├──────────────────┬──────────────────┬──────────────────────────┤
│  Разрешение      │  HOG, мс/кадр    │  Частота                 │
├──────────────────┼──────────────────┼──────────────────────────┤
│  640 × 480       │  90–120 мс       │  ~10 Гц                  │
│  640 × 480 ×0.5  │  20–30 мс        │  ~40 Гц  ← используем   │
│  1280 × 720      │  300+ мс         │  < 3 Гц  — слишком медл. │
└──────────────────┴──────────────────┴──────────────────────────┘
```

**Масштаб × 0.5 — обязательно!**

### Реализация person_detector_node.py

```python
import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from std_msgs.msg import Bool, Float32

class PersonDetectorNode(Node):
    def __init__(self):
        super().__init__('person_detector')
        self._bridge = CvBridge()

        # HOG + предобученный детектор людей
        self._hog = cv2.HOGDescriptor()
        self._hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

        # Подписка на камеру
        self.create_subscription(
            Image, '/camera_node/image_raw',
            self._image_callback, 1)   # queue=1: всегда свежий кадр

        # Публикация результатов
        self._det_pub    = self.create_publisher(Bool,    '/person_detected',  10)
        self._offset_pub = self.create_publisher(Float32, '/person_offset_x',  10)

    def _image_callback(self, msg: Image) -> None:
        frame = self._bridge.imgmsg_to_cv2(msg, 'bgr8')
        h, w  = frame.shape[:2]

        # Масштаб × 0.5 для скорости
        small  = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
        boxes, _ = self._hog.detectMultiScale(
            small, winStride=(8, 8), padding=(4, 4), scale=1.05)

        detected = len(boxes) > 0
        offset_x = 0.0

        if detected:
            # Центр первого bounding box, нормированный к ширине кадра
            x, y, bw, bh = boxes[0]
            # Масштабируем bbox обратно к оригинальному разрешению
            cx_norm = (x + bw / 2) * 2 / w   # диапазон 0..1
            offset_x = cx_norm - 0.5           # диапазон -0.5..+0.5
            offset_x = float(np.clip(offset_x * 2, -1.0, 1.0))  # -1..+1

        self._det_pub.publish(Bool(data=detected))
        self._offset_pub.publish(Float32(data=offset_x))

def main(args=None):
    rclpy.init(args=args)
    rclpy.spin(PersonDetectorNode())
    rclpy.shutdown()
```

**Публикуемые топики:**

```
/person_detected   std_msgs/Bool     — True/False (> 1 Гц)
/person_offset_x   std_msgs/Float32  — -1.0 (левый край) .. +1.0 (правый)
```

---

## Часть 5: Nav2 ActionClient и OccupancyGrid

### Асинхронная отправка NavigateToPose

```python
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseStamped
import math

class RobotNode(Node):
    def __init__(self):
        ...
        self._nav_client      = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self._nav_goal_handle = None

    def _send_nav_goal(self, x: float, y: float) -> None:
        """Отправить NavigateToPose goal асинхронно."""
        if not self._nav_client.wait_for_server(timeout_sec=1.0):
            self.get_logger().warn('Nav2 action server not available')
            return

        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id        = 'map'
        goal.pose.header.stamp           = self.get_clock().now().to_msg()
        goal.pose.pose.position.x        = x
        goal.pose.pose.position.y        = y
        goal.pose.pose.orientation.w     = 1.0   # смотреть на восток

        future = self._nav_client.send_goal_async(goal)
        future.add_done_callback(self._on_goal_accepted)

    def _on_goal_accepted(self, future):
        self._nav_goal_handle = future.result()
        if not self._nav_goal_handle.accepted:
            self.get_logger().warn('Nav2 goal rejected')
            return
        result_future = self._nav_goal_handle.get_result_async()
        result_future.add_done_callback(self._on_nav_result)

    def _on_nav_result(self, future):
        status = future.result().status
        if status == 4:  # SUCCEEDED
            self.get_logger().info('Goal reached!')
            # Отправить следующую цель
            self._tick_exploring()
        else:
            self.get_logger().warn(f'Goal failed, status={status}')
            self._tick_exploring()   # попробовать новую точку

    def _cancel_current_nav(self) -> None:
        """Отменить текущую Nav2 цель (при переходе в GOING_HOME)."""
        if self._nav_goal_handle is not None:
            self._nav_goal_handle.cancel_goal_async()
            self._nav_goal_handle = None
```

### Случайная свободная клетка из OccupancyGrid

```python
from nav_msgs.msg import OccupancyGrid
import numpy as np, random

class RobotNode(Node):
    def __init__(self):
        ...
        self._map: OccupancyGrid | None = None
        self.create_subscription(OccupancyGrid, '/map',
            lambda m: setattr(self, '_map', m), 1)

    def _pick_random_free_goal(self) -> tuple[float, float] | None:
        """Выбрать случайную свободную клетку карты."""
        if self._map is None:
            return None

        grid = np.array(self._map.data, dtype=np.int8).reshape(
            self._map.info.height, self._map.info.width)
        free_ys, free_xs = np.where(grid == 0)

        if len(free_xs) == 0:
            return None

        idx = random.randint(0, len(free_xs) - 1)
        res = self._map.info.resolution
        ox  = self._map.info.origin.position.x
        oy  = self._map.info.origin.position.y

        x = free_xs[idx] * res + ox
        y = free_ys[idx] * res + oy
        return (x, y)

    def _tick_exploring(self):
        goal = self._pick_random_free_goal()
        if goal:
            self.get_logger().info(f'Exploring: sending goal ({goal[0]:.2f}, {goal[1]:.2f})')
            self._send_nav_goal(*goal)
```

**Формат OccupancyGrid:**

```
┌──────────────────────────────────────────┐
│           OccupancyGrid.data             │
├──────────────────────────────────────────┤
│  -1  = неизвестно (серый)               │
│   0  = свободно   (белый) ← цель        │
│  100 = занято     (чёрный) ← препятствие│
└──────────────────────────────────────────┘
```

---

## Часть 6: Frontier exploration (продвинутое)

### Что такое frontier?

Frontier — клетка карты, которая одновременно:
- **Свободна** (value == 0)
- **Граничит** с неизвестной клеткой (value == -1)

Робот едет к frontier, чтобы исследовать неизвестное пространство. Это называется **frontier-based exploration**.

```
┌──────────────────────────────────────────────────────────┐
│           Карта: ??? = неизвестно                        │
│                                                          │
│  ???  ???  ???  ???  ???  ???  ???  ???                  │
│  ???  ???  ???  ███  ███  ???  ???  ???                  │
│  ???  ???  ███  ___  ___  ___  ???  ???    ← frontiers  │
│  ???  ???  ███  ___  ___  ___  ???  ???                  │
│  ???  ???  ___  ___  ___  ___  ???  ???                  │
│  ???  ???  ???  ███  ███  ???  ???  ???                  │
│                                                          │
│  ___ = свободно, ███ = занято, ??? = неизвестно         │
│  F   = frontier (свободно + сосед неизвестен)           │
└──────────────────────────────────────────────────────────┘
```

### Алгоритм поиска frontier на numpy

```python
from nav_msgs.msg import Odometry
import numpy as np

class RobotNode(Node):
    def __init__(self):
        ...
        self._robot_x = 0.0
        self._robot_y = 0.0
        self.create_subscription(
            Odometry, '/icp/odom', self._odom_callback, 10)

    def _odom_callback(self, msg: Odometry) -> None:
        self._robot_x = msg.pose.pose.position.x
        self._robot_y = msg.pose.pose.position.y

    def _find_nearest_frontier(self) -> tuple[float, float] | None:
        """Ближайший frontier к текущей позиции робота."""
        if self._map is None:
            return None

        grid = np.array(self._map.data, dtype=np.int8).reshape(
            self._map.info.height, self._map.info.width)

        free    = (grid == 0)
        unknown = (grid == -1)

        # Frontier: свободная клетка с хотя бы одним неизвестным соседом
        frontier_mask = np.zeros_like(free)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1),
                       (-1, -1), (-1, 1), (1, -1), (1, 1)]:
            shifted = np.roll(np.roll(unknown, dy, axis=0), dx, axis=1)
            frontier_mask |= (free & shifted)

        fy, fx = np.where(frontier_mask)
        if len(fx) == 0:
            return None   # карта полностью исследована

        # Конвертируем индексы в метры
        res = self._map.info.resolution
        ox  = self._map.info.origin.position.x
        oy  = self._map.info.origin.position.y
        world_x = fx * res + ox
        world_y = fy * res + oy

        # Ближайший frontier к роботу
        dists = (world_x - self._robot_x) ** 2 + (world_y - self._robot_y) ** 2
        best  = int(np.argmin(dists))
        return (float(world_x[best]), float(world_y[best]))
```

**Frontier vs случайные цели:**

```
┌──────────────────────────────────────────────────────────────┐
│          Случайные цели            Frontier                  │
├──────────────────────────────────────────────────────────────┤
│  Может вернуться в уже          Всегда едет к границе       │
│  исследованное место            исследованного               │
│                                                              │
│  Хаотичное движение             Систематическое покрытие    │
│                                                              │
│  Просто реализовать             Требует анализа карты       │
└──────────────────────────────────────────────────────────────┘
```

---

## Часть 7: Симуляция и реальные данные батареи

### Симуляция для тестирования FSM

Чтобы протестировать переходы без реального робота:

```python
class RobotNode(Node):
    def __init__(self):
        ...
        # Симуляция батареи (уменьшается на 1% каждые 10 сек)
        self._battery_level = 1.0
        self._battery_low   = False
        self.create_timer(10.0, self._simulate_battery)

        # Симуляция детекции (человек появляется через 15 сек)
        self.create_timer(15.0, lambda: setattr(self, '_person_detected', True))

    def _simulate_battery(self):
        self._battery_level = max(0.0, self._battery_level - 0.01)
        if self._battery_level < 0.20:
            self._battery_low = True
```

**Ожидаемые логи при тестировании:**

```
[  0s]  State: EXPLORING
[ 15s]  State: GREETING   ← person_detected
[ 18s]  State: EXPLORING  ← greeting done, cooldown started
[~45s]  State: GOING_HOME ← battery < 20% (~150 тиков × 10 сек = 1500 сек,
                              но _simulate_battery убывает быстро с timer 10s)
```

### Реальный топик батареи

На реальном роботе:

```python
from sensor_msgs.msg import BatteryState

class RobotNode(Node):
    def __init__(self):
        ...
        self.create_subscription(
            BatteryState, '/hardware/battery',
            self._battery_callback, 10)

    def _battery_callback(self, msg: BatteryState) -> None:
        self._battery_level = msg.percentage   # 0.0 – 1.0
        self._battery_low   = (self._battery_level < 0.20)
        self.get_logger().debug(
            f'Battery: {self._battery_level * 100:.0f}%')
```

**Проверить наличие топика:**

```bash
ros2 topic echo /hardware/battery --field percentage
```

---

## Часть 8: Полная архитектура `yandex_workshop_robot`

### Граф узлов и топиков

```
┌───────────────────────────────────────────────────────────────────┐
│                    yandex_workshop_robot                          │
├───────────────────────────────────────────────────────────────────┤
│                                                                   │
│   Внешние топики              Узел                Действия        │
│                                                                   │
│  /camera_node/image_raw ──→  person_detector  ──→ /person_detected│
│                                               ──→ /person_offset_x│
│                                                                   │
│  /person_detected       ──→                                       │
│  /person_offset_x       ──→                                       │
│  /voice_cmd             ──→  robot_node       ──→ espeak-ng       │
│  /hardware/battery      ──→  (FSM-диспетчер)  ──→ /navigate_to_pose│
│  /map                   ──→                   ──→ /cmd_vel (turn) │
│  /icp/odom              ──→                                       │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘
```

### Полный robot_node.py (скелет)

```python
#!/usr/bin/env python3
"""
robot_node.py — главный узел пакета yandex_workshop_robot.
Реализует FSM (EXPLORING / GOING_HOME / GREETING) с диспетчером.
"""
import subprocess, time, math, random
import numpy as np

import rclpy
from rclpy.node         import Node
from rclpy.action       import ActionClient
from enum               import Enum, auto

from std_msgs.msg       import String, Bool, Float32
from sensor_msgs.msg    import BatteryState
from geometry_msgs.msg  import Twist, PoseStamped
from nav_msgs.msg       import OccupancyGrid, Odometry
from nav2_msgs.action   import NavigateToPose


# ─── TTS ────────────────────────────────────────────────────────
_speech_proc: subprocess.Popen | None = None

def say(text: str) -> None:
    global _speech_proc
    if _speech_proc and _speech_proc.poll() is None:
        _speech_proc.terminate()
    _speech_proc = subprocess.Popen(
        ['espeak-ng', '-v', 'ru', '-s', '130', text],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def _is_speaking() -> bool:
    return _speech_proc is not None and _speech_proc.poll() is None


# ─── FSM ────────────────────────────────────────────────────────
class State(Enum):
    EXPLORING  = auto()
    GOING_HOME = auto()
    GREETING   = auto()


class RobotNode(Node):
    def __init__(self):
        super().__init__('robot_node')

        # Состояние
        self.state = State.EXPLORING

        # Флаги (только callback'и их меняют)
        self._battery_level   = 1.0
        self._battery_low     = False
        self._person_detected = False
        self._person_offset_x = 0.0
        self._map: OccupancyGrid | None = None
        self._robot_x = 0.0
        self._robot_y = 0.0

        # Cooldown
        self._last_greeting_time    = 0.0
        self._greeting_cooldown_sec = 30.0

        # Приветствие: фазовый автомат внутри GREETING
        self._greeting_phase = 'turn'

        # Nav2
        self._nav_client      = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self._nav_goal_handle = None

        # Подписки
        self.create_subscription(String,       '/voice_cmd',           self._voice_cb,   10)
        self.create_subscription(Bool,         '/person_detected',     self._person_cb,  10)
        self.create_subscription(Float32,      '/person_offset_x',     self._offset_cb,  10)
        self.create_subscription(BatteryState, '/hardware/battery',    self._battery_cb, 10)
        self.create_subscription(OccupancyGrid,'/map',                 self._map_cb,     1)
        self.create_subscription(Odometry,     '/icp/odom',            self._odom_cb,    10)

        # /cmd_vel для поворота во время GREETING
        self._cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)

        # Симуляция (для тестирования без реального робота)
        self.create_timer(10.0,  self._simulate_battery)
        self.create_timer(15.0,  lambda: setattr(self, '_person_detected', True))

        # Диспетчер
        self.create_timer(0.1, self._dispatch)
        self.get_logger().info('RobotNode started')

    # ─── Callback'и (только флаги!) ────────────────────────────
    def _voice_cb(self, msg: String):
        if 'робот' in msg.data.lower():
            say(msg.data)

    def _person_cb(self, msg: Bool):
        self._person_detected = msg.data

    def _offset_cb(self, msg: Float32):
        self._person_offset_x = msg.data

    def _battery_cb(self, msg: BatteryState):
        self._battery_level = msg.percentage
        self._battery_low   = (self._battery_level < 0.20)

    def _map_cb(self, msg: OccupancyGrid):
        self._map = msg

    def _odom_cb(self, msg: Odometry):
        self._robot_x = msg.pose.pose.position.x
        self._robot_y = msg.pose.pose.position.y

    def _simulate_battery(self):
        self._battery_level = max(0.0, self._battery_level - 0.01)
        if self._battery_level < 0.20:
            self._battery_low = True

    # ─── Диспетчер ─────────────────────────────────────────────
    def _dispatch(self):
        if self._battery_low and self.state != State.GOING_HOME:
            self._enter_going_home(); return
        if (self._person_detected and not self._in_cooldown()
                and self.state == State.EXPLORING):
            self._enter_greeting(); return
        if   self.state == State.EXPLORING:  self._tick_exploring()
        elif self.state == State.GOING_HOME: self._tick_going_home()
        elif self.state == State.GREETING:   self._tick_greeting()

    def _in_cooldown(self) -> bool:
        return (time.time() - self._last_greeting_time) < self._greeting_cooldown_sec

    # ─── Переходы ──────────────────────────────────────────────
    def _enter_exploring(self):
        self.state = State.EXPLORING
        self.get_logger().info('State → EXPLORING')

    def _enter_going_home(self):
        self._cancel_current_nav()
        self.state = State.GOING_HOME
        self.get_logger().info('State → GOING_HOME')
        say('Батарея разряжена, еду домой')
        self._send_nav_goal(0.0, 0.0)

    def _enter_greeting(self):
        self._person_detected = False
        self._last_greeting_time = time.time()
        self._greeting_phase = 'turn'
        self.state = State.GREETING
        self.get_logger().info('State → GREETING')

    # ─── Поведение в состояниях ────────────────────────────────
    def _tick_exploring(self):
        if self._nav_goal_handle is None:
            goal = self._pick_random_free_goal()
            if goal:
                self.get_logger().info(f'Exploring: goal ({goal[0]:.2f}, {goal[1]:.2f})')
                self._send_nav_goal(*goal)

    def _tick_going_home(self):
        pass  # Nav2 сам ведёт к (0, 0)

    def _tick_greeting(self):
        if self._greeting_phase == 'turn':
            twist = Twist()
            twist.angular.z = -self._person_offset_x * 0.5
            self._cmd_vel_pub.publish(twist)
            if abs(self._person_offset_x) < 0.1:
                self._greeting_phase = 'say'

        elif self._greeting_phase == 'say':
            say('Привет! Я рад тебя видеть!')
            self._greeting_phase = 'wait'

        elif self._greeting_phase == 'wait':
            if not _is_speaking():
                self._enter_exploring()

    # ─── Nav2 helpers ──────────────────────────────────────────
    def _send_nav_goal(self, x: float, y: float) -> None:
        if not self._nav_client.wait_for_server(timeout_sec=1.0):
            self.get_logger().warn('Nav2 not available')
            return
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id    = 'map'
        goal.pose.header.stamp       = self.get_clock().now().to_msg()
        goal.pose.pose.position.x    = x
        goal.pose.pose.position.y    = y
        goal.pose.pose.orientation.w = 1.0
        future = self._nav_client.send_goal_async(goal)
        future.add_done_callback(self._on_goal_accepted)

    def _on_goal_accepted(self, future):
        self._nav_goal_handle = future.result()
        if not self._nav_goal_handle.accepted:
            self._nav_goal_handle = None
            return
        self._nav_goal_handle.get_result_async().add_done_callback(
            self._on_nav_result)

    def _on_nav_result(self, future):
        self._nav_goal_handle = None
        # Следующий тик _tick_exploring() отправит новую цель

    def _cancel_current_nav(self) -> None:
        if self._nav_goal_handle is not None:
            self._nav_goal_handle.cancel_goal_async()
            self._nav_goal_handle = None

    def _pick_random_free_goal(self) -> tuple[float, float] | None:
        if self._map is None:
            return None
        grid = np.array(self._map.data, dtype=np.int8).reshape(
            self._map.info.height, self._map.info.width)
        ys, xs = np.where(grid == 0)
        if len(xs) == 0:
            return None
        i   = random.randint(0, len(xs) - 1)
        res = self._map.info.resolution
        ox  = self._map.info.origin.position.x
        oy  = self._map.info.origin.position.y
        return (float(xs[i] * res + ox), float(ys[i] * res + oy))


def main(args=None):
    rclpy.init(args=args)
    node = RobotNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()
```

---

## Часть 9: Сборка и проверка

### Пошаговая сборка

```bash
# 1. Перейти в workspace
cd ~/ros2_ws

# 2. Собрать только наш пакет
colcon build --packages-select yandex_workshop_robot

# 3. Source
source install/setup.bash

# 4. Запустить
ros2 launch yandex_workshop_robot robot_bringup.launch.py
```

### Тестирование компонентов

```bash
# Terminal 2: тест голоса
ros2 topic pub --once /voice_cmd std_msgs/msg/String "data: 'привет робот'"
# Должна прозвучать речь

# Terminal 3: проверка FSM логов
# Смотрим на переходы состояний в Terminal 1

# Terminal 4: проверка детектора
ros2 topic echo /person_detected   # должно быть data: false или true
ros2 topic echo /person_offset_x   # должно быть в диапазоне -1..+1

# Terminal 5: проверка Nav2
ros2 action list | grep navigate_to_pose
# Должно быть: /navigate_to_pose

# Батарея (если доступна)
ros2 topic echo /hardware/battery --field percentage
```

### Граф визуализации

```bash
ros2 run rqt_graph rqt_graph
# Должно показать:
# camera_node → person_detector → robot_node → /navigate_to_pose
```

---

## Итоги: план хакатона

### Роли в команде (3–4 человека)

```
┌─────────────────────────────────────────────────────────────────┐
│                   РОЛИ НА ХАКАТОНЕ                              │
├──────────────────┬──────────────────────────────────────────────┤
│  Navigation lead │ SLAM, Nav2, frontier, pick_random_free_goal  │
│  Vision lead     │ Камера, HOG/YOLO, person_detector_node.py   │
│  Integration lead│ FSM, launch-файлы, git merge                │
│  Speech/UX lead  │ espeak-ng, /voice_cmd, tick_greeting        │
└──────────────────┴──────────────────────────────────────────────┘
```

### MVP vs продвинутое

```
MVP (4 задания — ОБЯЗАТЕЛЬНО):
├── Задание 1: пакет собирается, /voice_cmd → речь
├── Задание 2: FSM с 3 состояниями + cooldown
├── Задание 3: person_detector_node.py работает
└── Задание 4: Nav2 goal отправляется

Продвинутое (если остаётся время):
├── Задание 5: frontier exploration
├── Бонус:     реальный battery subscriber
└── Бонус:     поворот к человеку по /person_offset_x
```

### Расписание дня хакатона

```
Час 1  — Scaffold + сборка (все вместе)
Час 2  — Параллельная разработка по ролям
Час 3  — Интеграция + первый запуск на реальном роботе
Час 4  — Отладка + финальная демонстрация
```

---

## Связь с другими занятиями

**Сегодняшний урок опирается на:**

| Занятие | Концепция | Где используется |
|---------|-----------|-----------------|
| 3–4 | Узлы, топики, таймеры | Всюду |
| 10–12 | Nav2, OccupancyGrid, ActionClient | `_send_nav_goal`, `_pick_random_free_goal` |
| 14–16 | OpenCV, cv_bridge, HOG | `person_detector_node.py` |
| 17 | NavigateToPose + обработка result | `_on_goal_accepted`, `_on_nav_result` |
| 18 | espeak-ng, /voice_cmd | `say()`, `_voice_cb` |

**После:**

```
Занятие 19: сборка инструментов в систему   ← СЕГОДНЯ
    ↓
Хакатон 16–17 мая: реальный робот
```

---

## Предыдущее занятие

**Занятие 18:** Распознавание и синтез речи, Yandex SpeechKit, streaming ASR, NLP-парсинг команд, espeak-ng для TTS.

## Следующее

**Хакатон 16–17 мая:** Полностью автономный робот-исследователь. Команды (3–4 человека) создают пакет `yandex_workshop_robot` для робота на базе ROS 2 Jazzy + Raspberry Pi 5 + LiDAR + RGB-камера.
