# Занятие 14: Основы компьютерного зрения — от пикселей до OpenCV

## Цели занятия

### Обучающие:
- Понять природу цифрового изображения как массива чисел
- Освоить базовые операции OpenCV для работы с изображениями
- Научиться работать с камерой робота в ROS 2
- Понять связь между типами сообщений ROS 2 и форматами OpenCV

### Развивающие:
- Сформировать понимание принципов представления визуальной информации
- Развить навыки обработки данных с помощью NumPy
- Освоить конвертацию между форматами данных (ROS ↔ OpenCV)

### Воспитательные:
- Развить интерес к области компьютерного зрения и её применениям
- Показать связь между теоретическими знаниями и реальными применениями
- Сформировать понимание важности визуального восприятия для роботов

---

## Введение: Зачем роботу «зрение»?

**Прогресс курса:**

```
┌─────────────────────────────────────────────────────────────┐
│                    ГДЕ МЫ СЕЙЧАС                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ✅ Модуль 1: Основы ROS 2                                  │
│     - Узлы, топики, сообщения                              │
│     - Координаты, трансформации                            │
│                                                             │
│  ✅ Модуль 2: Навигация                                     │
│     - Одометрия, датчики                                   │
│     - SLAM, локализация                                    │
│     - Nav2, планирование                                   │
│                                                             │
│  ✅ Занятие 13: Checkpoint                                  │
│     - Проверка всех систем                                 │
│     - Интеграция на реальном роботе                        │
│                                                             │
│  🔵 Модуль 3: Компьютерное зрение ← МЫ ЗДЕСЬ               │
│     ┌─────────────────────────────────────┐                │
│     │  Занятие 14: Основы CV и OpenCV     │ ← СЕГОДНЯ     │
│     │  Занятие 15: Нейросети и детекция   │                │
│     │  Занятие 16: Облачные сервисы ИИ    │                │
│     │  Занятие 17: Локализация объектов   │                │
│     │  Занятие 18: Интеграция CV + Nav    │                │
│     └─────────────────────────────────────┘                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Почему компьютерное зрение важно:**

До сих пор наш робот «слеп» — он знает только:
- Где препятствия (лидар)
- Как он движется (одометрия)
- Куда ехать (карта)

Но он НЕ ЗНАЕТ:
- Что перед ним — человек, стул или кошка?
- Какого цвета объект?
- Есть ли нужный предмет в комнате?

```
┌─────────────────────────────────────────────────────────────┐
│              СЕНСОРЫ РОБОТА: ДО И ПОСЛЕ                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Раньше (модуль 2):              Теперь (модуль 3):        │
│                                                             │
│  ┌──────────────┐               ┌──────────────┐           │
│  │    LiDAR     │               │    LiDAR     │           │
│  │  ─────────   │               │  ─────────   │           │
│  │  Расстояния  │               │  Расстояния  │           │
│  │  до объектов │               │  до объектов │           │
│  └──────────────┘               └──────────────┘           │
│                                          +                  │
│                                 ┌──────────────┐           │
│                                 │   КАМЕРА     │           │
│                                 │  ┌────────┐  │           │
│                                 │  │ 🐱     │  │           │
│                                 │  │ Кошка! │  │           │
│                                 │  └────────┘  │           │
│                                 │ Распознавание│           │
│                                 │  объектов    │           │
│                                 └──────────────┘           │
│                                                             │
│  "Что-то есть на расстоянии 2м"  →  "Кошка в 2м от меня!" │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Сегодня мы научимся:**
1. Понимать, как компьютер «видит» изображение
2. Работать с изображениями через OpenCV
3. Получать изображения с камеры робота в ROS 2

---

## Структура занятия (90 минут)

| Время | Этап | Описание |
|-------|------|----------|
| 0-5 мин | Введение | Мотивация, цели занятия |
| 5-25 мин | Теория | Природа цифрового изображения |
| 25-45 мин | Практика 1 | Основы OpenCV — работа с изображениями |
| 45-65 мин | Практика 2 | Камера в ROS 2, cv_bridge |
| 65-80 мин | Практика 3 | Обработка видеопотока с камеры |
| 80-90 мин | Итоги | Рефлексия, домашнее задание |

---

## Часть 1: Природа цифрового изображения (20 минут)

### 1.1 Что такое изображение для компьютера?

**Аналогия с мозаикой:**

Представьте, что изображение — это мозаика из крошечных цветных квадратиков. Каждый квадратик называется **пиксель** (picture element).

```
┌─────────────────────────────────────────────────────────────┐
│              ИЗОБРАЖЕНИЕ = МАССИВ ЧИСЕЛ                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Фотография котика           Как видит компьютер:         │
│   (как видим мы):                                          │
│                                                             │
│   ┌─────────────┐            ┌─────────────────────┐       │
│   │   🐱        │     →      │ 128  45  67  89 ... │       │
│   │             │            │  52 189 201  34 ... │       │
│   │             │            │  78  90 156 178 ... │       │
│   └─────────────┘            │ ...                 │       │
│                              └─────────────────────┘       │
│                                                             │
│   Непрерывное изображение  →  Сетка чисел (матрица)        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 Разрешение изображения

**Разрешение** — это количество пикселей по ширине и высоте.

| Название | Разрешение | Пикселей всего |
|----------|------------|----------------|
| VGA | 640 × 480 | 307,200 |
| HD (720p) | 1280 × 720 | 921,600 |
| Full HD (1080p) | 1920 × 1080 | 2,073,600 |
| 4K | 3840 × 2160 | 8,294,400 |

**Камера нашего робота:** 640 × 480 (VGA) — оптимально для обработки в реальном времени.

```python
# Разрешение изображения в Python/NumPy
import numpy as np

# Создаём «изображение» 480 строк × 640 столбцов
image = np.zeros((480, 640), dtype=np.uint8)

print(f"Форма изображения: {image.shape}")  # (480, 640)
print(f"Высота: {image.shape[0]} пикселей")  # 480
print(f"Ширина: {image.shape[1]} пикселей")  # 640
```

### 1.3 Цветовые модели

**Чёрно-белое изображение (Grayscale):**

Каждый пиксель — одно число от 0 до 255:
- 0 = чёрный
- 255 = белый
- Промежуточные значения = оттенки серого

```python
# Чёрно-белое изображение — 2D массив
gray_image = np.array([
    [0,   50,  100],
    [150, 200, 255]
], dtype=np.uint8)

# Форма: (высота, ширина)
print(gray_image.shape)  # (2, 3)
```

**Цветное изображение (RGB):**

Каждый пиксель — ТРИ числа (каналы):
- **R** (Red) — красный: 0-255
- **G** (Green) — зелёный: 0-255
- **B** (Blue) — синий: 0-255

```
┌─────────────────────────────────────────────────────────────┐
│                   ЦВЕТОВАЯ МОДЕЛЬ RGB                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│           R=255        G=255        B=255                  │
│           G=0          R=0          R=0                    │
│           B=0          B=0          G=0                    │
│            ↓            ↓            ↓                     │
│          🔴           🟢           🔵                      │
│         Красный      Зелёный      Синий                   │
│                                                             │
│                    Комбинации:                             │
│                                                             │
│   R=255, G=255, B=0   →  🟡 Жёлтый                        │
│   R=255, G=0,   B=255 →  🟣 Маджента                       │
│   R=0,   G=255, B=255 →  🔵 Голубой (Cyan)                │
│   R=255, G=255, B=255 →  ⬜ Белый                         │
│   R=0,   G=0,   B=0   →  ⬛ Чёрный                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

```python
# Цветное изображение — 3D массив
color_image = np.zeros((480, 640, 3), dtype=np.uint8)

# Форма: (высота, ширина, каналы)
print(color_image.shape)  # (480, 640, 3)

# Создаём красный пиксель в позиции (100, 200)
color_image[100, 200] = [255, 0, 0]  # [R, G, B]

# Создаём зелёный квадрат
color_image[50:100, 50:100] = [0, 255, 0]
```

### 1.4 Важно: BGR vs RGB

**⚠️ OpenCV использует порядок BGR, а не RGB!**

```
┌─────────────────────────────────────────────────────────────┐
│                    BGR vs RGB                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Большинство библиотек:    OpenCV:                         │
│  RGB (Red, Green, Blue)    BGR (Blue, Green, Red)          │
│                                                             │
│  [255, 0, 0] = Красный     [255, 0, 0] = Синий!           │
│  [0, 0, 255] = Синий       [0, 0, 255] = Красный!         │
│                                                             │
│  Почему так? Исторические причины — старые камеры          │
│  использовали BGR формат.                                  │
│                                                             │
│  Конвертация:                                              │
│  rgb_image = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB)    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 1.5 Система координат изображения

**Важно понимать, как адресуются пиксели:**

```
┌─────────────────────────────────────────────────────────────┐
│            СИСТЕМА КООРДИНАТ ИЗОБРАЖЕНИЯ                    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│    (0,0)───────────────────────────────→ X (столбцы)       │
│      │                                                      │
│      │   ┌───┬───┬───┬───┬───┐                             │
│      │   │0,0│0,1│0,2│0,3│...│  ← Первая строка (row=0)   │
│      │   ├───┼───┼───┼───┼───┤                             │
│      │   │1,0│1,1│1,2│1,3│...│  ← Вторая строка (row=1)   │
│      │   ├───┼───┼───┼───┼───┤                             │
│      │   │2,0│2,1│2,2│2,3│...│                             │
│      │   ├───┼───┼───┼───┼───┤                             │
│      │   │...│...│...│...│...│                             │
│      │   └───┴───┴───┴───┴───┘                             │
│      ↓                                                      │
│   Y (строки)                                               │
│                                                             │
│   Обращение: image[row, col] или image[y, x]               │
│                                                             │
│   ВНИМАНИЕ: Сначала Y (строка), потом X (столбец)!         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

```python
# Доступ к пикселю
pixel = image[100, 200]  # Строка 100, столбец 200

# НЕ image[x, y], а image[y, x] или image[row, col]!
```

---

## Часть 2: Основы OpenCV (20 минут)

### 2.1 Что такое OpenCV?

**OpenCV** (Open Source Computer Vision Library) — библиотека компьютерного зрения:
- Более 2500 оптимизированных алгоритмов
- Работает на Python, C++, Java
- Используется в робототехнике, беспилотниках, медицине

**Установка:**

```bash
# В Docker-контейнере (обычно уже установлено)
pip install opencv-python numpy

# Проверка установки
python3 -c "import cv2; print(cv2.__version__)"
```

### 2.2 Загрузка и сохранение изображений

```python
#!/usr/bin/env python3
"""Базовые операции с изображениями в OpenCV"""

import cv2
import numpy as np

# === ЗАГРУЗКА ИЗОБРАЖЕНИЯ ===

# Загрузка цветного изображения
image = cv2.imread('photo.jpg')

# Проверка успешности загрузки
if image is None:
    print("Ошибка: не удалось загрузить изображение")
else:
    print(f"Изображение загружено: {image.shape}")
    # (480, 640, 3) — высота, ширина, каналы

# Загрузка в оттенках серого
gray = cv2.imread('photo.jpg', cv2.IMREAD_GRAYSCALE)
print(f"Чёрно-белое: {gray.shape}")  # (480, 640)

# === СОХРАНЕНИЕ ИЗОБРАЖЕНИЯ ===

cv2.imwrite('output.jpg', image)
cv2.imwrite('output.png', image)  # PNG без потерь качества

# === ОТОБРАЖЕНИЕ (если есть дисплей) ===

cv2.imshow('Моё изображение', image)
cv2.waitKey(0)  # Ждать нажатия клавиши
cv2.destroyAllWindows()
```

### 2.3 Создание изображений программно

```python
#!/usr/bin/env python3
"""Создание тестовых изображений"""

import cv2
import numpy as np

# === СОЗДАНИЕ ПУСТЫХ ИЗОБРАЖЕНИЙ ===

# Чёрное изображение
black = np.zeros((480, 640, 3), dtype=np.uint8)

# Белое изображение
white = np.ones((480, 640, 3), dtype=np.uint8) * 255

# Изображение определённого цвета (синий в BGR)
blue = np.zeros((480, 640, 3), dtype=np.uint8)
blue[:] = (255, 0, 0)  # BGR: синий

# === РИСОВАНИЕ ПРИМИТИВОВ ===

canvas = np.zeros((480, 640, 3), dtype=np.uint8)

# Линия: начало, конец, цвет, толщина
cv2.line(canvas, (50, 50), (200, 200), (0, 255, 0), 2)

# Прямоугольник: верхний-левый угол, нижний-правый, цвет, толщина
cv2.rectangle(canvas, (100, 100), (300, 250), (0, 0, 255), 3)

# Заполненный прямоугольник (толщина = -1)
cv2.rectangle(canvas, (350, 100), (450, 200), (255, 255, 0), -1)

# Круг: центр, радиус, цвет, толщина
cv2.circle(canvas, (500, 300), 50, (255, 0, 255), 2)

# Текст
cv2.putText(canvas, 'OpenCV!', (50, 400), 
            cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)

cv2.imwrite('canvas.png', canvas)
print("Изображение сохранено: canvas.png")
```

### 2.4 Базовые преобразования

```python
#!/usr/bin/env python3
"""Базовые преобразования изображений"""

import cv2
import numpy as np

# Загружаем тестовое изображение
image = cv2.imread('photo.jpg')
if image is None:
    # Создаём тестовое изображение, если файла нет
    image = np.random.randint(0, 256, (480, 640, 3), dtype=np.uint8)

# === КОНВЕРТАЦИЯ ЦВЕТОВЫХ ПРОСТРАНСТВ ===

# BGR → Оттенки серого
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
print(f"Серое изображение: {gray.shape}")

# BGR → RGB (для matplotlib, PIL и т.д.)
rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

# BGR → HSV (оттенок, насыщенность, яркость)
hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

# === ИЗМЕНЕНИЕ РАЗМЕРА ===

# Уменьшение в 2 раза
small = cv2.resize(image, None, fx=0.5, fy=0.5)
print(f"Уменьшенное: {small.shape}")

# Точный размер
resized = cv2.resize(image, (320, 240))
print(f"Изменённое: {resized.shape}")

# === ПОВОРОТ ===

# Получаем размеры
height, width = image.shape[:2]
center = (width // 2, height // 2)

# Матрица поворота: центр, угол, масштаб
rotation_matrix = cv2.getRotationMatrix2D(center, 45, 1.0)

# Применяем поворот
rotated = cv2.warpAffine(image, rotation_matrix, (width, height))

# === ОТРАЖЕНИЕ ===

# Горизонтальное отражение
flipped_h = cv2.flip(image, 1)

# Вертикальное отражение
flipped_v = cv2.flip(image, 0)

# Оба направления
flipped_both = cv2.flip(image, -1)

# Сохраняем результаты
cv2.imwrite('gray.png', gray)
cv2.imwrite('small.png', small)
cv2.imwrite('rotated.png', rotated)
print("Преобразования сохранены")
```

### 2.5 Работа с областями изображения (ROI)

```python
#!/usr/bin/env python3
"""Работа с областями интереса (ROI - Region of Interest)"""

import cv2
import numpy as np

# Создаём тестовое изображение
image = np.zeros((480, 640, 3), dtype=np.uint8)

# Рисуем что-то для примера
cv2.rectangle(image, (100, 100), (300, 300), (0, 255, 0), -1)
cv2.circle(image, (450, 200), 80, (0, 0, 255), -1)

# === ИЗВЛЕЧЕНИЕ ROI ===

# Синтаксис: image[y1:y2, x1:x2]
roi = image[100:300, 100:300]  # Вырезаем зелёный квадрат
print(f"ROI размер: {roi.shape}")

# === ИЗМЕНЕНИЕ ROI ===

# Закрашиваем область синим
image[50:150, 400:550] = (255, 0, 0)

# Копируем ROI в другое место
image[350:450, 50:150] = cv2.resize(roi, (100, 100))

cv2.imwrite('roi_example.png', image)
print("ROI пример сохранён")
```

---

## Часть 3: Камера в ROS 2 (20 минут)

### 3.1 Типы сообщений для изображений

**sensor_msgs/Image — основное сообщение для изображений:**

```python
# Структура sensor_msgs/Image
std_msgs/Header header
  builtin_interfaces/Time stamp
  string frame_id
uint32 height          # Высота в пикселях
uint32 width           # Ширина в пикселях  
string encoding        # Формат: "rgb8", "bgr8", "mono8", etc.
uint8 is_bigendian     # Порядок байтов
uint32 step            # Байтов на строку (width * channels)
uint8[] data           # Сырые данные изображения
```

**Распространённые форматы encoding:**

| Encoding | Описание | Каналов | Байт/пиксель |
|----------|----------|---------|--------------|
| `mono8` | Чёрно-белое, 8 бит | 1 | 1 |
| `rgb8` | Цветное RGB | 3 | 3 |
| `bgr8` | Цветное BGR (OpenCV) | 3 | 3 |
| `rgba8` | RGB + альфа-канал | 4 | 4 |
| `16UC1` | Глубина, 16 бит | 1 | 2 |

**sensor_msgs/CameraInfo — параметры камеры:**

```python
# Содержит калибровочные данные:
# - Разрешение (width, height)
# - Внутренние параметры (focal length, optical center)
# - Коэффициенты дисторсии
# - Проекционная матрица

# Нужно для:
# - Преобразования пикселей в метры
# - Коррекции искажений объектива
# - 3D-реконструкции
```

### 3.2 cv_bridge — мост между ROS и OpenCV

**cv_bridge** — пакет для конвертации между `sensor_msgs/Image` и `numpy` массивами OpenCV.

```bash
# Установка (обычно уже есть в ROS 2)
sudo apt install ros-humble-cv-bridge
```

**Конвертация ROS → OpenCV:**

```python
from cv_bridge import CvBridge

bridge = CvBridge()

# sensor_msgs/Image → numpy array
cv_image = bridge.imgmsg_to_cv2(ros_image, desired_encoding='bgr8')

# Теперь cv_image — обычный numpy массив для OpenCV
```

**Конвертация OpenCV → ROS:**

```python
# numpy array → sensor_msgs/Image
ros_image = bridge.cv2_to_imgmsg(cv_image, encoding='bgr8')
```

### 3.3 Подписка на топик камеры

```python
#!/usr/bin/env python3
"""Узел ROS 2 для получения изображений с камеры"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2

class CameraSubscriber(Node):
    def __init__(self):
        super().__init__('camera_subscriber')
        
        # Создаём bridge для конвертации
        self.bridge = CvBridge()
        
        # Подписываемся на топик камеры
        self.subscription = self.create_subscription(
            Image,
            '/camera_node/image_raw',  # Топик камеры робота
            self.image_callback,
            10  # QoS глубина очереди
        )
        
        self.get_logger().info('Ожидание изображений с камеры...')
    
    def image_callback(self, msg):
        """Вызывается при получении каждого кадра"""
        try:
            # Конвертируем ROS Image → OpenCV
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            
            # Выводим информацию
            self.get_logger().info(
                f'Получен кадр: {cv_image.shape}, encoding: {msg.encoding}'
            )
            
            # Здесь можно обрабатывать изображение
            # ... cv2.cvtColor, cv2.GaussianBlur, etc.
            
            # Сохраняем кадр (для отладки)
            cv2.imwrite('/tmp/camera_frame.jpg', cv_image)
            
        except Exception as e:
            self.get_logger().error(f'Ошибка обработки: {e}')

def main():
    rclpy.init()
    node = CameraSubscriber()
    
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

### 3.4 Топики камеры на роботе MicroROS-Pi5

**Стандартные топики камеры:**

```bash
# Посмотреть доступные топики камеры
ros2 topic list | grep camera

# Типичные топики:
/camera_node/image_raw          # Сырое изображение
/camera/image_compressed   # Сжатое (JPEG)
/camera/camera_info        # Калибровочные параметры
```

**Проверка работы камеры:**

```bash
# Информация о топике
ros2 topic info /camera_node/image_raw

# Частота публикации
ros2 topic hz /camera_node/image_raw

# Посмотреть одно сообщение (без данных изображения)
ros2 topic echo /camera_node/image_raw --no-arr --once
```

### 3.5 Публикация обработанных изображений

```python
#!/usr/bin/env python3
"""Узел, который получает изображение, обрабатывает и публикует результат"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np

class ImageProcessor(Node):
    def __init__(self):
        super().__init__('image_processor')
        
        self.bridge = CvBridge()
        
        # Подписка на входное изображение
        self.subscription = self.create_subscription(
            Image,
            '/camera_node/image_raw',
            self.process_image,
            10
        )
        
        # Публикация обработанного изображения
        self.publisher = self.create_publisher(
            Image,
            '/camera/image_processed',
            10
        )
        
        self.get_logger().info('Image Processor запущен')
    
    def process_image(self, msg):
        """Обработка изображения"""
        try:
            # ROS → OpenCV
            cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
            
            # === ОБРАБОТКА ===
            
            # Пример 1: Конвертация в оттенки серого
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            
            # Пример 2: Детекция краёв
            edges = cv2.Canny(gray, 50, 150)
            
            # Пример 3: Конвертируем обратно в BGR для публикации
            result = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
            
            # Добавляем текст
            cv2.putText(result, 'Edges', (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # === ПУБЛИКАЦИЯ ===
            
            # OpenCV → ROS
            output_msg = self.bridge.cv2_to_imgmsg(result, 'bgr8')
            output_msg.header = msg.header  # Сохраняем timestamp
            
            self.publisher.publish(output_msg)
            
        except Exception as e:
            self.get_logger().error(f'Ошибка: {e}')

def main():
    rclpy.init()
    node = ImageProcessor()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

---

## Часть 4: Практические упражнения (15 минут)

### Упражнение 1: Симулятор камеры (без реального робота)

Для работы дома без доступа к роботу создадим симулятор камеры:

```python
#!/usr/bin/env python3
"""
camera_simulator.py — генерирует тестовые изображения
Используется для отладки без реальной камеры
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
import numpy as np
import math

class CameraSimulator(Node):
    def __init__(self):
        super().__init__('camera_simulator')
        
        # Параметры камеры
        self.width = 640
        self.height = 480
        self.fps = 30
        
        # Публикаторы
        self.image_pub = self.create_publisher(Image, '/camera_node/image_raw', 10)
        self.info_pub = self.create_publisher(CameraInfo, '/camera/camera_info', 10)
        
        # Таймер для генерации кадров
        self.timer = self.create_timer(1.0 / self.fps, self.publish_frame)
        
        self.frame_count = 0
        self.get_logger().info(
            f'Camera Simulator: {self.width}x{self.height} @ {self.fps} FPS'
        )
    
    def publish_frame(self):
        """Генерирует и публикует тестовый кадр"""
        
        # Создаём изображение
        image = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        
        # Добавляем движущийся градиент
        t = self.frame_count / self.fps
        for y in range(self.height):
            for x in range(self.width):
                r = int(127 + 127 * math.sin(x/50 + t))
                g = int(127 + 127 * math.sin(y/50 + t))
                b = int(127 + 127 * math.sin((x+y)/50 + t))
                image[y, x] = [b, g, r]  # BGR
        
        # Добавляем движущийся круг
        cx = int(self.width/2 + 150 * math.sin(t))
        cy = int(self.height/2 + 100 * math.cos(t))
        
        # Рисуем круг (простая реализация)
        for y in range(max(0, cy-30), min(self.height, cy+30)):
            for x in range(max(0, cx-30), min(self.width, cx+30)):
                if (x-cx)**2 + (y-cy)**2 < 30**2:
                    image[y, x] = [0, 0, 255]  # Красный круг
        
        # Создаём ROS сообщение
        msg = Image()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'camera_link'
        msg.height = self.height
        msg.width = self.width
        msg.encoding = 'bgr8'
        msg.is_bigendian = False
        msg.step = self.width * 3
        msg.data = image.tobytes()
        
        self.image_pub.publish(msg)
        
        # Публикуем CameraInfo
        info_msg = CameraInfo()
        info_msg.header = msg.header
        info_msg.width = self.width
        info_msg.height = self.height
        self.info_pub.publish(info_msg)
        
        self.frame_count += 1
        
        if self.frame_count % self.fps == 0:
            self.get_logger().info(f'Опубликовано {self.frame_count} кадров')

def main():
    rclpy.init()
    node = CameraSimulator()
    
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

### Упражнение 2: Детектор цвета

```python
#!/usr/bin/env python3
"""
color_detector.py — находит объекты определённого цвета
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np

class ColorDetector(Node):
    def __init__(self):
        super().__init__('color_detector')
        
        self.bridge = CvBridge()
        
        # Параметры для поиска красного цвета (HSV)
        # Красный в HSV: H около 0 или 180, S и V высокие
        self.lower_red1 = np.array([0, 100, 100])
        self.upper_red1 = np.array([10, 255, 255])
        self.lower_red2 = np.array([160, 100, 100])
        self.upper_red2 = np.array([180, 255, 255])
        
        self.subscription = self.create_subscription(
            Image, '/camera_node/image_raw', self.detect_color, 10
        )
        
        self.publisher = self.create_publisher(
            Image, '/camera/color_detected', 10
        )
        
        self.get_logger().info('Color Detector: ищем красные объекты')
    
    def detect_color(self, msg):
        try:
            # ROS → OpenCV
            cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
            
            # BGR → HSV
            hsv = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)
            
            # Создаём маску для красного цвета
            mask1 = cv2.inRange(hsv, self.lower_red1, self.upper_red1)
            mask2 = cv2.inRange(hsv, self.lower_red2, self.upper_red2)
            mask = mask1 | mask2
            
            # Находим контуры
            contours, _ = cv2.findContours(
                mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            # Рисуем результат
            result = cv_image.copy()
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > 500:  # Фильтруем мелкие объекты
                    # Рисуем контур
                    cv2.drawContours(result, [contour], -1, (0, 255, 0), 2)
                    
                    # Рисуем ограничивающий прямоугольник
                    x, y, w, h = cv2.boundingRect(contour)
                    cv2.rectangle(result, (x, y), (x+w, y+h), (255, 0, 0), 2)
                    
                    # Вычисляем центр
                    cx, cy = x + w//2, y + h//2
                    cv2.circle(result, (cx, cy), 5, (0, 0, 255), -1)
                    
                    # Подписываем
                    cv2.putText(result, f'Red: ({cx}, {cy})',
                               (x, y-10), cv2.FONT_HERSHEY_SIMPLEX,
                               0.5, (0, 255, 0), 2)
                    
                    self.get_logger().info(
                        f'Найден красный объект в ({cx}, {cy}), площадь: {area}'
                    )
            
            # Публикуем результат
            output_msg = self.bridge.cv2_to_imgmsg(result, 'bgr8')
            output_msg.header = msg.header
            self.publisher.publish(output_msg)
            
        except Exception as e:
            self.get_logger().error(f'Ошибка: {e}')

def main():
    rclpy.init()
    node = ColorDetector()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### Упражнение 3: Запуск и тестирование

```bash
# Терминал 1: Запустить симулятор камеры
cd ~/ros2_ws
source install/setup.bash
python3 camera_simulator.py

# Терминал 2: Запустить детектор цвета
python3 color_detector.py

# Терминал 3: Проверить топики
ros2 topic list
ros2 topic hz /camera_node/image_raw
ros2 topic hz /camera/color_detected

# В Foxglove: добавить панели для визуализации
# - /camera_node/image_raw
# - /camera/color_detected
```

---

## Итоги занятия

### Что мы изучили:

```
┌─────────────────────────────────────────────────────────────┐
│                  ИТОГИ ЗАНЯТИЯ 14                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ✅ Цифровое изображение = массив чисел (пикселей)         │
│                                                             │
│  ✅ Разрешение: ширина × высота (например, 640×480)        │
│                                                             │
│  ✅ Цветовые модели:                                        │
│     - Grayscale: 1 канал (0-255)                           │
│     - RGB/BGR: 3 канала (R, G, B)                          │
│                                                             │
│  ✅ OpenCV: библиотека компьютерного зрения                │
│     - imread/imwrite — чтение/запись                       │
│     - cvtColor — конвертация цветов                        │
│     - resize, flip, rotate — трансформации                 │
│                                                             │
│  ✅ ROS 2 + OpenCV:                                         │
│     - sensor_msgs/Image — сообщение для изображений        │
│     - cv_bridge — конвертация ROS ↔ OpenCV                 │
│     - Подписка и публикация изображений                    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Ключевые команды:

```python
# OpenCV
import cv2
image = cv2.imread('photo.jpg')
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
cv2.imwrite('output.jpg', image)

# cv_bridge
from cv_bridge import CvBridge
bridge = CvBridge()
cv_image = bridge.imgmsg_to_cv2(ros_msg, 'bgr8')
ros_msg = bridge.cv2_to_imgmsg(cv_image, 'bgr8')
```

---

## Домашнее задание

### Задание 1: Теоретическое (обязательное)

**Цель:** Закрепить понимание природы цифровых изображений.

Ответьте на вопросы в файле `homework/lesson14/theory.md`:

1. Чем отличается изображение 640×480 от 1920×1080?
   - Сколько пикселей в каждом?
   - Какое занимает больше памяти и во сколько раз?

2. Изображение 800×600 в формате RGB8:
   - Сколько байтов занимает один пиксель?
   - Сколько байтов занимает всё изображение?
   - Сколько это мегабайтов?

3. Почему OpenCV использует BGR, а не RGB?

4. Как преобразовать координаты пикселя (x=100, y=200) для доступа к массиву NumPy?

### Задание 2: Практическое (обязательное)

**Цель:** Создать узел обработки изображений.

Создайте ROS 2 узел `image_stats.py`, который:
1. Подписывается на `/camera_node/image_raw`
2. Для каждого кадра вычисляет:
   - Среднюю яркость (средний пиксель серого изображения)
   - Самый яркий пиксель (координаты и значение)
   - Доминирующий цвет (средние значения R, G, B)
3. Публикует результаты в лог

```python
# Шаблон
class ImageStats(Node):
    def __init__(self):
        super().__init__('image_stats')
        # ... подписка ...
    
    def analyze_image(self, msg):
        cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        
        # Средняя яркость
        gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
        mean_brightness = np.mean(gray)
        
        # Самый яркий пиксель
        # Подсказка: np.argmax, np.unravel_index
        
        # Доминирующий цвет
        # Подсказка: np.mean по осям
```

**Сдать:** 
- Файл `homework/lesson14/image_stats.py`
- Скриншот работы узла (вывод в терминал)

### Задание 3: Творческое (дополнительное)

**Цель:** Применить знания для решения практической задачи.

Выберите одно из заданий:

**Вариант A: Детектор движения**
- Сравнивайте текущий кадр с предыдущим
- Если разница больше порога — публикуйте "Motion detected!"
- Подсказка: `cv2.absdiff(frame1, frame2)`

**Вариант B: Калейдоскоп**
- Создайте эффект калейдоскопа из входного изображения
- Используйте `cv2.flip` и конкатенацию массивов

**Вариант C: Детектор синего/зелёного**
- Модифицируйте детектор цвета для поиска другого цвета
- Экспериментируйте с параметрами HSV

**Сдать:** Код + демонстрация работы (скриншот или видео)

### Критерии оценки

| Задание | Баллы | Критерии |
|---------|-------|----------|
| Задание 1 | 3 | Все вопросы отвечены корректно |
| Задание 2 | 4 | Узел работает, вычисления корректны |
| Задание 3 | 3 | Реализовано, работает, код читаем |

**Максимум:** 10 баллов
**Минимум для зачёта:** 5 баллов (задания 1 + 2)

---

## Подготовка к следующему занятию

**Занятие 15: Нейросети для детекции объектов**

На следующем занятии мы:
- Познакомимся с нейросетевыми архитектурами для детекции
- Научимся использовать YOLO для распознавания объектов
- Интегрируем детекцию объектов в ROS 2

**Что повторить:**
- Как работает подписка на топики в ROS 2
- Формат `sensor_msgs/Image`
- Базовые операции OpenCV

**Что почитать (по желанию):**
- [OpenCV-Python Tutorials](https://docs.opencv.org/4.x/d6/d00/tutorial_py_root.html)
- [Image Thresholding](https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html)
- [Contour Detection](https://docs.opencv.org/4.x/d4/d73/tutorial_py_contours_begin.html)

---

## Связь с реальным миром

**Где используется компьютерное зрение:**

```
┌─────────────────────────────────────────────────────────────┐
│            ПРИМЕНЕНИЯ КОМПЬЮТЕРНОГО ЗРЕНИЯ                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  🚗 Автопилоты                                              │
│     Tesla, Waymo, Яндекс.Беспилотники                      │
│     Распознавание дорожных знаков, пешеходов, разметки     │
│                                                             │
│  📱 Смартфоны                                               │
│     Face ID, улучшение фото, AR-фильтры                    │
│                                                             │
│  🏭 Производство                                            │
│     Контроль качества, сортировка, дефектоскопия           │
│                                                             │
│  🏥 Медицина                                                │
│     Анализ снимков МРТ, КТ, рентгена                       │
│     Диагностика заболеваний                                │
│                                                             │
│  🛒 Ритейл                                                  │
│     Amazon Go — магазины без касс                          │
│     Распознавание товаров                                  │
│                                                             │
│  🤖 Робототехника                                           │
│     Яндекс.Ровер — распознавание адресов, препятствий     │
│     Складские роботы — поиск товаров                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Яндекс.Ровер:**
- Камеры для детекции препятствий, людей, автомобилей
- Распознавание номеров домов для навигации
- Анализ дорожной ситуации в реальном времени

---

## Мотивационные моменты

**В начале занятия:**
> «Сегодня мы дадим роботу глаза! До сих пор он был как человек с завязанными глазами — знал только расстояния до препятствий. Теперь он научится ВИДЕТЬ.»

**При объяснении пикселей:**
> «Когда вы смотрите на экран телефона, вы видите 2 миллиона крошечных точек. Каждая точка — это три числа: красный, зелёный, синий. Ваш мозг складывает их в картинку за доли секунды.»

**При работе с OpenCV:**
> «OpenCV — это как суперсила для программиста. С помощью нескольких строк кода вы можете делать то, что раньше требовало целых команд исследователей.»

**В конце занятия:**
> «Поздравляю! Теперь вы знаете, как компьютеры видят мир. Это фундамент для всего модуля — детекции объектов, распознавания лиц, автопилотов. На следующем занятии мы добавим нейросети!»

---

## Дополнительные ресурсы

### Документация:
- [OpenCV Documentation](https://docs.opencv.org/)
- [ROS 2 Image Pipeline](https://github.com/ros-perception/image_pipeline)
- [cv_bridge Tutorial](http://wiki.ros.org/cv_bridge/Tutorials)

### Видео:
- [OpenCV Course - Full Tutorial with Python](https://www.youtube.com/watch?v=oXlwWbU8l2o)
- [Computer Vision for ROS](https://www.youtube.com/watch?v=Ax5ztWYsJSo)

### Книги:
- "Learning OpenCV 4" by Kaehler, Bradski
- "Programming Robots with ROS" by Quigley, Gerkey, Smart

---

## Глоссарий

| Термин | Определение |
|--------|-------------|
| **Пиксель** | Минимальный элемент изображения (picture element) |
| **Разрешение** | Количество пикселей по ширине и высоте |
| **RGB** | Цветовая модель: красный, зелёный, синий |
| **BGR** | Цветовая модель OpenCV: синий, зелёный, красный |
| **Grayscale** | Оттенки серого (один канал) |
| **HSV** | Hue, Saturation, Value — альтернативная цветовая модель |
| **OpenCV** | Open Source Computer Vision Library |
| **cv_bridge** | Пакет ROS для конвертации изображений |
| **ROI** | Region of Interest — область интереса |
| **Encoding** | Формат представления пикселей (rgb8, bgr8, mono8) |
