# План занятия 10: SLAM — теория и алгоритмы

## Цели занятия

### Обучающие:
- Понять проблему одновременной локализации и картографирования (SLAM)
- Изучить основные алгоритмы SLAM и их особенности
- Освоить настройку и запуск SLAM Toolbox в ROS 2
- Научиться строить карту помещения с использованием лидара
- Понять формат карт в ROS 2 (OccupancyGrid)

### Развивающие:
- Развить понимание вероятностных методов в робототехнике
- Сформировать навыки работы с картографическими системами
- Научиться оценивать качество построенной карты
- Освоить методы отладки SLAM

### Воспитательные:
- Развить понимание сложности задач робототехники
- Укрепить навыки терпеливой настройки параметров
- Сформировать системный подход к решению инженерных задач

---

## Структура занятия (90 минут)

### 1. Проверка домашнего задания и повторение (10 мин)

#### 1.1 Быстрый опрос
- Кто создал детектор свободного пространства?
- Кто добавил tracking кластеров?
- Как работает евклидова кластеризация?

#### 1.2 Демонстрация лучших решений
- 1-2 команды показывают обработку лидарных данных
- Обсуждение подходов к фильтрации

#### 1.3 Ключевые вопросы для повторения
- Что публикует лидар в топик `/scan`?
- Как преобразовать полярные координаты в декартовые?
- Зачем нужна фильтрация лидарных данных?

**Переход:** "На прошлом занятии мы научились обрабатывать данные лидара — видеть препятствия вокруг робота. Но это только один кадр! Сегодня мы научим робота запоминать всё, что он видит, и строить карту помещения. Это называется SLAM!"

---

### 2. Теория SLAM (20 мин)

#### 2.1 Проблема SLAM

**Что такое SLAM:**
- **S**imultaneous **L**ocalization **A**nd **M**apping
- Одновременная локализация и картографирование
- Одна из фундаментальных проблем робототехники

**Проблема курицы и яйца:**

```
┌─────────────────────────────────────────────────────┐
│                  ПАРАДОКС SLAM                      │
├─────────────────────────────────────────────────────┤
│                                                     │
│  Чтобы построить карту → нужно знать, где робот    │
│                    ↓                                │
│  Чтобы знать, где робот → нужна карта              │
│                    ↓                                │
│            ЗАМКНУТЫЙ КРУГ!                          │
│                                                     │
│  Решение: решать ОБЕ задачи ОДНОВРЕМЕННО           │
│           используя вероятностные методы           │
│                                                     │
└─────────────────────────────────────────────────────┘
```

**Аналогия:**
```
Представьте: вы в тёмной незнакомой комнате с фонариком.
- Фонарик освещает только маленький участок (как лидар)
- Вы не знаете, где стены (нет карты)
- Вы не знаете, где стоите (нет локализации)

Что делаете:
1. Светите вокруг, запоминаете что видите
2. Делаете шаг, снова светите
3. Сопоставляете: "Этот угол я уже видел!"
4. Постепенно строите ментальную карту

Это и есть SLAM!
```

**Формальная постановка:**

```
Дано:
├── Управляющие команды u₁, u₂, ..., uₜ (одометрия)
├── Наблюдения z₁, z₂, ..., zₜ (лидар)
└── Начальная позиция x₀ (обычно [0, 0, 0])

Найти:
├── Карту m (occupancy grid)
└── Траекторию x₁, x₂, ..., xₜ (позиции робота)

Математически:
p(x₁:ₜ, m | z₁:ₜ, u₁:ₜ)

Вероятность траектории и карты при данных
наблюдениях и командах управления
```

#### 2.2 Типы SLAM

**По типу карты:**

| Тип карты | Описание | Применение |
|-----------|----------|------------|
| **Occupancy Grid** | Сетка ячеек (занято/свободно) | Навигация внутри помещений |
| **Feature-based** | Карта особых точек (углов, линий) | Визуальный SLAM |
| **Topological** | Граф мест и связей | Большие пространства |
| **3D Point Cloud** | Облако точек | Автономные автомобили |

**По алгоритму:**

```
SLAM алгоритмы
├── Фильтры
│   ├── EKF-SLAM (Extended Kalman Filter)
│   │   └── Точный, но O(n²) по памяти
│   └── Particle Filter SLAM (FastSLAM)
│       └── Масштабируемый, вероятностный
│
├── Оптимизация графа (Graph-based)
│   ├── g2o, GTSAM
│   └── Самый точный, но требует много памяти
│
└── Scan Matching
    ├── ICP (Iterative Closest Point)
    └── Correlative Scan Matching
```

#### 2.3 Как работает 2D SLAM

**Основные компоненты:**

```
┌─────────────────────────────────────────────────────────┐
│                    2D SLAM PIPELINE                     │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Лидар (/scan)  ──────┐                                │
│                       ↓                                 │
│              ┌────────────────┐                        │
│              │ Scan Matching  │ ← Сравнение сканов     │
│              └───────┬────────┘                        │
│                      ↓                                  │
│  Одометрия   ──→ ┌────────────────┐                    │
│  (/odom)         │ Pose Estimation │ ← Оценка позиции  │
│                  └───────┬────────┘                    │
│                          ↓                              │
│              ┌────────────────────┐                    │
│              │ Map Update         │ ← Обновление карты │
│              └───────┬────────────┘                    │
│                      ↓                                  │
│              ┌────────────────────┐                    │
│              │ Loop Closure       │ ← Замыкание петель │
│              └───────┬────────────┘                    │
│                      ↓                                  │
│              /map (OccupancyGrid)                      │
│              /tf (map → odom)                          │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

**1. Scan Matching (сопоставление сканов):**

```
Скан в момент t:        Скан в момент t+1:
     ●●●●●                    ●●●●●
   ●       ●                ●       ●
  ●         ●              ●         ●
  ●    R    ●      →       ●    R    ●
  ●         ●              ●         ●
   ●       ●                ●       ●
     ●●●●●                    ●●●●●

Вопрос: На сколько сдвинулся робот R?

Алгоритм:
1. Взять скан t
2. Сдвинуть/повернуть скан t+1
3. Найти трансформацию, при которой сканы совпадают
4. Это и есть движение робота!
```

**2. Loop Closure (замыкание петель):**

```
Без loop closure:          С loop closure:
                           
    ┌───────┐                 ┌───────┐
    │       │                 │       │
    │   ┌───┘                 │   ┌───┘
    │   │                     │   │
    │   └───→ Дрейф!          │   └───┐
    │         ↓               │       │
    └─────────┘               └───────┘
          ↑                       ↑
    Карта не замкнулась     Робот узнал место,
                            карта исправлена!

Loop closure:
- Робот узнаёт ранее посещённое место
- Исправляет накопленную ошибку одометрии
- Критически важен для больших карт
```

#### 2.4 Формат карты OccupancyGrid

**Структура сообщения nav_msgs/OccupancyGrid:**

```python
# nav_msgs/msg/OccupancyGrid

Header header              # Метаданные
MapMetaData info           # Информация о карте
int8[] data                # Данные карты (массив ячеек)

# MapMetaData:
float32 resolution         # Размер ячейки в метрах (например, 0.05 = 5 см)
uint32 width               # Ширина карты в ячейках
uint32 height              # Высота карты в ячейках
Pose origin                # Позиция угла карты в мире

# Значения ячеек:
# -1  = неизвестно (серый)
# 0   = свободно (белый)
# 100 = занято (чёрный)
# 1-99 = вероятность занятости (градации серого)
```

**Пример карты 10×10:**

```
Значения ячеек:           Визуализация:
                          
100 100 100 100 100       ■ ■ ■ ■ ■
100   0   0   0 100       ■ □ □ □ ■
100   0  -1  -1 100       ■ □ ░ ░ ■
100   0  -1  -1 100       ■ □ ░ ░ ■
100 100 100 100 100       ■ ■ ■ ■ ■

■ = 100 (занято/стена)
□ = 0 (свободно)
░ = -1 (неизвестно)
```

---

### 3. Часть 1: Установка и настройка SLAM Toolbox (15 мин)

#### 3.1 Что такое SLAM Toolbox

**SLAM Toolbox — стандартный пакет SLAM для ROS 2:**
- Разработан Steve Macenski (Navigation2 maintainer)
- Поддерживает online (реальное время) и offline SLAM
- Использует Karto SLAM с улучшениями
- Хорошо работает с 2D лидарами
- Поддерживает сохранение/загрузку карт

**Режимы работы:**

| Режим | Описание | Когда использовать |
|-------|----------|-------------------|
| **mapping** | Построение новой карты | Первое исследование |
| **localization** | Локализация на готовой карте | Когда карта уже есть |
| **lifelong** | Непрерывное обновление карты | Изменяющаяся среда |

#### 3.2 Установка SLAM Toolbox

```bash
# SLAM Toolbox уже установлен в нашем контейнере
# Проверим:
ros2 pkg list | grep slam

# Если нет — устанавливаем:
sudo apt update
sudo apt install ros-humble-slam-toolbox
```

#### 3.3 Создание конфигурационного файла

```bash
cd ~/ros2_ws/src/my_robot_controller
mkdir -p config
touch config/slam_toolbox_params.yaml
```

**Код config/slam_toolbox_params.yaml:**

```yaml
# Конфигурация SLAM Toolbox для нашего робота
# Оптимизировано для LDROBOT D500 и симуляции

slam_toolbox:
  ros__parameters:
    # ═══════════════════════════════════════════════════
    # ОСНОВНЫЕ ПАРАМЕТРЫ
    # ═══════════════════════════════════════════════════
    
    # Режим работы: mapping, localization, lifelong
    mode: mapping
    
    # Частота обработки (Hz)
    # Не выше частоты лидара (10 Hz для D500)
    transform_publish_period: 0.02  # 50 Hz для TF
    map_update_interval: 0.5        # Обновление карты каждые 0.5 сек
    
    # Имена фреймов
    odom_frame: odom
    map_frame: map
    base_frame: base_link
    scan_topic: /scan
    
    # ═══════════════════════════════════════════════════
    # ПАРАМЕТРЫ СКАНЕРА (LDROBOT D500)
    # ═══════════════════════════════════════════════════
    
    # Максимальная дальность лидара
    max_laser_range: 12.0  # D500: до 12 метров
    
    # Минимальная дальность (отсечь шум вблизи)
    minimum_travel_distance: 0.3  # Минимум 30 см между сканами
    minimum_travel_heading: 0.3   # Минимум 0.3 рад (~17°) поворота
    
    # ═══════════════════════════════════════════════════
    # ПАРАМЕТРЫ SCAN MATCHING
    # ═══════════════════════════════════════════════════
    
    # Размер окна поиска для сопоставления сканов
    scan_buffer_size: 10
    scan_buffer_maximum_scan_distance: 10.0
    
    # Корреляционное сопоставление
    link_match_minimum_response_fine: 0.1
    link_scan_maximum_distance: 1.5
    
    # Параметры оптимизации
    loop_search_maximum_distance: 3.0
    do_loop_closing: true
    loop_match_minimum_chain_size: 10
    loop_match_maximum_variance_coarse: 3.0
    loop_match_minimum_response_coarse: 0.35
    loop_match_minimum_response_fine: 0.45
    
    # ═══════════════════════════════════════════════════
    # ПАРАМЕТРЫ КАРТЫ
    # ═══════════════════════════════════════════════════
    
    # Разрешение карты (метров на ячейку)
    resolution: 0.05  # 5 см — хороший баланс точности и памяти
    
    # Порог занятости для ячеек
    # Ячейка считается занятой, если вероятность > 0.65
    # Ячейка считается свободной, если вероятность < 0.35
    
    # ═══════════════════════════════════════════════════
    # ПАРАМЕТРЫ TF
    # ═══════════════════════════════════════════════════
    
    # Публиковать трансформацию map → odom
    use_map_saver: true
    
    # Тайм-аут для TF (секунды)
    transform_timeout: 0.2
    tf_buffer_duration: 30.0
    
    # ═══════════════════════════════════════════════════
    # РЕЖИМ СИМУЛЯЦИИ
    # ═══════════════════════════════════════════════════
    
    # Использовать время симуляции
    use_sim_time: false
    
    # Дебаг
    debug_logging: false
```

#### 3.4 Объяснение ключевых параметров

**minimum_travel_distance и minimum_travel_heading:**

```
Проблема: слишком много сканов = медленная работа
Решение: обрабатывать скан только после значительного движения

minimum_travel_distance: 0.3  # Робот должен проехать 30+ см
minimum_travel_heading: 0.3   # Или повернуться на 17+ градусов

Если робот стоит на месте — сканы игнорируются
```

**resolution (разрешение карты):**

```
resolution: 0.05 означает 1 ячейка = 5×5 см

Карта комнаты 10×10 м:
- 0.05 м/ячейку → 200×200 = 40,000 ячеек (норм)
- 0.01 м/ячейку → 1000×1000 = 1,000,000 ячеек (много!)

Рекомендации:
- 0.05 м — стандартное для навигации
- 0.02 м — высокая точность (больше памяти)
- 0.1 м — большие пространства
```

**loop_closing (замыкание петель):**

```
do_loop_closing: true — включить распознавание мест

loop_search_maximum_distance: 3.0
  → Искать совпадения в радиусе 3 метров

loop_match_minimum_response_fine: 0.45
  → Порог уверенности для подтверждения loop closure
  → Выше = меньше ложных срабатываний, но можно пропустить
```

---

### 4. Часть 2: Улучшенный симулятор для SLAM (15 мин)

#### 4.1 Создание виртуальной квартиры

Для тестирования SLAM нам нужна более сложная среда:

```bash
cd ~/ros2_ws/src/my_robot_controller/my_robot_controller
touch slam_world_simulator.py
chmod +x slam_world_simulator.py
```

**Код slam_world_simulator.py:**

```python
#!/usr/bin/env python3
"""
Симулятор виртуальной квартиры для тестирования SLAM.
Включает несколько комнат, коридоры, мебель.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist, TransformStamped
from tf2_ros import TransformBroadcaster
import math
import random


class SlamWorldSimulator(Node):
    """
    Симулятор квартиры с лидаром и одометрией для тестирования SLAM.
    """
    
    def __init__(self):
        super().__init__('slam_world_simulator')
        
        # ═══════════════════════════════════════════════════
        # ПАРАМЕТРЫ ЛИДАРА D500
        # ═══════════════════════════════════════════════════
        self.angle_min = 0.0
        self.angle_max = 2 * math.pi
        self.angle_increment = math.radians(0.5)
        self.num_readings = 720
        self.range_min = 0.1
        self.range_max = 12.0
        self.noise_std = 0.02
        
        # ═══════════════════════════════════════════════════
        # ПОЗИЦИЯ РОБОТА
        # ═══════════════════════════════════════════════════
        self.robot_x = 2.0
        self.robot_y = 2.0
        self.robot_theta = 0.0
        self.robot_vx = 0.0
        self.robot_vtheta = 0.0
        
        # ═══════════════════════════════════════════════════
        # ГЕОМЕТРИЯ КВАРТИРЫ
        # ═══════════════════════════════════════════════════
        
        # Внешние стены (квартира 12×10 метров)
        self.walls = [
            # Внешний периметр
            (0.0, 0.0, 12.0, 0.0),    # Нижняя стена
            (12.0, 0.0, 12.0, 10.0),  # Правая стена
            (12.0, 10.0, 0.0, 10.0),  # Верхняя стена
            (0.0, 10.0, 0.0, 0.0),    # Левая стена
            
            # Комната 1 (гостиная) - левый нижний угол
            (0.0, 4.0, 4.5, 4.0),     # Стена с проёмом
            (5.5, 4.0, 6.0, 4.0),     # Продолжение стены
            
            # Комната 2 (спальня) - правый нижний угол  
            (6.0, 0.0, 6.0, 3.5),     # Вертикальная стена
            (6.0, 4.5, 6.0, 5.0),     # Стена над дверью
            
            # Комната 3 (кухня) - левый верхний угол
            (0.0, 6.0, 4.0, 6.0),     # Горизонтальная стена
            (4.0, 6.0, 4.0, 10.0),    # Вертикальная стена
            
            # Коридор и ванная - правая часть
            (8.0, 5.0, 8.0, 10.0),    # Стена коридора
            (8.0, 5.0, 12.0, 5.0),    # Горизонтальная стена
        ]
        
        # Мебель и препятствия (круги и прямоугольники)
        self.obstacles = [
            # Гостиная - диван и стол
            {'type': 'rect', 'x': 1.0, 'y': 1.0, 'w': 2.0, 'h': 0.8},  # Диван
            {'type': 'circle', 'x': 2.5, 'y': 2.5, 'r': 0.4},          # Журнальный стол
            
            # Спальня - кровать
            {'type': 'rect', 'x': 8.0, 'y': 1.0, 'w': 2.0, 'h': 1.5},  # Кровать
            
            # Кухня - стол и холодильник
            {'type': 'rect', 'x': 1.0, 'y': 7.5, 'w': 1.2, 'h': 1.2},  # Стол
            {'type': 'rect', 'x': 0.1, 'y': 9.0, 'w': 0.7, 'h': 0.7},  # Холодильник
            
            # Коридор - шкаф
            {'type': 'rect', 'x': 9.0, 'y': 6.0, 'w': 1.0, 'h': 2.0},  # Шкаф
        ]
        
        # ═══════════════════════════════════════════════════
        # ROS 2 ИНТЕРФЕЙСЫ
        # ═══════════════════════════════════════════════════
        
        # Publishers
        self.scan_pub = self.create_publisher(LaserScan, '/scan', 10)
        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)
        
        # Subscriber для управления
        self.cmd_sub = self.create_subscription(
            Twist, '/cmd_vel', self.cmd_callback, 10)
        
        # TF broadcaster
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # Таймеры
        self.scan_timer = self.create_timer(0.1, self.publish_scan)    # 10 Hz
        self.odom_timer = self.create_timer(0.02, self.update_odom)    # 50 Hz
        
        self.last_time = self.get_clock().now()
        
        self.get_logger().info('SLAM World Simulator started')
        self.get_logger().info('Apartment size: 12×10 meters')
        self.get_logger().info(f'Robot start position: ({self.robot_x}, {self.robot_y})')
    
    def cmd_callback(self, msg):
        """Обработка команд управления."""
        self.robot_vx = msg.linear.x
        self.robot_vtheta = msg.angular.z
    
    def update_odom(self):
        """Обновление позиции робота и публикация одометрии."""
        current_time = self.get_clock().now()
        dt = (current_time - self.last_time).nanoseconds / 1e9
        self.last_time = current_time
        
        # Обновляем позицию
        if abs(self.robot_vtheta) < 0.001:
            # Движение по прямой
            self.robot_x += self.robot_vx * math.cos(self.robot_theta) * dt
            self.robot_y += self.robot_vx * math.sin(self.robot_theta) * dt
        else:
            # Движение по дуге
            radius = self.robot_vx / self.robot_vtheta
            self.robot_x += radius * (math.sin(self.robot_theta + self.robot_vtheta * dt) - 
                                      math.sin(self.robot_theta))
            self.robot_y += radius * (math.cos(self.robot_theta) - 
                                      math.cos(self.robot_theta + self.robot_vtheta * dt))
        
        self.robot_theta += self.robot_vtheta * dt
        
        # Нормализация угла
        while self.robot_theta > math.pi:
            self.robot_theta -= 2 * math.pi
        while self.robot_theta < -math.pi:
            self.robot_theta += 2 * math.pi
        
        # Проверка столкновений (простая)
        self.robot_x = max(0.3, min(11.7, self.robot_x))
        self.robot_y = max(0.3, min(9.7, self.robot_y))
        
        # Публикация одометрии
        odom = Odometry()
        odom.header.stamp = current_time.to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_link'
        
        odom.pose.pose.position.x = self.robot_x
        odom.pose.pose.position.y = self.robot_y
        odom.pose.pose.position.z = 0.0
        
        # Кватернион из угла
        odom.pose.pose.orientation.z = math.sin(self.robot_theta / 2)
        odom.pose.pose.orientation.w = math.cos(self.robot_theta / 2)
        
        odom.twist.twist.linear.x = self.robot_vx
        odom.twist.twist.angular.z = self.robot_vtheta
        
        self.odom_pub.publish(odom)
        
        # TF: odom → base_link
        t = TransformStamped()
        t.header.stamp = current_time.to_msg()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_link'
        t.transform.translation.x = self.robot_x
        t.transform.translation.y = self.robot_y
        t.transform.translation.z = 0.0
        t.transform.rotation.z = math.sin(self.robot_theta / 2)
        t.transform.rotation.w = math.cos(self.robot_theta / 2)
        
        self.tf_broadcaster.sendTransform(t)
        
        # TF: base_link → laser_link (лидар в центре)
        t_laser = TransformStamped()
        t_laser.header.stamp = current_time.to_msg()
        t_laser.header.frame_id = 'base_link'
        t_laser.child_frame_id = 'laser_link'
        t_laser.transform.translation.z = 0.1
        t_laser.transform.rotation.w = 1.0
        
        self.tf_broadcaster.sendTransform(t_laser)
    
    def publish_scan(self):
        """Генерация и публикация лидарного скана."""
        ranges = []
        
        for i in range(self.num_readings):
            angle = self.angle_min + i * self.angle_increment
            world_angle = self.robot_theta + angle
            
            min_dist = self.range_max
            
            # Проверяем пересечение со стенами
            for wall in self.walls:
                dist = self.ray_line_intersection(
                    self.robot_x, self.robot_y,
                    world_angle,
                    wall[0], wall[1], wall[2], wall[3]
                )
                if dist is not None and dist < min_dist:
                    min_dist = dist
            
            # Проверяем пересечение с препятствиями
            for obs in self.obstacles:
                if obs['type'] == 'circle':
                    dist = self.ray_circle_intersection(
                        self.robot_x, self.robot_y,
                        world_angle,
                        obs['x'], obs['y'], obs['r']
                    )
                elif obs['type'] == 'rect':
                    dist = self.ray_rect_intersection(
                        self.robot_x, self.robot_y,
                        world_angle,
                        obs['x'], obs['y'], obs['w'], obs['h']
                    )
                
                if dist is not None and dist < min_dist:
                    min_dist = dist
            
            # Добавляем шум
            if min_dist < self.range_max:
                min_dist += random.gauss(0, self.noise_std)
                min_dist = max(self.range_min, min(self.range_max, min_dist))
            
            # Случайные пропуски (2%)
            if random.random() < 0.02:
                min_dist = float('inf')
            
            ranges.append(min_dist)
        
        # Публикуем скан
        scan = LaserScan()
        scan.header.stamp = self.get_clock().now().to_msg()
        scan.header.frame_id = 'laser_link'
        scan.angle_min = self.angle_min
        scan.angle_max = self.angle_max
        scan.angle_increment = self.angle_increment
        scan.time_increment = 0.0
        scan.scan_time = 0.1
        scan.range_min = self.range_min
        scan.range_max = self.range_max
        scan.ranges = ranges
        
        self.scan_pub.publish(scan)
    
    def ray_line_intersection(self, rx, ry, angle, x1, y1, x2, y2):
        """Пересечение луча с отрезком."""
        dx = math.cos(angle)
        dy = math.sin(angle)
        
        x3, y3 = rx, ry
        x4, y4 = rx + dx * 100, ry + dy * 100
        
        denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(denom) < 1e-10:
            return None
        
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
        u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom
        
        if 0 <= t <= 1 and u > 0:
            ix = x1 + t * (x2 - x1)
            iy = y1 + t * (y2 - y1)
            return math.sqrt((ix - rx)**2 + (iy - ry)**2)
        
        return None
    
    def ray_circle_intersection(self, rx, ry, angle, cx, cy, radius):
        """Пересечение луча с кругом."""
        dx = math.cos(angle)
        dy = math.sin(angle)
        
        fx = rx - cx
        fy = ry - cy
        
        a = dx * dx + dy * dy
        b = 2 * (fx * dx + fy * dy)
        c = fx * fx + fy * fy - radius * radius
        
        discriminant = b * b - 4 * a * c
        
        if discriminant < 0:
            return None
        
        discriminant = math.sqrt(discriminant)
        t1 = (-b - discriminant) / (2 * a)
        t2 = (-b + discriminant) / (2 * a)
        
        if t1 > 0:
            return t1
        if t2 > 0:
            return t2
        
        return None
    
    def ray_rect_intersection(self, rx, ry, angle, ox, oy, w, h):
        """Пересечение луча с прямоугольником."""
        # Прямоугольник как 4 отрезка
        edges = [
            (ox, oy, ox + w, oy),         # Нижняя
            (ox + w, oy, ox + w, oy + h), # Правая
            (ox + w, oy + h, ox, oy + h), # Верхняя
            (ox, oy + h, ox, oy),         # Левая
        ]
        
        min_dist = None
        for edge in edges:
            dist = self.ray_line_intersection(rx, ry, angle, *edge)
            if dist is not None:
                if min_dist is None or dist < min_dist:
                    min_dist = dist
        
        return min_dist


def main(args=None):
    rclpy.init(args=args)
    node = SlamWorldSimulator()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 4.2 Регистрация узла

Добавьте в `setup.py`:

```python
entry_points={
    'console_scripts': [
        # ... предыдущие узлы ...
        'slam_world_simulator = my_robot_controller.slam_world_simulator:main',
    ],
},
```

---

### 5. Часть 3: Запуск SLAM и построение карты (15 мин)

#### 5.1 Создание launch-файла для SLAM

```bash
cd ~/ros2_ws/src/my_robot_controller/launch
touch slam_mapping.launch.py
```

**Код slam_mapping.launch.py:**

```python
#!/usr/bin/env python3
"""
Launch-файл для построения карты с помощью SLAM Toolbox.
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    # Путь к конфигурации
    pkg_dir = get_package_share_directory('my_robot_controller')
    slam_params_file = os.path.join(pkg_dir, 'config', 'slam_toolbox_params.yaml')
    
    return LaunchDescription([
        # ═══════════════════════════════════════════════════
        # СИМУЛЯТОР МИРА
        # ═══════════════════════════════════════════════════
        Node(
            package='my_robot_controller',
            executable='slam_world_simulator',
            name='slam_world_simulator',
            output='screen',
        ),
        
        # ═══════════════════════════════════════════════════
        # SLAM TOOLBOX
        # ═══════════════════════════════════════════════════
        Node(
            package='slam_toolbox',
            executable='async_slam_toolbox_node',
            name='slam_toolbox',
            output='screen',
            parameters=[slam_params_file],
        ),
        
        # ═══════════════════════════════════════════════════
        # ВИЗУАЛИЗАЦИЯ В RVIZ
        # ═══════════════════════════════════════════════════
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', os.path.join(pkg_dir, 'config', 'slam.rviz')],
        ),
        
        # ═══════════════════════════════════════════════════
        # FOXGLOVE BRIDGE (опционально)
        # ═══════════════════════════════════════════════════
        Node(
            package='foxglove_bridge',
            executable='foxglove_bridge',
            name='foxglove_bridge',
            output='screen',
        ),
    ])
```

#### 5.2 Конфигурация RViz для SLAM

```bash
touch ~/ros2_ws/src/my_robot_controller/config/slam.rviz
```

**Минимальная конфигурация slam.rviz:**

```yaml
Panels:
  - Class: rviz_common/Displays
    Name: Displays
Visualization Manager:
  Displays:
    - Class: rviz_default_plugins/Grid
      Name: Grid
      Value: true
      
    - Class: rviz_default_plugins/TF
      Name: TF
      Value: true
      Show Names: true
      
    - Class: rviz_default_plugins/LaserScan
      Name: LaserScan
      Topic:
        Value: /scan
      Size (m): 0.03
      
    - Class: rviz_default_plugins/Map
      Name: Map
      Topic:
        Value: /map
      Color Scheme: map
      
    - Class: rviz_default_plugins/RobotModel
      Name: RobotModel
      Value: false
      
  Global Options:
    Fixed Frame: map
    Frame Rate: 30
```

#### 5.3 Запуск системы

```bash
# Терминал 1: Сборка
cd ~/ros2_ws
colcon build --packages-select my_robot_controller
source install/setup.bash

# Терминал 1: Запуск SLAM
ros2 launch my_robot_controller slam_mapping.launch.py
```

#### 5.4 Управление роботом для построения карты

```bash
# Терминал 2: Телеуправление клавиатурой
ros2 run teleop_twist_keyboard teleop_twist_keyboard

# Или публикация команд вручную:
# Вперед
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.3}}"

# Поворот налево
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{angular: {z: 0.5}}"

# Остановка
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}"
```

**Стратегия исследования для хорошей карты:**

```
1. Двигайтесь МЕДЛЕННО (0.2-0.3 м/с)
2. Поворачивайтесь ПЛАВНО
3. Исследуйте СИСТЕМАТИЧНО:
   
   ┌─────────────────────────┐
   │ →→→→→→→→→→→→→→→→→→→→→→ │
   │                       ↓ │
   │ ←←←←←←←←←←←←←←←←←←←←← │
   │ ↓                       │
   │ →→→→→→→→→→→→→→→→→→→→→→ │
   │                       ↓ │
   │ ←←←←←←←←←←←←←←←←←←←←← │
   └─────────────────────────┘
   
   "Газонокосилка" - эффективный паттерн

4. ОБЯЗАТЕЛЬНО вернитесь в начало!
   Это создаст loop closure и улучшит карту
```

---

### 6. Часть 4: Сохранение и анализ карты (10 мин)

#### 6.1 Сохранение карты

```bash
# Способ 1: Через map_saver (стандартный)
ros2 run nav2_map_server map_saver_cli -f ~/maps/my_apartment

# Способ 2: Через SLAM Toolbox service
ros2 service call /slam_toolbox/save_map slam_toolbox/srv/SaveMap \
  "{name: {data: '/home/user/maps/my_apartment'}}"

# Способ 3: Сериализация полного состояния SLAM
ros2 service call /slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph \
  "{filename: '/home/user/maps/my_apartment_full'}"
```

**Результат сохранения:**

```
~/maps/
├── my_apartment.pgm    # Изображение карты (grayscale)
├── my_apartment.yaml   # Метаданные карты
└── my_apartment.posegraph  # (если serialize) Граф поз для продолжения
```

#### 6.2 Формат файлов карты

**my_apartment.yaml:**

```yaml
image: my_apartment.pgm
mode: trinary
resolution: 0.05          # Метров на пиксель
origin: [-5.0, -5.0, 0.0] # Координаты левого нижнего угла [x, y, yaw]
negate: 0
occupied_thresh: 0.65     # Порог: пиксель занят
free_thresh: 0.25         # Порог: пиксель свободен
```

**Интерпретация .pgm файла:**

```
Значение пикселя:
├── 0 (чёрный)     → Занято (стена)
├── 205 (светло-серый) → Неизвестно
└── 254 (белый)    → Свободно

Формула:
occupied_probability = (255 - pixel_value) / 255

Пример:
- Пиксель 0   → probability = 1.0 (точно стена)
- Пиксель 127 → probability = 0.5 (неизвестно)
- Пиксель 254 → probability = 0.004 (точно свободно)
```

#### 6.3 Анализ качества карты

**Критерии хорошей карты:**

```
✅ ХОРОШАЯ КАРТА:
├── Стены — чёткие прямые линии
├── Углы — острые, не размытые
├── Нет "призраков" (двойных стен)
├── Минимум серых (неизвестных) зон внутри
└── Петли замкнуты корректно

❌ ПЛОХАЯ КАРТА:
├── Стены "плывут" или двоятся
├── Углы скруглённые
├── Видны наложения (не сработал loop closure)
├── Много серых пятен
└── Комнаты не соединяются правильно
```

**Визуализация проблем:**

```
Хорошо:                  Плохо (нет loop closure):
┌───────────┐            ┌───────────┐
│           │            │           │
│   ┌───┐   │            │   ┌───┐   │
│   │   │   │            │   │   │   │╲
│   └───┘   │            │   └───┘   │ ╲← Стена сместилась
│           │            │           │  ╲
└───────────┘            └───────────┘───╲

При возврате в начальную точку карта должна "замкнуться"!
```

---

### 7. Практическое задание в классе (5 мин)

**Задание: Построить карту одной комнаты**

1. Запустите SLAM систему
2. Исследуйте одну комнату виртуальной квартиры
3. Вернитесь в начальную точку (loop closure)
4. Сохраните карту
5. Проверьте качество: стены прямые? углы острые?

---

## Домашнее задание

### Задание 1: Полная карта квартиры (обязательно)

**Требования:**
- Постройте карту ВСЕЙ виртуальной квартиры
- Исследуйте все комнаты
- Выполните минимум 2 loop closure
- Сохраните карту в файл

**Критерии качества:**
- Все комнаты видны на карте
- Стены — прямые линии
- Нет двоящихся стен
- Проходы между комнатами чётко видны

### Задание 2: Эксперимент с параметрами (обязательно)

Измените параметры и сравните результаты:

**Эксперимент A: Разрешение карты**
```yaml
# Вариант 1
resolution: 0.02  # 2 см
# Вариант 2
resolution: 0.1   # 10 см
```

**Эксперимент B: Минимальное движение**
```yaml
# Вариант 1
minimum_travel_distance: 0.1  # 10 см
# Вариант 2
minimum_travel_distance: 0.5  # 50 см
```

**Отчёт:**
- Скриншоты карт для каждого варианта
- Сравнение качества и времени построения
- Выводы: какие параметры лучше для какого применения

### Задание 3: Карта с препятствиями (обязательно)

Модифицируйте `slam_world_simulator.py`:
- Добавьте 3-4 новых препятствия (мебель)
- Добавьте одну "дверь" (проём в стене)
- Постройте карту с новой конфигурацией

### Задание 4: Автономное исследование (дополнительно)

Создайте узел `explorer.py`:
- Автоматически исследует помещение
- Едет к ближайшей неизвестной области
- Избегает столкновений
- Останавливается, когда карта построена (нет серых зон)

**Подсказка:**
```python
# Найти направление к неизвестной области
# 1. Подписаться на /map
# 2. Найти границу между известным и неизвестным
# 3. Поехать к ближайшей точке границы
```

### Задание 5: Сравнение алгоритмов (дополнительно)

Попробуйте другой SLAM пакет:
- `ros-humble-cartographer-ros`
- Сравните качество карты с SLAM Toolbox
- Сравните использование CPU и памяти

### Задание 6: Документация (обязательно)

Создайте `SLAM_GUIDE.md`:
- Что такое SLAM и зачем он нужен
- Как настроить SLAM Toolbox
- Советы по построению хороших карт
- Типичные проблемы и решения

### Задание 7: Git (обязательно)

```bash
git checkout -b lesson-10-slam
git add .
git commit -m "Add SLAM: world simulator, config, launch file"
git push origin lesson-10-slam
```

### Задание 8: Подготовка к следующему занятию

**Изучить:**
- AMCL (Adaptive Monte Carlo Localization)
- Локализация на готовой карте
- Particle filter

**Вопросы для подготовки:**
- Чем локализация отличается от SLAM?
- Что такое "частицы" в AMCL?
- Зачем нужна начальная оценка позиции?

---

## Справочные материалы

### Команды SLAM Toolbox

```bash
# Сервисы SLAM Toolbox
ros2 service list | grep slam

# Сохранение карты
ros2 service call /slam_toolbox/save_map slam_toolbox/srv/SaveMap \
  "{name: {data: 'map_name'}}"

# Сериализация (для продолжения)
ros2 service call /slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph \
  "{filename: 'map_full'}"

# Десериализация (загрузка)
ros2 service call /slam_toolbox/deserialize_map slam_toolbox/srv/DeserializePoseGraph \
  "{filename: 'map_full', match_type: 1}"

# Пауза/возобновление SLAM
ros2 service call /slam_toolbox/pause_new_measurements std_srvs/srv/Empty
ros2 service call /slam_toolbox/resume_new_measurements std_srvs/srv/Empty
```

### Мониторинг SLAM

```bash
# Топики SLAM Toolbox
ros2 topic list | grep -E "map|slam"

# Частота обновления карты
ros2 topic hz /map

# Просмотр метаданных карты
ros2 topic echo /map --once | head -20

# TF дерево
ros2 run tf2_tools view_frames
```

### Формат OccupancyGrid

```bash
ros2 interface show nav_msgs/msg/OccupancyGrid

# Поля:
# - header: время и frame_id
# - info: MapMetaData (resolution, width, height, origin)
# - data: int8[] (значения ячеек -1, 0-100)
```

---

## Заметки для преподавателя

### Типичные проблемы

**1. SLAM не запускается:**
- Проверить TF: `ros2 run tf2_tools view_frames`
- Должна быть цепочка: odom → base_link → laser_link
- Проверить топик `/scan`: `ros2 topic echo /scan --once`

**2. Карта "плывёт" или двоится:**
- Слишком быстрое движение → замедлить робота
- Увеличить `minimum_travel_distance`
- Проверить качество одометрии

**3. Не происходит loop closure:**
- Нужно ТОЧНО вернуться в ту же точку
- Проверить параметр `do_loop_closing: true`
- Уменьшить `loop_match_minimum_response_fine`

**4. RViz не показывает карту:**
- Fixed Frame = "map"
- Добавить display типа "Map"
- Проверить топик: `/map`

### Критерии успеха

**Минимум (100%):**
- Запустили SLAM Toolbox
- Видят карту в RViz
- Понимают, что делает SLAM

**Целевой (80%):**
- Построили карту комнаты
- Сохранили карту в файл
- Понимают параметры SLAM Toolbox

**Продвинутый (20%):**
- Полная карта квартиры с loop closure
- Эксперименты с параметрами
- Автономное исследование

### Управление временем

**Если опережаем:**
- Показать Cartographer (альтернативный SLAM)
- Демонстрация 3D SLAM
- Начать тему AMCL

**Если отстаем:**
- Упростить симулятор (меньше комнат)
- Дать готовый launch-файл
- Пропустить эксперименты с параметрами

---

## Связь с реальным миром

**Где используется SLAM:**

**Роботы-пылесосы:**
- Построение карты квартиры
- Запоминание расположения комнат
- Эффективное покрытие площади

**Складские роботы (Amazon, Яндекс Маркет):**
- Картографирование складов площадью в тысячи м²
- Непрерывное обновление карт (новые стеллажи)

**Беспилотные автомобили:**
- HD-карты дорог
- Локализация с сантиметровой точностью
- Обновление карт в реальном времени

**Дроны:**
- Обследование зданий
- Поиск и спасение
- Инспекция инфраструктуры

---

## Мотивационные моменты

**В начале:**
"Сегодня мы дадим роботу память! До этого он видел мир, но сразу забывал. Теперь он будет запоминать всё, что видит, и строить карту — как человек, который исследует новый город."

**В середине:**
"SLAM — одна из самых сложных задач в робототехнике. Над ней работали лучшие учёные мира 30 лет! А вы сейчас запустите её за 5 минут благодаря ROS 2."

**В конце:**
"Поздравляю! Вы построили свою первую карту с помощью робота! На следующем занятии мы научим робота понимать, где он находится на этой карте — это называется локализация."