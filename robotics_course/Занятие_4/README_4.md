# План занятия 4: Практика - Виртуальный робот и система мониторинга

## Цели занятия

### Обучающие:
- Закрепить навыки создания Publisher и Subscriber на практике
- Научиться создавать систему из нескольких взаимодействующих узлов
- Понять архитектуру симуляции робототехнических систем
- Познакомиться с launch-файлами для запуска нескольких узлов

### Развивающие:
- Развить навыки проектирования распределенных систем
- Сформировать понимание взаимосвязей между компонентами
- Научиться отлаживать систему из нескольких узлов
- Развить навыки работы с реальными робототехническими задачами

### Воспитательные:
- Укрепить системное мышление
- Развить навыки самостоятельной работы
- Сформировать культуру тестирования комплексных систем

---

## Концепция занятия

**Главная идея:** Создать виртуальную симуляцию робота с несколькими подсистемами, которые общаются через топики. Это подготовит студентов к работе с реальным роботом, где каждый компонент - отдельный узел.

**Что будем создавать:**
```
Виртуальный робот:
├── Батарея (разряжается со временем)
├── Моторы (потребляют энергию при движении)
├── Датчики (мониторинг состояния)
└── Система управления (принимает решения)
```

---

## Структура занятия (90 минут)

### 1. Проверка домашнего задания и повторение (10 мин)

#### 1.1 Быстрый опрос
- Кто выполнил Traffic Light?
- Кто сделал Counter System?
- Какие были трудности?

#### 1.2 Демонстрация лучших решений
- 1-2 команды показывают свой Traffic Light
- Обсуждение разных подходов

#### 1.3 Ключевые вопросы для повторения
- Как создать Publisher?
- Как создать Subscriber?
- Что такое callback?
- Как узнать, какие топики есть в системе?

---

### 2. Введение в практическую задачу (10 мин)

#### 2.1 Мотивация

**Проблема:** Перед тем как работать с реальным роботом, нужно научиться создавать виртуальные симуляции.

**Зачем нужна симуляция:**
- Тестирование без риска повредить робота
- Разработка дома (робот остается в классе)
- Отладка логики до загрузки на робота
- Возможность экспериментировать

#### 2.2 Архитектура виртуального робота

**Схема на доске:**
```
[Battery Simulator]
      ↓ /battery_level
[Motor Controller] → /cmd_vel → [Motor Simulator]
      ↓                              ↓
[System Monitor] ← ← ← ← ← ← ← /motor_state
      ↓
  [Decisions]
```

**Топики, которые мы создадим:**
- `/battery_level` - уровень батареи (Float32)
- `/cmd_vel` - команды скорости (Twist)
- `/motor_state` - состояние моторов (Bool, включены/выключены)
- `/system_status` - общее состояние системы (String)

---

### 3. Часть 1: Виртуальная батарея (20 мин)

#### 3.1 Требования к батарее

**Что должна делать батарея:**
- Начинать с 100% заряда
- Разряжаться со временем (1% каждые 2 секунды в режиме ожидания)
- Разряжаться быстрее при движении (5% каждые 2 секунды)
- Публиковать текущий уровень в `/battery_level`
- Останавливаться при достижении 0%

#### 3.2 Создание узла battery_node.py

```bash
cd ~/ros2_ws/src/my_robot_controller/my_robot_controller
touch battery_node.py
chmod +x battery_node.py
```

**Код battery_node.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, Bool


class BatteryNode(Node):
    """
    Симулятор батареи робота.
    Разряжается со временем, быстрее при движении.
    """
    
    def __init__(self):
        super().__init__('battery_node')
        
        # Начальные параметры
        self.battery_level = 100.0  # процент заряда
        self.is_robot_moving = False
        
        # Publisher для уровня батареи
        self.battery_publisher = self.create_publisher(
            Float32,
            '/battery_level',
            10
        )
        
        # Subscriber для состояния моторов
        self.motor_subscriber = self.create_subscription(
            Bool,
            '/motor_state',
            self.motor_state_callback,
            10
        )
        
        # Таймер для разрядки батареи (каждые 2 секунды)
        self.timer = self.create_timer(2.0, self.update_battery)
        
        self.get_logger().info('Battery Node started - Initial charge: 100%')
    
    def motor_state_callback(self, msg):
        """
        Получаем информацию о состоянии моторов.
        """
        self.is_robot_moving = msg.data
        state = "MOVING" if self.is_robot_moving else "IDLE"
        self.get_logger().info(f'Motor state changed: {state}')
    
    def update_battery(self):
        """
        Обновление уровня батареи.
        """
        if self.battery_level <= 0.0:
            self.battery_level = 0.0
            self.get_logger().error('Battery depleted! Robot shutdown.')
            return
        
        # Разрядка зависит от состояния
        if self.is_robot_moving:
            discharge_rate = 5.0  # 5% при движении
            self.get_logger().warn(f'Battery draining fast (moving): {self.battery_level:.1f}%')
        else:
            discharge_rate = 1.0  # 1% в покое
        
        self.battery_level -= discharge_rate
        
        # Публикуем текущий уровень
        msg = Float32()
        msg.data = max(0.0, self.battery_level)
        self.battery_publisher.publish(msg)
        
        # Предупреждения о низком заряде
        if self.battery_level < 20.0 and self.battery_level > 0:
            self.get_logger().warn(f'Low battery: {self.battery_level:.1f}%')
        elif self.battery_level > 0:
            self.get_logger().info(f'Battery level: {self.battery_level:.1f}%')


def main(args=None):
    rclpy.init(args=args)
    node = BatteryNode()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 3.3 Объяснение ключевых моментов

**Узел как Publisher и Subscriber одновременно:**
```python
# Публикует уровень батареи
self.battery_publisher = self.create_publisher(...)

# Подписывается на состояние моторов
self.motor_subscriber = self.create_subscription(...)
```

**Логика разрядки:**
- В покое: -1% каждые 2 секунды
- При движении: -5% каждые 2 секунды
- Проверка на 0% (робот выключается)

**Уровни логирования:**
```python
self.get_logger().info()   # Обычная информация
self.get_logger().warn()   # Предупреждение
self.get_logger().error()  # Ошибка
```

---

### 4. Часть 2: Симулятор моторов (20 мин)

#### 4.1 Требования к симулятору моторов

**Что должны делать моторы:**
- Получать команды из `/cmd_vel`
- Публиковать состояние (включены/выключены) в `/motor_state`
- Не работать при низком заряде батареи
- Показывать текущую скорость

#### 4.2 Создание узла motor_simulator.py

```bash
touch motor_simulator.py
chmod +x motor_simulator.py
```

**Код motor_simulator.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32, Bool


class MotorSimulator(Node):
    """
    Симулятор моторов робота.
    Получает команды движения и публикует состояние.
    """
    
    def __init__(self):
        super().__init__('motor_simulator')
        
        # Текущее состояние
        self.current_speed = 0.0
        self.current_angular = 0.0
        self.battery_level = 100.0
        self.is_moving = False
        
        # Subscriber для команд движения
        self.cmd_subscriber = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            10
        )
        
        # Subscriber для уровня батареи
        self.battery_subscriber = self.create_subscription(
            Float32,
            '/battery_level',
            self.battery_callback,
            10
        )
        
        # Publisher для состояния моторов
        self.state_publisher = self.create_publisher(
            Bool,
            '/motor_state',
            10
        )
        
        # Таймер для публикации состояния
        self.timer = self.create_timer(0.5, self.publish_state)
        
        self.get_logger().info('Motor Simulator started')
    
    def battery_callback(self, msg):
        """
        Получаем уровень батареи.
        """
        self.battery_level = msg.data
    
    def cmd_vel_callback(self, msg):
        """
        Получаем команды движения.
        """
        # Проверяем батарею
        if self.battery_level < 5.0:
            self.get_logger().error('Battery too low! Cannot move.')
            self.current_speed = 0.0
            self.current_angular = 0.0
            self.is_moving = False
            return
        
        # Сохраняем команды
        self.current_speed = msg.linear.x
        self.current_angular = msg.angular.z
        
        # Определяем, движется ли робот
        self.is_moving = abs(self.current_speed) > 0.01 or abs(self.current_angular) > 0.01
        
        if self.is_moving:
            self.get_logger().info(
                f'Motors running: speed={self.current_speed:.2f}, '
                f'angular={self.current_angular:.2f}'
            )
        else:
            self.get_logger().info('Motors stopped')
    
    def publish_state(self):
        """
        Публикуем текущее состояние моторов.
        """
        msg = Bool()
        msg.data = self.is_moving
        self.state_publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = MotorSimulator()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 4.3 Новый тип сообщения: geometry_msgs/Twist

**Что такое Twist:**
```python
from geometry_msgs.msg import Twist

msg = Twist()
msg.linear.x   # скорость вперед/назад
msg.linear.y   # скорость влево/вправо (для holonomic роботов)
msg.linear.z   # скорость вверх/вниз

msg.angular.x  # крен (roll)
msg.angular.y  # тангаж (pitch)
msg.angular.z  # поворот (yaw) - это мы используем
```

**Для нашего робота (дифференциальный привод):**
- `linear.x` - скорость движения вперед/назад
- `angular.z` - скорость поворота

---

### 5. Часть 3: Система мониторинга (15 мин)

#### 5.1 Создание system_monitor.py

```bash
touch system_monitor.py
chmod +x system_monitor.py
```

**Код system_monitor.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, Bool, String


class SystemMonitor(Node):
    """
    Мониторинг всей системы робота.
    Собирает данные со всех компонентов и публикует общий статус.
    """
    
    def __init__(self):
        super().__init__('system_monitor')
        
        # Состояние системы
        self.battery_level = 100.0
        self.is_moving = False
        
        # Subscribers
        self.battery_sub = self.create_subscription(
            Float32, '/battery_level', self.battery_callback, 10)
        
        self.motor_sub = self.create_subscription(
            Bool, '/motor_state', self.motor_callback, 10)
        
        # Publisher для общего статуса
        self.status_pub = self.create_publisher(
            String, '/system_status', 10)
        
        # Таймер для публикации статуса
        self.timer = self.create_timer(3.0, self.publish_status)
        
        self.get_logger().info('System Monitor started')
    
    def battery_callback(self, msg):
        self.battery_level = msg.data
    
    def motor_callback(self, msg):
        self.is_moving = msg.data
    
    def publish_status(self):
        """
        Публикуем общий статус системы.
        """
        # Определяем статус
        if self.battery_level < 5.0:
            status = "CRITICAL - System shutdown imminent"
        elif self.battery_level < 20.0:
            status = f"WARNING - Low battery ({self.battery_level:.1f}%)"
        elif self.is_moving:
            status = f"ACTIVE - Robot moving (Battery: {self.battery_level:.1f}%)"
        else:
            status = f"IDLE - Ready (Battery: {self.battery_level:.1f}%)"
        
        # Публикуем
        msg = String()
        msg.data = status
        self.status_pub.publish(msg)
        
        self.get_logger().info(f'System Status: {status}')


def main(args=None):
    rclpy.init(args=args)
    node = SystemMonitor()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

---

### 6. Регистрация и тестирование (10 мин)

#### 6.1 Обновление setup.py

```python
entry_points={
    'console_scripts': [
        'my_first_node = my_robot_controller.my_first_node:main',
        'my_second_node = my_robot_controller.my_second_node:main',
        'robot_news_station = my_robot_controller.robot_news_station:main',
        'smartphone = my_robot_controller.smartphone:main',
        'battery_node = my_robot_controller.battery_node:main',
        'motor_simulator = my_robot_controller.motor_simulator:main',
        'system_monitor = my_robot_controller.system_monitor:main',
    ],
},
```

#### 6.2 Сборка

```bash
cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash
```

#### 6.3 Запуск системы

**Терминал 1 - Батарея:**
```bash
ros2 run my_robot_controller battery_node
```

**Терминал 2 - Моторы:**
```bash
ros2 run my_robot_controller motor_simulator
```

**Терминал 3 - Мониторинг:**
```bash
ros2 run my_robot_controller system_monitor
```

**Терминал 4 - Команды управления:**
```bash
# Команда движения вперед
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 1.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# Остановка
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

#### 6.4 Наблюдение за системой

**В пятом терминале - мониторинг топиков:**
```bash
# Уровень батареи
ros2 topic echo /battery_level

# Состояние моторов
ros2 topic echo /motor_state

# Общий статус
ros2 topic echo /system_status

# rqt_graph
ros2 run rqt_graph rqt_graph
```

---

### 7. Введение в Launch-файлы (15 мин)

#### 7.1 Проблема: много терминалов

**Сейчас нужно:**
- 3 терминала для узлов
- 1 терминал для команд
- 1 терминал для мониторинга

**Решение:** Launch-файлы запускают все узлы одной командой!

#### 7.2 Создание launch-файла

```bash
cd ~/ros2_ws/src/my_robot_controller
mkdir -p launch
cd launch
touch robot_simulation.launch.py
chmod +x robot_simulation.launch.py
```

**Код robot_simulation.launch.py:**

```python
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='my_robot_controller',
            executable='battery_node',
            name='battery_node',
            output='screen'
        ),
        Node(
            package='my_robot_controller',
            executable='motor_simulator',
            name='motor_simulator',
            output='screen'
        ),
        Node(
            package='my_robot_controller',
            executable='system_monitor',
            name='system_monitor',
            output='screen'
        ),
    ])
```

#### 7.3 Регистрация launch-файла в setup.py

```python
import os
from glob import glob

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # Добавляем launch файлы
        (os.path.join('share', package_name, 'launch'), 
            glob('launch/*.launch.py')),
    ],
    # ... остальное
)
```

#### 7.4 Сборка и запуск

```bash
cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash

# Запуск всей системы одной командой!
ros2 launch my_robot_controller robot_simulation.launch.py
```

**Результат:** Все три узла запускаются в одном терминале!

---

## Домашнее задание

### Задание 1: Добавить индикатор температуры (обязательно)

Создайте узел `temperature_sensor.py`:

**Требования:**
- Симулирует температуру процессора
- Начальная температура: 25°C
- Растет при движении: +2°C каждые 2 секунды
- Падает в покое: -1°C каждые 2 секунды
- Минимум: 25°C, Максимум: 80°C
- При > 70°C выводит предупреждение
- Публикует в `/temperature` (Float32)

**Подсказка:**
```python
# Подписаться на /motor_state
# Если is_moving: temperature += 2.0
# Иначе: temperature -= 1.0
# temperature = max(25.0, min(80.0, temperature))
```

### Задание 2: Расширить system_monitor (обязательно)

Модифицируйте `system_monitor.py`:

1. Подпишитесь на `/temperature`
2. Добавьте проверку температуры в статус:
   - > 70°C: "OVERHEATING WARNING"
   - > 75°C: "CRITICAL TEMPERATURE"
3. Обновите launch-файл, добавив temperature_sensor

### Задание 3: Зарядная станция (дополнительно)

Создайте узел `charging_station.py`:

**Требования:**
- Подписывается на `/battery_level`
- Если батарея < 30%, публикует команду в новый топик `/charging_command` (Bool)
- Модифицируйте `battery_node.py`:
  - Подписывается на `/charging_command`
  - При зарядке: +10% каждые 2 секунды
  - Максимум: 100%

### Задание 4: Датчик расстояния (дополнительно)

Создайте узел `distance_sensor.py`:

**Требования:**
- Симулирует датчик расстояния до препятствия
- Публикует случайное расстояние 0.5-5.0 метров
- Топик: `/distance` (Float32)
- Частота: каждую 1 секунду
- Если < 1.0 метра: предупреждение "Obstacle close!"

Модифицируйте `motor_simulator.py`:
- Подписаться на `/distance`
- Если < 0.5 метра: остановить моторы
- Вывести: "Emergency stop - obstacle detected!"

### Задание 5: Улучшить launch-файл (обязательно)

Добавьте в launch-файл:
1. Все новые узлы из заданий 1-4
2. Параметр для установки начального уровня батареи
3. Комментарии к каждому узлу

### Задание 6: Документация (обязательно)

Создайте в корне пакета файл `SIMULATION.md`:

**Содержание:**
```markdown
# Симуляция робота

## Архитектура системы

[Нарисуйте схему с узлами и топиками]

## Узлы

### battery_node
- Назначение: ...
- Публикует: ...
- Подписывается: ...

[И так для каждого узла]

## Топики

### /battery_level
- Тип: Float32
- Описание: ...
- Publisher: ...
- Subscribers: ...

## Запуск

```bash
ros2 launch my_robot_controller robot_simulation.launch.py
```

## Управление

[Команды для управления роботом]
```

### Задание 7: Git (обязательно)

1. Создайте ветку `lesson-4-simulation`
2. Закоммитьте все изменения с понятными сообщениями
3. Запушьте в GitLab

### Задание 8: Подготовка к следующему занятию

**Изучить:**
1. **URDF (Unified Robot Description Format):**
   - https://docs.ros.org/en/humble/Tutorials/Intermediate/URDF/URDF-Main.html

2. **TF2 (Transform library):**
   - https://docs.ros.org/en/humble/Tutorials/Intermediate/Tf2/Introduction-To-Tf2.html

3. **Системы координат:**
   - Понятие фреймов (frames)
   - Трансформации между фреймами

**Вопросы для самопроверки:**
- Что такое URDF?
- Зачем нужны системы координат в робототехнике?
- Что такое трансформация (transform)?

---

## Справочные материалы

### Новые типы сообщений

**geometry_msgs/Twist:**
```python
from geometry_msgs.msg import Twist

msg = Twist()
msg.linear.x = 1.0   # м/с вперед
msg.angular.z = 0.5  # рад/с поворот
```

**Посмотреть структуру:**
```bash
ros2 interface show geometry_msgs/msg/Twist
```

### Полезные команды для отладки

```bash
# Список всех топиков с типами
ros2 topic list -t

# Информация о всех узлах
ros2 node list

# Граф системы
ros2 run rqt_graph rqt_graph

# Все данные сразу
ros2 run rqt rqt
```

### Структура launch-файла

**Базовый шаблон:**
```python
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='package_name',
            executable='node_name',
            name='node_name',
            output='screen',  # вывод в консоль
            parameters=[{
                'param_name': value
            }]
        ),
    ])
```

---

## Материалы для занятия

### Файлы для раздачи
- Шаблоны кода для слабых студентов
- Схема архитектуры системы
- Список топиков и их типов

### Оборудование
- Ноутбуки с запущенными Docker контейнерами
- Проектор для демонстрации rqt_graph
- Запасные ноутбуки

---

## Заметки для преподавателя

### Типичные проблемы и решения

**1. Узлы не видят друг друга**
```bash
# Проверить, что все узлы запущены
ros2 node list

# Проверить топики
ros2 topic list

# Убедиться, что имена топиков совпадают
ros2 topic info /battery_level
```

**2. Battery не реагирует на моторы**
- Проверить имя топика `/motor_state`
- Проверить тип сообщения (Bool)
- Добавить логирование в callback

**3. Launch-файл не находит узлы**
- Проверить setup.py (data_files)
- Пересобрать: `colcon build`
- Сделать source: `source install/setup.bash`

**4. Geometry_msgs не найден**
```bash
# Установить пакет
sudo apt-get install ros-jazzy-geometry-msgs
```

### Управление временем

**Если опережаем:**
- Добавить больше датчиков (gyro, accelerometer)
- Начать тему о пользовательских сообщениях
- Показать параметры узлов
- Дать задание на создание простого контроллера

**Если отстаем:**
- Пропустить temperature_sensor (в ДЗ)
- Упростить launch-файл (показать готовый)
- Меньше времени на тестирование
- Упростить домашнее задание

### Дифференциация

**Сильные студенты:**
- Создать контроллер, который автоматически останавливает робота при низкой батарее
- Добавить режим энергосбережения
- Создать систему автоматической зарядки
- Добавить GUI с помощью rqt

**Слабые студенты:**
- Дать готовые шаблоны кода
- Работать в паре с сильным студентом
- Только базовые узлы (battery + motor + monitor)
- Больше времени на объяснение

### Критерии успеха

**Минимум (все студенты):**
- [ ] Запустили все три базовых узла
- [ ] Увидели взаимодействие через топики
- [ ] Управляли роботом через ros2 topic pub
- [ ] Открыли rqt_graph

**Целевой уровень (80%+):**
- [ ] Создали все три узла самостоятельно
- [ ] Запустили систему через launch-файл
- [ ] Понимают архитектуру системы
- [ ] Могут объяснить роль каждого узла

**Продвинутый уровень (20%+):**
- [ ] Добавили дополнительные датчики
- [ ] Создали сложную логику взаимодействия
- [ ] Начали работу с пользовательскими сообщениями

### Интерактивные элементы

**Демонстрация:**
1. Запустить систему
2. Дать команду движения
3. Наблюдать падение батареи
4. Показать в rqt_graph потоки данных
5. Дать студентам управлять через командную строку

**Челлендж:**
"Кто первым заставит робота остановиться из-за низкой батареи?"

**Обсуждение:**
- Как эта симуляция связана с реальным роботом?
- Какие еще датчики нужны роботу?
- Как сделать систему более реалистичной?

---

## Связь с реальным роботом

**Покажите аналогии:**

1. **Battery Node ↔ Real Battery Controller:**
   - На реальном роботе есть контроллер батареи
   - Он также публикует уровень заряда
   - Также учитывает потребление при движении

2. **Motor Simulator ↔ Real Motor Controller:**
   - На роботе: Raspberry Pi → Motor Driver → Моторы
   - Получает Twist команды
   - Контролирует скорость колес

3. **System Monitor ↔ Robot Management System:**
   - На роботе собирает данные со всех систем
   - Принимает решения о безопасности
   - Может отключить системы при критических условиях

**Схема на доске:**
```
СИМУЛЯЦИЯ:                    РЕАЛЬНЫЙ РОБОТ:
[Battery Node]                [Battery Controller IC]
      ↓                              ↓
[Motor Simulator]  →→→→→   [Motor Driver + Real Motors]
      ↓                              ↓
[System Monitor]             [Raspberry Pi Monitoring]
```

---

## Мотивационные моменты

**В начале:**
"Сегодня вы создадите свою первую сложную систему! К концу занятия у вас будет работающая симуляция робота с батареей, моторами и системой мониторинга."

**В середине:**
"Посмотрите на rqt_graph - вы только что создали распределенную систему из трех независимых программ, которые работают вместе! Именно так устроены реальные роботы."

**В конце:**
"Поздравляю! Вы создали архитектуру, которая используется в промышленных роботах. На следующих занятиях мы будем добавлять все более сложные компоненты: навигацию, компьютерное зрение, голосовое управление."

---

## Дополнительные ресурсы

### Видео для домашнего просмотра
- ROS 2 Launch Files: https://youtu.be/PqNGvmE2Pv4
- Geometry Twist Message: https://youtu.be/mEn8d90MhhI

### Документация
- Launch System: https://docs.ros.org/en/humble/Tutorials/Intermediate/Launch/Launch-Main.html
- Geometry Messages: https://docs.ros.org/en/humble/p/geometry_msgs/