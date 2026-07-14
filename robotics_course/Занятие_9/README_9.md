# План занятия 8: Лидары и обработка данных

## Цели занятия

### Обучающие:
- Углубить понимание принципов работы 2D лидаров
- Научиться обрабатывать и фильтровать лидарные данные
- Освоить алгоритмы детекции препятствий и кластеризации
- Понять связь между лидарными данными и навигацией

### Развивающие:
- Развить навыки работы с облаками точек
- Сформировать понимание методов фильтрации сенсорных данных
- Научиться визуализировать и интерпретировать лидарные сканы
- Освоить практические приёмы обработки данных в реальном времени

### Воспитательные:
- Развить аналитическое мышление при работе с шумными данными
- Укрепить навыки отладки и тестирования алгоритмов
- Сформировать понимание ограничений сенсоров

---

## Структура занятия (90 минут)

### 1. Проверка домашнего задания и повторение (10 мин)

#### 1.1 Быстрый опрос
- Кто добавил калибровку систематических ошибок?
- Кто реализовал детектор проскальзывания?
- Как работает sensor fusion с IMU и энкодерами?

#### 1.2 Демонстрация лучших решений
- 1-2 команды показывают свою улучшенную одометрию
- Обсуждение подходов к калибровке

#### 1.3 Ключевые вопросы для повторения
- Какие источники ошибок есть в колёсной одометрии?
- Зачем объединять IMU и энкодеры?
- Что такое комплементарный фильтр?

**Переход:** "На прошлом занятии мы научились определять, где находится робот относительно старта. Но чтобы не врезаться в стену, нужно видеть окружающий мир. Сегодня — глаза робота: лидары!"

---

### 2. Теория лидаров (20 мин)

#### 2.1 Принцип работы лидара

**Что такое LiDAR:**
- **Li**ght **D**etection **A**nd **R**anging
- Лазерный дальномер, измеряющий расстояния по времени полёта света
- Аналог радара, но использует свет вместо радиоволн

**Принцип измерения (Time of Flight):**
```
         Лазерный луч
    ┌────────→●──────────┐
    │                    │ Препятствие
    │   d = c × t / 2    │
    │                    │
    └────────←●──────────┘
         Отражённый луч

где:
d - расстояние до препятствия
c - скорость света (≈3×10⁸ м/с)
t - время между отправкой и получением
```

**Типы лидаров:**

| Тип | Описание | Применение |
|-----|----------|------------|
| 2D лидар | Сканирование в одной плоскости (360°) | Навигация мобильных роботов |
| 3D лидар | Многослойное сканирование | Беспилотные автомобили |
| Solid-state | Без вращающихся частей | Новые беспилотники, ADAS |
| Flash LiDAR | Освещает всю сцену сразу | Короткие дистанции, дроны |

#### 2.2 Наш лидар LDROBOT D500

**Технические характеристики:**

```
┌─────────────────────────────────────────┐
│         LDROBOT D500 LiDAR              │
├─────────────────────────────────────────┤
│ Тип:           2D лазерный сканер       │
│ Дальность:     0.1 - 12 метров          │
│ Угол обзора:   360°                     │
│ Угловое разрешение: 0.5° (720 точек)    │
│ Частота сканирования: 10 Hz             │
│ Точность: ±30 мм (при d < 8м)           │
│ Интерфейс: UART (115200 baud)           │
│ Питание: 5V, 200mA                      │
│ Класс лазера: Class 1 (безопасен)       │
└─────────────────────────────────────────┘
```

**Принцип работы механического 2D лидара:**

```
        Вращающееся зеркало
              ┌───┐
    Лазер →   │ ╱ │  → Луч в пространство
              │╱  │
              └───┘
                ↻ Мотор вращает зеркало
                
Один оборот = 720 измерений = полный скан
10 оборотов/сек = 10 Hz
```

#### 2.3 Формат данных sensor_msgs/LaserScan

**Структура сообщения:**

```python
# sensor_msgs/msg/LaserScan

Header header          # Метаданные (время, frame_id)

float32 angle_min      # Начальный угол скана (рад)
float32 angle_max      # Конечный угол скана (рад)
float32 angle_increment # Шаг угла между лучами (рад)

float32 time_increment # Время между измерениями (сек)
float32 scan_time      # Время полного скана (сек)

float32 range_min      # Минимальная дальность (м)
float32 range_max      # Максимальная дальность (м)

float32[] ranges       # Массив расстояний (м)
float32[] intensities  # Массив интенсивностей (опционально)
```

**Пример данных D500:**

```python
angle_min = 0.0          # 0°
angle_max = 6.28318      # 360° (2π)
angle_increment = 0.00873 # 0.5° (π/360)

range_min = 0.1          # 10 см
range_max = 12.0         # 12 м

ranges = [2.5, 2.51, 2.49, ..., inf, ..., 3.2, ...]
# 720 значений, inf = нет отражения

intensities = [200, 198, 205, ..., 0, ..., 180, ...]
# Качество отражения (0-255)
```

**Интерпретация:**

```
           0° (вперёд)
             ↑
             │
    270° ←───●───→ 90°
      (лево) │ (право)
             ↓
           180° (назад)

Угол луча i = angle_min + i × angle_increment
Расстояние = ranges[i]

Точка в декартовых координатах:
x = ranges[i] × cos(angle)
y = ranges[i] × sin(angle)
```

#### 2.4 Особенности и ограничения

**Проблемы реальных лидаров:**

**1. Шум измерений:**
```
Реальные данные:  [2.50, 2.53, 2.48, 2.55, 2.47, ...]
Истинное значение: 2.50 м
Шум: ±3 см (стандартное отклонение)
```

**2. Ложные отражения (multipath):**
```
    Лидар         Зеркало
      ●──────────→┃
                  ┃→ Отражение в стену
                  
Результат: неверное расстояние
```

**3. Проблемы с материалами:**
- Чёрные поверхности → слабое отражение
- Стекло → проходит насквозь
- Зеркала → ложные отражения
- Вода → поглощает луч

**4. Слепые зоны:**
```
       Лидар
         ●
        ╱│╲
       ╱ │ ╲  ← Мёртвая зона
      ╱  │  ╲    (конус под лидаром)
     ───────────
     
Объекты ниже уровня лидара не видны!
```

---

### 3. Часть 1: Улучшенный симулятор лидара (15 мин)

#### 3.1 Реалистичная симуляция комнаты

Создаём симулятор с реалистичным окружением:

```bash
cd ~/ros2_ws/src/my_robot_controller/my_robot_controller
touch lidar_room_simulator.py
chmod +x lidar_room_simulator.py
```

**Код lidar_room_simulator.py:**

```python
#!/usr/bin/env python3
"""
Улучшенный симулятор лидара с реалистичной комнатой.
Включает стены, препятствия, двери и реалистичный шум.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import math
import random


class LidarRoomSimulator(Node):
    """
    Симулятор 2D лидара LDROBOT D500 в виртуальной комнате.
    """
    
    def __init__(self):
        super().__init__('lidar_room_simulator')
        
        # Параметры лидара D500
        self.angle_min = 0.0
        self.angle_max = 2 * math.pi
        self.angle_increment = math.radians(0.5)  # 0.5°
        self.num_readings = 720
        
        self.range_min = 0.1   # 10 см
        self.range_max = 12.0  # 12 м
        
        self.noise_std = 0.02  # Стандартный шум ±2 см
        self.miss_probability = 0.02  # 2% пропущенных точек
        
        # Позиция робота
        self.robot_x = 3.0
        self.robot_y = 2.0
        self.robot_theta = 0.0
        
        # Описание комнаты (5×4 метра)
        self.room_width = 5.0
        self.room_height = 4.0
        
        # Стены комнаты (линии: x1, y1, x2, y2)
        self.walls = [
            (0.0, 0.0, 5.0, 0.0),  # Нижняя
            (5.0, 0.0, 5.0, 4.0),  # Правая
            (5.0, 4.0, 0.0, 4.0),  # Верхняя
            (0.0, 4.0, 0.0, 0.0),  # Левая
        ]
        
        # Препятствия (круги: x, y, radius)
        self.obstacles = [
            (1.5, 1.5, 0.3),
            (3.5, 2.5, 0.4),
            (2.0, 3.0, 0.25),
        ]
        
        # ROS 2 интерфейсы
        self.scan_publisher = self.create_publisher(
            LaserScan, '/scan', 10)
        
        self.odom_subscriber = self.create_subscription(
            Odometry, '/odom/wheel', self.odom_callback, 10)
        
        self.cmd_subscriber = self.create_subscription(
            Twist, '/cmd_vel', self.cmd_callback, 10)
        
        # Таймер - 10 Hz
        self.timer = self.create_timer(0.1, self.publish_scan)
        
        self.get_logger().info('Lidar Room Simulator started')
        self.get_logger().info(f'Room size: {self.room_width}x{self.room_height}m')
    
    def odom_callback(self, msg):
        """Обновляем позицию робота из одометрии."""
        self.robot_x = msg.pose.pose.position.x + 3.0
        self.robot_y = msg.pose.pose.position.y + 2.0
        
        q = msg.pose.pose.orientation
        siny_cosp = 2 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1 - 2 * (q.y * q.y + q.z * q.z)
        self.robot_theta = math.atan2(siny_cosp, cosy_cosp)
    
    def cmd_callback(self, msg):
        """Простое обновление позиции из cmd_vel."""
        dt = 0.1
        self.robot_x += msg.linear.x * math.cos(self.robot_theta) * dt
        self.robot_y += msg.linear.x * math.sin(self.robot_theta) * dt
        self.robot_theta += msg.angular.z * dt
        
        # Ограничиваем в пределах комнаты
        self.robot_x = max(0.3, min(self.room_width - 0.3, self.robot_x))
        self.robot_y = max(0.3, min(self.room_height - 0.3, self.robot_y))
    
    def ray_line_intersection(self, ray_origin, ray_angle, line_start, line_end):
        """Вычисляет пересечение луча с отрезком."""
        rx, ry = ray_origin
        dx = math.cos(ray_angle)
        dy = math.sin(ray_angle)
        
        x1, y1 = line_start
        x2, y2 = line_end
        
        denom = dx * (y2 - y1) - dy * (x2 - x1)
        
        if abs(denom) < 1e-10:
            return None
        
        t = ((x1 - rx) * (y2 - y1) - (y1 - ry) * (x2 - x1)) / denom
        u = ((x1 - rx) * dy - (y1 - ry) * dx) / denom
        
        if t > 0 and 0 <= u <= 1:
            return t
        
        return None
    
    def ray_circle_intersection(self, ray_origin, ray_angle, circle_center, radius):
        """Вычисляет пересечение луча с кругом."""
        rx, ry = ray_origin
        dx = math.cos(ray_angle)
        dy = math.sin(ray_angle)
        
        cx, cy = circle_center
        
        fx = rx - cx
        fy = ry - cy
        
        a = dx * dx + dy * dy
        b = 2 * (fx * dx + fy * dy)
        c = fx * fx + fy * fy - radius * radius
        
        discriminant = b * b - 4 * a * c
        
        if discriminant < 0:
            return None
        
        sqrt_disc = math.sqrt(discriminant)
        t1 = (-b - sqrt_disc) / (2 * a)
        t2 = (-b + sqrt_disc) / (2 * a)
        
        if t1 > 0:
            return t1
        if t2 > 0:
            return t2
        
        return None
    
    def cast_ray(self, angle):
        """Бросает луч под заданным углом и возвращает расстояние."""
        global_angle = self.robot_theta + angle
        ray_origin = (self.robot_x, self.robot_y)
        
        min_distance = float('inf')
        
        # Проверяем пересечение со стенами
        for wall in self.walls:
            x1, y1, x2, y2 = wall
            dist = self.ray_line_intersection(
                ray_origin, global_angle,
                (x1, y1), (x2, y2)
            )
            if dist is not None and dist < min_distance:
                min_distance = dist
        
        # Проверяем пересечение с препятствиями
        for obs in self.obstacles:
            cx, cy, radius = obs
            dist = self.ray_circle_intersection(
                ray_origin, global_angle,
                (cx, cy), radius
            )
            if dist is not None and dist < min_distance:
                min_distance = dist
        
        return min_distance
    
    def publish_scan(self):
        """Генерирует и публикует лидарный скан."""
        scan = LaserScan()
        scan.header.stamp = self.get_clock().now().to_msg()
        scan.header.frame_id = 'laser_link'
        
        scan.angle_min = self.angle_min
        scan.angle_max = self.angle_max
        scan.angle_increment = self.angle_increment
        scan.time_increment = 0.1 / self.num_readings
        scan.scan_time = 0.1
        
        scan.range_min = self.range_min
        scan.range_max = self.range_max
        
        ranges = []
        intensities = []
        
        for i in range(self.num_readings):
            angle = self.angle_min + i * self.angle_increment
            
            distance = self.cast_ray(angle)
            
            if distance < self.range_min:
                distance = float('inf')
            elif distance > self.range_max:
                distance = float('inf')
            else:
                noise = random.gauss(0, self.noise_std)
                distance += noise
                distance = max(self.range_min, distance)
                
                if random.random() < self.miss_probability:
                    distance = float('inf')
            
            ranges.append(distance)
            
            if distance != float('inf'):
                intensity = max(50, 255 - int(distance * 20))
            else:
                intensity = 0
            intensities.append(float(intensity))
        
        scan.ranges = ranges
        scan.intensities = intensities
        
        self.scan_publisher.publish(scan)


def main(args=None):
    rclpy.init(args=args)
    node = LidarRoomSimulator()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 3.2 Объяснение алгоритма трассировки лучей

**Ray Casting (трассировка лучей):**

```
Для каждого угла θ от 0° до 360°:
    1. Вычисляем направление луча
    2. Для каждой стены:
       - Находим пересечение луч-отрезок
       - Запоминаем минимальное расстояние
    3. Для каждого препятствия:
       - Находим пересечение луч-круг
       - Обновляем минимальное расстояние
    4. Добавляем шум
    5. Записываем в массив ranges
```

---

### 4. Часть 2: Обработка лидарных данных (20 мин)

#### 4.1 Создание узла обработки

```bash
touch lidar_processor.py
chmod +x lidar_processor.py
```

**Код lidar_processor.py:**

```python
#!/usr/bin/env python3
"""
Обработка лидарных данных: фильтрация, кластеризация, детекция препятствий.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import ColorRGBA
from visualization_msgs.msg import Marker, MarkerArray
import math
import numpy as np
from collections import deque


class LidarProcessor(Node):
    """
    Узел обработки лидарных данных.
    
    Функции:
    - Фильтрация шумов (медианный фильтр)
    - Преобразование в декартовы координаты
    - Кластеризация точек (группировка препятствий)
    - Детекция ближайших препятствий
    """
    
    def __init__(self):
        super().__init__('lidar_processor')
        
        # Параметры обработки
        self.median_filter_size = 5
        self.cluster_threshold = 0.3
        self.min_cluster_size = 5
        self.danger_distance = 0.5
        self.warning_distance = 1.0
        
        # Статистика
        self.scan_count = 0
        
        # ROS 2 интерфейсы
        self.scan_sub = self.create_subscription(
            LaserScan, '/scan', self.scan_callback, 10)
        
        self.filtered_scan_pub = self.create_publisher(
            LaserScan, '/scan/filtered', 10)
        
        self.obstacles_pub = self.create_publisher(
            MarkerArray, '/obstacles', 10)
        
        self.get_logger().info('Lidar Processor started')
    
    def median_filter(self, ranges):
        """Применяет медианный фильтр к данным лидара."""
        filtered = []
        n = len(ranges)
        half_window = self.median_filter_size // 2
        
        for i in range(n):
            window = []
            for j in range(i - half_window, i + half_window + 1):
                idx = j % n
                r = ranges[idx]
                if not math.isinf(r) and not math.isnan(r):
                    window.append(r)
            
            if len(window) >= 3:
                window.sort()
                median = window[len(window) // 2]
                filtered.append(median)
            else:
                filtered.append(float('inf'))
        
        return filtered
    
    def polar_to_cartesian(self, ranges, angle_min, angle_increment):
        """Преобразует полярные координаты в декартовы."""
        points = []
        
        for i, r in enumerate(ranges):
            if math.isinf(r) or math.isnan(r):
                continue
            
            angle = angle_min + i * angle_increment
            x = r * math.cos(angle)
            y = r * math.sin(angle)
            points.append((x, y, i))
        
        return points
    
    def euclidean_cluster(self, points):
        """Кластеризация точек методом Евклидова расстояния."""
        if not points:
            return []
        
        points_array = np.array([(p[0], p[1]) for p in points])
        visited = [False] * len(points)
        clusters = []
        
        for i in range(len(points)):
            if visited[i]:
                continue
            
            cluster = []
            queue = [i]
            
            while queue:
                idx = queue.pop(0)
                if visited[idx]:
                    continue
                
                visited[idx] = True
                cluster.append(idx)
                
                for j in range(len(points)):
                    if visited[j]:
                        continue
                    
                    dist = np.linalg.norm(
                        points_array[idx] - points_array[j]
                    )
                    
                    if dist < self.cluster_threshold:
                        queue.append(j)
            
            if len(cluster) >= self.min_cluster_size:
                cluster_points = [points[idx] for idx in cluster]
                clusters.append(cluster_points)
        
        return clusters
    
    def compute_cluster_properties(self, cluster_points):
        """Вычисляет свойства кластера."""
        if not cluster_points:
            return None
        
        points = np.array([(p[0], p[1]) for p in cluster_points])
        
        centroid_x = np.mean(points[:, 0])
        centroid_y = np.mean(points[:, 1])
        
        distances = np.sqrt(points[:, 0]**2 + points[:, 1]**2)
        min_idx = np.argmin(distances)
        closest_distance = distances[min_idx]
        
        min_x, max_x = np.min(points[:, 0]), np.max(points[:, 0])
        min_y, max_y = np.min(points[:, 1]), np.max(points[:, 1])
        width = max_x - min_x
        height = max_y - min_y
        
        return {
            'centroid': (centroid_x, centroid_y),
            'closest_distance': closest_distance,
            'size': (width, height),
            'num_points': len(cluster_points)
        }
    
    def scan_callback(self, msg):
        """Главный callback обработки скана."""
        self.scan_count += 1
        
        # 1. Медианная фильтрация
        raw_ranges = list(msg.ranges)
        filtered_ranges = self.median_filter(raw_ranges)
        
        # Публикуем отфильтрованный скан
        filtered_msg = LaserScan()
        filtered_msg.header = msg.header
        filtered_msg.angle_min = msg.angle_min
        filtered_msg.angle_max = msg.angle_max
        filtered_msg.angle_increment = msg.angle_increment
        filtered_msg.time_increment = msg.time_increment
        filtered_msg.scan_time = msg.scan_time
        filtered_msg.range_min = msg.range_min
        filtered_msg.range_max = msg.range_max
        filtered_msg.ranges = filtered_ranges
        filtered_msg.intensities = list(msg.intensities) if msg.intensities else []
        
        self.filtered_scan_pub.publish(filtered_msg)
        
        # 2. Преобразование в декартовы координаты
        points = self.polar_to_cartesian(
            filtered_ranges, 
            msg.angle_min, 
            msg.angle_increment
        )
        
        # 3. Кластеризация
        clusters = self.euclidean_cluster(points)
        
        # Вычисляем свойства кластеров
        cluster_props = []
        for cluster in clusters:
            props = self.compute_cluster_properties(cluster)
            if props:
                cluster_props.append(props)
        
        # 4. Публикация визуализации препятствий
        self.publish_obstacle_markers(cluster_props, msg.header)
        
        # Логирование
        if self.scan_count % 10 == 0:
            self.get_logger().info(
                f'Scan #{self.scan_count}: '
                f'{len(points)} points, '
                f'{len(clusters)} clusters'
            )
            
            if cluster_props:
                closest = min(cluster_props, key=lambda x: x['closest_distance'])
                dist = closest['closest_distance']
                
                if dist < self.danger_distance:
                    self.get_logger().warn(f'DANGER! Obstacle at {dist:.2f}m')
                elif dist < self.warning_distance:
                    self.get_logger().info(f'Warning: Obstacle at {dist:.2f}m')
    
    def publish_obstacle_markers(self, cluster_props, header):
        """Публикует маркеры препятствий для RViz."""
        marker_array = MarkerArray()
        
        for i, props in enumerate(cluster_props):
            marker = Marker()
            marker.header = header
            marker.header.frame_id = 'laser_link'
            marker.ns = 'obstacles'
            marker.id = i
            marker.type = Marker.CYLINDER
            marker.action = Marker.ADD
            
            marker.pose.position.x = props['centroid'][0]
            marker.pose.position.y = props['centroid'][1]
            marker.pose.position.z = 0.1
            marker.pose.orientation.w = 1.0
            
            size = max(props['size'][0], props['size'][1], 0.1)
            marker.scale.x = size
            marker.scale.y = size
            marker.scale.z = 0.3
            
            dist = props['closest_distance']
            if dist < self.danger_distance:
                marker.color = ColorRGBA(r=1.0, g=0.0, b=0.0, a=0.8)
            elif dist < self.warning_distance:
                marker.color = ColorRGBA(r=1.0, g=0.5, b=0.0, a=0.6)
            else:
                marker.color = ColorRGBA(r=0.0, g=1.0, b=0.0, a=0.4)
            
            marker.lifetime.sec = 0
            marker.lifetime.nanosec = 200000000
            
            marker_array.markers.append(marker)
            
            # Текст с расстоянием
            text_marker = Marker()
            text_marker.header = header
            text_marker.header.frame_id = 'laser_link'
            text_marker.ns = 'distances'
            text_marker.id = i + 1000
            text_marker.type = Marker.TEXT_VIEW_FACING
            text_marker.action = Marker.ADD
            
            text_marker.pose.position.x = props['centroid'][0]
            text_marker.pose.position.y = props['centroid'][1]
            text_marker.pose.position.z = 0.4
            
            text_marker.text = f'{dist:.2f}m'
            text_marker.scale.z = 0.15
            text_marker.color = ColorRGBA(r=1.0, g=1.0, b=1.0, a=1.0)
            
            text_marker.lifetime.sec = 0
            text_marker.lifetime.nanosec = 200000000
            
            marker_array.markers.append(text_marker)
        
        self.obstacles_pub.publish(marker_array)


def main(args=None):
    rclpy.init(args=args)
    node = LidarProcessor()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 4.2 Объяснение алгоритмов

**1. Медианный фильтр:**

```
Входные данные:  [2.5, 15.0, 2.52, 2.48, 2.51]
                       ↑ выброс (шум)

Окно размера 5:  [2.5, 15.0, 2.52, 2.48, 2.51]
Сортировка:      [2.48, 2.5, 2.51, 2.52, 15.0]
Медиана:         2.51 ← центральный элемент

Результат: выброс удалён!
```

**2. Евклидова кластеризация:**

```
Точки:  A ● ● ● B     C ● ●     D ●
        ───────────   ─────     ──
        Кластер 1     Кластер 2  Кластер 3
        
Алгоритм:
1. Начинаем с A
2. Находим все точки ближе threshold → добавляем в кластер
3. Повторяем для новых точек
4. Когда новых нет — кластер готов
5. Переходим к следующей непосещённой точке
```

---

### 5. Часть 3: Визуализация в RViz и Foxglove (15 мин)

#### 5.1 Настройка RViz для лидара

**Запуск системы:**

```bash
# Терминал 1
ros2 run my_robot_controller lidar_room_simulator

# Терминал 2
ros2 run my_robot_controller lidar_processor

# Терминал 3
rviz2
```

**Настройка RViz:**

1. **Fixed Frame:** `laser_link`

2. **Добавить LaserScan (сырые данные):**
   - Add → By topic → /scan → LaserScan
   - Size: 0.03
   - Style: Points

3. **Добавить LaserScan (фильтрованные):**
   - Add → By topic → /scan/filtered → LaserScan
   - Size: 0.05
   - Color: Green

4. **Добавить MarkerArray (препятствия):**
   - Add → By topic → /obstacles → MarkerArray

#### 5.2 Тестирование управлением

```bash
# Движение вперёд
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}}"

# Поворот
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{angular: {z: 0.3}}"

# Остановка
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}"
```

---

### 6. Практическое задание в классе (5 мин)

**Задание: Модификация порога опасности**

1. Измените `danger_distance` на 0.3 м
2. Измените `warning_distance` на 0.7 м
3. Пересоберите
4. Проверьте, как изменилось поведение

---

## Домашнее задание

### Задание 1: Детектор свободного пространства (обязательно)

Создайте узел `free_space_detector.py`:

**Требования:**
- Анализирует лидарный скан
- Находит самое широкое свободное направление
- Публикует в `/free_direction` (geometry_msgs/Vector3):
  - x = угол направления (рад)
  - y = минимальная дальность в этом секторе
  - z = ширина сектора (рад)

### Задание 2: Улучшенная кластеризация (обязательно)

Модифицируйте `lidar_processor.py`:

**Добавьте:**
1. Отслеживание кластеров между кадрами (tracking)
2. Вычисление скорости кластеров
3. Классификация размера: small/medium/large

### Задание 3: Фильтр Калмана для точек (дополнительно)

Создайте `kalman_lidar_filter.py`:
- Применяет фильтр Калмана к каждому лучу лидара
- Сглаживает временные выбросы

### Задание 4: Визуализация в Foxglove (обязательно)

Создайте пользовательскую раскладку Foxglove:
- 3D с лидаром и маркерами
- Plot: расстояние до ближайшего препятствия vs время
- Plot: количество кластеров vs время

### Задание 5: Документация (обязательно)

Создайте `LIDAR_GUIDE.md` с описанием:
- Характеристики LDROBOT D500
- Формат данных LaserScan
- Алгоритмы обработки
- Настройка параметров

### Задание 6: Launch-файл (обязательно)

Создайте `lidar_processing.launch.py`:
- Симулятор комнаты
- Процессор лидара
- Статические трансформации
- Foxglove Bridge

### Задание 7: Git (обязательно)

```bash
git checkout -b lesson-8-lidar
git add .
git commit -m "Add lidar processing: filtering, clustering, obstacle detection"
git push origin lesson-8-lidar
```

### Задание 8: Подготовка к следующему занятию

**Изучить:**
- SLAM (Simultaneous Localization and Mapping)
- SLAM Toolbox
- Алгоритмы SLAM

**Вопросы:**
- Что такое SLAM и зачем он нужен?
- Почему нельзя просто использовать одометрию?
- Что такое "loop closure"?

---

## Справочные материалы

### Типы сообщений

```bash
ros2 interface show sensor_msgs/msg/LaserScan
ros2 interface show visualization_msgs/msg/Marker
```

### Полезные команды

```bash
ros2 topic echo /scan --once
ros2 topic hz /scan
ros2 bag record /scan /odom
```

### Математика лидара

**Полярные → Декартовы:**
```python
x = r × cos(θ)
y = r × sin(θ)
```

**Декартовы → Полярные:**
```python
r = √(x² + y²)
θ = atan2(y, x)
```

---

## Заметки для преподавателя

### Типичные проблемы

1. **Скан не отображается в RViz** — проверить Fixed Frame и Topic
2. **Кластеризация слишком мелкая/крупная** — настроить threshold
3. **Слишком много шума** — увеличить median_filter_size

### Критерии успеха

**Минимум (100%):**
- Запустили симулятор
- Видят скан в RViz
- Понимают формат LaserScan

**Целевой (80%):**
- Создали процессор
- Работает фильтрация и кластеризация
- Видят маркеры препятствий

**Продвинутый (20%):**
- Tracking объектов
- Классификация форм
- Фильтр Калмана

---

## Связь с реальным миром

**Где используются лидары:**
- Беспилотные автомобили (Waymo, Яндекс.Такси)
- Роботы-пылесосы с SLAM навигацией
- Складские роботы (Amazon Robotics, Яндекс Spectro)
- Дроны для облёта препятствий
- Строительство (BIM-сканирование зданий)

---

## Мотивационные моменты

**В начале:**
"Сегодня мы дадим роботу глаза! Лидар — это как сотни лазерных дальномеров, которые вращаются и измеряют расстояния 7200 раз в секунду!"

**В конце:**
"Теперь робот видит мир! На следующем занятии мы научим его запоминать увиденное и строить карту — это называется SLAM!"