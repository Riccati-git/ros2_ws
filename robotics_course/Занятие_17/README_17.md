# Занятие 17: Интеграция компьютерного зрения и навигации

## Цели занятия

### Обучающие:
- Научиться использовать детекцию объектов для постановки навигационных целей
- Освоить работу с Action servers в ROS 2 для навигации
- Понять принципы создания поведенческих сценариев робота
- Реализовать обработку ошибок и исключительных ситуаций

### Развивающие:
- Сформировать системное понимание интеграции различных модулей
- Развить навыки разработки робастных робототехнических систем
- Освоить паттерны обработки асинхронных событий в ROS 2

### Воспитательные:
- Показать важность надежности в автономных системах
- Продемонстрировать инженерный подход к обработке ошибок
- Сформировать понимание реальных задач в робототехнике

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
│  ✅ Занятие 16: Локализация объектов                        │
│                                                             │
│  🔵 Модуль 3: Компьютерное зрение                          │
│     ┌─────────────────────────────────────────┐            │
│     │  Занятие 14: Основы CV и OpenCV         │ ✅         │
│     │  Занятие 15: Калибровка + Нейросети     │ ✅         │
│     │  Занятие 16: Локализация объектов       │ ✅         │
│     │  Занятие 17: Интеграция CV + Nav        │ ← СЕГОДНЯ  │
│     └─────────────────────────────────────────┘            │
│                                                             │
│  ⏭  Модуль 4: Речевое управление (3 занятия)              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Проблема, которую решаем:**

За прошлые занятия мы научились:
- Детектировать объекты с YOLO (занятие 15)
- Определять их координаты в пространстве (занятие 16)
- Строить карты и планировать пути (модуль 2)

Но эти навыки разрознены! Сегодня мы их ОБЪЕДИНИМ:

```
┌─────────────────────────────────────────────────────────────┐
│                   ЧТО МЫ ОБЪЕДИНЯЕМ                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Модуль 3: CV            Модуль 2: Навигация              │
│   ┌──────────┐            ┌──────────┐                     │
│   │   YOLO   │  +         │   Nav2   │  =  УМНЫЙ РОБОТ    │
│   │ "person" │            │  Go to   │                     │
│   │ at (2.5m)│            │  goal    │                     │
│   └──────────┘            └──────────┘                     │
│                                                             │
│   ВИДИТ объект   →   ЕДЕТ к нему   →   ДОКЛАДЫВАЕТ        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Реальная задача:**

Представьте:
- Пользователь говорит: "Найди красную кружку"
- Робот должен:
  1. Построить карту помещения (SLAM)
  2. Искать кружку камерой (YOLO)
  3. Определить координаты кружки (локализация)
  4. Поехать к кружке (Nav2)
  5. Сообщить об успехе или проблемах

Это и есть ИНТЕГРАЦИЯ всех модулей!

---

## Структура занятия (90 минут)

| Время | Этап | Описание |
|-------|------|----------|
| 0-5 мин | Введение | Зачем нужна интеграция CV и навигации |
| 5-25 мин | Теория 1 | Action интерфейс Nav2 |
| 25-45 мин | Практика 1 | Навигация к детектированному объекту |
| 45-65 мин | Теория 2 | Поведенческие сценарии |
| 65-85 мин | Практика 2 | Обработка ошибок и граничных случаев |
| 85-90 мин | Итоги | Рефлексия, домашнее задание |

---

## Часть 1: Action интерфейс Nav2

### Что такое Actions в ROS 2?

До сих пор мы использовали:
- **Topics** (топики) - для потоков данных
- **Services** (сервисы) - для запрос-ответ

Actions - это третий тип коммуникации в ROS 2:

```
┌─────────────────────────────────────────────────────────────┐
│                    СРАВНЕНИЕ ТИПОВ                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Topic:                       Service:                      │
│  ┌──────┐    stream    ┌──────┐    ┌──────┐  req  ┌──────┐ │
│  │ Pub  │ ──────────→  │ Sub  │    │Client│ ────→ │Server│ │
│  └──────┘              └──────┘    └──────┘  ←──  └──────┘ │
│  Непрерывные данные              resp                       │
│  (сенсоры)                       Быстрый запрос             │
│                                                             │
│  Action:                                                    │
│  ┌──────┐  goal      ┌──────┐                              │
│  │Client│ ─────────→ │Server│                              │
│  └──────┘  ←─────── └──────┘                              │
│           feedback                                          │
│           ←─────────                                        │
│            result                                           │
│                                                             │
│  Длительная задача с прогрессом                            │
│  (навигация, захват)                                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Зачем нужны Actions?**

Навигация робота к цели - это ДЛИТЕЛЬНЫЙ процесс:
- Может занять 10-30 секунд
- Нужен прогресс выполнения
- Можно отменить в процессе

Service не подходит:
```python
# Service - блокирует до завершения
response = client.call(request)  # Ждём 30 секунд!
# Нет прогресса, нельзя отменить
```

Topic не подходит:
```python
# Topic - нет понятия "завершено"
publisher.publish(goal)  # Послали и забыли
# Как узнать, достиг ли робот цели?
```

Action - идеально:
```python
# Action - асинхронно с обратной связью
goal_handle = send_goal(goal)
while not done:
    feedback = get_feedback()  # "Проехал 50%"
    print(feedback)
if goal_handle.succeeded():
    print("Успешно!")
```

### Архитектура Nav2 Actions

Nav2 предоставляет несколько Action серверов:

```
┌─────────────────────────────────────────────────────────────┐
│                   NAV2 ACTION SERVERS                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  NavigateToPose                  NavigateThroughPoses       │
│  ┌──────────────────┐            ┌──────────────────┐      │
│  │  Одна цель       │            │  Несколько целей │      │
│  │  (x, y, θ)       │            │  [(x₁,y₁), ...]  │      │
│  └──────────────────┘            └──────────────────┘      │
│                                                             │
│  FollowPath                      ComputePathToPose          │
│  ┌──────────────────┐            ┌──────────────────┐      │
│  │  Следование по   │            │  Только          │      │
│  │  готовому пути   │            │  планирование    │      │
│  └──────────────────┘            └──────────────────┘      │
│                                                             │
│  Мы будем использовать: NavigateToPose                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Структура NavigateToPose:**

```
NavigateToPose Action:

Goal:
├── pose (geometry_msgs/PoseStamped)
│   ├── header
│   │   ├── frame_id: "map"
│   │   └── stamp: текущее время
│   └── pose
│       ├── position (x, y, z)
│       └── orientation (quaternion)
└── behavior_tree: "" (опционально)

Feedback:
├── current_pose (текущая позиция)
├── navigation_time (прошло времени)
├── estimated_time_remaining (осталось)
├── number_of_recoveries (попытки восстановления)
└── distance_remaining (осталось метров)

Result:
└── result (код завершения)
    ├── 0 = успех
    ├── 1 = отменено
    └── 2+ = ошибки
```

### Пример использования

Создадим узел для навигации к точке:

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseStamped
import math

class NavigationClient(Node):
    def __init__(self):
        super().__init__('navigation_client')
        
        # Создаём Action клиента
        self._action_client = ActionClient(
            self,
            NavigateToPose,
            'navigate_to_pose'
        )
        
        self.get_logger().info('Waiting for navigation action server...')
        self._action_client.wait_for_server()
        self.get_logger().info('Navigation action server ready!')
    
    def create_goal(self, x, y, yaw):
        """Создаёт цель навигации"""
        goal_msg = NavigateToPose.Goal()
        
        # Заполняем pose
        goal_msg.pose.header.frame_id = 'map'
        goal_msg.pose.header.stamp = self.get_clock().now().to_msg()
        
        # Позиция
        goal_msg.pose.pose.position.x = x
        goal_msg.pose.pose.position.y = y
        goal_msg.pose.pose.position.z = 0.0
        
        # Ориентация (из углов Эйлера в кватернион)
        goal_msg.pose.pose.orientation.x = 0.0
        goal_msg.pose.pose.orientation.y = 0.0
        goal_msg.pose.pose.orientation.z = math.sin(yaw / 2.0)
        goal_msg.pose.pose.orientation.w = math.cos(yaw / 2.0)
        
        return goal_msg
    
    def feedback_callback(self, feedback_msg):
        """Обработка промежуточного прогресса"""
        feedback = feedback_msg.feedback
        
        self.get_logger().info(
            f'Navigation progress:\n'
            f'  Distance remaining: {feedback.distance_remaining:.2f}m\n'
            f'  Time elapsed: {feedback.navigation_time.sec}s\n'
            f'  Estimated time remaining: {feedback.estimated_time_remaining.sec}s\n'
            f'  Recoveries performed: {feedback.number_of_recoveries}'
        )
    
    def send_goal(self, x, y, yaw):
        """Отправляет цель навигации"""
        goal_msg = self.create_goal(x, y, yaw)
        
        self.get_logger().info(f'Sending goal: x={x}, y={y}, yaw={yaw}')
        
        # Отправляем цель с callback для feedback
        send_goal_future = self._action_client.send_goal_async(
            goal_msg,
            feedback_callback=self.feedback_callback
        )
        
        # Ждём подтверждения приёма цели
        send_goal_future.add_done_callback(self.goal_response_callback)
    
    def goal_response_callback(self, future):
        """Обработка ответа на отправку цели"""
        goal_handle = future.result()
        
        if not goal_handle.accepted:
            self.get_logger().error('Goal was rejected!')
            return
        
        self.get_logger().info('Goal accepted, navigating...')
        
        # Ждём результата
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.result_callback)
    
    def result_callback(self, future):
        """Обработка финального результата"""
        result = future.result().result
        status = future.result().status
        
        if status == 4:  # SUCCEEDED
            self.get_logger().info('Navigation succeeded!')
        elif status == 5:  # CANCELED
            self.get_logger().warn('Navigation was canceled')
        else:
            self.get_logger().error(f'Navigation failed with status {status}')

def main():
    rclpy.init()
    client = NavigationClient()
    
    # Отправляем цель: x=2.0, y=1.5, yaw=0 (смотрим на восток)
    client.send_goal(2.0, 1.5, 0.0)
    
    # Ждём завершения
    rclpy.spin(client)
    
    client.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

**Важные детали:**

1. **Асинхронность**: Используем `send_goal_async()` - не блокирует выполнение
2. **Callbacks**: Три типа callback'ов:
   - `feedback_callback` - вызывается периодически во время выполнения
   - `goal_response_callback` - вызывается при подтверждении цели
   - `result_callback` - вызывается при завершении
3. **Frame координат**: Всегда `frame_id = 'map'` для навигации

---

## Часть 2: Навигация к детектированному объекту

### Задача

Объединим детекцию объектов с навигацией:

```
Этап 1: Детекция
┌──────────┐
│  Camera  │ ──→ YOLO ──→ "cup" detected
└──────────┘              at bbox [x1,y1,x2,y2]

Этап 2: Локализация
bbox + camera_info + lidar ──→ (x, y, z) в мире

Этап 3: Навигация
(x, y) ──→ Nav2 ──→ Робот едет к кружке
```

### Полный пример

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from sensor_msgs.msg import Image, CameraInfo, LaserScan
from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseStamped, TransformStamped
from cv_bridge import CvBridge
from tf2_ros import Buffer, TransformListener
import cv2
import numpy as np
import math
from ultralytics import YOLO

class ObjectNavigator(Node):
    def __init__(self):
        super().__init__('object_navigator')
        
        # YOLO модель
        self.model = YOLO('yolov8n.pt')
        
        # CV Bridge
        self.bridge = CvBridge()
        
        # TF для трансформаций
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        
        # Action клиент для навигации
        self._nav_client = ActionClient(
            self,
            NavigateToPose,
            'navigate_to_pose'
        )
        
        # Подписки
        self.image_sub = self.create_subscription(
            Image,
            '/camera/image_raw',
            self.image_callback,
            10
        )
        
        self.camera_info_sub = self.create_subscription(
            CameraInfo,
            '/camera/camera_info',
            self.camera_info_callback,
            10
        )
        
        self.scan_sub = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10
        )
        
        # Данные
        self.camera_info = None
        self.latest_scan = None
        self.target_object = 'cup'  # Ищем кружку
        self.navigating = False
        
        self.get_logger().info('Object Navigator initialized')
        self._nav_client.wait_for_server()
    
    def camera_info_callback(self, msg):
        """Сохраняем параметры камеры"""
        self.camera_info = msg
    
    def scan_callback(self, msg):
        """Сохраняем последний скан лидара"""
        self.latest_scan = msg
    
    def pixel_to_3d(self, u, v):
        """
        Переводит пиксель (u,v) в 3D координаты
        используя данные лидара
        """
        if self.camera_info is None or self.latest_scan is None:
            return None
        
        # Параметры камеры
        fx = self.camera_info.k[0]  # Фокусное расстояние X
        fy = self.camera_info.k[4]  # Фокусное расстояние Y
        cx = self.camera_info.k[2]  # Центр X
        cy = self.camera_info.k[5]  # Центр Y
        
        # Угол луча камеры
        angle_x = math.atan2(u - cx, fx)
        
        # Берём соответствующее расстояние из лидара
        # Лидар даёт 360° скан, находим ближайший угол
        scan_index = int((angle_x + math.pi) / self.latest_scan.angle_increment)
        scan_index = max(0, min(scan_index, len(self.latest_scan.ranges) - 1))
        
        distance = self.latest_scan.ranges[scan_index]
        
        if distance < 0.1 or distance > 10.0:  # Невалидное расстояние
            return None
        
        # Обратная проекция
        x_camera = (u - cx) * distance / fx
        y_camera = (v - cy) * distance / fy
        z_camera = distance
        
        return (x_camera, y_camera, z_camera)
    
    def transform_to_map(self, point_camera):
        """
        Трансформирует точку из camera_link в map
        """
        try:
            # Получаем трансформацию camera_link -> map
            transform = self.tf_buffer.lookup_transform(
                'map',
                'camera_link',
                rclpy.time.Time(),
                timeout=rclpy.duration.Duration(seconds=1.0)
            )
            
            # Применяем трансформацию
            x_cam, y_cam, z_cam = point_camera
            
            # Упрощённая трансформация (только перенос + поворот вокруг Z)
            tx = transform.transform.translation.x
            ty = transform.transform.translation.y
            
            # Извлекаем yaw из кватерниона
            qz = transform.transform.rotation.z
            qw = transform.transform.rotation.w
            yaw = math.atan2(2.0 * qw * qz, 1.0 - 2.0 * qz * qz)
            
            # Поворачиваем и переносим
            x_map = tx + z_cam * math.cos(yaw) - x_cam * math.sin(yaw)
            y_map = ty + z_cam * math.sin(yaw) + x_cam * math.cos(yaw)
            
            return (x_map, y_map)
            
        except Exception as e:
            self.get_logger().error(f'Transform failed: {e}')
            return None
    
    def image_callback(self, msg):
        """
        Обрабатываем изображение, детектируем объект,
        вычисляем координаты и отправляем цель навигации
        """
        if self.navigating:
            return  # Уже едем к цели
        
        # Конвертируем ROS Image в OpenCV
        cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        
        # Детекция с YOLO
        results = self.model(cv_image)
        
        # Ищем целевой объект
        for result in results:
            boxes = result.boxes
            for box in boxes:
                class_id = int(box.cls[0])
                class_name = self.model.names[class_id]
                confidence = float(box.conf[0])
                
                if class_name == self.target_object and confidence > 0.5:
                    # Нашли!
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    
                    # Центр bbox
                    u = int((x1 + x2) / 2)
                    v = int((y1 + y2) / 2)
                    
                    self.get_logger().info(
                        f'Found {class_name} at pixel ({u}, {v}), '
                        f'confidence: {confidence:.2f}'
                    )
                    
                    # Переводим в 3D
                    point_3d = self.pixel_to_3d(u, v)
                    if point_3d is None:
                        self.get_logger().warn('Failed to get 3D coordinates')
                        continue
                    
                    self.get_logger().info(
                        f'3D position in camera frame: '
                        f'x={point_3d[0]:.2f}, y={point_3d[1]:.2f}, z={point_3d[2]:.2f}'
                    )
                    
                    # Трансформируем в map
                    point_map = self.transform_to_map(point_3d)
                    if point_map is None:
                        self.get_logger().warn('Failed to transform to map')
                        continue
                    
                    x_map, y_map = point_map
                    self.get_logger().info(
                        f'Map coordinates: x={x_map:.2f}, y={y_map:.2f}'
                    )
                    
                    # Отправляем цель навигации
                    self.navigate_to_object(x_map, y_map)
                    self.navigating = True
                    
                    return  # Нашли и отправили цель
    
    def navigate_to_object(self, x, y):
        """Отправляет цель навигации к объекту"""
        goal_msg = NavigateToPose.Goal()
        
        goal_msg.pose.header.frame_id = 'map'
        goal_msg.pose.header.stamp = self.get_clock().now().to_msg()
        
        # Позиция - чуть дальше объекта (не въезжаем в него)
        approach_distance = 0.5  # Останавливаемся в 50см
        goal_msg.pose.pose.position.x = x - approach_distance
        goal_msg.pose.pose.position.y = y
        goal_msg.pose.pose.position.z = 0.0
        
        # Ориентация - смотрим на объект
        yaw = math.atan2(y, x)
        goal_msg.pose.pose.orientation.z = math.sin(yaw / 2.0)
        goal_msg.pose.pose.orientation.w = math.cos(yaw / 2.0)
        
        self.get_logger().info(
            f'Navigating to object at ({x:.2f}, {y:.2f})'
        )
        
        # Отправляем цель
        send_goal_future = self._nav_client.send_goal_async(
            goal_msg,
            feedback_callback=self.nav_feedback_callback
        )
        send_goal_future.add_done_callback(self.nav_goal_response)
    
    def nav_feedback_callback(self, feedback_msg):
        """Feedback от навигации"""
        feedback = feedback_msg.feedback
        self.get_logger().info(
            f'Distance remaining: {feedback.distance_remaining:.2f}m'
        )
    
    def nav_goal_response(self, future):
        """Обработка ответа на цель"""
        goal_handle = future.result()
        
        if not goal_handle.accepted:
            self.get_logger().error('Navigation goal rejected!')
            self.navigating = False
            return
        
        self.get_logger().info('Navigation goal accepted')
        
        # Ждём результата
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.nav_result)
    
    def nav_result(self, future):
        """Финальный результат навигации"""
        status = future.result().status
        
        if status == 4:  # SUCCEEDED
            self.get_logger().info('✓ Successfully reached the object!')
        else:
            self.get_logger().error(f'Navigation failed with status {status}')
        
        self.navigating = False

def main():
    rclpy.init()
    navigator = ObjectNavigator()
    
    try:
        rclpy.spin(navigator)
    except KeyboardInterrupt:
        pass
    
    navigator.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### Как это работает

```
┌─────────────────────────────────────────────────────────────┐
│                   ПРОЦЕСС ИНТЕГРАЦИИ                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. Получаем изображение                                   │
│     camera/image_raw ──→ cv_image                          │
│                                                             │
│  2. Детектируем объект                                     │
│     YOLO(cv_image) ──→ bbox [x1,y1,x2,y2]                 │
│                          class: "cup"                       │
│                          confidence: 0.87                   │
│                                                             │
│  3. Находим центр bbox                                     │
│     center_u = (x1 + x2) / 2                               │
│     center_v = (y1 + y2) / 2                               │
│                                                             │
│  4. Переводим пиксель в луч камеры                         │
│     angle = atan2(u - cx, fx)                              │
│                                                             │
│  5. Берём расстояние из лидара                             │
│     distance = scan.ranges[angle]                          │
│                                                             │
│  6. Вычисляем 3D координаты в camera_link                  │
│     x_cam = (u - cx) * distance / fx                       │
│     z_cam = distance                                        │
│                                                             │
│  7. Трансформируем в map                                   │
│     tf_buffer.lookup_transform('map', 'camera_link')       │
│     (x_map, y_map) = transform(x_cam, z_cam)              │
│                                                             │
│  8. Создаём цель навигации                                 │
│     goal.pose.position.x = x_map - 0.5                     │
│     goal.pose.position.y = y_map                            │
│                                                             │
│  9. Отправляем в Nav2                                      │
│     nav_client.send_goal_async(goal)                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Часть 3: Поведенческие сценарии

### Концепция

Реальный робот должен справляться с различными ситуациями:

```
┌─────────────────────────────────────────────────────────────┐
│                  СЦЕНАРИИ ПОВЕДЕНИЯ                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Сценарий 1: ПОИСК ОБЪЕКТА                                 │
│  ┌──────────────────────────────────────────────┐          │
│  │ 1. Вращение на месте (360°)                  │          │
│  │ 2. Детекция объекта в каждом кадре           │          │
│  │ 3. Если найден ──→ переход к навигации       │          │
│  │ 4. Если не найден ──→ движение в новую точку │          │
│  └──────────────────────────────────────────────┘          │
│                                                             │
│  Сценарий 2: ПРИБЛИЖЕНИЕ                                   │
│  ┌──────────────────────────────────────────────┐          │
│  │ 1. Навигация к объекту (Nav2)                │          │
│  │ 2. Мониторинг прогресса                      │          │
│  │ 3. Если застряли ──→ recovery behavior       │          │
│  │ 4. Если достигли ──→ финальная проверка      │          │
│  └──────────────────────────────────────────────┘          │
│                                                             │
│  Сценарий 3: ВЕРИФИКАЦИЯ                                   │
│  ┌──────────────────────────────────────────────┐          │
│  │ 1. Остановка у объекта                       │          │
│  │ 2. Повторная детекция                        │          │
│  │ 3. Если объект на месте ──→ успех            │          │
│  │ 4. Если объект потерян ──→ возврат к поиску  │          │
│  └──────────────────────────────────────────────┘          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Реализация State Machine

Используем конечный автомат (Finite State Machine):

```python
#!/usr/bin/env python3
from enum import Enum
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from geometry_msgs.msg import Twist
from nav2_msgs.action import NavigateToPose, Spin
from sensor_msgs.msg import Image
import time

class State(Enum):
    """Состояния робота"""
    IDLE = 0           # Ожидание команды
    SEARCHING = 1      # Поиск объекта (вращение)
    NAVIGATING = 2     # Навигация к объекту
    VERIFYING = 3      # Проверка достижения
    SUCCESS = 4        # Успешно завершено
    FAILED = 5         # Ошибка

class ObjectSeekingRobot(Node):
    def __init__(self):
        super().__init__('object_seeking_robot')
        
        # Текущее состояние
        self.state = State.IDLE
        
        # Action клиенты
        self._nav_client = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        self._spin_client = ActionClient(self, Spin, 'spin')
        
        # Publishers
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        
        # Subscriptions
        self.image_sub = self.create_subscription(
            Image,
            '/camera/image_raw',
            self.image_callback,
            10
        )
        
        # Параметры
        self.target_object = 'cup'
        self.object_detected = False
        self.object_position = None
        self.search_timeout = 30.0  # Секунды на поиск
        self.search_start_time = None
        
        # Таймер для state machine
        self.timer = self.create_timer(0.1, self.state_machine_update)
        
        self.get_logger().info('Object Seeking Robot initialized')
    
    def start_mission(self, target_object):
        """Запуск миссии поиска объекта"""
        self.target_object = target_object
        self.state = State.SEARCHING
        self.search_start_time = time.time()
        
        self.get_logger().info(f'Mission started: find {target_object}')
    
    def state_machine_update(self):
        """Основной цикл state machine"""
        
        if self.state == State.IDLE:
            pass  # Ожидаем команду
        
        elif self.state == State.SEARCHING:
            self.searching_behavior()
        
        elif self.state == State.NAVIGATING:
            self.navigating_behavior()
        
        elif self.state == State.VERIFYING:
            self.verifying_behavior()
        
        elif self.state == State.SUCCESS:
            self.get_logger().info('✓ Mission completed successfully!')
            self.state = State.IDLE
        
        elif self.state == State.FAILED:
            self.get_logger().error('✗ Mission failed')
            self.state = State.IDLE
    
    def searching_behavior(self):
        """Поведение в состоянии ПОИСК"""
        
        # Проверяем timeout
        if time.time() - self.search_start_time > self.search_timeout:
            self.get_logger().warn('Search timeout - object not found')
            self.state = State.FAILED
            return
        
        # Если объект детектирован
        if self.object_detected and self.object_position is not None:
            self.get_logger().info('Object found! Switching to NAVIGATING')
            self.state = State.NAVIGATING
            self.send_navigation_goal()
            return
        
        # Продолжаем вращаться
        # (детекция происходит в image_callback)
        self.spin_to_search()
    
    def navigating_behavior(self):
        """Поведение в состоянии НАВИГАЦИЯ"""
        # Проверяется через callbacks от action
        # Если достигли - переходим к VERIFYING
        pass
    
    def verifying_behavior(self):
        """Поведение в состоянии ВЕРИФИКАЦИЯ"""
        
        # Проверяем, виден ли объект сейчас
        if self.object_detected:
            self.get_logger().info('Object verified at destination!')
            self.state = State.SUCCESS
        else:
            self.get_logger().warn('Object not visible at destination')
            # Можно вернуться к поиску или объявить успех
            self.state = State.SUCCESS  # Считаем успехом - добрались
    
    def spin_to_search(self):
        """Вращение для поиска объекта"""
        # Медленное вращение на месте
        twist = Twist()
        twist.angular.z = 0.3  # рад/с
        self.cmd_vel_pub.publish(twist)
    
    def send_navigation_goal(self):
        """Отправляем цель навигации"""
        if self.object_position is None:
            return
        
        x, y = self.object_position
        
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose.header.frame_id = 'map'
        goal_msg.pose.header.stamp = self.get_clock().now().to_msg()
        goal_msg.pose.pose.position.x = x
        goal_msg.pose.pose.position.y = y
        goal_msg.pose.pose.orientation.w = 1.0
        
        send_future = self._nav_client.send_goal_async(goal_msg)
        send_future.add_done_callback(self.nav_response)
    
    def nav_response(self, future):
        """Callback при приёме цели навигации"""
        goal_handle = future.result()
        
        if not goal_handle.accepted:
            self.get_logger().error('Navigation goal rejected')
            self.state = State.FAILED
            return
        
        self.get_logger().info('Navigation in progress...')
        
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.nav_result)
    
    def nav_result(self, future):
        """Callback при завершении навигации"""
        status = future.result().status
        
        if status == 4:  # SUCCEEDED
            self.get_logger().info('Navigation completed')
            
            # Останавливаемся
            self.cmd_vel_pub.publish(Twist())
            
            # Переходим к проверке
            self.state = State.VERIFYING
        else:
            self.get_logger().error('Navigation failed')
            self.state = State.FAILED
    
    def image_callback(self, msg):
        """
        Обработка изображения для детекции
        (упрощённая версия - в реальности здесь YOLO + локализация)
        """
        if self.state != State.SEARCHING:
            return
        
        # ЗДЕСЬ: детекция с YOLO и локализация
        # Для примера - заглушка
        # self.object_detected = True
        # self.object_position = (2.0, 1.0)

def main():
    rclpy.init()
    robot = ObjectSeekingRobot()
    
    # Запускаем миссию
    robot.start_mission('cup')
    
    try:
        rclpy.spin(robot)
    except KeyboardInterrupt:
        pass
    
    robot.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### Диаграмма состояний

```
        ┌──────┐
        │ IDLE │
        └──┬───┘
           │ start_mission()
           ▼
     ┌──────────┐
     │SEARCHING │◄─────────┐
     └────┬─────┘          │
          │ object found   │ object lost
          ▼                │
    ┌───────────┐      ┌────────────┐
    │NAVIGATING │─────►│ VERIFYING  │
    └─────┬─────┘      └──────┬─────┘
          │                   │ verified
          │ failed            ▼
          │            ┌─────────┐
          └───────────►│ SUCCESS │
                       └─────────┘
                              │
                              ▼
                       ┌──────────┐
                       │  FAILED  │
                       └──────────┘
```

---

## Часть 4: Обработка ошибок

### Типы ошибок

```
┌─────────────────────────────────────────────────────────────┐
│                   ТИПЫ ОШИБОК                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. ОШИБКИ ДЕТЕКЦИИ                                        │
│     ❌ Объект не найден                                    │
│     ❌ Ложное срабатывание (не тот объект)                 │
│     ❌ Низкая уверенность детекции                         │
│                                                             │
│  2. ОШИБКИ ЛОКАЛИЗАЦИИ                                     │
│     ❌ Невалидные данные лидара                            │
│     ❌ TF transform не доступен                            │
│     ❌ Объект вне зоны достижимости                        │
│                                                             │
│  3. ОШИБКИ НАВИГАЦИИ                                       │
│     ❌ Путь не найден                                      │
│     ❌ Робот застрял                                       │
│     ❌ Цель в препятствии                                  │
│     ❌ Превышен timeout                                    │
│                                                             │
│  4. СИСТЕМНЫЕ ОШИБКИ                                       │
│     ❌ Сенсор не отвечает                                  │
│     ❌ Action server недоступен                            │
│     ❌ Низкий заряд батареи                                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Стратегии восстановления

```python
class RobustObjectNavigator(Node):
    def __init__(self):
        super().__init__('robust_navigator')
        
        # Счётчики попыток
        self.detection_attempts = 0
        self.max_detection_attempts = 5
        
        self.navigation_attempts = 0
        self.max_navigation_attempts = 3
        
        # Таймауты
        self.detection_timeout = 30.0
        self.navigation_timeout = 60.0
        
        # Логи ошибок
        self.error_history = []
    
    def handle_detection_failure(self, reason):
        """Обработка ошибки детекции"""
        self.detection_attempts += 1
        
        self.get_logger().warn(
            f'Detection failed: {reason} '
            f'(attempt {self.detection_attempts}/{self.max_detection_attempts})'
        )
        
        if self.detection_attempts >= self.max_detection_attempts:
            self.get_logger().error('Max detection attempts reached')
            self.report_failure('Detection failed after multiple attempts')
            return False
        
        # Стратегии восстановления
        if reason == 'object_not_visible':
            # Переместиться в другую позицию
            self.move_to_search_position()
        
        elif reason == 'low_confidence':
            # Подъехать ближе для лучшего обзора
            self.approach_for_better_view()
        
        elif reason == 'sensor_error':
            # Переинициализировать сенсор
            self.reinit_sensor()
        
        return True  # Продолжаем попытки
    
    def handle_navigation_failure(self, error_code):
        """Обработка ошибки навигации"""
        self.navigation_attempts += 1
        
        self.get_logger().warn(
            f'Navigation failed with code {error_code} '
            f'(attempt {self.navigation_attempts}/{self.max_navigation_attempts})'
        )
        
        if self.navigation_attempts >= self.max_navigation_attempts:
            self.get_logger().error('Max navigation attempts reached')
            self.report_failure('Navigation failed after multiple attempts')
            return False
        
        # Стратегии в зависимости от кода ошибки
        if error_code == 'path_not_found':
            # Попробовать альтернативную цель
            self.try_alternative_goal()
        
        elif error_code == 'robot_stuck':
            # Recovery поведение
            self.execute_recovery_spin()
        
        elif error_code == 'goal_occupied':
            # Цель рядом с препятствием - выбрать другую точку
            self.adjust_goal_position()
        
        return True
    
    def handle_transform_error(self, frames):
        """Обработка ошибки TF"""
        self.get_logger().error(
            f'Transform error between {frames[0]} and {frames[1]}'
        )
        
        # Проверяем доступность фреймов
        try:
            # Список всех фреймов
            all_frames = self.tf_buffer.all_frames_as_string()
            self.get_logger().info(f'Available frames:\n{all_frames}')
            
            # Ждём появления трансформации
            for i in range(5):
                time.sleep(1.0)
                if self.tf_buffer.can_transform(frames[0], frames[1], rclpy.time.Time()):
                    self.get_logger().info('Transform now available')
                    return True
            
            return False
            
        except Exception as e:
            self.get_logger().error(f'TF diagnostic failed: {e}')
            return False
    
    def handle_sensor_timeout(self, sensor_name):
        """Обработка таймаута сенсора"""
        self.get_logger().error(f'Sensor timeout: {sensor_name}')
        
        # Проверяем топики
        topic_list = self.get_topic_names_and_types()
        
        expected_topics = {
            'camera': '/camera/image_raw',
            'lidar': '/scan',
            'camera_info': '/camera/camera_info'
        }
        
        missing = []
        for sensor, topic in expected_topics.items():
            if not any(topic in t[0] for t in topic_list):
                missing.append(sensor)
        
        if missing:
            self.get_logger().error(f'Missing sensors: {missing}')
            self.report_failure(f'Sensor unavailable: {missing}')
            return False
        
        return True
    
    def report_failure(self, reason):
        """Финальный отчёт об ошибке"""
        self.error_history.append({
            'timestamp': self.get_clock().now(),
            'reason': reason,
            'state': self.state.name
        })
        
        self.get_logger().error(
            f'Mission failed: {reason}\n'
            f'Error history: {self.error_history}'
        )
        
        # Публикуем статус для внешних систем
        # (можно добавить отдельный топик для статуса)
    
    def try_alternative_goal(self):
        """Выбор альтернативной цели"""
        if self.object_position is None:
            return
        
        x, y = self.object_position
        
        # Пробуем точки вокруг объекта
        alternatives = [
            (x + 0.5, y),      # Справа
            (x - 0.5, y),      # Слева
            (x, y + 0.5),      # Сзади
            (x, y - 0.5),      # Спереди
        ]
        
        for alt_x, alt_y in alternatives:
            self.get_logger().info(f'Trying alternative goal: ({alt_x}, {alt_y})')
            success = self.send_navigation_goal(alt_x, alt_y)
            if success:
                return
    
    def execute_recovery_spin(self):
        """Recovery поведение - вращение на месте"""
        self.get_logger().info('Executing recovery spin')
        
        # Вращение 360°
        spin_goal = Spin.Goal()
        spin_goal.target_yaw = 2 * math.pi
        
        self._spin_client.send_goal_async(spin_goal)
    
    def adjust_goal_position(self):
        """Корректировка позиции цели"""
        if self.object_position is None:
            return
        
        x, y = self.object_position
        
        # Отодвигаем цель дальше от объекта
        approach_distance = 0.8  # Было 0.5, делаем больше
        
        self.get_logger().info(f'Adjusting goal position: approach distance = {approach_distance}m')
        
        self.send_navigation_goal(
            x - approach_distance,
            y
        )
```

### Обработка граничных случаев

```python
def validate_detection(self, detection):
    """Валидация детекции объекта"""
    
    # 1. Проверка уверенности
    if detection.confidence < 0.6:
        self.get_logger().warn(
            f'Low confidence: {detection.confidence:.2f}'
        )
        return False
    
    # 2. Проверка размера bbox
    width = detection.bbox.x2 - detection.bbox.x1
    height = detection.bbox.y2 - detection.bbox.y1
    
    if width < 10 or height < 10:
        self.get_logger().warn(
            f'Detection too small: {width}x{height} pixels'
        )
        return False
    
    if width > 500 or height > 500:
        self.get_logger().warn(
            f'Detection too large: {width}x{height} pixels'
        )
        return False
    
    # 3. Проверка aspect ratio
    aspect_ratio = width / height
    if aspect_ratio > 5.0 or aspect_ratio < 0.2:
        self.get_logger().warn(
            f'Unusual aspect ratio: {aspect_ratio:.2f}'
        )
        return False
    
    # 4. Проверка позиции в кадре
    center_x = (detection.bbox.x1 + detection.bbox.x2) / 2
    center_y = (detection.bbox.y1 + detection.bbox.y2) / 2
    
    if center_x < 50 or center_x > 590:  # Для 640px ширины
        self.get_logger().warn(
            f'Detection at frame edge: x={center_x}'
        )
        return False
    
    return True

def validate_position(self, x, y):
    """Валидация координат цели"""
    
    # 1. Проверка расстояния
    distance = math.sqrt(x**2 + y**2)
    
    if distance < 0.5:
        self.get_logger().warn(f'Target too close: {distance:.2f}m')
        return False
    
    if distance > 10.0:
        self.get_logger().warn(f'Target too far: {distance:.2f}m')
        return False
    
    # 2. Проверка по карте (если есть)
    if self.map_data is not None:
        if self.is_occupied(x, y):
            self.get_logger().warn(
                f'Target position occupied: ({x:.2f}, {y:.2f})'
            )
            return False
    
    # 3. Проверка достижимости
    if not self.is_reachable(x, y):
        self.get_logger().warn(
            f'Target not reachable: ({x:.2f}, {y:.2f})'
        )
        return False
    
    return True

def is_reachable(self, x, y):
    """Проверка достижимости цели"""
    # Запрашиваем путь у Nav2 (без фактического движения)
    # Это можно сделать через ComputePathToPose action
    
    try:
        path = self.request_path(x, y)
        return path is not None and len(path.poses) > 0
    except:
        return False
```

---

## Практическое задание

### Задача

Реализуйте робота, который:
1. Ищет заданный объект (например, "bottle")
2. Подъезжает к нему на расстояние 0.5 метра
3. Обрабатывает ошибки навигации
4. Логирует все события

### Требования

```python
# Файл: object_finding_mission.py

class ObjectFindingMission(Node):
    def __init__(self):
        # TODO: Инициализация
        pass
    
    def start_search(self, object_name):
        """Запуск поиска объекта"""
        # TODO: Начать вращение и детекцию
        pass
    
    def on_object_detected(self, bbox, confidence):
        """Callback при детекции объекта"""
        # TODO:
        # 1. Валидировать детекцию
        # 2. Вычислить 3D координаты
        # 3. Отправить цель навигации
        pass
    
    def on_navigation_complete(self, success):
        """Callback при завершении навигации"""
        # TODO:
        # 1. Если успех - проверить объект
        # 2. Если ошибка - попытаться recovery
        pass
    
    def handle_error(self, error_type):
        """Обработка ошибок"""
        # TODO: Реализовать стратегии восстановления
        pass
```

### Тестирование

1. **В симуляции:**
```bash
# Терминал 1: Запуск симуляции
ros2 launch robot_bringup simulation.launch.py

# Терминал 2: Запуск Nav2
ros2 launch nav2_bringup navigation_launch.py use_sim_time:=true

# Терминал 3: Запуск миссии
ros2 run my_package object_finding_mission

# Терминал 4: Мониторинг
ros2 topic echo /mission_status
```

2. **Проверка работы:**
- Поместите объект в симуляцию
- Запустите поиск
- Наблюдайте в Foxglove Studio:
  - Траекторию робота
  - Детекции камеры
  - Статусы навигации

3. **Тестируйте граничные случаи:**
- Объект вне зоны видимости
- Объект в труднодоступном месте
- Множественные объекты одного класса
- Ложные срабатывания YOLO

---

## Домашнее задание

### Обязательное задание

Реализуйте систему поиска и подъезда к объекту:

**Требования:**
1. Использует YOLO для детекции
2. Вычисляет 3D координаты через лидар
3. Использует Nav2 для навигации
4. Обрабатывает минимум 2 типа ошибок
5. Логирует все этапы

**Критерии:**
- Код запускается без ошибок: **3 балла**
- Робот находит объект: **2 балла**
- Робот подъезжает к объекту: **3 балла**
- Обработка ошибок работает: **2 балла**

### Продвинутое задание (+5 баллов)

Добавьте state machine с 5 состояниями:
- `IDLE` - ожидание
- `SEARCHING` - поиск объекта
- `APPROACHING` - приближение
- `VERIFYING` - проверка
- `COMPLETED` - завершено

**Дополнительные требования:**
- Визуализация состояний в Foxglove
- Таймауты для каждого состояния
- Recovery поведение при застревании
- Логирование переходов состояний

### Экспертное задание (+10 баллов)

Реализуйте поиск нескольких объектов:

```
Задание: "Найди бутылку, затем кружку, затем вернись к начальной позиции"
```

**Требования:**
1. Последовательный поиск объектов
2. Запоминание найденных позиций
3. Оптимальный маршрут обхода
4. Возврат в начальную точку
5. Полный отчёт о миссии

**Бонус (+3 балла):**
- Граф состояний экспортируется в DOT формат
- Визуализация маршрута в Foxglove
- Автоматическое тестирование с 5 различными сценариями

---

## Итоги занятия

### Что мы изучили

1. **Action интерфейс ROS 2:**
   - Отличия от Topics и Services
   - Структура NavigateToPose
   - Асинхронные callbacks

2. **Интеграция модулей:**
   - CV → 3D координаты → Навигация
   - Работа с TF трансформациями
   - Fusion данных сенсоров

3. **Поведенческие сценарии:**
   - Конечные автоматы (FSM)
   - Переходы между состояниями
   - Логика принятия решений

4. **Обработка ошибок:**
   - Типы ошибок в робототехнике
   - Стратегии восстановления
   - Валидация данных

### Навыки

После этого занятия вы можете:
- ✅ Использовать Actions для долгих операций
- ✅ Интегрировать CV и навигацию
- ✅ Проектировать поведение робота через state machines
- ✅ Обрабатывать ошибки в автономных системах

### Связь с реальными проектами

Примеры из Yandex Robotics:

**Yandex.Rover (доставка):**
```
Задача: "Доставь заказ в квартиру 42"
├── SEARCHING: Поиск двери квартиры (CV)
├── APPROACHING: Навигация к двери
├── VERIFYING: Проверка номера квартиры
└── DELIVERING: Вызов лифта
```

**Spectro (инвентаризация):**
```
Задача: "Посчитай товары на полке A3"
├── NAVIGATING: Едем к полке A3
├── SCANNING: Детекция товаров (CV)
├── COUNTING: Подсчёт через ML
└── REPORTING: Отправка данных
```

Это те же паттерны, которые мы изучили!

---

## Контрольные вопросы

1. В чём отличие Action от Service в ROS 2?
2. Какие три типа callback используются в Actions?
3. Как получить прогресс выполнения навигации?
4. Что такое конечный автомат (FSM)?
5. Какие состояния нужны для поиска объекта?
6. Как обработать ошибку "путь не найден"?
7. Зачем нужна валидация координат цели?
8. Что делать, если робот застрял?

---

## Дополнительные материалы

### Документация
- [ROS 2 Actions](https://docs.ros.org/en/humble/Tutorials/Beginner-CLI-Tools/Understanding-ROS2-Actions/Understanding-ROS2-Actions.html)
- [Nav2 Actions API](https://navigation.ros.org/)
- [Behavior Trees](https://www.behaviortree.dev/)

### Примеры кода
- [Nav2 Simple Commander](https://github.com/ros-planning/navigation2/tree/main/nav2_simple_commander)
- [Object Follower Example](https://github.com/ros-planning/navigation2_tutorials)

### Видео
- "ROS 2 Actions Explained" - The Construct
- "Nav2 Integration Tutorial" - Articulated Robotics

---

## Следующее занятие

**Занятие 18: Распознавание и синтез речи**

Добавим голосовое управление:
- Интеграция Yandex SpeechKit
- Обработка команд на естественном языке
- Синтез речи для обратной связи
- Полный пайплайн: "речь → действие → отчёт"
