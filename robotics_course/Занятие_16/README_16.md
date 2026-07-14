# Занятие 16: Пространственная локализация объектов

## Цели занятия

### Обучающие:
- Понять принципы перевода координат из пикселей в метры
- Освоить методы оценки расстояния до объектов без камеры глубины
- Научиться выполнять fusion данных камеры и лидара
- Реализовать публикацию координат объектов в TF

### Развивающие:
- Сформировать понимание геометрии проекции камеры
- Развить навыки работы с несколькими источниками данных
- Освоить интеграцию компьютерного зрения с навигацией

### Воспитательные:
- Показать важность точной калибровки сенсоров
- Продемонстрировать инженерный подход к решению сложных задач
- Сформировать понимание ограничений различных методов

---

## Введение: От детекции к действию

**Прогресс курса:**

```
┌─────────────────────────────────────────────────────────────┐
│                    ГДЕ МЫ СЕЙЧАС                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ✅ Модуль 1: Основы ROS 2                                  │
│  ✅ Модуль 2: Навигация                                     │
│  ✅ Занятие 13: Checkpoint на реальном роботе              │
│  ✅ Занятие 14: Основы CV и OpenCV                          │
│  ✅ Занятие 15: Калибровка камеры + YOLO                    │
│                                                             │
│  🔵 Модуль 3: Компьютерное зрение                          │
│     ┌─────────────────────────────────────────┐            │
│     │  Занятие 14: Основы CV и OpenCV         │ ✅         │
│     │  Занятие 15: Калибровка + Нейросети     │ ✅         │
│     │  Занятие 16: Локализация объектов       │ ← СЕГОДНЯ  │
│     │  Занятие 17: Интеграция CV + Nav        │            │
│     └─────────────────────────────────────────┘            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Проблема прошлых занятий:**

На прошлом занятии мы научились детектировать объекты с YOLO:
- Видим: "person" в пикселях (320, 240)
- Видим: bounding box [100, 150, 400, 450]

Но этого НЕДОСТАТОЧНО для робота!

```
┌─────────────────────────────────────────────────────────────┐
│                      ПРОБЛЕМА                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   YOLO говорит:                  Роботу нужно:             │
│                                                             │
│   "person" в пикселе (320, 240)  "person" в 2.5 метрах     │
│                                   под углом 15° влево      │
│                                   от центра робота         │
│                                                             │
│   ┌────────────────────┐         ┌────────────────────┐    │
│   │    Изображение     │         │       Карта        │    │
│   │    ┌─────┐         │   ?     │                    │    │
│   │    │ 🧑 │         │   →     │     ◎ ← робот     │    │
│   │    └─────┘         │         │      \            │    │
│   │   (320, 240)       │         │       • ← person  │    │
│   └────────────────────┘         └────────────────────┘    │
│                                                             │
│   Как перевести ПИКСЕЛИ в МЕТРЫ?                           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Решение:**

Сегодня мы научимся определять реальные координаты объектов, комбинируя:
1. **Калибровку камеры** (из занятия 15)
2. **Данные лидара** (из модуля навигации)
3. **Геометрические методы**

---

## Структура занятия (90 минут)

| Время | Этап | Описание |
|-------|------|----------|
| 0-5 мин | Введение | Зачем нужна локализация объектов |
| 5-20 мин | Теория 1 | Обратная проекция: из пикселей в лучи |
| 20-40 мин | Теория 2 | Методы определения глубины |
| 40-60 мин | Практика 1 | Fusion камеры и лидара |
| 60-80 мин | Практика 2 | Публикация координат в TF |
| 80-90 мин | Итоги | Рефлексия, домашнее задание |

---

## Часть 1: Обратная проекция (15 минут)

### 1.1 От пикселей к лучам

**Вспоминаем калибровку:**

На прошлом занятии мы получили intrinsic matrix K:

```
        ┌             ┐
        │ fx   0   cx │
    K = │  0  fy   cy │
        │  0   0    1 │
        └             ┘
```

**Прямая проекция** (3D → 2D):
```
u = fx × X/Z + cx
v = fy × Y/Z + cy
```

**Обратная проекция** (2D → луч в 3D):
```
X/Z = (u - cx) / fx
Y/Z = (v - cy) / fy
```

Мы получаем не точку, а **направление** (луч)!

```
┌─────────────────────────────────────────────────────────────┐
│                  ОБРАТНАЯ ПРОЕКЦИЯ                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Пиксель (u, v)                                           │
│        ↓                                                   │
│   Луч: direction = [(u-cx)/fx, (v-cy)/fy, 1]              │
│                                                             │
│                    Луч                                      │
│                   /                                        │
│                  /   ?                                     │
│                 /       ?                                  │
│        ◎──────●───────────•───────────→ Z                  │
│      Камера   │                                            │
│               │                                            │
│               Без глубины Z мы не знаем,                   │
│               ГДЕ именно на луче находится объект!         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 Нормализованные координаты

```python
import numpy as np

def pixel_to_ray(u, v, K):
    """
    Преобразует пиксель в нормализованный луч.
    
    Args:
        u, v: координаты пикселя
        K: intrinsic matrix 3x3
    
    Returns:
        ray: единичный вектор направления [x, y, z]
    """
    fx, fy = K[0, 0], K[1, 1]
    cx, cy = K[0, 2], K[1, 2]
    
    # Нормализованные координаты камеры
    x_norm = (u - cx) / fx
    y_norm = (v - cy) / fy
    z_norm = 1.0
    
    # Единичный вектор направления
    ray = np.array([x_norm, y_norm, z_norm])
    ray = ray / np.linalg.norm(ray)
    
    return ray

# Пример
K = np.array([
    [600,   0, 320],
    [  0, 600, 240],
    [  0,   0,   1]
], dtype=np.float64)

# Центр изображения → луч вперёд
ray_center = pixel_to_ray(320, 240, K)
print(f"Центр: {ray_center}")  # [0, 0, 1]

# Правый край → луч вправо
ray_right = pixel_to_ray(640, 240, K)
print(f"Правый край: {ray_right}")  # [~0.47, 0, ~0.88]
```

### 1.3 Вычисление угла к объекту

**Угол в горизонтальной плоскости (bearing):**

```python
def pixel_to_bearing(u, K):
    """
    Вычисляет угол к объекту в горизонтальной плоскости.
    
    Args:
        u: горизонтальная координата пикселя
        K: intrinsic matrix
    
    Returns:
        angle: угол в радианах (положительный = влево)
    """
    fx = K[0, 0]
    cx = K[0, 2]
    
    # Угол через арктангенс
    angle = np.arctan2(cx - u, fx)
    
    return angle

# Пример: объект справа от центра
u = 480  # правее центра (320)
angle = pixel_to_bearing(u, K)
print(f"Угол: {np.degrees(angle):.1f}°")  # ~-15° (вправо)
```

**Визуализация:**

```
┌─────────────────────────────────────────────────────────────┐
│                    УГОЛ К ОБЪЕКТУ                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Вид сверху (робот смотрит вверх):                        │
│                                                             │
│                      ↑ X (вперёд)                          │
│                      │                                      │
│                      │   ● объект                          │
│                      │  /                                   │
│                      │ /  angle                             │
│                      │/                                     │
│            ──────────◎──────────→ Y (влево)                │
│                    робот                                    │
│                                                             │
│   angle > 0: объект слева (u < cx)                         │
│   angle < 0: объект справа (u > cx)                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Часть 2: Методы определения глубины (20 минут)

### 2.1 Проблема: нам нужна глубина!

**Что мы имеем на нашем роботе:**
- ✅ PTZ камера (обычная, 2D)
- ✅ 2D лидар (LDROBOT D500)
- ❌ Камера глубины (RealSense) — НЕТ

**Как определить глубину без специального сенсора?**

```
┌─────────────────────────────────────────────────────────────┐
│              МЕТОДЫ ОПРЕДЕЛЕНИЯ ГЛУБИНЫ                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Метод 1: Fusion с лидаром                                 │
│  ─────────────────────────                                 │
│  Идея: Проецируем точки лидара на изображение,            │
│        находим соответствие с bounding box                 │
│  ✅ Точность: высокая                                      │
│  ❌ Ограничение: объект должен быть на уровне лидара      │
│                                                             │
│  Метод 2: Ground plane assumption                          │
│  ────────────────────────────────                          │
│  Идея: Предполагаем, что объект стоит на полу             │
│  ✅ Простота: не нужен лидар                               │
│  ❌ Ограничение: работает только для объектов на полу     │
│                                                             │
│  Метод 3: Known object size                                │
│  ──────────────────────────                                │
│  Идея: Если знаем размер объекта, можем вычислить Z       │
│  ✅ Универсальность: работает для известных объектов      │
│  ❌ Ограничение: нужно знать реальный размер              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Метод 1: Fusion камеры и лидара

**Основная идея:**

1. Получаем scan от лидара (точки в 2D)
2. Преобразуем точки лидара в 3D
3. Проецируем 3D точки на изображение камеры
4. Находим точки внутри bounding box
5. Усредняем расстояние

```
┌─────────────────────────────────────────────────────────────┐
│                   FUSION КАМЕРА + ЛИДАР                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Шаг 1: Лидар даёт точки в своей СК                        │
│                                                             │
│         ● ●                                                │
│        ●   ●                                               │
│       ●     ●    ← точки лидара                           │
│        ●   ●                                               │
│         ● ●                                                │
│           ◎ лидар                                          │
│                                                             │
│  Шаг 2: Трансформируем в СК камеры                         │
│                                                             │
│         (tf2: lidar_link → camera_link)                    │
│                                                             │
│  Шаг 3: Проецируем на изображение                          │
│                                                             │
│     ┌────────────────────┐                                 │
│     │  ● ● ● ● ●        │                                 │
│     │  ┌───────┐        │                                 │
│     │  │ ● ● ● │ ← точки внутри bbox                     │
│     │  │ ● ● ● │                                          │
│     │  └───────┘                                          │
│     └────────────────────┘                                 │
│                                                             │
│  Шаг 4: Берём среднее расстояние точек внутри bbox        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Координаты лидара:**

Наш 2D лидар даёт точки в плоскости XY:

```python
def lidar_scan_to_points(ranges, angle_min, angle_increment):
    """
    Преобразует LaserScan в список 3D точек.
    
    2D лидар: все точки на одной высоте (Z = 0 в СК лидара).
    """
    points = []
    
    for i, r in enumerate(ranges):
        if r < 0.1 or r > 10.0:  # Фильтр недопустимых
            continue
        
        angle = angle_min + i * angle_increment
        
        x = r * np.cos(angle)
        y = r * np.sin(angle)
        z = 0.0  # 2D лидар — плоскость
        
        points.append([x, y, z])
    
    return np.array(points)
```

### 2.3 Метод 2: Ground plane assumption

**Идея:**
Если мы знаем:
- Высоту камеры над полом (h_camera)
- Угол наклона камеры (pitch)
- Пиксель нижней границы объекта

То можем вычислить расстояние!

```
┌─────────────────────────────────────────────────────────────┐
│                 GROUND PLANE GEOMETRY                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Вид сбоку:                                               │
│                                                             │
│                    │ camera                                │
│                    ●────────────────→ optical axis         │
│                   /│\                                      │
│                  / │ \ ray to bottom of object             │
│       h_camera  /  │  \                                    │
│                /   │   \                                   │
│    ───────────/────┼────●────────────────── floor          │
│              │←─ d ─→│  object base                        │
│                                                             │
│   Из подобия треугольников:                                │
│   d = h_camera / tan(angle_to_bottom)                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

```python
def depth_from_ground_plane(v_bottom, K, h_camera, pitch=0):
    """
    Оценивает расстояние до объекта, предполагая что он на полу.
    
    Args:
        v_bottom: вертикальный пиксель нижней границы bbox
        K: intrinsic matrix
        h_camera: высота камеры над полом (метры)
        pitch: угол наклона камеры (радианы, вниз = положительный)
    
    Returns:
        distance: расстояние до объекта (метры)
    """
    fy = K[1, 1]
    cy = K[1, 2]
    
    # Угол от оптической оси до нижней границы объекта
    angle_pixel = np.arctan2(v_bottom - cy, fy)
    
    # Полный угол с учётом наклона камеры
    angle_total = pitch + angle_pixel
    
    # Расстояние по земле
    if angle_total > 0:  # Смотрим вниз
        distance = h_camera / np.tan(angle_total)
    else:
        distance = float('inf')  # Смотрим вверх горизонта
    
    return distance

# Пример: камера на высоте 15 см, смотрит прямо
# Нижняя граница объекта в пикселе v=400 (ниже центра 240)
K = np.array([[600, 0, 320], [0, 600, 240], [0, 0, 1]])
d = depth_from_ground_plane(v_bottom=400, K=K, h_camera=0.15)
print(f"Расстояние: {d:.2f} м")
```

### 2.4 Метод 3: Known object size

**Идея:**
Если мы знаем реальный размер объекта (например, ширина человека ~50 см),
то можем вычислить расстояние по видимому размеру в пикселях.

```
Z = (real_width × fx) / pixel_width
```

```python
def depth_from_known_size(bbox_width_pixels, real_width_meters, K):
    """
    Оценивает расстояние по известному размеру объекта.
    
    Args:
        bbox_width_pixels: ширина bounding box в пикселях
        real_width_meters: реальная ширина объекта в метрах
        K: intrinsic matrix
    
    Returns:
        distance: расстояние до объекта (метры)
    """
    fx = K[0, 0]
    
    if bbox_width_pixels < 1:
        return float('inf')
    
    distance = (real_width_meters * fx) / bbox_width_pixels
    
    return distance

# Пример: человек шириной 50 см виден как bbox шириной 200 пикселей
d = depth_from_known_size(bbox_width_pixels=200, 
                          real_width_meters=0.5, 
                          K=K)
print(f"Расстояние: {d:.2f} м")  # ~1.5 м
```

### 2.5 Сравнение методов

```
┌─────────────────────────────────────────────────────────────┐
│                  СРАВНЕНИЕ МЕТОДОВ                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Метод          │ Точность │ Условия применения            │
│  ───────────────┼──────────┼────────────────────────────── │
│  Fusion лидар   │ ★★★★★   │ Объект на уровне лидара       │
│  Ground plane   │ ★★★☆☆   │ Объект стоит на полу          │
│  Known size     │ ★★☆☆☆   │ Известен размер объекта       │
│                                                             │
│  Рекомендация для нашего робота:                           │
│  1. Приоритет: Fusion с лидаром (для объектов ~10 см)     │
│  2. Fallback: Ground plane (для людей, мебели)            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Часть 3: Практика — Fusion камеры и лидара (20 минут)

### 3.1 Трансформации между сенсорами

**Иерархия фреймов нашего робота:**

```
base_link
├── lidar_link (лидар на высоте ~10 см)
└── camera_link (камера на высоте ~15 см)
```

**Статическая трансформация в URDF:**

Трансформация между камерой и лидаром уже определена в URDF модели робота. 
Используем tf2 для автоматического преобразования координат.

### 3.2 Код проекции точек лидара на изображение

```python
import numpy as np
from sensor_msgs.msg import CameraInfo, LaserScan
import tf2_ros
import tf2_geometry_msgs
from geometry_msgs.msg import PointStamped


class LidarCameraFusion:
    """Класс для fusion данных лидара и камеры."""
    
    def __init__(self, node, camera_frame='camera_link', lidar_frame='lidar_link'):
        self.node = node
        self.camera_frame = camera_frame
        self.lidar_frame = lidar_frame
        
        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer, node)
        
        self.K = None  # Intrinsic matrix
        self.image_width = 640
        self.image_height = 480
    
    def set_camera_info(self, camera_info_msg):
        """Сохраняет параметры камеры."""
        self.K = np.array(camera_info_msg.k).reshape(3, 3)
        self.image_width = camera_info_msg.width
        self.image_height = camera_info_msg.height
    
    def lidar_scan_to_camera_points(self, scan_msg):
        """
        Преобразует точки лидара в систему координат камеры.
        
        Returns:
            list of (u, v, distance) для точек, попавших в кадр
        """
        if self.K is None:
            return []
        
        try:
            # Получаем трансформацию lidar → camera
            transform = self.tf_buffer.lookup_transform(
                self.camera_frame,
                self.lidar_frame,
                scan_msg.header.stamp,
                timeout=rclpy.duration.Duration(seconds=0.1)
            )
        except tf2_ros.TransformException as e:
            self.node.get_logger().warn(f'TF error: {e}')
            return []
        
        projected_points = []
        
        for i, r in enumerate(scan_msg.ranges):
            # Фильтруем невалидные значения
            if r < scan_msg.range_min or r > scan_msg.range_max:
                continue
            if np.isnan(r) or np.isinf(r):
                continue
            
            # Угол и координаты в СК лидара
            angle = scan_msg.angle_min + i * scan_msg.angle_increment
            
            # Точка в СК лидара
            point_lidar = PointStamped()
            point_lidar.header = scan_msg.header
            point_lidar.point.x = r * np.cos(angle)
            point_lidar.point.y = r * np.sin(angle)
            point_lidar.point.z = 0.0  # 2D лидар
            
            # Трансформируем в СК камеры
            try:
                point_camera = tf2_geometry_msgs.do_transform_point(
                    point_lidar, transform)
            except Exception:
                continue
            
            # Координаты в СК камеры
            X = point_camera.point.x
            Y = point_camera.point.y
            Z = point_camera.point.z
            
            # Точки позади камеры игнорируем
            if Z <= 0.1:
                continue
            
            # Проецируем на изображение
            fx, fy = self.K[0, 0], self.K[1, 1]
            cx, cy = self.K[0, 2], self.K[1, 2]
            
            u = int(fx * X / Z + cx)
            v = int(fy * Y / Z + cy)
            
            # Проверяем, что точка в пределах кадра
            if 0 <= u < self.image_width and 0 <= v < self.image_height:
                projected_points.append((u, v, r))
        
        return projected_points
    
    def get_depth_for_bbox(self, projected_points, bbox, margin=10):
        """
        Возвращает расстояние до объекта по точкам лидара внутри bbox.
        
        Args:
            projected_points: список (u, v, distance)
            bbox: [x1, y1, x2, y2]
            margin: расширение bbox для поиска точек
        
        Returns:
            distance или None
        """
        x1, y1, x2, y2 = bbox
        
        # Расширяем bbox
        x1 -= margin
        y1 -= margin
        x2 += margin
        y2 += margin
        
        # Находим точки внутри bbox
        distances = []
        for u, v, d in projected_points:
            if x1 <= u <= x2 and y1 <= v <= y2:
                distances.append(d)
        
        if distances:
            # Медиана более робастна к выбросам
            return np.median(distances)
        
        return None
```

### 3.3 Полный узел локализации объектов

```python
#!/usr/bin/env python3
"""
object_localizer.py — Узел пространственной локализации объектов.

Объединяет данные YOLO детекции и лидара для определения
3D координат обнаруженных объектов.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan, CameraInfo
from std_msgs.msg import String
from geometry_msgs.msg import TransformStamped
from visualization_msgs.msg import Marker, MarkerArray
from tf2_ros import Buffer, TransformListener, TransformBroadcaster
import numpy as np
import json


class ObjectLocalizer(Node):
    def __init__(self):
        super().__init__('object_localizer')
        
        # Параметры
        self.declare_parameter('camera_height', 0.15)  # метры
        self.declare_parameter('use_ground_plane_fallback', True)
        self.declare_parameter('min_distance', 0.3)
        self.declare_parameter('max_distance', 5.0)
        
        self.camera_height = self.get_parameter('camera_height').value
        self.use_ground_plane = self.get_parameter('use_ground_plane_fallback').value
        self.min_distance = self.get_parameter('min_distance').value
        self.max_distance = self.get_parameter('max_distance').value
        
        # TF2
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # Данные
        self.camera_info = None
        self.latest_scan = None
        self.K = None
        
        # Подписки
        self.create_subscription(
            CameraInfo, '/camera/camera_info',
            self.camera_info_callback, 10)
        
        self.create_subscription(
            LaserScan, '/scan',
            self.scan_callback, 10)
        
        self.create_subscription(
            String, '/detections',
            self.detections_callback, 10)
        
        # Публикации
        self.marker_pub = self.create_publisher(
            MarkerArray, '/detected_objects_markers', 10)
        
        self.objects_pub = self.create_publisher(
            String, '/detected_objects_3d', 10)
        
        self.get_logger().info('Object Localizer запущен')
    
    def camera_info_callback(self, msg):
        """Сохраняет параметры камеры."""
        self.camera_info = msg
        self.K = np.array(msg.k).reshape(3, 3)
    
    def scan_callback(self, msg):
        """Сохраняет последний скан лидара."""
        self.latest_scan = msg
    
    def detections_callback(self, msg):
        """Обрабатывает детекции и вычисляет 3D координаты."""
        if self.K is None:
            self.get_logger().warn('Нет данных camera_info', throttle_duration_sec=5)
            return
        
        try:
            detections = json.loads(msg.data)
        except json.JSONDecodeError:
            return
        
        if not detections:
            return
        
        objects_3d = []
        markers = MarkerArray()
        
        for i, det in enumerate(detections):
            bbox = det['bbox']  # [x1, y1, x2, y2]
            class_name = det['class']
            confidence = det['confidence']
            
            # Центр и низ bounding box
            u_center = (bbox[0] + bbox[2]) / 2
            v_center = (bbox[1] + bbox[3]) / 2
            v_bottom = bbox[3]
            bbox_width = bbox[2] - bbox[0]
            
            # Вычисляем угол (bearing)
            bearing = self.pixel_to_bearing(u_center)
            
            # Определяем расстояние
            distance = None
            method_used = None
            
            # Метод 1: Fusion с лидаром
            if self.latest_scan is not None:
                distance = self.estimate_depth_lidar(
                    bearing, bbox_width)
                if distance is not None:
                    method_used = 'lidar_fusion'
            
            # Метод 2: Ground plane (fallback)
            if distance is None and self.use_ground_plane:
                distance = self.estimate_depth_ground_plane(v_bottom)
                if distance is not None and distance < self.max_distance:
                    method_used = 'ground_plane'
            
            # Метод 3: Known size для людей
            if distance is None and class_name == 'person':
                distance = self.estimate_depth_known_size(
                    bbox_width, real_width=0.5)
                if distance is not None:
                    method_used = 'known_size'
            
            if distance is None:
                continue
            
            # Фильтрация по расстоянию
            if distance < self.min_distance or distance > self.max_distance:
                continue
            
            # Вычисляем 3D координаты в base_link
            x = distance * np.cos(bearing)
            y = distance * np.sin(bearing)
            z = 0.0  # На уровне пола
            
            obj_3d = {
                'class': class_name,
                'confidence': confidence,
                'position': {'x': float(x), 'y': float(y), 'z': float(z)},
                'distance': float(distance),
                'bearing_deg': float(np.degrees(bearing)),
                'method': method_used
            }
            objects_3d.append(obj_3d)
            
            # Публикуем TF для объекта
            self.publish_object_tf(class_name, i, x, y, z)
            
            # Создаём маркер для визуализации
            marker = self.create_marker(i, class_name, x, y, z, confidence)
            markers.markers.append(marker)
            
            self.get_logger().info(
                f'{class_name}: d={distance:.2f}м, '
                f'угол={np.degrees(bearing):.1f}°, '
                f'метод={method_used}'
            )
        
        # Публикуем результаты
        if objects_3d:
            self.objects_pub.publish(String(data=json.dumps(objects_3d)))
            self.marker_pub.publish(markers)
    
    def pixel_to_bearing(self, u):
        """Вычисляет угол к объекту по горизонтальной координате."""
        fx = self.K[0, 0]
        cx = self.K[0, 2]
        return np.arctan2(cx - u, fx)
    
    def estimate_depth_lidar(self, bearing, bbox_width):
        """
        Оценивает расстояние по данным лидара.
        """
        scan = self.latest_scan
        
        # Угловой диапазон для поиска
        angle_tolerance = np.arctan2(bbox_width / 2, self.K[0, 0]) + 0.1
        
        distances = []
        
        for i, r in enumerate(scan.ranges):
            if r < scan.range_min or r > scan.range_max:
                continue
            if np.isnan(r) or np.isinf(r):
                continue
            
            angle = scan.angle_min + i * scan.angle_increment
            
            # Проверяем угловое соответствие
            # Примечание: знаки углов могут отличаться в зависимости от настроек
            if abs(angle - bearing) < angle_tolerance:
                distances.append(r)
        
        if distances:
            return float(np.median(distances))
        
        return None
    
    def estimate_depth_ground_plane(self, v_bottom):
        """Оценивает расстояние методом ground plane."""
        fy = self.K[1, 1]
        cy = self.K[1, 2]
        
        angle_pixel = np.arctan2(v_bottom - cy, fy)
        
        if angle_pixel > 0.01:
            distance = self.camera_height / np.tan(angle_pixel)
            return float(distance)
        
        return None
    
    def estimate_depth_known_size(self, bbox_width_pixels, real_width):
        """Оценивает расстояние по известному размеру объекта."""
        if bbox_width_pixels < 10:
            return None
        
        fx = self.K[0, 0]
        return float((real_width * fx) / bbox_width_pixels)
    
    def publish_object_tf(self, class_name, obj_id, x, y, z):
        """Публикует позицию объекта как TF frame."""
        t = TransformStamped()
        
        t.header.stamp = self.get_clock().now().to_msg()
        t.header.frame_id = 'base_link'
        t.child_frame_id = f'detected_{class_name}_{obj_id}'
        
        t.transform.translation.x = x
        t.transform.translation.y = y
        t.transform.translation.z = z
        t.transform.rotation.w = 1.0
        
        self.tf_broadcaster.sendTransform(t)
    
    def create_marker(self, id, class_name, x, y, z, confidence):
        """Создаёт маркер для визуализации в Foxglove."""
        marker = Marker()
        marker.header.frame_id = 'base_link'
        marker.header.stamp = self.get_clock().now().to_msg()
        marker.ns = 'detected_objects'
        marker.id = id
        marker.type = Marker.CYLINDER
        marker.action = Marker.ADD
        
        marker.pose.position.x = x
        marker.pose.position.y = y
        marker.pose.position.z = z + 0.5
        marker.pose.orientation.w = 1.0
        
        marker.scale.x = 0.3
        marker.scale.y = 0.3
        marker.scale.z = 1.0
        
        # Цвет зависит от класса
        if class_name == 'person':
            marker.color.r = 0.0
            marker.color.g = 1.0
            marker.color.b = 0.0
        else:
            marker.color.r = 1.0
            marker.color.g = 0.5
            marker.color.b = 0.0
        
        marker.color.a = float(confidence)
        marker.lifetime.sec = 1
        
        return marker


def main(args=None):
    rclpy.init(args=args)
    node = ObjectLocalizer()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
```

### 3.4 Запуск и тестирование

```bash
# Терминал 1: Симулятор или реальный робот
ros2 launch robot_bringup robot.launch.py

# Терминал 2: YOLO детектор (из занятия 15)
ros2 run robot_vision yolo_detector

# Терминал 3: Локализатор объектов
ros2 run robot_vision object_localizer

# Терминал 4: Проверка публикуемых данных
ros2 topic echo /detected_objects_3d

# Терминал 5: Визуализация (Foxglove в браузере)
# Foxglove Bridge уже запущен на роботе
# Откройте в браузере: http://foxglove.robotics-lab.ru/
```

**Настройка Foxglove:**
1. Откройте Foxglove Studio (http://foxglove.robotics-lab.ru/)
2. Подключитесь к роботу через Foxglove Bridge (порт 8765)
3. Добавьте панель **3D** → настройте топики:
   - `/detected_objects_markers` (MarkerArray)
   - `/scan` (LaserScan)
   - Включите отображение TF фреймов `detected_*`
4. Добавьте панель **Image** → Topic: `/camera/image_annotated`
5. Добавьте панель **Raw Messages** → Topic: `/detected_objects_3d` для отладки

---

## Часть 4: Практические задания на занятии

### Задание 1: Проверка обратной проекции (10 минут)

Создайте тестовый скрипт:

```python
import numpy as np

def pixel_to_bearing(u, K):
    fx = K[0, 0]
    cx = K[0, 2]
    return np.arctan2(cx - u, fx)

K = np.array([[600, 0, 320], [0, 600, 240], [0, 0, 1]])

# Тесты
print("Тест 1: центр изображения")
print(f"  u=320 → угол = {np.degrees(pixel_to_bearing(320, K)):.1f}°")

print("Тест 2: правый край")
print(f"  u=640 → угол = {np.degrees(pixel_to_bearing(640, K)):.1f}°")

print("Тест 3: левый край")
print(f"  u=0 → угол = {np.degrees(pixel_to_bearing(0, K)):.1f}°")
```

Ожидаемые результаты:
- Центр: ~0°
- Правый край: отрицательный угол (~-28°)
- Левый край: положительный угол (~28°)

### Задание 2: Запуск локализатора (15 минут)

1. Скопируйте код `object_localizer.py`
2. Запустите совместно с детектором из занятия 15
3. Покажите объекты камере
4. Проверьте в терминале выводимые координаты

### Задание 3: Визуализация в Foxglove (10 минут)

1. Настройте отображение маркеров
2. Убедитесь, что позиции объектов соответствуют реальности
3. Сделайте скриншот работающей визуализации

---

## Домашнее задание

### Задание 1: Теоретическое (обязательное)

Ответьте на вопросы:

1. Почему из пикселя мы получаем ЛУЧ, а не точку? Какая дополнительная информация нужна?

2. Почему 2D лидар может не "видеть" объекты, которые видит камера? Приведите примеры.

3. В каких случаях метод ground plane даст большую ошибку?

4. **Расчётная задача:**
   - Камера: fx=600, fy=600, cx=320, cy=240
   - Высота камеры: 0.20 м
   - Нижняя граница объекта в пикселе v=350
   - Вычислите расстояние методом ground plane

### Задание 2: Практическое — Улучшенный локализатор (обязательное)

Модифицируйте `object_localizer.py`:

1. **Добавьте сглаживание координат:**
   - Храните историю последних 5 позиций каждого класса объектов
   - Публикуйте скользящее среднее

2. **Добавьте текстовые маркеры:**
   - Показывайте класс и расстояние рядом с объектом в Foxglove

3. **Добавьте логирование:**
   - Выводите статистику: сколько объектов найдено каждым методом

**Сдать:** 
- Файл `homework/lesson16/object_localizer_improved.py`
- Скриншот работы в Foxglove

### Задание 3: Творческое (дополнительное)

**Вариант A: Зоны интереса**
- Определите "зоны интереса" (например, круг радиусом 1 м перед роботом)
- Публикуйте сообщение, когда объект входит в зону
- Визуализируйте зону в Foxglove

**Вариант B: Определение скорости объекта**
- Отслеживайте изменение позиции объекта между кадрами
- Вычисляйте и публикуйте скорость движения

### Критерии оценки

| Задание | Баллы | Критерии |
|---------|-------|----------|
| Задание 1 | 3 | Все вопросы отвечены корректно |
| Задание 2 | 5 | Сглаживание и маркеры работают |
| Задание 3 | 2 | Творческое задание реализовано |

**Максимум:** 10 баллов  
**Минимум для зачёта:** 6 баллов

---

## Подготовка к следующему занятию

**Занятие 17: Интеграция зрения и навигации**

На следующем занятии мы:
- Научимся отправлять робота к обнаруженному объекту
- Освоим Action servers Nav2
- Создадим поведенческий сценарий "найди и подъедь"

**Что повторить:**
- Nav2 и отправка целей (занятие 12)
- TF трансформации (занятие 6)

---

## Глоссарий

| Термин | Определение |
|--------|-------------|
| **Bearing** | Угол к объекту в горизонтальной плоскости |
| **Ground plane** | Метод оценки глубины по плоскости пола |
| **Sensor fusion** | Объединение данных нескольких сенсоров |
| **Ray casting** | Построение луча из пикселя в 3D |
| **Intrinsic matrix** | Матрица внутренних параметров камеры |

---

## Мотивационные моменты

**В начале занятия:**
> «На прошлых занятиях робот научился видеть — "там человек!". Сегодня научим понимать — "человек в 2 метрах слева". Это как разница между "вижу дом" и "дом на Ленина, 15".»

**При объяснении fusion:**
> «Камера и лидар по отдельности — как два глаза: один видит цвета, другой — расстояния. Вместе они дают полную картину!»

**В конце занятия:**
> «Теперь робот знает точные координаты объектов. На следующем занятии соединим зрение с навигацией — робот сможет найти объект и подъехать к нему!»
