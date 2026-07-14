# План занятия 6: Системы координат и трансформации

## Цели занятия

### Обучающие:
- Понять концепцию систем координат (coordinate frames) в робототехнике
- Научиться работать с библиотекой tf2 для трансформаций
- Освоить создание URDF моделей роботов
- Научиться визуализировать робота в RViz2 и Foxglove Studio

### Развивающие:
- Развить пространственное мышление
- Сформировать понимание геометрии робототехнических систем
- Научиться работать с инструментами 3D визуализации
- Освоить описание роботов в формате URDF

### Воспитательные:
- Развить внимание к деталям при работе с координатами
- Укрепить навыки работы с техническими спецификациями
- Сформировать культуру документирования робототехнических систем

---

## Структура занятия (90 минут)

### 1. Проверка домашнего задания и повторение (10 мин)

#### 1.1 Быстрый опрос
- Кто добавил temperature_sensor?
- Кто создал charging_station?
- У всех работает launch-файл?
- Какие трудности возникли?

#### 1.2 Демонстрация лучших решений
- 1-2 команды показывают свою симуляцию с дополнительными датчиками
- Обсуждение разных подходов к реализации
- Анализ архитектуры системы

#### 1.3 Ключевые вопросы для повторения
- Как узлы общаются друг с другом?
- Зачем нужны launch-файлы?
- Какие типы сообщений вы использовали?
- Как отлаживать систему из нескольких узлов?

---

### 2. Введение в системы координат (15 мин)

#### 2.1 Мотивация: почему это важно

**Проблема реального мира:**

Представьте ситуацию:
```
Вы говорите роботу: "Двигайся на 1 метр вперед"

Вопросы:
- Вперед относительно чего?
- Относительно самого робота?
- Относительно комнаты?
- Относительно начальной точки запуска?
- Относительно карты?
```

**Реальный пример с нашим роботом:**
```
Камера видит объект "на расстоянии 2 метра впереди"

Проблема: Камера установлена на 20 см впереди центра робота
          и на 15 см выше

Вопрос: Где на самом деле находится объект относительно колес робота?
        
Ответ: Нужна трансформация между системой координат камеры 
       и системой координат базы робота!
```

**Аналогия из жизни:**
```
Задача: Встретиться с другом

Способ 1 (GPS координаты):
"Встретимся на 55.7558° N, 37.6173° E"
→ Непонятно, сложно

Способ 2 (относительные координаты):
"Красная площадь, около памятника Минину и Пожарскому, 
слева от входа в ГУМ, 5 метров от фонтана"
→ Понятно, но привязано к локации

Робототехника: используем ОБЕ системы одновременно!
Глобальные (карта) + Локальные (части робота)
```

#### 2.2 Системы координат в повседневной жизни

**Пример: Ваша комната**

```
Глобальная система (здание Яндекса):
├── Начало координат: угол здания
├── X: на восток
├── Y: на север
├── Z: вверх
└── Ваша комната: где-то на 3-м этаже, офис 307

Локальная система (комната):
├── Начало координат: дверь комнаты
├── X: от двери к окну
├── Y: влево от двери
├── Z: вверх
└── Стул: 2 метра от двери, 1 метр влево

Вопрос: Где стул в глобальных координатах здания?
Ответ: Нужна ТРАНСФОРМАЦИЯ!
```

**Визуализация на доске:**

```
         Z (вверх)
         ↑
         |
         |____→ X (вперед)
        /
       /
      ↙ Y (влево)

Правило правой руки:
- Большой палец: X (вперед)
- Указательный: Y (влево)
- Средний: Z (вверх)

ROS 2 использует правую систему координат (REP 103)
```

#### 2.3 Координатные фреймы (frames) в робототехнике

**Что такое фрейм (frame):**
- Система координат с началом (origin) и тремя осями X, Y, Z
- Имеет уникальное имя (например, "base_link", "camera_link")
- Может двигаться относительно других фреймов
- Связан с физическим объектом (звено робота, сенсор)

**Иерархия фреймов нашего робота:**

```
map (глобальная карта помещения)
  └── odom (одометрия - откуда робот стартовал)
      └── base_link (центр базы робота)
          ├── lidar_link (лидар MS200)
          ├── camera_link (PTZ камера)
          ├── imu_link (IMU сенсор)
          ├── wheel_left_front_link (переднее левое колесо)
          ├── wheel_left_back_link (заднее левое колесо)
          ├── wheel_right_front_link (переднее правое колесо)
          └── wheel_right_back_link (заднее правое колесо)
```

**Стандартные фреймы в ROS 2 (REP 105):**

- `map` - фиксированная карта мира
- `odom` - постоянно дрейфующая одометрия
- `base_link` - центр робота
- `base_footprint` - проекция робота на землю
- `*_link` - все части робота

#### 2.4 Зачем нужны множественные фреймы

**Пример 1: Камера видит объект**

```
Дано:
- Камера видит мяч на координатах (в системе камеры):
  x_cam = 1.5 м, y_cam = 0.2 м, z_cam = 0.0 м

- Камера установлена:
  x = 0.2 м впереди центра робота
  z = 0.15 м выше центра робота

Вопрос: Где мяч относительно центра робота?

Решение: Трансформация camera_link → base_link
```

**Пример 2: Лидар обнаружил препятствие**

```
Дано:
- Лидар видит стену на расстоянии 2 метра под углом 45°
- Лидар установлен в центре робота, но на высоте 0.1 м

Вопрос: Где находится точка на стене в системе базы робота?

Решение: Трансформация lidar_link → base_link
```

**Пример 3: Навигация к цели**

```
Дано:
- Робот находится в точке (5, 3) на карте, повернут на 90°
- Цель находится в точке (8, 7) на карте

Вопрос: В какую сторону и как далеко ехать?

Решение: Трансформация map → base_link
```

**Пример 4: Координация нескольких сенсоров**

```
Проблема:
- Камера видит объект в точке A
- Лидар видит объект в точке B
- Это один и тот же объект?

Решение:
1. Трансформировать A из camera_link → base_link
2. Трансформировать B из lidar_link → base_link
3. Сравнить координаты в общей системе base_link
```

---

### 3. Библиотека tf2 в ROS 2 (20 мин)

#### 3.1 Что такое tf2

**tf2 (Transform Library 2):**
- Система для отслеживания множественных систем координат во времени
- Автоматически вычисляет трансформации между ЛЮБЫМИ фреймами
- Хранит историю трансформаций (по умолчанию 10 секунд)
- Интерполирует трансформации во времени
- Буферизует данные для синхронизации

**Ключевая магия tf2:**
```
1. Узел A публикует: base_link → camera_link
2. Узел B публикует: base_link → lidar_link
3. Узел C публикует: odom → base_link
4. Узел D публикует: map → odom

tf2 автоматически может вычислить:
- map → camera_link (через 3 трансформации!)
- camera_link → lidar_link
- И любую другую комбинацию!
```

**Принцип работы:**
```
Каждый узел публикует трансформации, которые он ЗНАЕТ
    ↓
tf2 собирает все трансформации в единое дерево
    ↓
Любой узел может запросить ЛЮБУЮ трансформацию
    ↓
tf2 автоматически находит путь по дереву и вычисляет результат
```

#### 3.2 Команды для работы с tf2

**Базовые команды:**

```bash
# Список всех фреймов в системе
ros2 run tf2_ros tf2_echo <source_frame> <target_frame>

# Пример: трансформация от base_link к camera_link
ros2 run tf2_ros tf2_echo base_link camera_link

# Вывод будет показывать в реальном времени:
# - Translation: x, y, z
# - Rotation: x, y, z, w (quaternion)

# Мониторинг конкретной трансформации
ros2 run tf2_ros tf2_monitor base_link camera_link
# Показывает: частоту, задержку, издателя
```

**Визуализация дерева фреймов:**

```bash
# Создать PDF с графом всех фреймов
ros2 run tf2_tools view_frames

# Подождать 5 секунд (собирает данные)
# Создается файл frames.pdf

# Открыть PDF
xdg-open frames.pdf
```

**Что показывает view_frames:**
```
Граф дерева трансформаций:
├── Какие фреймы существуют
├── Кто публикует каждую трансформацию (какой узел)
├── Частота обновления каждой трансформации
├── Средняя задержка
└── Возможные проблемы (разрывы в дереве)
```

**GUI инструменты:**

```bash
# Визуализация дерева в rqt
ros2 run rqt_tf_tree rqt_tf_tree

# Интерактивный просмотр tf в rqt
ros2 run rqt_tf rqt_tf
```

#### 3.3 Типы трансформаций

**1. Статические трансформации (Static Transforms):**

Характеристики:
- Не меняются со временем
- Публикуются один раз
- Кэшируются навсегда
- Низкая нагрузка на сеть

Примеры:
- Расстояние от базы робота до камеры (крепление фиксировано)
- Позиция лидара относительно центра робота
- Смещение IMU от центра

```bash
# Публикация статической трансформации из командной строки
ros2 run tf2_ros static_transform_publisher \
  0.2 0 0.15 0 0 0 base_link camera_link

# Формат: x y z yaw pitch roll parent_frame child_frame
```

**2. Динамические трансформации (Dynamic Transforms):**

Характеристики:
- Постоянно меняются
- Публикуются регулярно (обычно 10-50 Hz)
- Хранятся в буфере (история)
- Выше нагрузка на сеть

Примеры:
- Позиция робота на карте (робот движется)
- Углы суставов роботизированной руки
- Позиция захваченного объекта

#### 3.4 Создание узла со статической трансформацией

**Создаем файл:**

```bash
cd ~/ros2_ws/src/my_robot_controller/my_robot_controller
touch static_transform_publisher.py
chmod +x static_transform_publisher.py
```

**Код static_transform_publisher.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
from tf2_ros import StaticTransformBroadcaster
import math


class StaticTransformPublisher(Node):
    """
    Узел, публикующий статические трансформации между фреймами робота.
    
    Публикует трансформации от base_link к различным сенсорам.
    """
    
    def __init__(self):
        super().__init__('static_transform_publisher')
        
        # Создаем StaticTransformBroadcaster
        self.tf_static_broadcaster = StaticTransformBroadcaster(self)
        
        # Публикуем все статические трансформации
        self.publish_transforms()
        
        self.get_logger().info('Static transforms published')
    
    def publish_transforms(self):
        """
        Публикуем все статические трансформации робота.
        """
        transforms = []
        
        # 1. Трансформация base_link → camera_link
        t_camera = TransformStamped()
        t_camera.header.stamp = self.get_clock().now().to_msg()
        t_camera.header.frame_id = 'base_link'
        t_camera.child_frame_id = 'camera_link'
        
        # Камера: 20 см впереди, 0 см влево, 15 см вверх
        t_camera.transform.translation.x = 0.2
        t_camera.transform.translation.y = 0.0
        t_camera.transform.translation.z = 0.15
        
        # Без вращения (камера смотрит вперед)
        t_camera.transform.rotation.x = 0.0
        t_camera.transform.rotation.y = 0.0
        t_camera.transform.rotation.z = 0.0
        t_camera.transform.rotation.w = 1.0
        
        transforms.append(t_camera)
        
        # 2. Трансформация base_link → lidar_link
        t_lidar = TransformStamped()
        t_lidar.header.stamp = self.get_clock().now().to_msg()
        t_lidar.header.frame_id = 'base_link'
        t_lidar.child_frame_id = 'lidar_link'
        
        # Лидар: в центре, чуть выше
        t_lidar.transform.translation.x = 0.0
        t_lidar.transform.translation.y = 0.0
        t_lidar.transform.translation.z = 0.1
        
        # Без вращения
        t_lidar.transform.rotation.x = 0.0
        t_lidar.transform.rotation.y = 0.0
        t_lidar.transform.rotation.z = 0.0
        t_lidar.transform.rotation.w = 1.0
        
        transforms.append(t_lidar)
        
        # 3. Трансформация base_link → imu_link
        t_imu = TransformStamped()
        t_imu.header.stamp = self.get_clock().now().to_msg()
        t_imu.header.frame_id = 'base_link'
        t_imu.child_frame_id = 'imu_link'
        
        # IMU: внутри корпуса
        t_imu.transform.translation.x = 0.0
        t_imu.transform.translation.y = 0.0
        t_imu.transform.translation.z = 0.05
        
        # Без вращения
        t_imu.transform.rotation.x = 0.0
        t_imu.transform.rotation.y = 0.0
        t_imu.transform.rotation.z = 0.0
        t_imu.transform.rotation.w = 1.0
        
        transforms.append(t_imu)
        
        # Публикуем все трансформации
        self.tf_static_broadcaster.sendTransform(transforms)
        
        self.get_logger().info('Published transforms:')
        self.get_logger().info('  - base_link → camera_link')
        self.get_logger().info('  - base_link → lidar_link')
        self.get_logger().info('  - base_link → imu_link')


def main(args=None):
    rclpy.init(args=args)
    node = StaticTransformPublisher()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

**Объяснение ключевых элементов:**

**1. TransformStamped - структура трансформации:**
```python
transform = TransformStamped()

# Header (метаданные)
transform.header.stamp = self.get_clock().now().to_msg()  # время
transform.header.frame_id = 'base_link'     # родительский фрейм
transform.child_frame_id = 'camera_link'   # дочерний фрейм
```

**2. Translation - перемещение (в метрах):**
```python
transform.transform.translation.x = 0.2   # вперед (X)
transform.transform.translation.y = 0.0   # влево (Y)
transform.transform.translation.z = 0.15  # вверх (Z)
```

**3. Rotation - вращение (quaternion):**
```python
# Quaternion (кватернион) - способ представления вращения в 3D
# Компоненты: x, y, z, w
# Для "без вращения": x=0, y=0, z=0, w=1
transform.transform.rotation.x = 0.0
transform.transform.rotation.y = 0.0
transform.transform.rotation.z = 0.0
transform.transform.rotation.w = 1.0
```

**Почему quaternion, а не углы Эйлера?**
- Нет "gimbal lock" (блокировки осей)
- Плавная интерполяция
- Вычислительно эффективнее
- Стандарт в 3D графике и робототехнике

**Перевод углов Эйлера в quaternion:**
```python
from tf_transformations import quaternion_from_euler

# Углы в радианах: roll, pitch, yaw
roll = 0.0
pitch = 0.0
yaw = math.pi / 4  # 45 градусов поворот

# Конвертация
q = quaternion_from_euler(roll, pitch, yaw)

transform.transform.rotation.x = q[0]
transform.transform.rotation.y = q[1]
transform.transform.rotation.z = q[2]
transform.transform.rotation.w = q[3]
```

#### 3.5 Регистрация и тестирование

**Добавляем в setup.py:**
```python
entry_points={
    'console_scripts': [
        # ... предыдущие узлы ...
        'static_transform_publisher = my_robot_controller.static_transform_publisher:main',
    ],
},
```

**Сборка:**
```bash
cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash
```

**Запуск и проверка:**

```bash
# Терминал 1 - запускаем наш узел
ros2 run my_robot_controller static_transform_publisher

# Терминал 2 - проверяем трансформации
ros2 run tf2_ros tf2_echo base_link camera_link

# Вывод покажет:
# At time 0.0
# - Translation: [0.200, 0.000, 0.150]
# - Rotation: in Quaternion [0.000, 0.000, 0.000, 1.000]

# Список всех фреймов
ros2 topic echo /tf_static

# Визуализация дерева
ros2 run tf2_tools view_frames
```

---

### 4. URDF - описание робота (20 мин)

#### 4.1 Что такое URDF

**URDF (Unified Robot Description Format):**
- XML-формат для описания структуры робота
- Определяет геометрию, физику, внешний вид
- Используется для симуляции, визуализации, планирования
- Стандарт в ROS/ROS 2

**Основные элементы URDF:**

1. **Link (звено)** - твердая часть робота:
   - Корпус
   - Колесо
   - Рука
   - Сенсор

2. **Joint (сустав)** - соединение между звеньями:
   - Фиксированное (fixed)
   - Вращающееся (revolute, continuous)
   - Скользящее (prismatic)

**Структура робота:**
```
Robot = Links + Joints

Links определяют:
├── Visual (внешний вид)
├── Collision (для физики)
├── Inertial (масса, инерция)
└── Sensors (опционально)

Joints определяют:
├── Тип соединения
├── Родителя и ребенка
├── Позицию и ориентацию
└── Ограничения (для подвижных)
```

#### 4.2 Простой пример: робот-коробка с колесами

**Создаем директорию для URDF:**

```bash
cd ~/ros2_ws/src/my_robot_controller
mkdir -p urdf
cd urdf
touch simple_robot.urdf
```

**Содержимое simple_robot.urdf:**

```xml
<?xml version="1.0"?>
<robot name="simple_robot">
  
  <!-- ============================================ -->
  <!-- BASE LINK - основа робота (корпус)           -->
  <!-- ============================================ -->
  <link name="base_link">
    <visual>
      <geometry>
        <!-- Коробка: длина x ширина x высота в метрах -->
        <box size="0.4 0.3 0.1"/>
      </geometry>
      <material name="blue">
        <color rgba="0 0 0.8 1"/>
      </material>
    </visual>
    <collision>
      <geometry>
        <box size="0.4 0.3 0.1"/>
      </geometry>
    </collision>
    <inertial>
      <mass value="5.0"/>
      <inertia ixx="0.1" ixy="0.0" ixz="0.0" iyy="0.1" iyz="0.0" izz="0.1"/>
    </inertial>
  </link>
  
  <!-- ============================================ -->
  <!-- CAMERA LINK - камера                         -->
  <!-- ============================================ -->
  <link name="camera_link">
    <visual>
      <geometry>
        <box size="0.05 0.1 0.05"/>
      </geometry>
      <material name="red">
        <color rgba="1 0 0 1"/>
      </material>
    </visual>
  </link>
  
  <!-- Joint: base_link -> camera_link -->
  <joint name="base_to_camera" type="fixed">
    <parent link="base_link"/>
    <child link="camera_link"/>
    <!-- Позиция: 20 см вперед, 0 влево, 7.5 см вверх от центра base -->
    <origin xyz="0.2 0 0.075" rpy="0 0 0"/>
  </joint>
  
  <!-- ============================================ -->
  <!-- LIDAR LINK - лидар                           -->
  <!-- ============================================ -->
  <link name="lidar_link">
    <visual>
      <geometry>
        <cylinder length="0.05" radius="0.05"/>
      </geometry>
      <material name="green">
        <color rgba="0 1 0 1"/>
      </material>
    </visual>
  </link>
  
  <!-- Joint: base_link -> lidar_link -->
  <joint name="base_to_lidar" type="fixed">
    <parent link="base_link"/>
    <child link="lidar_link"/>
    <origin xyz="0 0 0.1" rpy="0 0 0"/>
  </joint>
  
  <!-- ============================================ -->
  <!-- LEFT WHEEL - левое колесо                    -->
  <!-- ============================================ -->
  <link name="wheel_left_link">
    <visual>
      <geometry>
        <!-- Цилиндр: длина=5см, радиус=10см -->
        <cylinder length="0.05" radius="0.1"/>
      </geometry>
      <material name="black">
        <color rgba="0.1 0.1 0.1 1"/>
      </material>
    </visual>
    <collision>
      <geometry>
        <cylinder length="0.05" radius="0.1"/>
      </geometry>
    </collision>
    <inertial>
      <mass value="0.5"/>
      <inertia ixx="0.01" ixy="0.0" ixz="0.0" iyy="0.01" iyz="0.0" izz="0.01"/>
    </inertial>
  </link>
  
  <!-- Joint: base_link -> left_wheel -->
  <joint name="base_to_left_wheel" type="continuous">
    <parent link="base_link"/>
    <child link="wheel_left_link"/>
    <!-- Позиция: 0 вперед, 17.5 см влево, на уровне base -->
    <origin xyz="0 0.175 0" rpy="1.5708 0 0"/>
    <!-- rpy: roll=90° (поворот чтобы колесо было вертикально) -->
    <axis xyz="0 0 1"/>
    <!-- Ось вращения колеса -->
  </joint>
  
  <!-- ============================================ -->
  <!-- RIGHT WHEEL - правое колесо                  -->
  <!-- ============================================ -->
  <link name="wheel_right_link">
    <visual>
      <geometry>
        <cylinder length="0.05" radius="0.1"/>
      </geometry>
      <material name="black">
        <color rgba="0.1 0.1 0.1 1"/>
      </material>
    </visual>
    <collision>
      <geometry>
        <cylinder length="0.05" radius="0.1"/>
      </geometry>
    </collision>
    <inertial>
      <mass value="0.5"/>
      <inertia ixx="0.01" ixy="0.0" ixz="0.0" iyy="0.01" iyz="0.0" izz="0.01"/>
    </inertial>
  </link>
  
  <!-- Joint: base_link -> right_wheel -->
  <joint name="base_to_right_wheel" type="continuous">
    <parent link="base_link"/>
    <child link="wheel_right_link"/>
    <origin xyz="0 -0.175 0" rpy="1.5708 0 0"/>
    <axis xyz="0 0 1"/>
  </joint>
  
  <!-- ============================================ -->
  <!-- IMU LINK - инерциальный сенсор               -->
  <!-- ============================================ -->
  <link name="imu_link">
    <visual>
      <geometry>
        <box size="0.02 0.02 0.01"/>
      </geometry>
      <material name="yellow">
        <color rgba="1 1 0 1"/>
      </material>
    </visual>
  </link>
  
  <!-- Joint: base_link -> imu_link -->
  <joint name="base_to_imu" type="fixed">
    <parent link="base_link"/>
    <child link="imu_link"/>
    <origin xyz="0 0 0.055" rpy="0 0 0"/>
  </joint>
  
</robot>
```

**Подробное объяснение элементов:**

**1. Link (звено):**
```xml
<link name="base_link">
  <!-- VISUAL - как выглядит (для визуализации) -->
  <visual>
    <geometry>
      <box size="0.4 0.3 0.1"/>  <!-- размеры в метрах -->
    </geometry>
    <material name="blue">
      <color rgba="0 0 0.8 1"/>  <!-- RGBA: red green blue alpha -->
    </material>
  </visual>
  
  <!-- COLLISION - форма для расчета столкновений (физика) -->
  <collision>
    <geometry>
      <box size="0.4 0.3 0.1"/>  <!-- обычно упрощенная -->
    </geometry>
  </collision>
  
  <!-- INERTIAL - физические свойства -->
  <inertial>
    <mass value="5.0"/>  <!-- масса в кг -->
    <inertia ixx="0.1" ixy="0.0" ixz="0.0" 
             iyy="0.1" iyz="0.0" izz="0.1"/>
    <!-- Тензор инерции - для физической симуляции -->
  </inertial>
</link>
```

**Типы геометрии:**
```xml
<!-- Коробка -->
<box size="x y z"/>

<!-- Цилиндр -->
<cylinder length="height" radius="radius"/>

<!-- Сфера -->
<sphere radius="radius"/>

<!-- Меш из файла (STL, DAE, OBJ) -->
<mesh filename="package://my_robot/meshes/chassis.stl" scale="1 1 1"/>
```

**2. Joint (сустав):**
```xml
<joint name="base_to_camera" type="fixed">
  <parent link="base_link"/>    <!-- родительское звено -->
  <child link="camera_link"/>   <!-- дочернее звено -->
  
  <!-- Позиция и ориентация ребенка относительно родителя -->
  <origin xyz="0.2 0 0.075" rpy="0 0 0"/>
  <!-- xyz: x y z в метрах -->
  <!-- rpy: roll pitch yaw в радианах -->
</joint>
```

**Типы суставов:**

| Тип | Описание | Пример |
|-----|----------|--------|
| `fixed` | Жестко закреплен | Камера на корпусе |
| `continuous` | Вращение бесконечное | Колеса |
| `revolute` | Вращение с ограничениями | Сустав руки |
| `prismatic` | Линейное движение | Лифт, телескоп |
| `planar` | Движение в плоскости | Редко |
| `floating` | 6 степеней свободы | Очень редко |

**3. Origin - позиция и ориентация:**
```xml
<origin xyz="0.2 0 0.075" rpy="0 0 0"/>

<!-- xyz: Translation (перемещение) -->
<!-- x: вперед (+) / назад (-) -->
<!-- y: влево (+) / вправо (-) -->
<!-- z: вверх (+) / вниз (-) -->

<!-- rpy: Rotation (вращение) в радианах -->
<!-- roll:  вращение вокруг оси X -->
<!-- pitch: вращение вокруг оси Y -->
<!-- yaw:   вращение вокруг оси Z -->

<!-- Примеры: -->
<!-- Без вращения: rpy="0 0 0" -->
<!-- Поворот 90° вокруг X: rpy="1.5708 0 0" (π/2) -->
<!-- Поворот 180° вокруг Z: rpy="0 0 3.14159" (π) -->
```

**4. Материалы и цвета:**
```xml
<!-- Определение материала -->
<material name="blue">
  <color rgba="0 0 0.8 1"/>
  <!-- R G B Alpha (прозрачность) -->
  <!-- Значения от 0.0 до 1.0 -->
</material>

<!-- Использование материала -->
<visual>
  <geometry>...</geometry>
  <material name="blue"/>
</visual>

<!-- Стандартные цвета: -->
<!-- Красный:   rgba="1 0 0 1" -->
<!-- Зеленый:   rgba="0 1 0 1" -->
<!-- Синий:     rgba="0 0 1 1" -->
<!-- Черный:    rgba="0 0 0 1" -->
<!-- Белый:     rgba="1 1 1 1" -->
<!-- Серый:     rgba="0.5 0.5 0.5 1" -->
<!-- Желтый:    rgba="1 1 0 1" -->
<!-- Полупрозрачный: rgba="1 0 0 0.5" -->
```

#### 4.3 Проверка URDF

**Установка инструментов (если еще нет):**
```bash
sudo apt-get install liburdfdom-tools
```

**Проверка синтаксиса:**
```bash
cd ~/ros2_ws/src/my_robot_controller/urdf
check_urdf simple_robot.urdf
```

**Ожидаемый вывод успешной проверки:**
```
robot name is: simple_robot
---------- Successfully Parsed XML ---------------
root Link: base_link has 4 child(ren)
    child(1):  camera_link
    child(2):  lidar_link
    child(3):  wheel_left_link
    child(4):  wheel_right_link
    child(5):  imu_link
```

**Визуализация структуры:**
```bash
# Экспорт дерева в графический формат
urdf_to_graphiz simple_robot.urdf
# Создается файл simple_robot.pdf
```

---

### 5. Визуализация в RViz2 и Foxglove Studio (20 мин)

#### 5.1 Создание launch-файла

**Создаем launch-файл:**
```bash
cd ~/ros2_ws/src/my_robot_controller/launch
touch view_robot.launch.py
chmod +x view_robot.launch.py
```

**Код view_robot.launch.py:**

```python
import os
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    
    # Путь к URDF файлу
    urdf_file = os.path.join(
        get_package_share_directory('my_robot_controller'),
        'urdf',
        'simple_robot.urdf'
    )
    
    # Читаем содержимое URDF
    with open(urdf_file, 'r') as file:
        robot_description = file.read()
    
    return LaunchDescription([
        
        # Robot State Publisher - публикует tf для всех звеньев
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{
                'robot_description': robot_description,
                'use_sim_time': False
            }]
        ),
        
        # Joint State Publisher GUI - для управления подвижными суставами
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
            name='joint_state_publisher_gui',
            output='screen'
        ),
        
        # RViz2 для визуализации
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', os.path.join(
                get_package_share_directory('my_robot_controller'),
                'rviz',
                'robot_view.rviz'
            )] if os.path.exists(os.path.join(
                get_package_share_directory('my_robot_controller'),
                'rviz',
                'robot_view.rviz'
            )) else []
        ),
        
        # Foxglove Bridge для визуализации в Foxglove Studio
        Node(
            package='foxglove_bridge',
            executable='foxglove_bridge',
            name='foxglove_bridge',
            output='screen',
            parameters=[{
                'port': 8765,
                'address': '0.0.0.0',
                'tls': False,
                'certfile': '',
                'keyfile': '',
                'topic_whitelist': ['.*'],
                'service_whitelist': ['.*'],
                'param_whitelist': ['.*'],
                'client_topic_whitelist': ['.*']
            }]
        ),
    ])
```

**Регистрируем URDF и launch файлы в setup.py:**

```python
import os
from glob import glob
from setuptools import setup

package_name = 'my_robot_controller'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # Launch файлы
        (os.path.join('share', package_name, 'launch'), 
            glob('launch/*.launch.py')),
        # URDF файлы
        (os.path.join('share', package_name, 'urdf'), 
            glob('urdf/*.urdf')),
        # RViz конфигурации (создадим позже)
        (os.path.join('share', package_name, 'rviz'), 
            glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='student',
    maintainer_email='student@todo.todo',
    description='My robot controller package',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'my_first_node = my_robot_controller.my_first_node:main',
            'my_second_node = my_robot_controller.my_second_node:main',
            'robot_news_station = my_robot_controller.robot_news_station:main',
            'smartphone = my_robot_controller.smartphone:main',
            'battery_node = my_robot_controller.battery_node:main',
            'motor_simulator = my_robot_controller.motor_simulator:main',
            'system_monitor = my_robot_controller.system_monitor:main',
            'static_transform_publisher = my_robot_controller.static_transform_publisher:main',
        ],
    },
)
```

**Установка необходимых пакетов:**

```bash
# Robot State Publisher и Joint State Publisher
sudo apt-get update
sudo apt-get install -y \
    ros-jazzy-robot-state-publisher \
    ros-jazzy-joint-state-publisher-gui \
    ros-jazzy-foxglove-bridge \
    ros-jazzy-rviz2
```

**Сборка:**
```bash
cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash
```

#### 5.2 Запуск и работа с RViz2

**Запуск:**
```bash
ros2 launch my_robot_controller view_robot.launch.py
```

**Должны запуститься:**
1. Robot State Publisher (публикует tf)
2. Joint State Publisher GUI (окно с слайдерами)
3. RViz2 (3D визуализация)
4. Foxglove Bridge (для Foxglove Studio)

**Настройка RViz2 (первый запуск):**

**Шаг 1: Fixed Frame**
- Левая панель, внизу: "Global Options"
- "Fixed Frame" → выбрать `base_link`

**Шаг 2: Добавить RobotModel**
- Кнопка "Add" внизу слева
- Вкладка "By display type"
- Найти и выбрать "RobotModel"
- Нажать "OK"
- Робот должен появиться!

**Шаг 3: Добавить TF**
- "Add" → "TF"
- Увидите оси координат для каждого фрейма
- Настройки TF:
  - Show Names: включить (показывать имена фреймов)
  - Show Axes: включить (показывать оси)
  - Show Arrows: включить (показывать стрелки)
  - Scale: 0.3 (размер осей)

**Шаг 4: Добавить Axes**
- "Add" → "Axes"
- Показывает оси глобальной системы координат
- Reference Frame: base_link

**Навигация в RViz2:**
- **Левая кнопка мыши + движение**: вращение камеры
- **Средняя кнопка (колесико) + движение**: панорама
- **Колесико**: приближение/отдаление
- **Shift + левая кнопка**: движение вверх/вниз
- **Shift + средняя кнопка**: вращение вокруг точки

**Шаг 5: Управление колесами**
- В окне "Joint State Publisher GUI"
- Двигайте слайдеры для `base_to_left_wheel` и `base_to_right_wheel`
- Колеса будут вращаться в RViz2!

**Шаг 6: Сохранение конфигурации**
- File → Save Config As...
- Сохранить в: `~/ros2_ws/src/my_robot_controller/rviz/robot_view.rviz`
- При следующем запуске настройки загрузятся автоматически

#### 5.3 Foxglove Studio - современная визуализация

**Что такое Foxglove Studio:**
- Современная веб-платформа для визуализации ROS 2
- Работает в браузере (не нужно устанавливать)
- Более интуитивный интерфейс, чем RViz2
- Мощные инструменты отладки
- Кроссплатформенность (Mac, Windows, Linux)

**Преимущества Foxglove:**
- ✓ Красивый современный UI
- ✓ Легче освоить новичкам
- ✓ Встроенные графики и логи
- ✓ Работает на планшетах/телефонах
- ✓ Автосохранение раскладки
- ✓ Встроенная запись данных
- ✓ Расширяемость (plugins)

**Когда использовать RViz2:**
- Работа с Nav2 (навигация)
- Интерактивные маркеры
- Максимальная производительность для больших данных
- Специфичные для ROS инструменты

**Когда использовать Foxglove:**
- Обучение (проще для начинающих)
- Отладка и мониторинг
- Удаленная работа
- Демонстрации
- Анализ данных

**Запуск Foxglove Studio:**

**Вариант 1: Веб-версия (рекомендуется)**
1. Открыть браузер
2. Перейти на: https://studio.foxglove.dev
3. Или локальная версия: http://localhost:8080 (если установлена)

**Вариант 2: Desktop приложение**
```bash
# Если установлен Foxglove Studio
foxglove-studio
```

**Подключение к роботу:**

1. В Foxglove нажать **"Open connection"**
2. Выбрать **"Foxglove WebSocket"**
3. WebSocket URL: `ws://localhost:8765`
4. Нажать **"Open"**

Вы подключены! Теперь Foxglove видит все топики и tf.

#### 5.4 Настройка Foxglove Studio

**Создадим полную раскладку для нашего робота:**

**Панель 1: 3D View - модель робота**
1. Нажать кнопку **"+"** (Add panel)
2. Выбрать **"3D"**
3. Настройки панели (кнопка шестеренки):
   - Frame: `base_link`
   - Follow Mode: Position
4. В дереве топиков включить:
   - `/robot_description` (модель робота)
   - `/tf` и `/tf_static` (трансформации)
5. Робот появится в 3D!

**Настройка отображения в 3D:**
- Topics → `/tf`: включить "Show labels" (показывать имена фреймов)
- Topics → `/tf`: включить "Axis scale" → 0.2

**Панель 2: TF Tree - дерево трансформаций**
1. Add panel → **"TF"**
2. Показывает иерархию всех фреймов
3. Можно кликнуть на фрейм для деталей

**Панель 3: Diagnostics - состояние системы**
1. Add panel → **"Diagnostics - Summary"**
2. Показывает здоровье всех узлов

**Панель 4: Parameters - параметры узлов**
1. Add panel → **"Parameters"**
2. Можно видеть и менять параметры узлов в реальном времени

**Панель 5: Raw Messages - данные топиков**
1. Add panel → **"Raw Messages"**
2. Выбрать топик: `/joint_states`
3. Видим текущие углы колес в реальном времени

**Панель 6: Plot - графики**
1. Add panel → **"Plot"**
2. Добавить series (временной ряд):
   - Путь: `/joint_states.position[0]` (угол левого колеса)
3. Добавить еще series:
   - Путь: `/joint_states.position[1]` (угол правого колеса)
4. График показывает изменение углов во времени!

**Панель 7: Topic Graph - граф топиков**
1. Add panel → **"Topic Graph"**
2. Визуализация всех узлов и топиков
3. Кликните на узел → увидите его топики

**Расположение панелей:**
```
┌──────────────────┬──────────────────┐
│   3D View        │   TF Tree        │
│   (большой)      │                  │
├──────────────────┼──────────────────┤
│   Plot           │   Raw Messages   │
│   (графики)      │                  │
├──────────────────┴──────────────────┤
│   Topic Graph                       │
└─────────────────────────────────────┘
```

**Интерактивное управление колесами:**
1. В окне Joint State Publisher GUI двигайте слайдеры
2. Смотрите изменения:
   - 3D View: колеса вращаются
   - Plot: график углов обновляется
   - Raw Messages: значения меняются в реальном времени

**Сохранение раскладки:**
- Foxglove автоматически сохраняет вашу раскладку
- При следующем подключении все восстановится

#### 5.5 Сравнение инструментов визуализации

**Быстрое сравнение для студентов:**

| Задача | RViz2 | Foxglove Studio |
|--------|-------|-----------------|
| Просмотр модели робота | ✓✓ | ✓✓ |
| Визуализация tf | ✓✓ | ✓✓ |
| Отладка топиков | ✓ | ✓✓ |
| Графики данных | через rqt | ✓✓ встроенные |
| Работа с навигацией | ✓✓ | ✓ |
| Удобство для новичков | ✓ | ✓✓✓ |
| Производительность | ✓✓✓ | ✓✓ |
| Доступ с мобильных | ✗ | ✓ |

**Наша рекомендация:** Учитесь работать с обоими!
- **RViz2** - для навигации и точной 3D визуализации
- **Foxglove** - для отладки, мониторинга, обучения

---

### 6. Практическое задание в классе (5 мин)

#### 6.1 Задание: Добавить лидар в URDF

**Модифицируйте URDF файл:**

```xml
<!-- В файле simple_robot.urdf уже есть lidar_link -->
<!-- Убедитесь, что он правильно настроен -->

<!-- Проверьте, что лидар: -->
<!-- 1. Находится выше корпуса (z = 0.1) -->
<!-- 2. Имеет форму цилиндра -->
<!-- 3. Зеленого цвета -->
```

**Проверка:**
1. Пересоберите пакет: `colcon build`
2. Запустите: `ros2 launch my_robot_controller view_robot.launch.py`
3. В RViz2 и Foxglove должен быть виден лидар

---

## Домашнее задание

### Задание 1: Улучшить модель робота (обязательно)

**Добавьте в URDF:**

1. **Задние колеса** (наш робот 4-колесный):
   - `wheel_left_back_link`
   - `wheel_right_back_link`
   - Позиция: x=-0.15 (сзади)

2. **Передние светодиоды**:
   - `led_front_left_link` и `led_front_right_link`
   - Форма: маленькие сферы (radius=0.01)
   - Цвет: красный
   - Позиция: спереди по бокам

3. **Задние светодиоды**:
   - `led_back_left_link` и `led_back_right_link`
   - Цвет: белый

**Подсказка для колеса:**
```xml
<link name="wheel_left_back_link">
  <visual>
    <geometry>
      <cylinder length="0.05" radius="0.1"/>
    </geometry>
    <material name="black">
      <color rgba="0.1 0.1 0.1 1"/>
    </material>
  </visual>
</link>

<joint name="base_to_left_back_wheel" type="continuous">
  <parent link="base_link"/>
  <child link="wheel_left_back_link"/>
  <origin xyz="-0.15 0.175 0" rpy="1.5708 0 0"/>
  <axis xyz="0 0 1"/>
</joint>
```

### Задание 2: Создать узел динамических трансформаций (обязательно)

Создайте узел `robot_tf_broadcaster.py`:

**Требования:**
- Публикует динамическую трансформацию `odom` → `base_link`
- Робот "движется" по кругу:
  - Радиус круга: 2 метра
  - Скорость: один оборот за 30 секунд
- Частота публикации: 10 Hz

**Подсказка:**
```python
import math
from tf2_ros import TransformBroadcaster

class RobotTFBroadcaster(Node):
    def __init__(self):
        super().__init__('robot_tf_broadcaster')
        self.tf_broadcaster = TransformBroadcaster(self)
        self.timer = self.create_timer(0.1, self.broadcast_timer_callback)
        self.time_start = self.get_clock().now()
    
    def broadcast_timer_callback(self):
        # Вычислить позицию на круге
        t = (self.get_clock().now() - self.time_start).nanoseconds / 1e9
        angle = 2 * math.pi * t / 30.0  # один оборот за 30 сек
        
        x = 2.0 * math.cos(angle)
        y = 2.0 * math.sin(angle)
        
        # Создать и опубликовать TransformStamped
        # ...
```

### Задание 3: Визуализировать траекторию (дополнительно)

В Foxglove Studio:

1. Запустите вашего робота с динамическими трансформациями
2. Создайте панель "3D"
3. Настройте отображение:
   - Frame: `odom`
   - Включите "Show path" для base_link
4. Сделайте скриншот траектории движения
5. Добавьте скриншот в отчет

### Задание 4: Реалистичная модель нашего робота (дополнительно, сложное)

Создайте новый URDF `real_robot.urdf` с характеристиками нашего робота:

**Размеры (по архитектуре):**
```
Корпус (base_link):
- Длина: 0.3 м
- Ширина: 0.25 м
- Высота: 0.1 м

Колеса:
- Радиус: 0.065 м
- Ширина: 0.026 м
- База (расстояние между колесами): 0.238 м
- Колесная база (передние-задние): 0.17 м

Камера PTZ:
- Позиция: x=0.15, y=0, z=0.15 от base_link
- Размер: 0.05 x 0.05 x 0.05

Лидар MS200:
- Позиция: x=0, y=0, z=0.12 от base_link
- Форма: цилиндр, radius=0.04, length=0.05

IMU (MPU9250):
- Позиция: внутри корпуса, x=0, y=0, z=0.05
```

### Задание 5: Симулятор движения робота (дополнительно)

Создайте узел `robot_motion_simulator.py`:

**Требования:**
1. Подписывается на `/cmd_vel` (команды движения)
2. Вычисляет новую позицию робота на основе команд
3. Публикует трансформацию `odom` → `base_link`
4. Учитывает:
   - Линейную скорость (linear.x)
   - Угловую скорость (angular.z)
   - Время между обновлениями

**Это начало одометрии!**

### Задание 6: Создать launch-файл для полной системы (обязательно)

Создайте `robot_full_system.launch.py`:

**Должен запускать:**
1. Robot State Publisher (URDF)
2. Robot TF Broadcaster (динамические tf)
3. Battery Node (из прошлого занятия)
4. Motor Simulator (из прошлого занятия)
5. System Monitor (из прошлого занятия)
6. Foxglove Bridge
7. RViz2 (опционально)

### Задание 7: Документация (обязательно)

Создайте файл `TF_GUIDE.md`:

```markdown
# Руководство по системам координат нашего робота

## Дерево фреймов

[Нарисуйте схему дерева фреймов]

## Описание фреймов

### map
- Глобальная система координат
- Не двигается
- Используется для навигации

### odom
- Одометрия
- Начало - точка старта робота
- Дрейфует со временем

### base_link
- Центр робота
- Начало координат для всех частей робота

[И так далее для каждого фрейма]

## Примеры использования

### Как узнать позицию камеры в системе map?
```bash
ros2 run tf2_ros tf2_echo map camera_link
```

### Как трансформировать точку?
[Пример кода]
```

### Задание 8: Git (обязательно)

1. Создайте ветку `lesson-6-tf`
2. Закоммитьте все изменения:
   - URDF файлы
   - Новые узлы
   - Launch файлы
   - Документация
3. Напишите понятные commit messages
4. Запушьте в GitLab

### Задание 9: Подготовка к следующему занятию

**Изучить:**

1. **Кинематика робота:**
   - https://docs.ros.org/en/humble/Tutorials/Intermediate/URDF/Using-URDF-with-Robot-State-Publisher.html

2. **Одометрия:**
   - Что такое одометрия?
   - Как вычислять позицию робота по скорости колес?
   - Источники ошибок одометрии

3. **Sensor Fusion:**
   - Объединение данных с нескольких сенсоров
   - IMU + Одометрия

**Вопросы для самопроверки:**
- Что такое одометрия?
- Как вычислить новую позицию робота, зная скорость?
- Почему одометрия накапливает ошибку?
- Зачем нужен IMU?

---

## Справочные материалы

### Полезные команды tf2

```bash
# Просмотр трансформации в реальном времени
ros2 run tf2_ros tf2_echo <source> <target>

# Создание PDF с деревом фреймов
ros2 run tf2_tools view_frames

# Мониторинг трансформации
ros2 run tf2_ros tf2_monitor <source> <target>

# GUI для просмотра дерева
ros2 run rqt_tf_tree rqt_tf_tree

# Публикация статической трансформации
ros2 run tf2_ros static_transform_publisher x y z yaw pitch roll parent child
```

### Шаблон URDF звена

```xml
<link name="my_link">
  <!-- Визуальная геометрия -->
  <visual>
    <origin xyz="0 0 0" rpy="0 0 0"/>
    <geometry>
      <box size="1 1 1"/>
    </geometry>
    <material name="blue">
      <color rgba="0 0 1 1"/>
    </material>
  </visual>
  
  <!-- Геометрия столкновений -->
  <collision>
    <origin xyz="0 0 0" rpy="0 0 0"/>
    <geometry>
      <box size="1 1 1"/>
    </geometry>
  </collision>
  
  <!-- Физические свойства -->
  <inertial>
    <origin xyz="0 0 0" rpy="0 0 0"/>
    <mass value="1.0"/>
    <inertia ixx="1.0" ixy="0.0" ixz="0.0"
             iyy="1.0" iyz="0.0" izz="1.0"/>
  </inertial>
</link>
```

### Шаблон URDF сустава

```xml
<joint name="my_joint" type="fixed">
  <parent link="parent_link"/>
  <child link="child_link"/>
  <origin xyz="0 0 0" rpy="0 0 0"/>
  
  <!-- Для подвижных суставов: -->
  <axis xyz="0 0 1"/>
  <limit lower="-3.14" upper="3.14" 
         effort="10.0" velocity="1.0"/>
</joint>
```

### Конвертация углов

```python
import math

# Градусы в радианы
def deg_to_rad(degrees):
    return degrees * math.pi / 180.0

# Радианы в градусы
def rad_to_deg(radians):
    return radians * 180.0 / math.pi

# Примеры
deg_to_rad(90)   # 1.5708 (π/2)
deg_to_rad(180)  # 3.14159 (π)
deg_to_rad(360)  # 6.28318 (2π)
```

### Quaternion ↔ Euler

```python
from tf_transformations import quaternion_from_euler, euler_from_quaternion

# Euler → Quaternion
roll, pitch, yaw = 0.0, 0.0, math.pi/4  # 45° поворот
q = quaternion_from_euler(roll, pitch, yaw)
# q = [x, y, z, w]

# Quaternion → Euler
q = [0, 0, 0.382, 0.924]
euler = euler_from_quaternion(q)
# euler = (roll, pitch, yaw)
```

---

## Материалы для занятия

### Оборудование
- Ноутбуки с Docker контейнерами
- Проектор для демонстрации RViz2 и Foxglove
- Доступ к интернету (для Foxglove веб-версии)

### Подготовка преподавателя
1. Проверить, что все пакеты установлены
2. Подготовить готовый URDF на случай проблем у студентов
3. Создать примерную раскладку Foxglove для демонстрации
4. Подготовить визуальные материалы (схемы фреймов)

### Файлы для раздачи
- Шаблон URDF
- Пример launch-файла
- Скрипт проверки tf

---

## Заметки для преподавателя

### Типичные проблемы и решения

**1. URDF не парсится**

```bash
# Проверка синтаксиса
check_urdf simple_robot.urdf

# Частые ошибки:
# - Незакрытые теги
# - Неправильные имена фреймов (пробелы, спецсимволы)
# - Отрицательные размеры
# - Неправильный quaternion (должен быть нормализован)
```

**2. Robot State Publisher не запускается**

```bash
# Проверить, что пакет установлен
ros2 pkg list | grep robot_state_publisher

# Проверить, что URDF файл найден
ros2 pkg prefix my_robot_controller
```

**3. В RViz2 не видно робота**

Проверить:
- Fixed Frame установлен правильно (base_link)
- RobotModel добавлен в дисплеи
- robot_state_publisher запущен
- Нет ошибок в логах

```bash
# Проверить топики
ros2 topic list | grep robot_description

# Проверить tf
ros2 run tf2_ros tf2_echo base_link camera_link
```

**4. Foxglove не подключается**

```bash
# Проверить, что foxglove_bridge запущен
ros2 node list | grep foxglove

# Проверить порт
netstat -an | grep 8765

# Перезапустить bridge
ros2 run foxglove_bridge foxglove_bridge --ros-args -p port:=8765
```

**5. Колеса не вращаются**

- Joint State Publisher GUI запущен?
- Тип сустава `continuous`?
- Ось (axis) указана правильно?

### Управление временем

**Если опережаем:**
- Показать более сложный URDF с меш-моделями
- Рассказать про Gazebo симуляцию
- Начать тему одометрии
- Показать параметры robot_state_publisher

**Если отстаем:**
- Пропустить детальный разбор quaternion
- Показать готовый URDF вместо пошагового создания
- Упростить Foxglove (только 3D панель)
- Домашнее задание: изучить RViz2 самостоятельно

### Дифференциация

**Сильные студенты:**
- Создать робота с подвижной рукой (revolute joints)
- Добавить камеру с pan-tilt механизмом
- Изучить xacro (макросы для URDF)
- Начать работу с меш-моделями

**Слабые студенты:**
- Дать готовый шаблон URDF
- Работать в паре с сильным
- Только базовые задания (1-2)
- Больше времени на объяснение координат

### Критерии успеха

**Минимум (все студенты):**
- [ ] Понимают, что такое системы координат
- [ ] Запустили RViz2 с моделью робота
- [ ] Видят дерево tf
- [ ] Могут добавить простое звено в URDF

**Целевой уровень (80%+):**
- [ ] Создали полный URDF с несколькими звеньями
- [ ] Запустили Foxglove Studio
- [ ] Понимают разницу между статическими и динамическими tf
- [ ] Могут объяснить иерархию фреймов

**Продвинутый уровень (20%+):**
- [ ] Создали узел с динамическими трансформациями
- [ ] Добавили все компоненты реального робота в URDF
- [ ] Настроили комплексную раскладку в Foxglove
- [ ] Начали работу с одометрией

### Интерактивные элементы

**Демонстрация с роботом:**
1. Показать физическую модель робота (если есть)
2. Указать на каждый компонент и его фрейм
3. Объяснить, почему координаты важны

**Упражнение "Где объект?":**
```
Задача: На столе стоит кружка
- Опишите позицию кружки относительно двери
- Опишите позицию относительно окна
- Опишите относительно вашего стула

Вывод: Разные системы координат для одного объекта!
```

**Игра с координатами:**
- Студенты по очереди называют координату
- Другие должны показать руками направление
- Например: "x = 2, y = 0, z = 1" → вперед и вверх

---

## Связь с реальным роботом

**Покажите схему фреймов нашего робота:**

```
                      map
                       ↓
                      odom
                       ↓
                   base_link
          ┌────────┬────┴────┬─────────┐
          ↓        ↓         ↓         ↓
    lidar_link  camera_link  imu_link  wheels...
```

**Объясните применение:**

1. **Камера видит мяч:**
   - Координаты в camera_link: (2.0, 0.5, 0)
   - Трансформация → base_link
   - Робот знает, куда ехать!

2. **Лидар и камера видят один объект:**
   - Лидар: (3.0, 0.0, 0) в lidar_link
   - Камера: (2.5, 0.2, 0.1) в camera_link
   - Трансформация → base_link
   - Проверка: это один объект?

3. **Навигация:**
   - Робот в (5, 3) на карте (map)
   - Цель в (8, 7) на карте (map)
   - Трансформация map → base_link
   - Вычисление: куда ехать?

---

## Мотивационные моменты

**В начале:**
"Сегодня вы узнаете, как робот понимает, где он находится и где находятся все его части. Это фундамент для навигации, манипуляции, компьютерного зрения - всего!"

**В середине:**
"Посмотрите на RViz2 - вы только что создали 3D модель робота! Это то же самое, что делают инженеры в Boston Dynamics, Tesla, Yandex."

**При работе с Foxglove:**
"Foxglove Studio - это тот же инструмент, который используют профессиональные робототехники для отладки реальных роботов. Вы работаете с industry-standard технологиями!"

**В конце:**
"Вы создали полное описание робота и систему координат. Теперь робот 'знает' свою геометрию. На следующем занятии мы научим его двигаться, используя эту информацию!"

---

## Дополнительные ресурсы

### Видео
- URDF Tutorials: https://www.youtube.com/watch?v=CwdbsvcpOHM
- TF2 Explained: https://www.youtube.com/watch?v=QyvHhY4Y_Y8
- Foxglove Studio Guide: https://www.youtube.com/watch?v=xth7-7NZ8FU

### Документация
- URDF: http://wiki.ros.org/urdf/Tutorials
- TF2: https://docs.ros.org/en/humble/Tutorials/Intermediate/Tf2/Introduction-To-Tf2.html
- Foxglove: https://docs.foxglove.dev/

### Интерактивные инструменты
- URDF Visualizer Online: https://mymodelrobot.appspot.com/
- TF Tree Generator: https://wiki.ros.org/tf2/Tutorials
- Quaternion Calculator: https://quaternions.online/

---
