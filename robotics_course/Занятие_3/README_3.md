# План занятия 3: Архитектура ROS 2

## Цели занятия

### Обучающие:
- Понять концепцию узлов, топиков и сообщений в ROS 2
- Научиться создавать Publisher и Subscriber
- Освоить основные команды ros2 cli
- Визуализировать систему в rqt_graph и Foxglove Studio

### Развивающие:
- Развить понимание распределенных систем
- Сформировать навыки отладки взаимодействия узлов
- Освоить инструменты мониторинга ROS 2

### Воспитательные:
- Развить системное мышление
- Укрепить навыки самостоятельной работы с документацией
- Сформировать культуру тестирования и отладки

---

## Структура занятия (90 минут)

### 1. Проверка домашнего задания и повторение

#### 1.1 Быстрый опрос
- Кто выполнил все задания?
- Какие были трудности?
- У всех работают оба узла?

#### 1.2 Демонстрация лучших решений
- 1-2 студента показывают свои узлы
- Обсуждение разных подходов

#### 1.3 Проверка понимания прошлого занятия
**Вопросы:**
- Что такое ROS 2 пакет?
- Зачем нужен colcon build?
- Что делает `source install/setup.bash`?
- Что такое Node (узел)?

---

### 2. Концепция распределенной системы в ROS 2 

#### 2.1 Введение в архитектуру

**Аналогия с городом:**
```
Робот = Город
Узлы = Здания (больница, полиция, школа)
Топики = Дороги между зданиями
Сообщения = Машины, перевозящие информацию
```

**Почему распределенная система?**
- Модульность: каждый узел - одна задача
- Независимость: узлы можно включать/выключать
- Масштабируемость: легко добавить новые узлы
- Переиспользование: один узел можно использовать в разных роботах
- Отладка: легко тестировать каждый узел отдельно

#### 2.2 Основные компоненты

**Node (Узел):**
```python
# Пример из прошлого занятия
class MyFirstNode(Node):
    def __init__(self):
        super().__init__('my_first_node')  # имя узла
```

- Программа, выполняющая одну задачу
- Может публиковать и подписываться на топики
- Может предоставлять/вызывать сервисы
- Может выполнять Actions

**Topic (Топик):**
- Канал для передачи данных
- Однонаправленный (Publisher → Subscriber)
- Много-ко-многим (N publishers, M subscribers)
- Асинхронный (не ждет ответа)

**Message (Сообщение):**
- Структура данных в топике
- Определяет формат передаваемой информации
- Типизированное (строгая структура)

**Примеры топиков:**
```bash
/cmd_vel          - команды скорости для робота
/scan             - данные лидара
/image_raw        - изображения с камеры
/odom             - одометрия (позиция робота)
/battery_state    - состояние батареи
```

#### 2.3 Граф коммуникации

**Простой пример:**
```
[Camera Node] --/image_raw--> [Object Detector Node] --/detections--> [Robot Controller]
```

**Наш робот (схема на доске):**
```
                    /cmd_vel
[Joystick Node] -----------------> [Motor Controller]
                                          |
                                          v
                                     [Моторы]

[LiDAR Node] ----/scan----> [SLAM Node] ----/map----> [Visualizer]
                                  |
                                  v
                            [Navigation Node]
```

---

### 3. Publisher - создание издателя 

#### 3.1 Концепция Publisher

**Что делает Publisher:**
- Создает топик
- Публикует в него сообщения
- Работает независимо от Subscriber'ов

**Когда использовать:**
- Датчики (камера публикует изображения)
- Телеметрия (публикация состояния робота)
- Команды (публикация управляющих сигналов)

#### 3.2 Создание Publisher узла

**Открываем VS Code, создаем новый файл:**

```bash
cd ~/ros2_ws/src/my_robot_controller/my_robot_controller
touch robot_news_station.py
```

**Содержимое robot_news_station.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String  # Импортируем тип сообщения


class RobotNewsStation(Node):
    """
    Узел-издатель, который публикует новости робота.
    """
    
    def __init__(self):
        super().__init__('robot_news_station')
        
        # Создаем Publisher
        # Аргументы: тип_сообщения, имя_топика, размер_очереди
        self.publisher_ = self.create_publisher(
            String,           # тип сообщения
            'robot_news',     # имя топика
            10                # размер очереди (QoS)
        )
        
        # Таймер для публикации каждую 0.5 секунды
        self.timer = self.create_timer(0.5, self.publish_news)
        
        # Счетчик сообщений
        self.counter = 0
        
        self.get_logger().info('Robot News Station has been started')
    
    def publish_news(self):
        """
        Функция, вызываемая таймером для публикации новостей.
        """
        # Создаем сообщение
        msg = String()
        msg.data = f'Breaking news! Robot update #{self.counter}'
        
        # Публикуем
        self.publisher_.publish(msg)
        
        # Логируем
        self.get_logger().info(f'Publishing: "{msg.data}"')
        
        self.counter += 1


def main(args=None):
    rclpy.init(args=args)
    node = RobotNewsStation()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 3.3 Построчное объяснение

**Импорт сообщения:**
```python
from std_msgs.msg import String
```
- `std_msgs` - пакет стандартных сообщений
- `String` - тип сообщения (строка)
- Другие типы: `Int32`, `Float64`, `Bool`

**Создание Publisher:**
```python
self.publisher_ = self.create_publisher(String, 'robot_news', 10)
```
- `String` - тип сообщений в топике
- `'robot_news'` - имя топика (будет `/robot_news`)
- `10` - размер очереди (QoS - Quality of Service)

**QoS (Quality of Service):**
- Размер очереди: сколько сообщений хранить, если Subscriber медленный
- `10` - хорошее значение по умолчанию
- Больше → надежнее, но больше памяти

**Создание и публикация сообщения:**
```python
msg = String()
msg.data = 'Hello'
self.publisher_.publish(msg)
```

#### 3.4 Регистрация в setup.py

**Редактируем setup.py:**
```python
entry_points={
    'console_scripts': [
        'my_first_node = my_robot_controller.my_first_node:main',
        'my_second_node = my_robot_controller.my_second_node:main',
        'robot_news_station = my_robot_controller.robot_news_station:main',
    ],
},
```

#### 3.5 Сборка и запуск

```bash
# Переходим в workspace
cd ~/ros2_ws

# Собираем (с symlink для удобства)
colcon build --packages-select my_robot_controller --symlink-install

# Source
source install/setup.bash

# Запускаем
ros2 run my_robot_controller robot_news_station
```

**Ожидаемый вывод:**
```
[INFO] [robot_news_station]: Robot News Station has been started
[INFO] [robot_news_station]: Publishing: "Breaking news! Robot update #0"
[INFO] [robot_news_station]: Publishing: "Breaking news! Robot update #1"
[INFO] [robot_news_station]: Publishing: "Breaking news! Robot update #2"
...
```

---

### 4. Исследование топиков через CLI 

#### 4.1 Основные команды ros2 topic

**Открываем второй терминал:**

```bash
# Список всех топиков
ros2 topic list

# Должен показать:
# /parameter_events
# /robot_news
# /rosout

# Подробная информация о топике
ros2 topic info /robot_news

# Вывод:
# Type: std_msgs/msg/String
# Publisher count: 1
# Subscription count: 0

# Просмотр сообщений в реальном времени
ros2 topic echo /robot_news

# Будет выводить:
# data: 'Breaking news! Robot update #5'
# ---
# data: 'Breaking news! Robot update #6'
# ---

# Частота публикации
ros2 topic hz /robot_news

# Примерный вывод:
# average rate: 2.000
#   min: 0.500s max: 0.500s std dev: 0.00001s window: 10

# Информация о типе сообщения
ros2 interface show std_msgs/msg/String

# Покажет структуру:
# string data

# Публикация из командной строки
ros2 topic pub /robot_news std_msgs/msg/String "{data: 'Hello from terminal'}"
```

#### 4.2 Практическое задание

**Задание классу:**
1. Запустите `robot_news_station`
2. Откройте второй терминал
3. Выполните все команды выше
4. Попробуйте опубликовать свое сообщение

**Вопросы для проверки понимания:**
- Сколько Publisher'ов у топика `/robot_news`?
- Какой тип сообщения использует этот топик?
- С какой частотой публикуются сообщения?

---

### 5. Subscriber - создание подписчика 

#### 5.1 Концепция Subscriber

**Что делает Subscriber:**
- Подписывается на топик
- Получает сообщения из топика
- Вызывает callback функцию при получении

**Когда использовать:**
- Обработка данных с датчиков
- Реакция на команды
- Мониторинг состояния системы

#### 5.2 Создание Subscriber узла

```bash
cd ~/ros2_ws/src/my_robot_controller/my_robot_controller
touch smartphone.py
```

**Содержимое smartphone.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class Smartphone(Node):
    """
    Узел-подписчик, который получает новости робота.
    """
    
    def __init__(self):
        super().__init__('smartphone')
        
        # Создаем Subscriber
        # Аргументы: тип_сообщения, имя_топика, callback_функция, размер_очереди
        self.subscriber_ = self.create_subscription(
            String,                # тип сообщения
            'robot_news',          # имя топика
            self.callback_receive_news,  # callback функция
            10                     # размер очереди (QoS)
        )
        
        self.get_logger().info('Smartphone has been started')
    
    def callback_receive_news(self, msg):
        """
        Эта функция вызывается каждый раз при получении сообщения.
        """
        self.get_logger().info(f'Received news: "{msg.data}"')


def main(args=None):
    rclpy.init(args=args)
    node = Smartphone()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 5.3 Построчное объяснение

**Создание Subscriber:**
```python
self.subscriber_ = self.create_subscription(
    String,
    'robot_news',
    self.callback_receive_news,
    10
)
```

- `String` - тип сообщения (должен совпадать с Publisher'ом)
- `'robot_news'` - имя топика
- `self.callback_receive_news` - функция, вызываемая при получении
- `10` - размер очереди

**Callback функция:**
```python
def callback_receive_news(self, msg):
    self.get_logger().info(f'Received news: "{msg.data}"')
```

- Вызывается автоматически при получении сообщения
- `msg` - полученное сообщение (тип `String`)
- `msg.data` - содержимое сообщения

**Важно:** Callback должен быть быстрым, не блокировать выполнение!

#### 5.4 Регистрация и сборка

**setup.py:**
```python
entry_points={
    'console_scripts': [
        'my_first_node = my_robot_controller.my_first_node:main',
        'my_second_node = my_robot_controller.my_second_node:main',
        'robot_news_station = my_robot_controller.robot_news_station:main',
        'smartphone = my_robot_controller.smartphone:main',
    ],
},
```

```bash
cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash
```

#### 5.5 Запуск обоих узлов

**Терминал 1:**
```bash
ros2 run my_robot_controller robot_news_station
```

**Терминал 2:**
```bash
ros2 run my_robot_controller smartphone
```

**Ожидаемый результат:**

Терминал 1 (Publisher):
```
[INFO] [robot_news_station]: Publishing: "Breaking news! Robot update #10"
[INFO] [robot_news_station]: Publishing: "Breaking news! Robot update #11"
```

Терминал 2 (Subscriber):
```
[INFO] [smartphone]: Smartphone has been started
[INFO] [smartphone]: Received news: "Breaking news! Robot update #10"
[INFO] [smartphone]: Received news: "Breaking news! Robot update #11"
```

**Магия!** Два независимых узла общаются через топик!

---

### 6. Визуализация графа узлов 
#### 6.1 rqt_graph

**В третьем терминале:**

```bash
# Запускаем rqt_graph
ros2 run rqt_graph rqt_graph
```

**Что вы увидите:**
- Круги = узлы
- Прямоугольники = топики
- Стрелки = направление передачи данных

```
[ robot_news_station ] ---> [ /robot_news ] ---> [ smartphone ]
```

**Кнопки управления:**
- "Refresh" - обновить граф
- "Hide" - скрыть системные топики
- "Group" - группировать узлы по namespace

**Практика:**
- Запустите второй smartphone: `ros2 run my_robot_controller smartphone --ros-args -r __node:=smartphone2`
- Обновите граф
- Теперь два подписчика на один топик!

#### 6.2 ros2 node info

```bash
# Информация об узле
ros2 node info /robot_news_station

# Вывод:
# /robot_news_station
#   Subscribers:
#   Publishers:
#     /robot_news: std_msgs/msg/String
#   Service Servers:
#     ...
#   Service Clients:
#     ...
#   Action Servers:
#   Action Clients:

ros2 node info /smartphone

# Вывод:
# /smartphone
#   Subscribers:
#     /robot_news: std_msgs/msg/String
#   Publishers:
#   ...
```

---

### 7. Практическое задание: Traffic Light System 

#### 7.1 Задание

**Создайте систему "Светофор":**

1. **Узел `traffic_light` (Publisher):**
   - Публикует текущий цвет светофора
   - Топик: `/traffic_light`
   - Тип: `std_msgs/msg/String`
   - Меняет цвет каждые 3 секунды: "RED" → "YELLOW" → "GREEN" → "RED" ...

2. **Узел `car` (Subscriber):**
   - Подписывается на `/traffic_light`
   - Реагирует на цвет:
     - RED: "Stopping..."
     - YELLOW: "Slowing down..."
     - GREEN: "Driving..."

#### 7.2 Подсказки

**traffic_light.py структура:**
```python
class TrafficLight(Node):
    def __init__(self):
        # Publisher
        # Timer (3 секунды)
        # Список цветов: ['RED', 'YELLOW', 'GREEN']
        # Текущий индекс
    
    def change_light(self):
        # Переключить на следующий цвет
        # Опубликовать
```

**car.py структура:**
```python
class Car(Node):
    def __init__(self):
        # Subscriber
    
    def callback_light(self, msg):
        if msg.data == 'RED':
            # ...
        elif msg.data == 'YELLOW':
            # ...
        elif msg.data == 'GREEN':
            # ...
```

**Работа в командах:**
- 10 минут на разработку
- Один компьютер на команду
- Проверка через rqt_graph

---

## Домашнее задание

### Задание 1: Улучшение Traffic Light (обязательно)

1. Добавьте в узел `traffic_light`:
   - Время для каждого цвета (RED: 5 сек, YELLOW: 2 сек, GREEN: 6 сек)
   - Логирование каждого переключения

2. Добавьте второй узел `pedestrian` (Subscriber):
   - Подписывается на `/traffic_light`
   - RED/YELLOW: "Can cross safely"
   - GREEN: "Wait for green light"

### Задание 2: Counter System (обязательно)

Создайте систему подсчета:

1. **Узел `number_publisher`:**
   - Публикует числа от 0 до бесконечности
   - Топик: `/number`
   - Тип: `std_msgs/msg/Int64`
   - Частота: 1 сообщение в секунду

2. **Узел `number_counter`:**
   - Подписывается на `/number`
   - Подсчитывает сумму всех полученных чисел
   - Каждые 5 чисел выводит текущую сумму

**Пример вывода counter:**
```
Received: 0, Total sum: 0
Received: 1, Total sum: 1
Received: 2, Total sum: 3
Received: 3, Total sum: 6
Received: 4, Total sum: 10
--- Sum after 5 numbers: 10 ---
```

### Задание 3: Robot Battery Monitor (дополнительно)

1. **Узел `battery_simulator`:**
   - Публикует уровень батареи (100% → 0%)
   - Топик: `/battery_level`
   - Тип: `std_msgs/msg/Float32`
   - Разряжается на 1% каждую секунду

2. **Узел `battery_monitor`:**
   - Подписывается на `/battery_level`
   - Выводит предупреждения:
     - < 50%: "Battery getting low"
     - < 20%: "Battery critical!"
     - < 10%: "SHUTDOWN IMMINENT!"

### Задание 4: Исследование существующих топиков (обязательно)

Запустите turtlesim:
```bash
ros2 run turtlesim turtlesim_node
ros2 run turtlesim turtle_teleop_key
```

Исследуйте систему:
1. Список всех топиков
2. Типы сообщений для каждого топика
3. Частоту публикации `/turtle1/pose`
4. Структуру сообщения `geometry_msgs/msg/Twist`
5. Запустите rqt_graph и сделайте скриншот


### Задание 5: Custom Message Type (дополнительно, для продвинутых)

Создайте свой тип сообщения:

1. В пакете создайте директорию `msg/`
2. Создайте файл `RobotStatus.msg`:
```
string robot_name
float32 battery_level
bool is_moving
int32 error_code
```

3. Настройте package.xml и CMakeLists.txt (см. документацию)
4. Создайте Publisher и Subscriber для этого типа

**Подсказка:** https://docs.ros.org/en/humble/Tutorials/Beginner-Client-Libraries/Custom-ROS2-Interfaces.html

### Задание 6: Git и документация (обязательно)

1. Закоммитьте все новые узлы
2. Создайте файл README.md в корне пакета:
   - Описание всех узлов
   - Список топиков
   - Инструкции по запуску
3. Запушьте в GitLab

### Задание 7: Подготовка к следующему занятию

**Изучить:**
1. **Custom messages:**
   - https://docs.ros.org/en/humble/Tutorials/Beginner-Client-Libraries/Custom-ROS2-Interfaces.html

2. **Services:**
   - https://docs.ros.org/en/humble/Tutorials/Beginner-CLI-Tools/Understanding-ROS2-Services/Understanding-ROS2-Services.html

3. **Parameters:**
   - https://docs.ros.org/en/humble/Tutorials/Beginner-CLI-Tools/Understanding-ROS2-Parameters/Understanding-ROS2-Parameters.html

**Вопросы для самопроверки:**
- В чем разница между Topic и Service?
- Когда использовать Topic, а когда Service?
- Что такое параметры узла?
- Как создать свой тип сообщения?

---

## Справочные материалы

### Полезные команды ros2 topic

```bash
# Основные команды
ros2 topic list                                    # Список топиков
ros2 topic info <topic>                           # Информация о топике
ros2 topic echo <topic>                           # Просмотр сообщений
ros2 topic hz <topic>                             # Частота публикации
ros2 topic bw <topic>                             # Пропускная способность

# Публикация
ros2 topic pub <topic> <msg_type> '<data>'        # Опубликовать один раз
ros2 topic pub -r 10 <topic> <msg_type> '<data>'  # Публиковать с частотой 10 Hz

# Типы сообщений
ros2 interface list                                # Все типы
ros2 interface show <type>                        # Структура типа
ros2 interface package <package>                  # Типы из пакета
```

### Стандартные типы сообщений (std_msgs)

```python
# Примитивные типы
from std_msgs.msg import String, Int32, Float64, Bool

# Массивы
from std_msgs.msg import Int32MultiArray, Float64MultiArray

# Использование
msg = String()
msg.data = "Hello"

msg2 = Int32()
msg2.data = 42

msg3 = Float64()
msg3.data = 3.14

msg4 = Bool()
msg4.data = True
```

### Структура Publisher/Subscriber

**Publisher шаблон:**
```python
class MyPublisher(Node):
    def __init__(self):
        super().__init__('my_publisher')
        self.publisher_ = self.create_publisher(MsgType, 'topic_name', 10)
        self.timer = self.create_timer(period, self.timer_callback)
    
    def timer_callback(self):
        msg = MsgType()
        # заполнить msg
        self.publisher_.publish(msg)
```

**Subscriber шаблон:**
```python
class MySubscriber(Node):
    def __init__(self):
        super().__init__('my_subscriber')
        self.subscriber_ = self.create_subscription(
            MsgType, 'topic_name', self.callback, 10)
    
    def callback(self, msg):
        # обработать msg
        pass
```

### QoS (Quality of Service)

```python
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

# Надежная доставка (по умолчанию)
qos_profile = QoSProfile(
    reliability=ReliabilityPolicy.RELIABLE,  # гарантированная доставка
    history=HistoryPolicy.KEEP_LAST,         # хранить последние N
    depth=10                                 # размер очереди
)

# Быстрая доставка (для датчиков)
qos_profile = QoSProfile(
    reliability=ReliabilityPolicy.BEST_EFFORT,  # лучшее усилие
    history=HistoryPolicy.KEEP_LAST,
    depth=1                                     # только последнее значение
)

# Использование
self.publisher_ = self.create_publisher(
    String, 'topic', qos_profile=qos_profile)
```

---

## Материалы для занятия

### Оборудование
- Ноутбуки с запущенным Docker контейнером
- Проектор для демонстрации rqt_graph
- Доступ к интернету

### Подготовка преподавателя
- Заранее протестировать все примеры кода
- Подготовить визуальные схемы для объяснения
- Приготовить шаблоны кода для слабых студентов

---

## Заметки для преподавателя

### Типичные проблемы и решения

**1. Subscriber не получает сообщения**

Проверить:
```bash
# Оба узла запущены?
ros2 node list

# Топик существует?
ros2 topic list

# Есть Publisher?
ros2 topic info /robot_news

# Тип сообщения совпадает?
ros2 topic info /robot_news
ros2 interface show std_msgs/msg/String
```

Решение:
- Проверить имя топика (опечатки)
- Проверить тип сообщения
- Сделать source после сборки

**2. Узел не появляется в ros2 node list**

Причины:
- Не сделали `source install/setup.bash`
- Ошибка в setup.py (entry_points)
- Ошибка в коде узла (не запустился)

**3. rqt_graph показывает пустой граф**

Решение:
- Нажать "Refresh"
- Убрать галочку "Hide..."
- Проверить, что узлы запущены

**4. Callback не вызывается**

Причины:
- Забыли `rclpy.spin(node)`
- Ошибка в callback (исключение)
- Неправильное имя callback функции

### Управление временем

**Если опережаем график:**
- Показать Foxglove Studio (следующая тема)
- Дать более сложное практическое задание
- Начать тему Services
- Показать launch файлы для запуска нескольких узлов

**Если отстаем:**
- Сократить объяснение QoS (дать как справочный материал)
- Упростить практическое задание (только traffic light, без car)
- Домашнее задание: самостоятельно изучить rqt инструменты

### Дифференциация по уровням

**Сильные студенты:**
- Задание с custom message type
- Создать систему из 3+ узлов
- Изучить QoS политики
- Начать работу с геометрическими типами (geometry_msgs)

**Слабые студенты:**
- Дать готовые шаблоны
- Работать в паре с сильным
- Только базовые задания (1-2)
- Больше времени на объяснение

### Критерии успеха занятия

**Минимальные критерии (должны выполнить все):**
- [ ] Запустили Publisher и Subscriber
- [ ] Увидели общение через топик
- [ ] Открыли rqt_graph
- [ ] Выполнили базовые команды ros2 topic

**Целевые критерии (80%+ студентов):**
- [ ] Создали свои Publisher и Subscriber
- [ ] Выполнили практическое задание traffic light
- [ ] Понимают граф коммуникации
- [ ] Могут объяснить разницу между Publisher и Subscriber

**Продвинутые критерии (20%+ студентов):**
- [ ] Создали систему из 3+ узлов
- [ ] Понимают QoS
- [ ] Начали работу с custom messages

### Интерактивные элементы

**Вопросы для вовлечения:**
1. "Приведите примеры Publisher'ов и Subscriber'ов в реальной жизни"
2. "Что произойдет, если Publisher остановится?"
3. "Может ли один узел быть и Publisher, и Subscriber?"
4. "Зачем нужна очередь сообщений?"

**Живая демонстрация:**
- Запустить turtlesim
- Показать топики в реальном времени
- Управлять черепашкой через ros2 topic pub
- Студенты по очереди дают команды

---

## Контрольные вопросы для проверки понимания

### Базовый уровень
1. Что такое топик в ROS 2?
2. В чем разница между Publisher и Subscriber?
3. Что такое callback функция?
4. Зачем нужна команда `ros2 topic echo`?

### Средний уровень
1. Может ли один топик иметь несколько Publisher'ов?
2. Что произойдет, если Subscriber подключится после того, как Publisher отправил сообщения?
3. Зачем в Publisher и Subscriber нужен параметр queue_size?
4. Как узнать тип сообщения для топика?

### Продвинутый уровень
1. Объясните концепцию QoS в ROS 2
2. В каких случаях использовать RELIABLE, а в каких BEST_EFFORT?
3. Как создать свой тип сообщения?
4. Чем отличается Topic от Service? (подготовка к следующему занятию)

---

## Связь с реальным роботом

**Покажите студентам, где эти концепции используются на нашем роботе:**

1. **Camera Node (Publisher):**
   - Публикует изображения в `/image_raw`
   - Тип: `sensor_msgs/msg/Image`
   - Частота: 30 Hz

2. **Motor Controller (Subscriber):**
   - Подписывается на `/cmd_vel`
   - Тип: `geometry_msgs/msg/Twist`
   - Управляет моторами робота

3. **LiDAR Node (Publisher):**
   - Публикует данные сканирования в `/scan`
   - Тип: `sensor_msgs/msg/LaserScan`
   - Частота: 10 Hz

4. **Navigation Node (Subscriber + Publisher):**
   - Подписывается на `/scan` (входные данные)
   - Публикует в `/cmd_vel` (команды движения)

**Схема на доске:**
```
[Camera] --/image_raw--> [Object Detector] --/detections--> [Decision Maker]
                                                                    |
                                                                    v
[LiDAR] --/scan--> [SLAM] --/map--> [Navigation] --/cmd_vel--> [Motors]
```

---

## Мотивационные элементы

**В начале занятия:**
"Сегодня вы научитесь создавать узлы, которые общаются друг с другом. Это фундамент ЛЮБОГО робота. В конце курса ваш робот будет иметь 10-15 узлов, работающих вместе!"

**В середине:**
"Посмотрите на rqt_graph - это карта 'мозга' вашего робота. С каждым занятием она будет становиться сложнее и интереснее!"

**В конце:**
"Вы только что создали распределенную систему! Такие системы используются в беспилотных автомобилях, дронах, промышленных роботах. Это реальные навыки!"

---
