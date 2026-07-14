# Занятие 15: Калибровка камеры и введение в нейронные сети для компьютерного зрения

## Цели занятия

### Обучающие:
- Понять необходимость калибровки камеры и её влияние на точность измерений
- Освоить процедуру калибровки с помощью шахматной доски в OpenCV
- Познакомиться с архитектурой свёрточных нейронных сетей (CNN)
- Научиться использовать предобученные модели для детекции объектов

### Развивающие:
- Сформировать понимание математической модели камеры
- Развить навыки работы с калибровочными данными в ROS 2
- Освоить базовые концепции глубокого обучения для CV

### Воспитательные:
- Показать важность точной калибровки в реальных робототехнических системах
- Продемонстрировать мощь современных методов машинного обучения
- Сформировать критическое отношение к результатам нейросетей

---

## Введение: От пикселей к метрам

**Прогресс курса:**

```
┌─────────────────────────────────────────────────────────────┐
│                    ГДЕ МЫ СЕЙЧАС                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ✅ Модуль 1: Основы ROS 2                                  │
│  ✅ Модуль 2: Навигация                                     │
│  ✅ Занятие 13: Checkpoint                                  │
│  ✅ Занятие 14: Основы CV и OpenCV                          │
│                                                             │
│  🔵 Модуль 3: Компьютерное зрение                          │
│     ┌─────────────────────────────────────┐                │
│     │  Занятие 14: Основы CV и OpenCV     │ ✅             │
│     │  Занятие 15: Калибровка + Нейросети │ ← СЕГОДНЯ     │
│     │  Занятие 16: Облачные сервисы ИИ    │                │
│     │  Занятие 17: Локализация объектов   │                │
│     │  Занятие 18: Интеграция CV + Nav    │                │
│     └─────────────────────────────────────┘                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Проблема прошлого занятия:**

На прошлом занятии мы научились получать изображения с камеры и обрабатывать их. Но есть важный вопрос:

```
┌─────────────────────────────────────────────────────────────┐
│                      ПРОБЛЕМА                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Мы видим объект на изображении:                          │
│                                                             │
│   ┌────────────────────────────┐                           │
│   │                            │                           │
│   │         🎾                 │   Мяч виден в пикселе     │
│   │      (x=320, y=240)        │   (320, 240)              │
│   │                            │                           │
│   └────────────────────────────┘                           │
│                                                             │
│   ❓ Но где этот мяч в РЕАЛЬНОМ мире?                      │
│      - На каком расстоянии от робота?                      │
│      - Под каким углом?                                    │
│      - Какого он размера?                                  │
│                                                             │
│   Без КАЛИБРОВКИ камеры мы не можем                        │
│   перевести ПИКСЕЛИ в МЕТРЫ!                               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**А ещё одна проблема:**

```
┌─────────────────────────────────────────────────────────────┐
│               ОГРАНИЧЕНИЯ КЛАССИЧЕСКИХ МЕТОДОВ              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Методы с прошлого занятия:                               │
│                                                             │
│   ✅ Детекция по цвету          │  Только один цвет       │
│   ✅ Поиск контуров             │  Только простые формы   │
│   ✅ Пороговая фильтрация       │  Чувствительна к свету  │
│                                                             │
│   ❌ Не работает для:                                       │
│      - "Найди кружку" (любого цвета и формы)              │
│      - "Найди человека"                                    │
│      - "Найди дверь"                                       │
│      - "Найди мою собаку"                                  │
│                                                             │
│   Решение: НЕЙРОННЫЕ СЕТИ                                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Сегодня мы научимся:**
1. Калибровать камеру для точных измерений
2. Понимать, как работают нейросети для CV
3. Использовать YOLO для детекции объектов

---

## Структура занятия (90 минут)

| Время | Этап | Описание |
|-------|------|----------|
| 0-5 мин | Введение | Зачем калибровка и нейросети |
| 5-25 мин | Теория 1 | Математическая модель камеры |
| 25-45 мин | Практика 1 | Калибровка камеры |
| 45-60 мин | Теория 2 | Введение в CNN и детекцию |
| 60-80 мин | Практика 2 | YOLO для детекции объектов |
| 80-90 мин | Итоги | Рефлексия, домашнее задание |

---

## Часть 1: Математическая модель камеры (20 минут)

### 1.1 Зачем нужна калибровка?

**Камера — это НЕ идеальный датчик:**

```
┌─────────────────────────────────────────────────────────────┐
│                  ПРОБЛЕМЫ РЕАЛЬНОЙ КАМЕРЫ                   │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. ДИСТОРСИЯ (искажение объектива):                       │
│                                                             │
│     Идеальное:         Реальное (бочка):   Реальное (подуш):│
│     ┌─────────┐        ┌─────────┐        ┌─────────┐      │
│     │ ┌─────┐ │        │ ╭─────╮ │        │ ╭─────╮ │      │
│     │ │     │ │        │╭│     │╮│        │ │     │ │      │
│     │ │     │ │   →    │ │     │ │   или  │╯│     │╰│      │
│     │ │     │ │        │╰│     │╯│        │ │     │ │      │
│     │ └─────┘ │        │ ╰─────╯ │        │ ╰─────╯ │      │
│     └─────────┘        └─────────┘        └─────────┘      │
│     Прямые линии       Barrel             Pincushion       │
│     остаются           (бочка)            (подушка)        │
│     прямыми                                                │
│                                                             │
│  2. НЕИЗВЕСТНЫЕ ПАРАМЕТРЫ:                                 │
│     - Фокусное расстояние (в пикселях)                     │
│     - Центр изображения (не всегда в центре!)             │
│     - Соотношение пикселей (не всегда квадратные)         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Аналогия с глазами:**
> «Когда офтальмолог выписывает очки, он измеряет параметры ВАШИХ глаз. У каждого человека они разные. То же самое с камерами — каждая камера уникальна, и нам нужно её "измерить".»

### 1.2 Pinhole Camera Model (модель камеры-обскуры)

**Базовая геометрия:**

```
┌─────────────────────────────────────────────────────────────┐
│                    МОДЕЛЬ КАМЕРЫ-ОБСКУРЫ                    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│                         Мировые координаты                  │
│                              (X, Y, Z)                      │
│                                 ●                           │
│                                /│                           │
│                               / │                           │
│                              /  │ Z (глубина)               │
│                             /   │                           │
│                            /    │                           │
│     ─────────────────────●──────┼───────────────────        │
│                    Центр камеры │                           │
│                         ╲       │                           │
│                          ╲      │ f (фокусное)              │
│                           ╲     │                           │
│                            ╲    │                           │
│                         ┌───●───┐                           │
│                         │(u,v)  │  Плоскость изображения    │
│                         │       │  (пиксели)                │
│                         └───────┘                           │
│                                                             │
│   Проекция: u = f × X/Z + cx                               │
│             v = f × Y/Z + cy                               │
│                                                             │
│   где (cx, cy) — оптический центр                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 1.3 Внутренние параметры камеры (Intrinsic Matrix)

**Матрица внутренних параметров K:**

```
┌─────────────────────────────────────────────────────────────┐
│                    INTRINSIC MATRIX (K)                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│       ┌             ┐                                       │
│       │ fx   0   cx │                                       │
│   K = │  0  fy   cy │                                       │
│       │  0   0    1 │                                       │
│       └             ┘                                       │
│                                                             │
│   fx, fy — фокусное расстояние в пикселях                  │
│            (по X и Y, могут отличаться!)                   │
│                                                             │
│   cx, cy — координаты главной точки (оптический центр)     │
│            (обычно близко к центру изображения)            │
│                                                             │
│   Типичные значения для камеры 640×480:                    │
│   - fx ≈ fy ≈ 500-800 пикселей                             │
│   - cx ≈ 320 (половина ширины)                             │
│   - cy ≈ 240 (половина высоты)                             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Проекция 3D точки на изображение:**

```python
# Математически:
#
#     ┌   ┐       ┌             ┐   ┌   ┐
#     │ u │       │ fx   0   cx │   │ X │
# s × │ v │   =   │  0  fy   cy │ × │ Y │
#     │ 1 │       │  0   0    1 │   │ Z │
#     └   ┘       └             ┘   └   ┘
#
# где s = Z (глубина, масштабный множитель)

# На Python:
import numpy as np

def project_point_3d_to_2d(point_3d, K):
    """Проецирует 3D точку на плоскость изображения"""
    X, Y, Z = point_3d
    
    fx, fy = K[0, 0], K[1, 1]
    cx, cy = K[0, 2], K[1, 2]
    
    u = fx * X / Z + cx
    v = fy * Y / Z + cy
    
    return (int(u), int(v))

# Пример: точка в 1 метре перед камерой, 10 см вправо
K = np.array([
    [600,   0, 320],
    [  0, 600, 240],
    [  0,   0,   1]
], dtype=np.float64)

point_3d = (0.1, 0.0, 1.0)  # X=0.1м, Y=0, Z=1м
pixel = project_point_3d_to_2d(point_3d, K)
print(f"3D точка {point_3d} → пиксель {pixel}")
# Вывод: 3D точка (0.1, 0.0, 1.0) → пиксель (380, 240)
```

### 1.4 Коэффициенты дисторсии

**Радиальная дисторсия (главная проблема):**

```
┌─────────────────────────────────────────────────────────────┐
│                   РАДИАЛЬНАЯ ДИСТОРСИЯ                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Искажение зависит от расстояния до центра:               │
│                                                             │
│   r² = x² + y²   (квадрат расстояния от центра)            │
│                                                             │
│   x_distorted = x × (1 + k1×r² + k2×r⁴ + k3×r⁶)            │
│   y_distorted = y × (1 + k1×r² + k2×r⁴ + k3×r⁶)            │
│                                                             │
│   Коэффициенты:                                             │
│   - k1 — главный (обычно отрицательный = бочка)            │
│   - k2 — коррекция для краёв                               │
│   - k3 — тонкая коррекция (часто ≈ 0)                      │
│                                                             │
│   Визуально:                                                │
│                                                             │
│      k1 < 0 (бочка)        k1 > 0 (подушка)                │
│        ╭───────╮              ╭───────╮                     │
│       ╱         ╲            ╱   ___   ╲                    │
│      │           │          │  ╱   ╲  │                    │
│      │           │          │ │     │ │                    │
│      │           │          │  ╲___╱  │                    │
│       ╲         ╱            ╲       ╱                      │
│        ╰───────╯              ╰───────╯                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Тангенциальная дисторсия:**

```
┌─────────────────────────────────────────────────────────────┐
│                 ТАНГЕНЦИАЛЬНАЯ ДИСТОРСИЯ                    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Возникает из-за непараллельности объектива и сенсора:    │
│                                                             │
│      Идеально:              Реально:                        │
│                                                             │
│      ║  объектив           ╲  объектив                     │
│      ║                      ╲                              │
│      ═══════════            ═══════════                     │
│        сенсор                  сенсор                       │
│                                (под углом!)                 │
│                                                             │
│   Формулы:                                                  │
│   x_distorted += 2×p1×x×y + p2×(r² + 2×x²)                 │
│   y_distorted += p1×(r² + 2×y²) + 2×p2×x×y                 │
│                                                             │
│   Коэффициенты p1, p2 обычно очень малы                    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Полный вектор коэффициентов дисторсии:**

```python
# OpenCV использует вектор из 4, 5, 8, 12 или 14 коэффициентов
# Стандартный (5 коэффициентов):

distortion_coeffs = np.array([k1, k2, p1, p2, k3])

# Пример типичных значений:
distortion_coeffs = np.array([
    -0.28,   # k1 (радиальная, отрицательная = бочка)
     0.07,   # k2
     0.001,  # p1 (тангенциальная, обычно мала)
    -0.002,  # p2
     0.0     # k3
])
```

### 1.5 sensor_msgs/CameraInfo в ROS 2

**Структура сообщения:**

```python
# sensor_msgs/CameraInfo содержит все параметры калибровки

std_msgs/Header header    # Время и frame_id

uint32 height             # Разрешение
uint32 width

string distortion_model   # "plumb_bob" или "rational_polynomial"
float64[] D               # Коэффициенты дисторсии [k1, k2, p1, p2, k3]

float64[9] K              # Intrinsic matrix (3×3, развёрнута в строку)
                          # [fx, 0, cx, 0, fy, cy, 0, 0, 1]

float64[9] R              # Матрица ректификации (для стереопар)
float64[12] P             # Проекционная матрица (для стереопар)

uint32 binning_x          # Биннинг (объединение пикселей)
uint32 binning_y

sensor_msgs/RegionOfInterest roi  # Область интереса
```

**Чтение CameraInfo:**

```python
#!/usr/bin/env python3
"""Чтение параметров камеры из топика"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo
import numpy as np

class CameraInfoReader(Node):
    def __init__(self):
        super().__init__('camera_info_reader')
        
        self.subscription = self.create_subscription(
            CameraInfo,
            '/camera/camera_info',
            self.camera_info_callback,
            10
        )
        self.get_logger().info('Ожидание CameraInfo...')
    
    def camera_info_callback(self, msg):
        # Извлекаем intrinsic matrix
        K = np.array(msg.K).reshape(3, 3)
        
        # Извлекаем коэффициенты дисторсии
        D = np.array(msg.D)
        
        self.get_logger().info(f'''
Параметры камеры:
  Разрешение: {msg.width}×{msg.height}
  Модель дисторсии: {msg.distortion_model}
  
  Intrinsic matrix K:
    fx = {K[0,0]:.2f}
    fy = {K[1,1]:.2f}
    cx = {K[0,2]:.2f}
    cy = {K[1,2]:.2f}
  
  Дисторсия D: {D}
''')


def main(args=None):
    rclpy.init(args=args)
    node = CameraInfoReader()
    rclpy.spin(node)
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

---

## Часть 2: Практика калибровки камеры (20 минут)

### 2.1 Метод калибровки с шахматной доской

**Почему шахматная доска?**

```
┌─────────────────────────────────────────────────────────────┐
│                ПОЧЕМУ ШАХМАТНАЯ ДОСКА?                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌───┬───┬───┬───┬───┬───┬───┐                            │
│   │▓▓▓│   │▓▓▓│   │▓▓▓│   │▓▓▓│  ← Углы легко детектируются│
│   ├───┼───●───●───●───●───┼───┤                            │
│   │   │▓▓▓│   │▓▓▓│   │▓▓▓│   │  ← Известные расстояния    │
│   ├───●───●───●───●───●───●───┤     между точками          │
│   │▓▓▓│   │▓▓▓│   │▓▓▓│   │▓▓▓│                            │
│   ├───●───●───●───●───●───●───┤  ← Высокий контраст        │
│   │   │▓▓▓│   │▓▓▓│   │▓▓▓│   │                            │
│   └───┴───┴───┴───┴───┴───┴───┘                            │
│                                                             │
│   Преимущества:                                             │
│   1. OpenCV автоматически находит внутренние углы          │
│   2. Мы знаем РЕАЛЬНЫЕ координаты углов                    │
│   3. Работает с любого ракурса                             │
│   4. Легко напечатать на принтере                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Подготовка к калибровке

**Шаг 1: Создаём или печатаем шахматную доску**

```python
#!/usr/bin/env python3
"""Генерация шахматной доски для калибровки"""

import cv2
import numpy as np

def create_chessboard(squares_x=9, squares_y=6, square_size_mm=25, dpi=300):
    """
    Создаёт изображение шахматной доски для печати.
    
    squares_x, squares_y: количество КВАДРАТОВ (не углов!)
    square_size_mm: размер квадрата в мм
    dpi: разрешение печати
    """
    # Пиксели на квадрат
    px_per_mm = dpi / 25.4
    square_px = int(square_size_mm * px_per_mm)
    
    # Размер изображения
    width = squares_x * square_px
    height = squares_y * square_px
    
    # Создаём белое изображение
    board = np.ones((height, width), dtype=np.uint8) * 255
    
    # Рисуем чёрные квадраты
    for i in range(squares_y):
        for j in range(squares_x):
            if (i + j) % 2 == 0:
                x1 = j * square_px
                y1 = i * square_px
                x2 = x1 + square_px
                y2 = y1 + square_px
                board[y1:y2, x1:x2] = 0
    
    # Добавляем белую рамку
    border = 50
    bordered = np.ones((height + 2*border, width + 2*border), dtype=np.uint8) * 255
    bordered[border:-border, border:-border] = board
    
    return bordered

# Генерируем доску 9×6 квадратов (8×5 внутренних углов)
board = create_chessboard(squares_x=9, squares_y=6, square_size_mm=25)
cv2.imwrite('chessboard_9x6.png', board)
print("Шахматная доска сохранена: chessboard_9x6.png")
print("Напечатайте её на листе A4!")
print("Размер квадрата: 25мм")
print("Внутренних углов: 8×5")
```

**Шаг 2: Собираем калибровочные изображения**

```python
#!/usr/bin/env python3
"""Сбор изображений для калибровки камеры"""

import cv2
import os
from datetime import datetime

class CalibrationImageCollector:
    def __init__(self, output_dir='calibration_images'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.image_count = 0
        
        # Параметры шахматной доски
        self.board_size = (8, 5)  # Внутренние углы (squares - 1)
        
    def collect_from_camera(self, camera_index=0):
        """Собираем изображения с веб-камеры"""
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            print("Не удалось открыть камеру!")
            return
        
        print(f"""
╔══════════════════════════════════════════════════════════╗
║           СБОР КАЛИБРОВОЧНЫХ ИЗОБРАЖЕНИЙ                 ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║   Инструкции:                                            ║
║   1. Держите шахматную доску перед камерой              ║
║   2. Нажмите ПРОБЕЛ для сохранения кадра                ║
║   3. Меняйте положение и угол доски                     ║
║   4. Соберите 15-20 разных ракурсов                     ║
║   5. Нажмите ESC для завершения                         ║
║                                                          ║
║   Советы:                                                ║
║   - Покройте всю площадь кадра (углы важны!)            ║
║   - Меняйте расстояние до камеры                        ║
║   - Наклоняйте доску под разными углами                 ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
        """)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Пытаемся найти шахматную доску
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            found, corners = cv2.findChessboardCorners(
                gray, self.board_size,
                cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
            )
            
            # Рисуем результат
            display = frame.copy()
            if found:
                cv2.drawChessboardCorners(display, self.board_size, corners, found)
                status = "✓ Доска найдена! Нажмите ПРОБЕЛ"
                color = (0, 255, 0)
            else:
                status = "✗ Доска не найдена"
                color = (0, 0, 255)
            
            cv2.putText(display, status, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            cv2.putText(display, f"Собрано: {self.image_count}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            cv2.imshow('Calibration', display)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord(' ') and found:
                # Сохраняем изображение
                filename = f"calib_{self.image_count:02d}.png"
                filepath = os.path.join(self.output_dir, filename)
                cv2.imwrite(filepath, frame)
                self.image_count += 1
                print(f"Сохранено: {filepath}")
                
            elif key == 27:  # ESC
                break
        
        cap.release()
        cv2.destroyAllWindows()
        print(f"\nСобрано {self.image_count} изображений в {self.output_dir}/")


if __name__ == '__main__':
    collector = CalibrationImageCollector()
    collector.collect_from_camera()
```

### 2.3 Калибровка камеры

```python
#!/usr/bin/env python3
"""Калибровка камеры по собранным изображениям"""

import cv2
import numpy as np
import glob
import json

class CameraCalibrator:
    def __init__(self, board_size=(8, 5), square_size=0.025):
        """
        board_size: количество внутренних углов (width, height)
        square_size: размер квадрата в метрах
        """
        self.board_size = board_size
        self.square_size = square_size
        
        # Подготавливаем "идеальные" 3D координаты углов
        # (0,0,0), (1,0,0), (2,0,0)...
        self.objp = np.zeros((board_size[0] * board_size[1], 3), np.float32)
        self.objp[:, :2] = np.mgrid[0:board_size[0], 0:board_size[1]].T.reshape(-1, 2)
        self.objp *= square_size
        
        # Списки для хранения точек
        self.objpoints = []  # 3D точки в мировых координатах
        self.imgpoints = []  # 2D точки в координатах изображения
        
        self.image_size = None
        
    def process_images(self, image_pattern):
        """Обрабатываем все калибровочные изображения"""
        images = glob.glob(image_pattern)
        
        if len(images) == 0:
            print(f"Не найдено изображений по шаблону: {image_pattern}")
            return False
        
        print(f"Найдено {len(images)} изображений")
        
        successful = 0
        for fname in images:
            img = cv2.imread(fname)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            if self.image_size is None:
                self.image_size = gray.shape[::-1]
            
            # Ищем углы шахматной доски
            flags = (cv2.CALIB_CB_ADAPTIVE_THRESH + 
                    cv2.CALIB_CB_NORMALIZE_IMAGE +
                    cv2.CALIB_CB_FAST_CHECK)
            
            ret, corners = cv2.findChessboardCorners(gray, self.board_size, flags)
            
            if ret:
                # Уточняем положение углов с субпиксельной точностью
                criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 
                           30, 0.001)
                corners2 = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)
                
                self.objpoints.append(self.objp)
                self.imgpoints.append(corners2)
                
                successful += 1
                print(f"  ✓ {fname}")
            else:
                print(f"  ✗ {fname} — доска не найдена")
        
        print(f"\nУспешно обработано: {successful}/{len(images)}")
        return successful >= 10  # Минимум 10 изображений для хорошей калибровки
    
    def calibrate(self):
        """Выполняем калибровку"""
        if len(self.objpoints) < 10:
            print("Недостаточно изображений! Нужно минимум 10.")
            return None
        
        print("\nКалибрую камеру...")
        
        # Главная функция калибровки
        ret, K, dist, rvecs, tvecs = cv2.calibrateCamera(
            self.objpoints,
            self.imgpoints,
            self.image_size,
            None, None
        )
        
        if ret:
            print("\n" + "="*60)
            print("КАЛИБРОВКА УСПЕШНА!")
            print("="*60)
            
            print(f"\nОшибка репроекции: {ret:.4f} пикселей")
            print("(Хорошо если < 0.5, отлично если < 0.2)")
            
            print(f"\nIntrinsic Matrix K:")
            print(f"  fx = {K[0,0]:.2f}")
            print(f"  fy = {K[1,1]:.2f}")
            print(f"  cx = {K[0,2]:.2f}")
            print(f"  cy = {K[1,2]:.2f}")
            
            print(f"\nDistortion coefficients:")
            print(f"  k1 = {dist[0,0]:.6f}")
            print(f"  k2 = {dist[0,1]:.6f}")
            print(f"  p1 = {dist[0,2]:.6f}")
            print(f"  p2 = {dist[0,3]:.6f}")
            print(f"  k3 = {dist[0,4]:.6f}")
            
            return {
                'reprojection_error': ret,
                'camera_matrix': K,
                'distortion_coeffs': dist,
                'image_size': self.image_size
            }
        else:
            print("Калибровка не удалась!")
            return None
    
    def save_calibration(self, calibration, filename='camera_calibration.json'):
        """Сохраняем результаты в файл"""
        data = {
            'image_width': self.image_size[0],
            'image_height': self.image_size[1],
            'camera_matrix': calibration['camera_matrix'].tolist(),
            'distortion_coefficients': calibration['distortion_coeffs'].tolist(),
            'reprojection_error': calibration['reprojection_error']
        }
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"\nКалибровка сохранена в {filename}")
        
    def save_calibration_yaml(self, calibration, filename='camera.yaml'):
        """Сохраняем в YAML формате для ROS"""
        K = calibration['camera_matrix']
        D = calibration['distortion_coeffs']
        
        yaml_content = f"""image_width: {self.image_size[0]}
image_height: {self.image_size[1]}
camera_name: robot_camera
camera_matrix:
  rows: 3
  cols: 3
  data: [{K[0,0]}, {K[0,1]}, {K[0,2]}, {K[1,0]}, {K[1,1]}, {K[1,2]}, {K[2,0]}, {K[2,1]}, {K[2,2]}]
distortion_model: plumb_bob
distortion_coefficients:
  rows: 1
  cols: 5
  data: [{D[0,0]}, {D[0,1]}, {D[0,2]}, {D[0,3]}, {D[0,4]}]
rectification_matrix:
  rows: 3
  cols: 3
  data: [1, 0, 0, 0, 1, 0, 0, 0, 1]
projection_matrix:
  rows: 3
  cols: 4
  data: [{K[0,0]}, 0, {K[0,2]}, 0, 0, {K[1,1]}, {K[1,2]}, 0, 0, 0, 1, 0]
"""
        with open(filename, 'w') as f:
            f.write(yaml_content)
        
        print(f"ROS калибровка сохранена в {filename}")


def main():
    # Создаём калибратор
    # Внимание: размер квадрата в МЕТРАХ!
    calibrator = CameraCalibrator(
        board_size=(8, 5),      # 8×5 внутренних углов
        square_size=0.025       # 25 мм = 0.025 м
    )
    
    # Обрабатываем изображения
    if calibrator.process_images('calibration_images/*.png'):
        # Калибруем
        result = calibrator.calibrate()
        
        if result:
            # Сохраняем
            calibrator.save_calibration(result)
            calibrator.save_calibration_yaml(result)


if __name__ == '__main__':
    main()
```

### 2.4 Применение калибровки (undistortion)

```python
#!/usr/bin/env python3
"""Коррекция дисторсии изображений"""

import cv2
import numpy as np
import json

def load_calibration(filename='camera_calibration.json'):
    """Загружаем калибровку из файла"""
    with open(filename, 'r') as f:
        data = json.load(f)
    
    K = np.array(data['camera_matrix'])
    D = np.array(data['distortion_coefficients'])
    image_size = (data['image_width'], data['image_height'])
    
    return K, D, image_size


def undistort_image(image, K, D):
    """Убираем дисторсию с изображения"""
    h, w = image.shape[:2]
    
    # Получаем оптимальную новую матрицу камеры
    # alpha=0 — все пиксели валидны (могут быть чёрные края)
    # alpha=1 — сохраняем все исходные пиксели
    new_K, roi = cv2.getOptimalNewCameraMatrix(K, D, (w, h), 1, (w, h))
    
    # Убираем дисторсию
    undistorted = cv2.undistort(image, K, D, None, new_K)
    
    # Обрезаем по ROI (опционально)
    x, y, w, h = roi
    if w > 0 and h > 0:
        undistorted = undistorted[y:y+h, x:x+w]
    
    return undistorted


def compare_distortion(image, K, D):
    """Показываем сравнение до и после"""
    undistorted = undistort_image(image, K, D)
    
    # Ресайзим для сравнения
    h, w = image.shape[:2]
    undistorted_resized = cv2.resize(undistorted, (w, h))
    
    # Склеиваем горизонтально
    comparison = np.hstack([image, undistorted_resized])
    
    # Добавляем подписи
    cv2.putText(comparison, "Original", (10, 30), 
               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.putText(comparison, "Undistorted", (w + 10, 30), 
               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    
    return comparison


# Пример использования
if __name__ == '__main__':
    # Загружаем калибровку
    K, D, image_size = load_calibration()
    
    # Загружаем изображение
    img = cv2.imread('test_image.jpg')
    
    if img is not None:
        comparison = compare_distortion(img, K, D)
        cv2.imwrite('distortion_comparison.png', comparison)
        print("Сравнение сохранено: distortion_comparison.png")
```

### 2.5 ROS 2 узел для публикации CameraInfo

```python
#!/usr/bin/env python3
"""ROS 2 узел публикации CameraInfo"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge
import cv2
import numpy as np
import json

class CalibratedCameraNode(Node):
    def __init__(self):
        super().__init__('calibrated_camera')
        
        # Загружаем калибровку
        self.load_calibration('camera_calibration.json')
        
        # Publishers
        self.image_pub = self.create_publisher(Image, '/camera/image_raw', 10)
        self.info_pub = self.create_publisher(CameraInfo, '/camera/camera_info', 10)
        self.image_rect_pub = self.create_publisher(Image, '/camera/image_rect', 10)
        
        # cv_bridge
        self.bridge = CvBridge()
        
        # Открываем камеру
        self.cap = cv2.VideoCapture(0)
        
        # Таймер для захвата кадров
        self.timer = self.create_timer(0.033, self.capture_frame)  # ~30 FPS
        
        self.get_logger().info('Calibrated camera node started')
    
    def load_calibration(self, filename):
        """Загружаем параметры калибровки"""
        with open(filename, 'r') as f:
            data = json.load(f)
        
        self.K = np.array(data['camera_matrix'])
        self.D = np.array(data['distortion_coefficients'])
        self.image_width = data['image_width']
        self.image_height = data['image_height']
        
        # Создаём сообщение CameraInfo
        self.camera_info_msg = CameraInfo()
        self.camera_info_msg.width = self.image_width
        self.camera_info_msg.height = self.image_height
        self.camera_info_msg.distortion_model = 'plumb_bob'
        self.camera_info_msg.d = self.D.flatten().tolist()
        self.camera_info_msg.k = self.K.flatten().tolist()
        self.camera_info_msg.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
        
        # Projection matrix
        P = np.zeros((3, 4))
        P[:3, :3] = self.K
        self.camera_info_msg.p = P.flatten().tolist()
        
        self.get_logger().info(f'Loaded calibration: {self.image_width}x{self.image_height}')
    
    def capture_frame(self):
        """Захватываем и публикуем кадр"""
        ret, frame = self.cap.read()
        if not ret:
            return
        
        # Время
        stamp = self.get_clock().now().to_msg()
        
        # Публикуем raw изображение
        raw_msg = self.bridge.cv2_to_imgmsg(frame, 'bgr8')
        raw_msg.header.stamp = stamp
        raw_msg.header.frame_id = 'camera_link'
        self.image_pub.publish(raw_msg)
        
        # Публикуем CameraInfo
        self.camera_info_msg.header.stamp = stamp
        self.camera_info_msg.header.frame_id = 'camera_link'
        self.info_pub.publish(self.camera_info_msg)
        
        # Публикуем rectified изображение
        rectified = cv2.undistort(frame, self.K, self.D)
        rect_msg = self.bridge.cv2_to_imgmsg(rectified, 'bgr8')
        rect_msg.header.stamp = stamp
        rect_msg.header.frame_id = 'camera_link'
        self.image_rect_pub.publish(rect_msg)


def main(args=None):
    rclpy.init(args=args)
    node = CalibratedCameraNode()
    rclpy.spin(node)
    node.cap.release()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

---

## Часть 3: Введение в нейронные сети для CV (15 минут)

### 3.1 Почему нейросети?

**Ограничения классических методов:**

```
┌─────────────────────────────────────────────────────────────┐
│        КЛАССИЧЕСКИЕ МЕТОДЫ vs НЕЙРОННЫЕ СЕТИ               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   КЛАССИЧЕСКИЕ МЕТОДЫ:                                      │
│   ┌──────────────────────────────────────────────────┐     │
│   │ Программист                  Результат           │     │
│   │     │                            ↑               │     │
│   │     ▼                            │               │     │
│   │  Придумывает      →    Пишет    →  Детектирует  │     │
│   │   правила               код         объекты     │     │
│   │                                                  │     │
│   │  "Если пиксель красный И форма круглая,         │     │
│   │   то это, наверное, яблоко..."                  │     │
│   └──────────────────────────────────────────────────┘     │
│                                                             │
│   ❌ Невозможно описать ВСЕ объекты правилами              │
│   ❌ Не работает при изменении освещения                   │
│   ❌ Не масштабируется                                     │
│                                                             │
│   НЕЙРОННЫЕ СЕТИ:                                          │
│   ┌──────────────────────────────────────────────────┐     │
│   │ Данные (миллионы картинок с разметкой)          │     │
│   │     │                                            │     │
│   │     ▼                                            │     │
│   │  Обучение       →   Модель   →   Детектирует    │     │
│   │  (автоматически     (веса)       объекты        │     │
│   │   находит                                        │     │
│   │   признаки)                                      │     │
│   └──────────────────────────────────────────────────┘     │
│                                                             │
│   ✅ Сама находит признаки объектов                        │
│   ✅ Устойчива к вариациям                                 │
│   ✅ Масштабируется на тысячи классов                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Свёрточные нейронные сети (CNN)

**Идея свёртки:**

```
┌─────────────────────────────────────────────────────────────┐
│                    ОПЕРАЦИЯ СВЁРТКИ                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Входное изображение        Фильтр (kernel)               │
│   ┌─────────────────┐        ┌───────┐                     │
│   │ 1  2  3  4  5   │        │-1 0 1 │                     │
│   │ 2  3  4  5  6   │   *    │-2 0 2 │  = ?                │
│   │ 3  4  5  6  7   │        │-1 0 1 │                     │
│   │ 4  5  6  7  8   │        └───────┘                     │
│   │ 5  6  7  8  9   │      Sobel фильтр                    │
│   └─────────────────┘      (детектирует                    │
│                             вертикальные                    │
│                             края)                           │
│                                                             │
│   Процесс:                                                  │
│   ┌───┬───┬───┐                                            │
│   │ 1 │ 2 │ 3 │  × [-1,0,1]                                │
│   ├───┼───┼───┤  × [-2,0,2]  →  сумма  →  результат       │
│   │ 2 │ 3 │ 4 │  × [-1,0,1]                                │
│   ├───┼───┼───┤                                            │
│   │ 3 │ 4 │ 5 │  = 1×(-1) + 3×1 + 2×(-2) + 4×2 +          │
│   └───┴───┴───┘    3×(-1) + 5×1 = 8                        │
│                                                             │
│   В CNN фильтры ОБУЧАЮТСЯ автоматически!                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Архитектура CNN:**

```
┌─────────────────────────────────────────────────────────────┐
│               АРХИТЕКТУРА CNN ДЛЯ КЛАССИФИКАЦИИ             │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Вход          Свёрточные слои        Полносвязные  Выход │
│                                                             │
│  ┌──────┐      ┌────┐ ┌────┐ ┌────┐    ┌───┐ ┌───┐ ┌────┐ │
│  │      │      │    │ │    │ │    │    │   │ │   │ │кошка│ │
│  │ 🐱   │  →   │    │→│    │→│    │ →  │   │→│   │→│собака│ │
│  │      │      │    │ │    │ │    │    │   │ │   │ │птица│ │
│  │224×224│     │    │ │    │ │    │    │   │ │   │ │ ... │ │
│  └──────┘      └────┘ └────┘ └────┘    └───┘ └───┘ └────┘ │
│                                                             │
│               Извлечение               Классификация        │
│               признаков                                     │
│                                                             │
│   Что происходит:                                           │
│   - Первые слои: края, текстуры                            │
│   - Средние слои: части объектов (глаза, уши)              │
│   - Последние слои: целые объекты                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 3.3 Задача детекции объектов

**Три уровня задач CV:**

```
┌─────────────────────────────────────────────────────────────┐
│                    ЗАДАЧИ КОМПЬЮТЕРНОГО ЗРЕНИЯ              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   1. КЛАССИФИКАЦИЯ                                          │
│      ┌─────────┐                                           │
│      │  🐱    │  →  "Это кошка"                            │
│      │         │     (один класс на всё изображение)       │
│      └─────────┘                                           │
│                                                             │
│   2. ДЕТЕКЦИЯ (Object Detection)                           │
│      ┌─────────┐                                           │
│      │ ┌───┐   │  →  "Кошка: [x1,y1,x2,y2]"               │
│      │ │🐱│   │     "Собака: [x3,y3,x4,y4]"               │
│      │ └───┘   │     (где + что)                           │
│      │   ┌───┐ │                                           │
│      │   │🐕│ │                                           │
│      │   └───┘ │                                           │
│      └─────────┘                                           │
│                                                             │
│   3. СЕГМЕНТАЦИЯ                                            │
│      ┌─────────┐                                           │
│      │▓▓▓      │  →  Пиксельная маска каждого объекта     │
│      │▓▓▓      │     (контур объекта)                      │
│      │    ░░░░ │                                           │
│      │    ░░░░ │                                           │
│      └─────────┘                                           │
│                                                             │
│   Для робототехники чаще всего нужна ДЕТЕКЦИЯ:             │
│   - Где объект? (bounding box)                             │
│   - Что это? (класс)                                       │
│   - Насколько уверены? (confidence)                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 3.4 YOLO — You Only Look Once

**Почему YOLO популярен:**

```
┌─────────────────────────────────────────────────────────────┐
│                         YOLO                                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   YOLO = You Only Look Once                                │
│                                                             │
│   Особенности:                                              │
│   ✅ БЫСТРО — один проход по изображению                   │
│   ✅ Real-time — 30-60 FPS на GPU                          │
│   ✅ Точно — state-of-the-art качество                     │
│   ✅ Просто — готовые модели для Python                    │
│                                                             │
│   Версии:                                                   │
│   - YOLOv5 — PyTorch, популярная                           │
│   - YOLOv8 — Ultralytics, актуальная                       │
│   - YOLOv11 — самая новая (2024)                           │
│                                                             │
│   Размеры моделей:                                          │
│   ┌──────────┬─────────┬─────────┬─────────────────┐       │
│   │ Модель   │ Размер  │ Скорость│ Точность (mAP)  │       │
│   ├──────────┼─────────┼─────────┼─────────────────┤       │
│   │ YOLOv8n  │ 3.2 MB  │ Быстро  │ Ниже            │       │
│   │ YOLOv8s  │ 11 MB   │ Быстро  │ Средняя         │       │
│   │ YOLOv8m  │ 26 MB   │ Средне  │ Хорошая         │       │
│   │ YOLOv8l  │ 44 MB   │ Медленно│ Высокая         │       │
│   │ YOLOv8x  │ 68 MB   │ Медленно│ Лучшая          │       │
│   └──────────┴─────────┴─────────┴─────────────────┘       │
│                                                             │
│   Для Raspberry Pi 5: YOLOv8n или YOLOv8s                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Как работает YOLO:**

```
┌─────────────────────────────────────────────────────────────┐
│                   КАК РАБОТАЕТ YOLO                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   1. Делим изображение на сетку:                           │
│                                                             │
│      ┌───┬───┬───┬───┬───┐                                 │
│      │   │   │   │   │   │                                 │
│      ├───┼───┼───┼───┼───┤                                 │
│      │   │ 🐱│   │   │   │  Каждая ячейка предсказывает:  │
│      ├───┼───┼───┼───┼───┤  - Есть ли объект?             │
│      │   │   │   │ 🐕│   │  - Координаты bbox             │
│      ├───┼───┼───┼───┼───┤  - Класс объекта               │
│      │   │   │   │   │   │  - Уверенность                 │
│      └───┴───┴───┴───┴───┘                                 │
│                                                             │
│   2. Для каждой ячейки предсказываем:                      │
│                                                             │
│      Выход = [x, y, w, h, confidence, class1, class2, ...] │
│                                                             │
│      x, y — центр объекта                                  │
│      w, h — ширина и высота bbox                           │
│      confidence — уверенность (0-1)                        │
│      class1, class2... — вероятности классов               │
│                                                             │
│   3. Non-Maximum Suppression (NMS):                        │
│      Убираем дублирующие боксы                             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Часть 4: Практика — YOLO для детекции (20 минут)

### 4.1 Установка Ultralytics YOLO

```bash
# Установка
pip install ultralytics --break-system-packages

# Проверка установки
python3 -c "from ultralytics import YOLO; print('YOLO установлен!')"
```

### 4.2 Простейший пример детекции

```python
#!/usr/bin/env python3
"""Простейший пример детекции объектов с YOLO"""

from ultralytics import YOLO
import cv2

# Загружаем предобученную модель
# При первом запуске скачает веса (~6 MB для nano)
model = YOLO('yolov8n.pt')  # nano — самая лёгкая

# Детекция на изображении
results = model('test_image.jpg')

# Показываем результат
for result in results:
    # Получаем изображение с нарисованными боксами
    annotated = result.plot()
    
    # Сохраняем
    cv2.imwrite('detection_result.jpg', annotated)
    
    # Выводим информацию о найденных объектах
    boxes = result.boxes
    for box in boxes:
        # Координаты
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        
        # Уверенность
        confidence = box.conf[0].item()
        
        # Класс
        class_id = int(box.cls[0].item())
        class_name = model.names[class_id]
        
        print(f"Найден: {class_name}")
        print(f"  Координаты: ({x1:.0f}, {y1:.0f}) - ({x2:.0f}, {y2:.0f})")
        print(f"  Уверенность: {confidence:.2%}")
        print()

print("Результат сохранён: detection_result.jpg")
```

### 4.3 Детекция в реальном времени

```python
#!/usr/bin/env python3
"""Детекция объектов в реальном времени с веб-камеры"""

from ultralytics import YOLO
import cv2
import time

class RealtimeDetector:
    def __init__(self, model_name='yolov8n.pt', confidence_threshold=0.5):
        self.model = YOLO(model_name)
        self.confidence_threshold = confidence_threshold
        
    def detect_from_camera(self, camera_index=0):
        """Запуск детекции с камеры"""
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            print("Не удалось открыть камеру!")
            return
        
        print("Нажмите 'q' для выхода")
        
        fps_counter = 0
        fps_start_time = time.time()
        fps = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Детекция
            results = self.model(frame, conf=self.confidence_threshold, verbose=False)
            
            # Рисуем результаты
            annotated = results[0].plot()
            
            # Считаем FPS
            fps_counter += 1
            if time.time() - fps_start_time >= 1.0:
                fps = fps_counter
                fps_counter = 0
                fps_start_time = time.time()
            
            # Добавляем FPS на изображение
            cv2.putText(annotated, f"FPS: {fps}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Добавляем количество объектов
            num_objects = len(results[0].boxes)
            cv2.putText(annotated, f"Objects: {num_objects}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            cv2.imshow('YOLO Detection', annotated)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()


if __name__ == '__main__':
    detector = RealtimeDetector(
        model_name='yolov8n.pt',
        confidence_threshold=0.5
    )
    detector.detect_from_camera()
```

### 4.4 Интеграция YOLO с ROS 2

```python
#!/usr/bin/env python3
"""ROS 2 узел для детекции объектов с YOLO"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2DArray, Detection2D, ObjectHypothesisWithPose
from std_msgs.msg import Header
from cv_bridge import CvBridge
from ultralytics import YOLO
import cv2
import numpy as np

class YoloDetectorNode(Node):
    def __init__(self):
        super().__init__('yolo_detector')
        
        # Параметры
        self.declare_parameter('model', 'yolov8n.pt')
        self.declare_parameter('confidence', 0.5)
        self.declare_parameter('device', 'cpu')  # или 'cuda:0' для GPU
        
        model_name = self.get_parameter('model').value
        self.confidence = self.get_parameter('confidence').value
        device = self.get_parameter('device').value
        
        # Загружаем модель
        self.get_logger().info(f'Загрузка модели {model_name}...')
        self.model = YOLO(model_name)
        self.model.to(device)
        
        # cv_bridge
        self.bridge = CvBridge()
        
        # Подписка на камеру
        self.subscription = self.create_subscription(
            Image,
            '/camera/image_raw',
            self.image_callback,
            10
        )
        
        # Публикация детекций
        self.detection_pub = self.create_publisher(
            Detection2DArray,
            '/detections',
            10
        )
        
        # Публикация изображения с разметкой
        self.annotated_pub = self.create_publisher(
            Image,
            '/camera/image_annotated',
            10
        )
        
        self.get_logger().info('YOLO detector готов!')
    
    def image_callback(self, msg):
        """Обработка входящего изображения"""
        # Конвертируем ROS Image → OpenCV
        cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        
        # Детекция
        results = self.model(cv_image, conf=self.confidence, verbose=False)
        
        # Создаём сообщение с детекциями
        detections_msg = Detection2DArray()
        detections_msg.header = msg.header
        
        for result in results:
            for box in result.boxes:
                detection = Detection2D()
                
                # Bounding box
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                detection.bbox.center.position.x = (x1 + x2) / 2
                detection.bbox.center.position.y = (y1 + y2) / 2
                detection.bbox.size_x = x2 - x1
                detection.bbox.size_y = y2 - y1
                
                # Класс и уверенность
                hypothesis = ObjectHypothesisWithPose()
                hypothesis.hypothesis.class_id = self.model.names[int(box.cls[0])]
                hypothesis.hypothesis.score = float(box.conf[0])
                detection.results.append(hypothesis)
                
                detections_msg.detections.append(detection)
        
        # Публикуем детекции
        self.detection_pub.publish(detections_msg)
        
        # Публикуем аннотированное изображение
        annotated = results[0].plot()
        annotated_msg = self.bridge.cv2_to_imgmsg(annotated, encoding='bgr8')
        annotated_msg.header = msg.header
        self.annotated_pub.publish(annotated_msg)
        
        # Логируем
        num_detections = len(detections_msg.detections)
        if num_detections > 0:
            classes = [d.results[0].hypothesis.class_id for d in detections_msg.detections]
            self.get_logger().info(f'Обнаружено {num_detections}: {classes}')


def main(args=None):
    rclpy.init(args=args)
    node = YoloDetectorNode()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

### 4.5 Запуск YOLO на Raspberry Pi 5

```python
#!/usr/bin/env python3
"""Оптимизированный YOLO для Raspberry Pi 5"""

from ultralytics import YOLO
import cv2
import time

class OptimizedYoloRPi:
    """Оптимизированный детектор для Raspberry Pi"""
    
    def __init__(self):
        # Используем самую лёгкую модель
        self.model = YOLO('yolov8n.pt')
        
        # Уменьшаем разрешение для скорости
        self.input_size = 320  # вместо 640
        
        # Снижаем порог уверенности
        self.confidence = 0.4
        
        # Ограничиваем классы (опционально)
        # self.classes = [0, 1, 2]  # только person, bicycle, car
        
    def detect(self, frame):
        """Детекция с оптимизациями"""
        # Ресайз для скорости
        h, w = frame.shape[:2]
        scale = self.input_size / max(h, w)
        
        if scale < 1:
            new_w = int(w * scale)
            new_h = int(h * scale)
            frame_small = cv2.resize(frame, (new_w, new_h))
        else:
            frame_small = frame
            scale = 1
        
        # Детекция
        results = self.model(
            frame_small,
            conf=self.confidence,
            verbose=False,
            imgsz=self.input_size
        )
        
        # Масштабируем координаты обратно
        detections = []
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                
                # Масштабируем координаты
                x1 /= scale
                y1 /= scale
                x2 /= scale
                y2 /= scale
                
                class_id = int(box.cls[0])
                class_name = self.model.names[class_id]
                confidence = float(box.conf[0])
                
                detections.append({
                    'class': class_name,
                    'confidence': confidence,
                    'bbox': [int(x1), int(y1), int(x2), int(y2)]
                })
        
        return detections
    
    def draw_detections(self, frame, detections):
        """Рисуем детекции на изображении"""
        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            label = f"{det['class']} {det['confidence']:.2f}"
            
            # Рисуем бокс
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Рисуем подпись
            cv2.putText(frame, label, (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        return frame


def benchmark_rpi():
    """Бенчмарк для Raspberry Pi"""
    detector = OptimizedYoloRPi()
    
    # Тестовое изображение
    test_frame = cv2.imread('test_image.jpg')
    if test_frame is None:
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    # Прогрев
    for _ in range(5):
        detector.detect(test_frame)
    
    # Бенчмарк
    times = []
    for _ in range(20):
        start = time.time()
        detections = detector.detect(test_frame)
        elapsed = time.time() - start
        times.append(elapsed)
    
    avg_time = sum(times) / len(times)
    fps = 1.0 / avg_time
    
    print(f"""
╔══════════════════════════════════════════════════════════╗
║             YOLO Benchmark на Raspberry Pi               ║
╠══════════════════════════════════════════════════════════╣
║  Модель: YOLOv8n                                         ║
║  Входное разрешение: {detector.input_size}×{detector.input_size}                          ║
║  Среднее время: {avg_time*1000:.1f} мс                                   ║
║  FPS: {fps:.1f}                                                ║
╚══════════════════════════════════════════════════════════╝
    """)


if __name__ == '__main__':
    import numpy as np
    benchmark_rpi()
```

---

## Домашнее задание

### Задание 1: Теоретическое (обязательное)

Ответьте на вопросы:

1. **Калибровка камеры:**
   - Что такое intrinsic matrix? Какие параметры она содержит?
   - Зачем нужны коэффициенты дисторсии?
   - Почему калибровка важна для робототехники?

2. **Нейронные сети:**
   - В чём разница между классификацией и детекцией?
   - Почему YOLO называется "You Only Look Once"?
   - Что означает confidence score в детекции?

3. **Практический вопрос:**
   - У вас камера с разрешением 1920×1080. После калибровки получили fx=1200, fy=1200, cx=960, cy=540. Точка находится на расстоянии 2 метра от камеры и смещена вправо на 0.5 метра. В каком пикселе она будет видна?

### Задание 2: Практическое — Калибровка (обязательное)

**Цель:** Откалибровать камеру (реальную или в симуляции).

**Для реальной камеры:**
1. Напечатайте шахматную доску или используйте экран монитора
2. Соберите 15-20 изображений
3. Выполните калибровку
4. Сохраните результаты в `camera_calibration.json`

**Для симуляции (если нет камеры):**
```python
#!/usr/bin/env python3
"""Симулятор калибровки для домашнего задания"""

import cv2
import numpy as np
import os

def generate_synthetic_calibration_images():
    """Генерируем синтетические изображения для калибровки"""
    output_dir = 'synthetic_calibration'
    os.makedirs(output_dir, exist_ok=True)
    
    # Размер изображения
    img_size = (640, 480)
    
    # Истинные параметры камеры
    true_K = np.array([
        [500, 0, 320],
        [0, 500, 240],
        [0, 0, 1]
    ], dtype=np.float64)
    
    # Истинная дисторсия (бочка)
    true_dist = np.array([-0.2, 0.05, 0.0, 0.0, 0.0])
    
    # Шахматная доска
    board_size = (8, 5)
    square_size = 0.03  # 3 см
    
    # 3D точки доски
    objp = np.zeros((board_size[0] * board_size[1], 3), np.float32)
    objp[:, :2] = np.mgrid[0:board_size[0], 0:board_size[1]].T.reshape(-1, 2)
    objp *= square_size
    
    for i in range(15):
        # Случайное положение доски
        rvec = np.array([
            np.random.uniform(-0.5, 0.5),
            np.random.uniform(-0.5, 0.5),
            np.random.uniform(-0.3, 0.3)
        ])
        tvec = np.array([
            np.random.uniform(-0.1, 0.1),
            np.random.uniform(-0.1, 0.1),
            np.random.uniform(0.3, 0.6)
        ])
        
        # Проецируем точки
        imgpoints, _ = cv2.projectPoints(objp, rvec, tvec, true_K, true_dist)
        
        # Создаём изображение
        img = np.ones((img_size[1], img_size[0], 3), dtype=np.uint8) * 200
        
        # Рисуем шахматную доску
        for j, pt in enumerate(imgpoints):
            x, y = int(pt[0, 0]), int(pt[0, 1])
            row = j // board_size[0]
            col = j % board_size[0]
            
            if 0 <= x < img_size[0] and 0 <= y < img_size[1]:
                color = (0, 0, 0) if (row + col) % 2 == 0 else (255, 255, 255)
                cv2.circle(img, (x, y), 5, color, -1)
        
        # Добавляем шум
        noise = np.random.normal(0, 5, img.shape).astype(np.uint8)
        img = cv2.add(img, noise)
        
        filename = os.path.join(output_dir, f'calib_{i:02d}.png')
        cv2.imwrite(filename, img)
    
    print(f"Сгенерировано 15 изображений в {output_dir}/")
    print(f"Истинные параметры:")
    print(f"  fx = {true_K[0,0]}, fy = {true_K[1,1]}")
    print(f"  cx = {true_K[0,2]}, cy = {true_K[1,2]}")
    print(f"  k1 = {true_dist[0]}, k2 = {true_dist[1]}")

if __name__ == '__main__':
    generate_synthetic_calibration_images()
```

**Сдать:** 
- Файл `camera_calibration.json` с результатами
- Скриншот сравнения до/после undistortion

### Задание 3: Практическое — YOLO (обязательное)

**Цель:** Создать ROS 2 узел детекции объектов.

Создайте узел `object_detector.py`, который:
1. Подписывается на `/camera/image_raw`
2. Выполняет детекцию с YOLOv8n
3. Публикует:
   - Список детекций в `/detections` (используйте простой формат)
   - Аннотированное изображение в `/camera/image_annotated`
4. Логирует найденные объекты

**Упрощённый формат детекций (если vision_msgs недоступен):**

```python
from std_msgs.msg import String
import json

# В callback:
detections_data = {
    'timestamp': msg.header.stamp.sec,
    'objects': [
        {'class': 'person', 'confidence': 0.95, 'bbox': [100, 200, 300, 400]},
        {'class': 'cup', 'confidence': 0.87, 'bbox': [400, 150, 500, 350]}
    ]
}
detection_msg = String()
detection_msg.data = json.dumps(detections_data)
self.detection_pub.publish(detection_msg)
```

**Сдать:**
- Файл `homework/lesson15/object_detector.py`
- Скриншот работы (терминал + изображение с детекциями)

### Задание 4: Творческое (дополнительное)

Выберите одно из заданий:

**Вариант A: Фильтрация по классам**
- Модифицируйте детектор для поиска только определённых классов
- Например: только люди и стулья
- Параметризуйте через ROS параметры

**Вариант B: Отслеживание объекта**
- При обнаружении объекта вычисляйте его положение в кадре
- Публикуйте команды: "объект слева", "объект справа", "объект в центре"
- Это основа для следования за объектом

**Вариант C: Подсчёт объектов**
- Считайте количество объектов каждого класса
- Публикуйте статистику раз в секунду
- Визуализируйте гистограмму

### Критерии оценки

| Задание | Баллы | Критерии |
|---------|-------|----------|
| Задание 1 | 2 | Все вопросы отвечены корректно |
| Задание 2 | 3 | Калибровка выполнена, результаты сохранены |
| Задание 3 | 4 | ROS 2 узел работает, детекции публикуются |
| Задание 4 | 1 | Творческое задание выполнено |

**Максимум:** 10 баллов  
**Минимум для зачёта:** 6 баллов (задания 1 + 2 + 3)

---

## Подготовка к следующему занятию

**Занятие 16: Облачные сервисы ИИ (Yandex Cloud)**

На следующем занятии мы:
- Познакомимся с облачными API для компьютерного зрения
- Научимся использовать Yandex Vision API
- Интегрируем облачные сервисы с ROS 2

**Что повторить:**
- HTTP запросы в Python (библиотека requests)
- JSON формат данных
- Работа с API ключами

**Что почитать (по желанию):**
- [Yandex Vision API](https://cloud.yandex.ru/services/vision)
- [OpenAI Vision API](https://platform.openai.com/docs/guides/vision)

---

## Связь с реальным миром

**Где используется калибровка камеры:**

```
┌─────────────────────────────────────────────────────────────┐
│            ПРИМЕНЕНИЯ КАЛИБРОВКИ КАМЕРЫ                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  🚗 Автономные автомобили                                   │
│     - Калибровка каждой камеры                             │
│     - Синхронизация с лидарами                             │
│     - Точное определение расстояний                        │
│                                                             │
│  📷 Фотограмметрия и 3D-сканирование                       │
│     - Создание 3D-моделей из фотографий                    │
│     - Требует точной калибровки                            │
│                                                             │
│  🔬 Научные измерения                                       │
│     - Микроскопия                                          │
│     - Астрономия                                           │
│                                                             │
│  🤖 Робототехника                                           │
│     - Определение координат объектов                       │
│     - Визуальная навигация                                 │
│     - Манипуляция объектами                                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Где используется YOLO:**

```
┌─────────────────────────────────────────────────────────────┐
│                ПРИМЕНЕНИЯ YOLO                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  🛒 Ритейл                                                  │
│     - Amazon Go: распознавание товаров                     │
│     - Автоматические кассы                                 │
│                                                             │
│  🏭 Производство                                            │
│     - Контроль качества                                    │
│     - Детекция дефектов                                    │
│                                                             │
│  🚦 Умный город                                             │
│     - Подсчёт транспорта                                   │
│     - Детекция нарушений                                   │
│                                                             │
│  🤖 Робототехника                                           │
│     - Яндекс.Ровер: обнаружение людей, препятствий         │
│     - Складские роботы: поиск товаров                      │
│     - Дроны: отслеживание объектов                         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Мотивационные моменты

**В начале занятия:**
> «На прошлом занятии мы научились видеть изображения. Но это было как смотреть на мир через кривое стекло. Сегодня мы научимся видеть точно — откалибруем камеру. А потом дадим роботу суперспособность — умение распознавать объекты с помощью нейросетей!»

**При объяснении калибровки:**
> «Калибровка — это как подбор очков для близорукого человека. Без правильных очков всё размыто. Без калибровки камеры робот не сможет точно определить, где находятся объекты.»

**При работе с YOLO:**
> «YOLO может распознавать 80 классов объектов: от людей до зубных щёток. И всё это за доли секунды! Представьте, сколько правил нужно было бы написать вручную для такого...»

**В конце занятия:**
> «Теперь наш робот умеет не только видеть, но и понимать, что он видит. На следующих занятиях мы соединим зрение с навигацией — робот сможет найти и подъехать к нужному объекту!»

---

## Глоссарий

| Термин | Определение |
|--------|-------------|
| **Калибровка** | Процесс определения параметров камеры |
| **Intrinsic Matrix** | Матрица внутренних параметров камеры (K) |
| **Дисторсия** | Искажение изображения объективом |
| **Pinhole Model** | Модель камеры-обскуры |
| **CNN** | Convolutional Neural Network — свёрточная нейросеть |
| **YOLO** | You Only Look Once — архитектура детекции |
| **Bounding Box** | Ограничивающий прямоугольник объекта |
| **Confidence** | Уверенность модели в детекции (0-1) |
| **mAP** | Mean Average Precision — метрика качества детекции |
| **Undistortion** | Коррекция дисторсии изображения |
| **CameraInfo** | ROS 2 сообщение с параметрами камеры |
