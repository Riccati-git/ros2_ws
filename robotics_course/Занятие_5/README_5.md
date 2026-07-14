# План занятия 5: Работа с аппаратурой робота

## Цели занятия

### Обучающие:
- Понять двухуровневую архитектуру робота (STM32 + Raspberry Pi)
- Изучить принципы работы датчиков: IMU, лидары, ToF-сенсоры, энкодеры
- Научиться создавать узлы-драйверы для чтения данных с датчиков
- Освоить управление актуаторами через микроконтроллер
- Понять различия между симуляцией и реальным железом

### Развивающие:
- Развить понимание embedded-систем и real-time контроля
- Сформировать навыки работы с последовательными интерфейсами
- Научиться обрабатывать и фильтровать данные с датчиков
- Понять принципы разделения ответственности в робототехнике

### Воспитательные:
- Развить внимательность при работе с аппаратурой
- Укрепить навыки систематической отладки
- Сформировать понимание архитектурных решений

---

## Структура занятия (90 минут)

### 1. Проверка домашнего задания и повторение (10 мин)

#### 1.1 Демонстрация симуляции
- 2-3 команды показывают работающую систему с датчиками
- Запуск через launch-файл
- Демонстрация в rqt_graph

#### 1.2 Обсуждение архитектуры
**Вопросы для класса:**
- Какие узлы у вас в системе?
- Как датчики взаимодействуют с моторами?
- Что происходит при низкой батарее?
- Чем симуляция отличается от реального робота?

#### 1.3 Переход к реальному железу

**Вопрос:** "Как вы думаете, где в роботе работает ROS 2?"

**Обсуждение:**
- ROS 2 работает на Raspberry Pi 5
- Но кто управляет моторами напрямую?
- Кто читает данные с датчиков?
- Зачем два процессора?

**Сегодня:** разберем двухуровневую архитектуру робота и научимся работать с реальными датчиками.

---

### 2. Двухуровневая архитектура робота (15 мин)

#### 2.1 Зачем два процессора?

**Raspberry Pi 5 (Linux + ROS 2):**
- Операционная система Ubuntu 24.04
- ROS 2 Jazzy
- Высокоуровневые задачи:
  - Навигация и планирование пути
  - Компьютерное зрение
  - Машинное обучение
  - Обработка голосовых команд
  - Связь с облаком
- **Проблема:** Linux - не real-time ОС
  - Задержки непредсказуемы
  - Процессы могут "зависнуть"
  - Нельзя гарантировать время отклика

**STM32F405RG (Bare Metal):**
- Микроконтроллер ARM Cortex-M4
- 168 MHz, 1 MB Flash, 192 KB RAM
- Работает "на голом железе" без ОС
- Низкоуровневые задачи:
  - Управление моторами (PWM с точным таймингом)
  - Чтение датчиков (IMU, энкодеры, лидары)
  - Светодиодная индикация
  - Контроль батареи
- **Преимущество:** гарантированное время отклика
  - Предсказуемые задержки
  - Критичные задачи выполняются всегда
  - Real-time контроль

**Аналогия:**
```
Raspberry Pi = Мозг (думает, планирует, анализирует)
STM32        = Спинной мозг (рефлексы, движение, чувства)
```

#### 2.2 Архитектура системы

**Полная схема:**

```
┌─────────────────────────────────────────────────────┐
│         Raspberry Pi 5 (Ubuntu 24.04 + ROS 2)       │
│                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────┐ │
│  │ Navigation   │  │ Vision       │  │ Voice    │ │
│  │ Nodes        │  │ Nodes        │  │ Control  │ │
│  └──────────────┘  └──────────────┘  └──────────┘ │
│                                                     │
│  ┌──────────────┐                 ┌──────────────┐ │
│  │ Camera       │                 │ WiFi/BT      │ │
│  │ Module       │                 │ Роутер       │ │
│  └──────────────┘                 └──────────────┘ │
└────────────┬────────────────────────────────────────┘
             │ UART (Serial)
             │ Команды: /cmd_vel
             │ Телеметрия: IMU, odometry, battery
             ▼
┌─────────────────────────────────────────────────────┐
│         STM32F405RG Микроконтроллер                 │
│                                                     │
│  ┌────────────────────────────────────────────┐   │
│  │  Real-time Firmware                        │   │
│  │  • Motor Control Loop (1 kHz)              │   │
│  │  • Sensor Reading (100-1000 Hz)            │   │
│  │  • UART Communication Handler              │   │
│  └────────────────────────────────────────────┘   │
└─┬───┬────┬────┬────┬─────┬──────┬───────┬─────┬───┘
  │   │    │    │    │     │      │       │     │
  │   │    │    │    │     │      │       │     │
┌─▼─┐ │  ┌─▼─┐  │  ┌─▼──┐ │   ┌──▼───┐  │   ┌─▼──┐
│IMU│ │  │VL │  │  │VL  │ │   │DTOF  │  │   │DTOF│
│MPU│ │  │52 │  │  │52  │ │   │Left  │  │   │Right│
│925│ │  │L0X│  │  │L0X │ │   │      │  │   │    │
│0  │ │  │   │  │  │    │ │   │      │  │   │    │
└───┘ │  └───┘  │  └────┘ │   └──────┘  │   └────┘
   SPI│      I2C│      I2C│         UART│       UART
      │         │         │             │
   ┌──▼──────┐  │      ┌──▼──────────┐  │
   │LDROBOT  │  │      │  Энкодеры   │  │
   │D500     │  │      │  MT6701 x4  │  │
   │Лидар    │  │      │  (I2C/SSI)  │  │
   └─────────┘  │      └─────────────┘  │
           UART │                       │
                │                       │
        ┌───────▼─────────┐    ┌────────▼──────┐
        │ Драйверы        │    │ Светодиоды    │
        │ Моторов x4      │    │ (передние,    │
        │ (PWM + GPIO)    │    │  задние,      │
        │                 │    │  левые,       │
        │ Энкодеры        │    │  правые)      │
        │ MT6701 x4       │    │               │
        └─────────────────┘    └───────────────┘
                │
        ┌───────▼────────┐
        │   Моторы DC    │
        │   4 штуки      │
        └────────────────┘

┌──────────────────┐      ┌───────────────┐
│  Батарея         │──────│  Контроллер   │
│  Li-Po 2S1P      │      │  зарядки BQ   │
│                  │      │               │
└──────────────────┘      └───────┬───────┘
                                  │
                          ┌───────▼───────┐
                          │  DC/DC        │
                          │  3.3V / 5V    │
                          └───────────────┘
```

#### 2.3 Датчики и их интерфейсы

**Таблица датчиков:**

| Датчик | Назначение | Интерфейс | Частота | Подключен к |
|--------|-----------|-----------|---------|-------------|
| IMU MPU9250 | Ориентация, ускорение, магн. поле | SPI + EXTI | 100-1000 Hz | STM32 |
| LDROBOT D500 | 360° лидар для навигации | UART | 10 Hz | STM32 |
| VL52L0X (×2) | ToF датчик расстояния | I2C | 50 Hz | STM32 |
| DTOF лидары (×2) | Точечные дальномеры | UART | 100 Hz | STM32 |
| Энкодеры MT6701 (×4) | Магнитные энкодеры колес | I2C/SSI | 1000 Hz | STM32 |
| Камера | Компьютерное зрение | CSI | 30 fps | RPI5 |

**Актуаторы:**

| Актуатор | Назначение | Интерфейс | Управление |
|----------|-----------|-----------|------------|
| DC моторы (×4) | Движение робота | PWM + GPIO | STM32 |
| Светодиоды | Индикация состояния | GPIO/PWM | STM32 |

#### 2.4 Протокол связи RPI5 ↔ STM32

**UART коммуникация:**

```
Raspberry Pi 5  ←──────UART──────→  STM32F405RG
                (115200 baud)

Команды от RPI → STM32:
┌────────────────────────────────────┐
│ Тип сообщения: CMD_VEL            │
│ linear_x:  float32 (м/с)          │
│ angular_z: float32 (рад/с)        │
│ checksum:  uint16                 │
└────────────────────────────────────┘

Телеметрия STM32 → RPI:
┌────────────────────────────────────┐
│ Тип сообщения: TELEMETRY           │
│ timestamp:     uint32              │
│ imu_data:      9 × float32         │
│ encoder_ticks: 4 × int32           │
│ battery_volt:  float32             │
│ distances:     6 × float32         │
│ checksum:      uint16              │
└────────────────────────────────────┘
```

**Частота обмена:**
- Команды RPI → STM32: 50 Hz
- Телеметрия STM32 → RPI: 100 Hz

---

### 3. Часть 1: IMU MPU9250 (20 мин)

#### 3.1 Теория IMU

**Что такое IMU:**
- **I**nertial **M**easurement **U**nit - инерциальный измерительный блок
- Определяет ориентацию и движение в пространстве
- Аналог: вестибулярный аппарат человека

**Компоненты MPU9250:**

**1. Акселерометр (Accelerometer):**
- Измеряет линейное ускорение
- 3 оси: X, Y, Z
- Диапазон: ±2g, ±4g, ±8g, ±16g (настраиваемый)
- Единицы: м/с² или g (1g = 9.81 м/с²)
- Применение: определение наклона, детекция падения

**2. Гироскоп (Gyroscope):**
- Измеряет угловую скорость
- 3 оси: вокруг X, Y, Z
- Диапазон: ±250°/с, ±500°/с, ±1000°/с, ±2000°/с
- Единицы: °/с или рад/с
- Применение: определение поворотов, стабилизация

**3. Магнетометр (Magnetometer - AK8963):**
- Измеряет магнитное поле Земли
- 3 оси: X, Y, Z
- Единицы: мкТл (микротесла)
- Применение: компас, определение направления на север

**Системы координат IMU:**
```
       Z (вверх)
       ↑
       │
       │
       └────→ X (вперед по направлению движения)
      ╱
     ╱
    Y (влево)
    
Правило правой руки:
- Большой палец = X
- Указательный = Y  
- Средний = Z
```

**Подключение к STM32:**
- Интерфейс: SPI (высокая скорость)
- EXTI: прерывание для Data Ready (новые данные готовы)
- Частота чтения: до 1000 Hz

#### 3.2 Создание симулятора IMU

Создадим реалистичный симулятор, который имитирует работу STM32 и отправку данных через UART.

```bash
cd ~/ros2_ws/src/my_robot_controller/my_robot_controller
touch imu_simulator.py
chmod +x imu_simulator.py
```

**Код imu_simulator.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu, MagneticField
from geometry_msgs.msg import Twist
import math
import random


class ImuSimulator(Node):
    """
    Симулятор IMU MPU9250 с реалистичным шумом.
    Имитирует данные, получаемые от STM32 через UART.
    """
    
    def __init__(self):
        super().__init__('imu_simulator')
        
        # Текущее состояние робота
        self.linear_velocity = 0.0  # м/с
        self.angular_velocity = 0.0  # рад/с
        
        # Ориентация (углы Эйлера в радианах)
        self.roll = 0.0   # крен
        self.pitch = 0.0  # тангаж
        self.yaw = 0.0    # рысканье (курс)
        
        # Смещения (bias) датчиков - характерно для реальных IMU
        self.gyro_bias = [
            random.gauss(0, 0.01),
            random.gauss(0, 0.01),
            random.gauss(0, 0.01)
        ]
        self.accel_bias = [
            random.gauss(0, 0.05),
            random.gauss(0, 0.05),
            random.gauss(0, 0.05)
        ]
        
        # Publishers
        self.imu_publisher = self.create_publisher(
            Imu,
            '/imu/data',
            10
        )
        
        self.mag_publisher = self.create_publisher(
            MagneticField,
            '/imu/mag',
            10
        )
        
        # Subscriber для команд движения
        self.cmd_subscriber = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            10
        )
        
        # Таймер - имитация частоты 100 Hz (как STM32 отправляет)
        self.timer = self.create_timer(0.01, self.publish_imu_data)
        
        self.get_logger().info('IMU Simulator (MPU9250) started')
        self.get_logger().info('Publishing at 100 Hz on /imu/data and /imu/mag')
        self.get_logger().info('Simulating STM32→RPI UART communication')
    
    def cmd_vel_callback(self, msg):
        """
        Обновляем скорости на основе команд.
        """
        self.linear_velocity = msg.linear.x
        self.angular_velocity = msg.angular.z
    
    def publish_imu_data(self):
        """
        Генерируем и публикуем данные IMU (как от STM32).
        """
        dt = 0.01  # период таймера
        
        # ═══════════════════════════════════════════
        # 1. ГИРОСКОП (угловая скорость)
        # ═══════════════════════════════════════════
        
        # Реальная угловая скорость + bias + шум
        gyro_noise = random.gauss(0, 0.005)  # шум гироскопа
        gyro_x = 0.0 + self.gyro_bias[0] + gyro_noise
        gyro_y = 0.0 + self.gyro_bias[1] + gyro_noise
        gyro_z = self.angular_velocity + self.gyro_bias[2] + gyro_noise
        
        # Обновляем ориентацию (интегрирование)
        self.yaw += gyro_z * dt
        
        # Нормализуем угол в диапазон [-π, π]
        self.yaw = math.atan2(math.sin(self.yaw), math.cos(self.yaw))
        
        # ═══════════════════════════════════════════
        # 2. АКСЕЛЕРОМЕТР (линейное ускорение)
        # ═══════════════════════════════════════════
        
        # Ускорение от движения (упрощенно)
        # В реальности зависит от изменения скорости
        accel_noise = random.gauss(0, 0.1)  # шум акселерометра
        
        # Гравитация проецируется на оси в зависимости от наклона
        # Упрощенно: робот на плоскости, наклоны малы
        accel_x = 0.0 + self.accel_bias[0] + accel_noise
        accel_y = 0.0 + self.accel_bias[1] + accel_noise
        accel_z = 9.81 + self.accel_bias[2] + accel_noise  # гравитация
        
        # ═══════════════════════════════════════════
        # 3. ОРИЕНТАЦИЯ (quaternion)
        # ═══════════════════════════════════════════
        
        # Преобразуем углы Эйлера в кватернион
        # Упрощенно: только yaw (робот на плоскости)
        cy = math.cos(self.yaw * 0.5)
        sy = math.sin(self.yaw * 0.5)
        cp = math.cos(self.pitch * 0.5)
        sp = math.sin(self.pitch * 0.5)
        cr = math.cos(self.roll * 0.5)
        sr = math.sin(self.roll * 0.5)
        
        q_w = cr * cp * cy + sr * sp * sy
        q_x = sr * cp * cy - cr * sp * sy
        q_y = cr * sp * cy + sr * cp * sy
        q_z = cr * cp * sy - sr * sp * cy
        
        # ═══════════════════════════════════════════
        # 4. ПУБЛИКАЦИЯ IMU DATA
        # ═══════════════════════════════════════════
        
        msg = Imu()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'imu_link'
        
        # Ориентация
        msg.orientation.w = q_w
        msg.orientation.x = q_x
        msg.orientation.y = q_y
        msg.orientation.z = q_z
        msg.orientation_covariance[0] = 0.01
        msg.orientation_covariance[4] = 0.01
        msg.orientation_covariance[8] = 0.05  # yaw менее точен
        
        # Угловая скорость
        msg.angular_velocity.x = gyro_x
        msg.angular_velocity.y = gyro_y
        msg.angular_velocity.z = gyro_z
        msg.angular_velocity_covariance[0] = 0.0001
        msg.angular_velocity_covariance[4] = 0.0001
        msg.angular_velocity_covariance[8] = 0.0001
        
        # Линейное ускорение
        msg.linear_acceleration.x = accel_x
        msg.linear_acceleration.y = accel_y
        msg.linear_acceleration.z = accel_z
        msg.linear_acceleration_covariance[0] = 0.01
        msg.linear_acceleration_covariance[4] = 0.01
        msg.linear_acceleration_covariance[8] = 0.01
        
        self.imu_publisher.publish(msg)
        
        # ═══════════════════════════════════════════
        # 5. МАГНЕТОМЕТР (компас)
        # ═══════════════════════════════════════════
        
        # Магнитное поле Земли в Москве: ~50 мкТл
        # Направление: север = 0°, восток = 90°
        mag_strength = 50.0  # мкТл
        mag_noise = random.gauss(0, 2.0)
        
        # Проекции на оси (зависят от yaw)
        mag_x = mag_strength * math.cos(self.yaw) + mag_noise
        mag_y = mag_strength * math.sin(self.yaw) + mag_noise
        mag_z = 0.0 + mag_noise
        
        mag_msg = MagneticField()
        mag_msg.header.stamp = msg.header.stamp
        mag_msg.header.frame_id = 'imu_link'
        
        mag_msg.magnetic_field.x = mag_x * 1e-6  # переводим в Тесла
        mag_msg.magnetic_field.y = mag_y * 1e-6
        mag_msg.magnetic_field.z = mag_z * 1e-6
        
        mag_msg.magnetic_field_covariance[0] = 4e-12
        mag_msg.magnetic_field_covariance[4] = 4e-12
        mag_msg.magnetic_field_covariance[8] = 4e-12
        
        self.mag_publisher.publish(mag_msg)


def main(args=None):
    rclpy.init(args=args)
    node = ImuSimulator()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 3.3 Создание узла-читателя IMU

```bash
touch imu_reader.py
chmod +x imu_reader.py
```

**Код imu_reader.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu, MagneticField
import math


class ImuReader(Node):
    """
    Узел для чтения и интерпретации данных IMU MPU9250.
    """
    
    def __init__(self):
        super().__init__('imu_reader')
        
        # Subscribers
        self.imu_sub = self.create_subscription(
            Imu, '/imu/data', self.imu_callback, 10)
        
        self.mag_sub = self.create_subscription(
            MagneticField, '/imu/mag', self.mag_callback, 10)
        
        # Последние данные
        self.last_imu = None
        self.last_mag = None
        
        # Счетчик для вывода (не каждое сообщение)
        self.counter = 0
        
        self.get_logger().info('IMU Reader started')
        self.get_logger().info('Reading MPU9250 data from STM32')
    
    def quaternion_to_euler(self, w, x, y, z):
        """
        Преобразование кватерниона в углы Эйлера.
        Возвращает: (roll, pitch, yaw) в радианах
        """
        # Roll (крен вокруг X)
        sinr_cosp = 2 * (w * x + y * z)
        cosr_cosp = 1 - 2 * (x * x + y * y)
        roll = math.atan2(sinr_cosp, cosr_cosp)
        
        # Pitch (тангаж вокруг Y)
        sinp = 2 * (w * y - z * x)
        if abs(sinp) >= 1:
            pitch = math.copysign(math.pi / 2, sinp)
        else:
            pitch = math.asin(sinp)
        
        # Yaw (рысканье вокруг Z)
        siny_cosp = 2 * (w * z + x * y)
        cosy_cosp = 1 - 2 * (y * y + z * z)
        yaw = math.atan2(siny_cosp, cosy_cosp)
        
        return roll, pitch, yaw
    
    def imu_callback(self, msg):
        """
        Обработка данных IMU.
        """
        self.last_imu = msg
        self.counter += 1
        
        # Выводим каждые 50 сообщений (~0.5 сек при 100 Hz)
        if self.counter % 50 != 0:
            return
        
        # Извлекаем кватернион
        q_w = msg.orientation.w
        q_x = msg.orientation.x
        q_y = msg.orientation.y
        q_z = msg.orientation.z
        
        # Преобразуем в углы Эйлера
        roll, pitch, yaw = self.quaternion_to_euler(q_w, q_x, q_y, q_z)
        
        # В градусы
        roll_deg = math.degrees(roll)
        pitch_deg = math.degrees(pitch)
        yaw_deg = math.degrees(yaw)
        
        # Угловая скорость (гироскоп)
        gyro_x = msg.angular_velocity.x
        gyro_y = msg.angular_velocity.y
        gyro_z = msg.angular_velocity.z
        
        # В градусы/сек
        gyro_x_deg = math.degrees(gyro_x)
        gyro_y_deg = math.degrees(gyro_y)
        gyro_z_deg = math.degrees(gyro_z)
        
        # Линейное ускорение (акселерометр)
        accel_x = msg.linear_acceleration.x
        accel_y = msg.linear_acceleration.y
        accel_z = msg.linear_acceleration.z
        
        # Вывод
        self.get_logger().info('─' * 70)
        self.get_logger().info('IMU MPU9250 Data:')
        self.get_logger().info(
            f'  Orientation (°):  Roll={roll_deg:6.1f}  '
            f'Pitch={pitch_deg:6.1f}  Yaw={yaw_deg:6.1f}'
        )
        self.get_logger().info(
            f'  Gyroscope (°/s):  X={gyro_x_deg:6.2f}  '
            f'Y={gyro_y_deg:6.2f}  Z={gyro_z_deg:6.2f}'
        )
        self.get_logger().info(
            f'  Accelerometer (m/s²): X={accel_x:5.2f}  '
            f'Y={accel_y:5.2f}  Z={accel_z:5.2f}'
        )
        
        # Если есть данные магнетометра
        if self.last_mag:
            mag_heading = math.degrees(
                math.atan2(
                    self.last_mag.magnetic_field.y,
                    self.last_mag.magnetic_field.x
                )
            )
            self.get_logger().info(f'  Magnetic Heading: {mag_heading:6.1f}°')
    
    def mag_callback(self, msg):
        """
        Сохраняем данные магнетометра.
        """
        self.last_mag = msg


def main(args=None):
    rclpy.init(args=args)
    node = ImuReader()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 3.4 Тестирование IMU

**Регистрация в setup.py:**
```python
'imu_simulator = my_robot_controller.imu_simulator:main',
'imu_reader = my_robot_controller.imu_reader:main',
```

**Сборка:**
```bash
cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash
```

**Запуск (3 терминала):**

Терминал 1 - IMU симулятор:
```bash
ros2 run my_robot_controller imu_simulator
```

Терминал 2 - Читатель IMU:
```bash
ros2 run my_robot_controller imu_reader
```

Терминал 3 - Команды движения:
```bash
# Поворот на месте - увидим изменение yaw и gyro_z
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0}, angular: {z: 1.0}}"

# Подождать 3 секунды

# Остановка
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0}, angular: {z: 0.0}}"
```

**Наблюдение:**
- При повороте: yaw постепенно меняется (0° → 360°)
- Gyro Z показывает ~57°/s (1.0 рад/с)
- Акселерометр показывает ~9.81 м/с² по оси Z (гравитация)
- Видны шумы и bias (как в реальном датчике)

---

### 4. Часть 2: Энкодеры MT6701 (20 мин)

#### 4.1 Теория магнитных энкодеров

**Что такое MT6701:**
- Магнитный энкодер высокого разрешения
- Бесконтактный (не изнашивается)
- 14-bit разрешение (16384 позиций на оборот)
- Интерфейсы: I2C, SSI, ABZ (квадратурный выход)

**Принцип работы:**
```
    Магнит на валу мотора
         │
    ┌────┴────┐
    │    N    │  ← Круговой магнит
    │  ◉   S  │
    └─────────┘
         │
    ┌────▼────┐
    │ MT6701  │  ← Магнитный сенсор (Hall sensor)
    │ Chip    │
    └─────────┘
         │
      I2C/SSI
```

**Преимущества над оптическими:**
- Работают в грязи, пыли
- Не требуют точного выравнивания
- Дешевле и надежнее
- Абсолютная позиция сохраняется при отключении питания

**Параметры MT6701:**
- Разрешение: 14 бит = 16384 counts/rev
- Частота опроса: до 1 kHz через I2C
- Точность: ±0.1°

**Расчет расстояния:**
```python
# Параметры
counts_per_rev = 16384  # позиций на оборот
wheel_diameter = 0.065  # метров (65 мм)
wheel_circumference = math.pi * wheel_diameter  # ~0.204 м

# Расстояние
counts = 10000  # прочитали с энкодера
revolutions = counts / counts_per_rev  # ~0.61 оборота
distance = revolutions * wheel_circumference  # ~0.124 м
```

#### 4.2 Создание симулятора энкодеров

```bash
touch encoder_simulator.py
chmod +x encoder_simulator.py
```

**Код encoder_simulator.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Int32MultiArray
import math


class EncoderSimulator(Node):
    """
    Симулятор магнитных энкодеров MT6701.
    Имитирует данные от STM32, который читает энкодеры через I2C.
    4 колеса: левое переднее, левое заднее, правое переднее, правое заднее
    """
    
    def __init__(self):
        super().__init__('encoder_simulator')
        
        # Параметры энкодера MT6701
        self.counts_per_rev = 16384  # 14-bit разрешение
        self.wheel_diameter = 0.065  # метров
        self.wheel_base = 0.25  # расстояние между левыми и правыми колесами
        self.wheel_circumference = math.pi * self.wheel_diameter
        
        # Абсолютные позиции энкодеров (накопительные counts)
        # Индексы: [LF, LR, RF, RR]
        self.encoder_counts = [0, 0, 0, 0]
        
        # Текущие скорости
        self.linear_vel = 0.0
        self.angular_vel = 0.0
        
        # Subscriber на команды
        self.cmd_subscriber = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            10
        )
        
        # Publisher для данных энкодеров
        # Формат: [LF_counts, LR_counts, RF_counts, RR_counts]
        self.encoder_publisher = self.create_publisher(
            Int32MultiArray,
            '/encoders/raw',
            10
        )
        
        # Таймер - имитация STM32 читающего энкодеры (100 Hz)
        self.timer = self.create_timer(0.01, self.update_encoders)
        
        self.get_logger().info('Encoder Simulator (MT6701 x4) started')
        self.get_logger().info(f'Resolution: {self.counts_per_rev} counts/rev')
        self.get_logger().info('Publishing at 100 Hz on /encoders/raw')
        self.get_logger().info('Simulating STM32 I2C encoder reading')
    
    def cmd_vel_callback(self, msg):
        """
        Получаем команды скорости.
        """
        self.linear_vel = msg.linear.x
        self.angular_vel = msg.angular.z
    
    def update_encoders(self):
        """
        Обновляем показания энкодеров на основе скоростей.
        """
        dt = 0.01  # период таймера
        
        # Дифференциальная кинематика
        # Скорости левых и правых колес
        v_left = self.linear_vel - (self.angular_vel * self.wheel_base / 2.0)
        v_right = self.linear_vel + (self.angular_vel * self.wheel_base / 2.0)
        
        # Пройденное расстояние за dt
        distance_left = v_left * dt
        distance_right = v_right * dt
        
        # Количество оборотов
        revolutions_left = distance_left / self.wheel_circumference
        revolutions_right = distance_right / self.wheel_circumference
        
        # Изменение counts (с округлением)
        delta_counts_left = round(revolutions_left * self.counts_per_rev)
        delta_counts_right = round(revolutions_right * self.counts_per_rev)
        
        # Обновляем абсолютные позиции (накопительные)
        self.encoder_counts[0] += delta_counts_left   # Left Front
        self.encoder_counts[1] += delta_counts_left   # Left Rear
        self.encoder_counts[2] += delta_counts_right  # Right Front
        self.encoder_counts[3] += delta_counts_right  # Right Rear
        
        # Публикуем
        msg = Int32MultiArray()
        msg.data = self.encoder_counts.copy()
        self.encoder_publisher.publish(msg)
        
        # Логируем только при движении
        if abs(self.linear_vel) > 0.01 or abs(self.angular_vel) > 0.01:
            total_left = (self.encoder_counts[0] + self.encoder_counts[1]) / 2
            total_right = (self.encoder_counts[2] + self.encoder_counts[3]) / 2
            self.get_logger().info(
                f'Encoders [counts]: L_avg={int(total_left)}, '
                f'R_avg={int(total_right)}'
            )


def main(args=None):
    rclpy.init(args=args)
    node = EncoderSimulator()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 4.3 Создание узла одометрии

```bash
touch wheel_odometry.py
chmod +x wheel_odometry.py
```

**Код wheel_odometry.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32MultiArray
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Quaternion
import math


class WheelOdometry(Node):
    """
    Вычисление одометрии робота из энкодеров MT6701.
    Публикует позицию, ориентацию и скорости.
    """
    
    def __init__(self):
        super().__init__('wheel_odometry')
        
        # Параметры
        self.counts_per_rev = 16384
        self.wheel_diameter = 0.065
        self.wheel_base = 0.25
        self.wheel_circumference = math.pi * self.wheel_diameter
        
        # Предыдущие показания энкодеров
        self.prev_counts = [0, 0, 0, 0]
        self.first_reading = True
        
        # Позиция робота в системе координат odom
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0  # ориентация (yaw)
        
        # Скорости
        self.vx = 0.0
        self.vy = 0.0
        self.vth = 0.0
        
        # Время последнего обновления
        self.last_time = self.get_clock().now()
        
        # Subscriber на энкодеры
        self.encoder_sub = self.create_subscription(
            Int32MultiArray,
            '/encoders/raw',
            self.encoder_callback,
            10
        )
        
        # Publisher одометрии
        self.odom_pub = self.create_publisher(
            Odometry,
            '/odom/wheel',
            10
        )
        
        self.get_logger().info('Wheel Odometry started')
        self.get_logger().info('Computing odometry from MT6701 encoders')
    
    def encoder_callback(self, msg):
        """
        Вычисляем одометрию из изменений энкодеров.
        """
        current_time = self.get_clock().now()
        counts = list(msg.data)
        
        # Пропускаем первое чтение
        if self.first_reading:
            self.prev_counts = counts
            self.last_time = current_time
            self.first_reading = False
            return
        
        # Изменение в counts для каждого колеса
        delta_counts = [
            counts[i] - self.prev_counts[i]
            for i in range(4)
        ]
        
        # Средние изменения для левых и правых колес
        delta_left = (delta_counts[0] + delta_counts[1]) / 2.0
        delta_right = (delta_counts[2] + delta_counts[3]) / 2.0
        
        # Преобразуем в расстояние
        dist_left = (delta_left / self.counts_per_rev) * self.wheel_circumference
        dist_right = (delta_right / self.counts_per_rev) * self.wheel_circumference
        
        # Центральное расстояние и изменение угла
        dist_center = (dist_left + dist_right) / 2.0
        delta_theta = (dist_right - dist_left) / self.wheel_base
        
        # Обновляем позицию (одометрическая интеграция)
        delta_x = dist_center * math.cos(self.theta + delta_theta / 2.0)
        delta_y = dist_center * math.sin(self.theta + delta_theta / 2.0)
        
        self.x += delta_x
        self.y += delta_y
        self.theta += delta_theta
        
        # Нормализуем угол
        self.theta = math.atan2(math.sin(self.theta), math.cos(self.theta))
        
        # Вычисляем скорости
        dt = (current_time - self.last_time).nanoseconds / 1e9
        if dt > 0:
            self.vx = dist_center / dt
            self.vy = 0.0  # дифференциальный привод не движется вбок
            self.vth = delta_theta / dt
        
        # Публикуем одометрию
        self.publish_odometry(current_time)
        
        # Сохраняем для следующей итерации
        self.prev_counts = counts
        self.last_time = current_time
        
        # Логируем
        self.get_logger().info(
            f'Odometry: x={self.x:.3f}m, y={self.y:.3f}m, '
            f'θ={math.degrees(self.theta):.1f}°, v={self.vx:.2f}m/s'
        )
    
    def publish_odometry(self, current_time):
        """
        Публикует сообщение одометрии.
        """
        odom = Odometry()
        odom.header.stamp = current_time.to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_link'
        
        # Позиция
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.position.z = 0.0
        
        # Ориентация (quaternion из yaw)
        q = self.yaw_to_quaternion(self.theta)
        odom.pose.pose.orientation = q
        
        # Ковариация позиции (неопределенность растет со временем)
        odom.pose.covariance[0] = 0.01   # x
        odom.pose.covariance[7] = 0.01   # y
        odom.pose.covariance[35] = 0.05  # yaw
        
        # Скорости
        odom.twist.twist.linear.x = self.vx
        odom.twist.twist.linear.y = self.vy
        odom.twist.twist.angular.z = self.vth
        
        # Ковариация скоростей
        odom.twist.covariance[0] = 0.001
        odom.twist.covariance[35] = 0.01
        
        self.odom_pub.publish(odom)
    
    def yaw_to_quaternion(self, yaw):
        """
        Преобразует yaw в quaternion.
        """
        q = Quaternion()
        q.w = math.cos(yaw / 2.0)
        q.x = 0.0
        q.y = 0.0
        q.z = math.sin(yaw / 2.0)
        return q


def main(args=None):
    rclpy.init(args=args)
    node = WheelOdometry()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 4.4 Тестирование энкодеров и одометрии

**Регистрация:**
```python
'encoder_simulator = my_robot_controller.encoder_simulator:main',
'wheel_odometry = my_robot_controller.wheel_odometry:main',
```

**Сборка:**
```bash
cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash
```

**Запуск (3 терминала):**

Терминал 1:
```bash
ros2 run my_robot_controller encoder_simulator
```

Терминал 2:
```bash
ros2 run my_robot_controller wheel_odometry
```

Терминал 3:
```bash
# Движение вперед на 2 секунды
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.5}}"

# Подождать 2 секунды, затем Ctrl+C

# Проверить, что x ≈ 1.0 метр
ros2 topic echo /odom/wheel --once
```

---

### 5. Часть 3: Лидар LDROBOT D500 (15 мин)

#### 5.1 Теория 2D лидара

**Что такое LDROBOT D500:**
- 2D лазерный дальномер (360° сканирование)
- Дальность: 0.1 - 12 метров
- Разрешение: 0.5° (720 точек на оборот)
- Частота сканирования: 10 Hz
- Интерфейс: UART (115200 baud)
- Точность: ±1-2 см

**Принцип работы:**
```
   Вращающийся лазер + приемник
         ┌─────────┐
         │    ╱╲   │  ← Лазер + фотодиод
         │   │  │  │
         │   └──┘  │
         └────┬────┘
              ↓
        Измерение времени
        отражения луча
              ↓
        Расстояние = c × t / 2
        
Данные: 720 точек × (угол, расстояние)
```

**Применение:**
- SLAM (построение карты)
- Обнаружение препятствий
- Локализация робота
- Навигация

#### 5.2 Создание симулятора лидара

```bash
touch lidar_simulator.py
chmod +x lidar_simulator.py
```

**Код lidar_simulator.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
import math
import random


class LidarSimulator(Node):
    """
    Симулятор 2D лидара LDROBOT D500.
    Имитирует данные от STM32 через UART.
    """
    
    def __init__(self):
        super().__init__('lidar_simulator')
        
        # Параметры D500
        self.angle_min = 0.0  # 0°
        self.angle_max = 2 * math.pi  # 360°
        self.angle_increment = math.radians(0.5)  # 0.5°
        self.num_readings = 720  # 720 точек
        
        self.range_min = 0.1  # минимум 10 см
        self.range_max = 12.0  # максимум 12 м
        
        self.scan_time = 0.1  # 10 Hz
        
        # Publisher
        self.scan_publisher = self.create_publisher(
            LaserScan,
            '/scan',
            10
        )
        
        # Таймер - 10 Hz (как реальный лидар)
        self.timer = self.create_timer(0.1, self.publish_scan)
        
        self.get_logger().info('LDROBOT D500 Lidar Simulator started')
        self.get_logger().info('Publishing at 10 Hz on /scan')
        self.get_logger().info('Simulating STM32→RPI UART lidar data')
    
    def publish_scan(self):
        """
        Генерируем и публикуем симуляцию лидарного скана.
        """
        scan = LaserScan()
        scan.header.stamp = self.get_clock().now().to_msg()
        scan.header.frame_id = 'laser_link'
        
        scan.angle_min = self.angle_min
        scan.angle_max = self.angle_max
        scan.angle_increment = self.angle_increment
        scan.time_increment = self.scan_time / self.num_readings
        scan.scan_time = self.scan_time
        
        scan.range_min = self.range_min
        scan.range_max = self.range_max
        
        # Генерируем данные - простая симуляция комнаты
        ranges = []
        intensities = []
        
        for i in range(self.num_readings):
            angle = self.angle_min + i * self.angle_increment
            
            # Симуляция стен на расстоянии 3-5 метров
            # с некоторыми "проемами"
            base_distance = 4.0
            
            # Добавляем вариации (стены под разными углами)
            distance = base_distance + math.sin(angle * 4) * 0.5
            
            # Проемы (двери)
            if 0.3 < angle < 0.6:  # "дверь" впереди справа
                distance = float('inf')  # нет отражения
            elif 2.5 < angle < 2.8:  # "дверь" сзади слева
                distance = float('inf')
            
            # Добавляем шум (как у реального лидара)
            if distance != float('inf'):
                noise = random.gauss(0, 0.02)  # 2 см шум
                distance += noise
                distance = max(self.range_min, min(self.range_max, distance))
            
            ranges.append(distance)
            
            # Интенсивность отражения (0-255)
            intensity = 200 if distance != float('inf') else 0
            intensities.append(intensity)
        
        scan.ranges = ranges
        scan.intensities = intensities
        
        self.scan_publisher.publish(scan)


def main(args=None):
    rclpy.init(args=args)
    node = LidarSimulator()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 5.3 Визуализация лидара

**Тестирование:**

Терминал 1:
```bash
ros2 run my_robot_controller lidar_simulator
```

Терминал 2 - RViz:
```bash
rviz2
```

**Настройка RViz:**
1. Fixed Frame → `laser_link`
2. Add → LaserScan
3. Topic → `/scan`
4. Size → 0.05
5. Color → по интенсивности

Вы увидите визуализацию комнаты с "дверями".

---

### 6. Интеграция: STM32 Bridge Node (10 мин)

Создадим узел, который имитирует работу STM32 - объединяет все датчики и отправляет через "UART".

```bash
touch stm32_bridge.py
chmod +x stm32_bridge.py
```

**Код stm32_bridge.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String
import json


class STM32Bridge(Node):
    """
    Имитация STM32 микроконтроллера.
    Принимает команды от RPI через "UART" и управляет датчиками/моторами.
    """
    
    def __init__(self):
        super().__init__('stm32_bridge')
        
        # Subscriber на команды от RPI
        self.cmd_sub = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_callback,
            10
        )
        
        # Publisher для статуса STM32
        self.status_pub = self.create_publisher(
            String,
            '/stm32/status',
            10
        )
        
        # Таймер для отправки телеметрии
        self.timer = self.create_timer(0.1, self.send_telemetry)
        
        # Счетчики
        self.cmd_count = 0
        self.telemetry_count = 0
        
        self.get_logger().info('STM32 Bridge started')
        self.get_logger().info('Simulating STM32F405RG microcontroller')
        self.get_logger().info('UART communication: RPI5 ↔ STM32')
    
    def cmd_callback(self, msg):
        """
        Получили команду от Raspberry Pi (через "UART").
        """
        self.cmd_count += 1
        
        # В реальности STM32 получает байты через UART
        # и декодирует их в структуру команд
        
        self.get_logger().info(
            f'[STM32] RX from RPI: CMD_VEL #{self.cmd_count} | '
            f'linear={msg.linear.x:.2f} angular={msg.angular.z:.2f}'
        )
        
        # Здесь STM32 обновил бы PWM моторов
        # Наши симуляторы подписаны напрямую на /cmd_vel
    
    def send_telemetry(self):
        """
        Отправка телеметрии от STM32 к RPI (через "UART").
        """
        self.telemetry_count += 1
        
        # В реальности STM32 собирает данные со всех датчиков
        # и отправляет пакет через UART
        
        telemetry = {
            'packet_id': self.telemetry_count,
            'sensors_active': {
                'imu': True,
                'encoders': True,
                'lidar': True,
                'tof': True
            },
            'battery_voltage': 8.1,  # вольт (2S Li-Po)
            'stm32_temp': 42.5  # °C
        }
        
        msg = String()
        msg.data = json.dumps(telemetry)
        self.status_pub.publish(msg)
        
        if self.telemetry_count % 10 == 0:
            self.get_logger().info(
                f'[STM32] TX to RPI: TELEMETRY #{self.telemetry_count} | '
                f'All sensors OK, Battery: {telemetry["battery_voltage"]}V'
            )


def main(args=None):
    rclpy.init(args=None)
    node = STM32Bridge()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

---

### 7. Launch-файл для полной системы (10 мин)

```bash
cd ~/ros2_ws/src/my_robot_controller/launch
touch hardware_simulation.launch.py
chmod +x hardware_simulation.launch.py
```

**Код:**

```python
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # STM32 Bridge (имитация микроконтроллера)
        Node(
            package='my_robot_controller',
            executable='stm32_bridge',
            name='stm32_bridge',
            output='screen',
            prefix='xterm -e'  # отдельное окно
        ),
        
        # Датчики (управляются STM32)
        Node(
            package='my_robot_controller',
            executable='imu_simulator',
            name='imu_simulator',
            output='screen'
        ),
        Node(
            package='my_robot_controller',
            executable='encoder_simulator',
            name='encoder_simulator',
            output='screen'
        ),
        Node(
            package='my_robot_controller',
            executable='lidar_simulator',
            name='lidar_simulator',
            output='screen'
        ),
        
        # Обработка данных (на RPI5)
        Node(
            package='my_robot_controller',
            executable='imu_reader',
            name='imu_reader',
            output='screen'
        ),
        Node(
            package='my_robot_controller',
            executable='wheel_odometry',
            name='wheel_odometry',
            output='screen'
        ),
        
        # Мониторинг (из прошлого занятия)
        Node(
            package='my_robot_controller',
            executable='battery_node',
            name='battery_node',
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

**Запуск:**
```bash
cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash

ros2 launch my_robot_controller hardware_simulation.launch.py
```

**Тестирование:**
```bash
# В новом терминале
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.3}, angular: {z: 0.2}}"

# Открыть RViz для визуализации лидара
rviz2
```

---

## Домашнее задание

### Задание 1: Добавить ToF датчики VL52L0X (обязательно)

Создайте узел `tof_simulator.py`:

**Требования:**
- Симулирует 2 ToF датчика (левый и правый)
- Диапазон: 0.03 - 2.0 метра
- Частота: 50 Hz
- Публикует в `/tof/left` и `/tof/right` (sensor_msgs/Range)
- При движении вперед расстояние уменьшается
- При повороте - асимметрия левого/правого

**Подсказка:**
```python
from sensor_msgs.msg import Range

msg = Range()
msg.header.frame_id = 'tof_left_link'
msg.radiation_type = Range.INFRARED
msg.field_of_view = 0.44  # 25° в радианах
msg.min_range = 0.03
msg.max_range = 2.0
msg.range = calculated_distance
```

### Задание 2: DTOF точечные лидары (обязательно)

Создайте узел `dtof_lidar_simulator.py`:

**Требования:**
- 2 датчика (левый передний, правый передний)
- Дальность: 0.05 - 10 метров
- Частота: 100 Hz
- Публикует в `/dtof/left` и `/dtof/right` (sensor_msgs/Range)

### Задание 3: Фильтр одометрии (обязательно)

Модифицируйте `wheel_odometry.py`:

**Добавьте:**
- Обнаружение проскальзывания колес
  - Если левое и правое различаются > 20% → WARNING
- Ограничение максимальной скорости
  - vx > 2.0 м/с → ОШИБКА
- Reset сервис для сброса одометрии

### Задание 4: Калибровка IMU (дополнительно)

Создайте узел `imu_calibration.py`:

**Требования:**
- Собирает 500 измерений в покое
- Вычисляет bias для гироскопа и акселерометра
- Сохраняет в YAML файл
- Другие узлы могут загрузить калибровку

### Задание 5: Визуализация в RViz (обязательно)

Создайте конфигурацию RViz:

**Требования:**
- LaserScan с /scan
- Одометрия (/odom/wheel)
- TF дерево (добавим на следующем занятии)
- Сохраните как `robot_view.rviz`

### Задание 6: Sensor fusion (дополнительно, сложное)

Создайте узел `sensor_fusion.py`:

**Требования:**
- Объединяет IMU + энкодеры
- Использует комплементарный фильтр:
  ```
  yaw_fused = α × yaw_gyro + (1-α) × yaw_encoders
  ```
- α = 0.98 (доверяем больше гироскопу на коротких интервалах)
- Публикует улучшенную одометрию

### Задание 7: Документация (обязательно)

Обновите `HARDWARE.md`:

```markdown
# Аппаратная архитектура робота

## Двухуровневая система

### Raspberry Pi 5
- ОС: Ubuntu 24.04
- ROS 2: Jazzy
- Задачи: ...

### STM32F405RG
- Тактовая: 168 MHz
- Память: ...
- Задачи: ...

## Протокол UART

### Структура пакетов
[Диаграммы]

### Частоты обмена
...

## Датчики

### IMU MPU9250
[Подробное описание]

[И так для всех датчиков]

## Схемы подключений
[Диаграммы с Архитектура_2.png]
```

### Задание 8: Git (обязательно)

```bash
git checkout -b lesson-5-hardware
git add .
git commit -m "Add hardware simulation: IMU, encoders, lidar, STM32 bridge"
git tag -a v0.5 -m "Lesson 5: Hardware simulation complete"
git push origin lesson-5-hardware
git push origin v0.5
```

### Задание 9: Подготовка к следующему занятию

**Изучить:**

1. **TF2 (Transform Library):**
   - https://docs.ros.org/en/humble/Tutorials/Intermediate/Tf2/Introduction-To-Tf2.html

2. **URDF (робот-описание):**
   - https://docs.ros.org/en/humble/Tutorials/Intermediate/URDF/Building-a-Visual-Robot-Model-with-URDF-from-Scratch.html

3. **Фреймы координат:**
   - `base_link`, `odom`, `map`, `laser_link`

**Вопросы:**
- Что такое transform (трансформация)?
- Зачем роботу несколько систем координат?
- Как связаны `base_link` и `laser_link`?
- Что такое URDF?

---

## Справочные материалы

### Типы сообщений

**sensor_msgs/LaserScan:**
```bash
ros2 interface show sensor_msgs/msg/LaserScan
```

**sensor_msgs/Range:**
```bash
ros2 interface show sensor_msgs/msg/Range
```

**nav_msgs/Odometry:**
```bash
ros2 interface show nav_msgs/msg/Odometry
```

### Полезные команды

```bash
# Просмотр топиков с частотой
ros2 topic hz /scan
ros2 topic hz /imu/data

# Просмотр данных
ros2 topic echo /scan --once
ros2 topic echo /odom/wheel

# Запись данных (для анализа)
ros2 bag record /scan /imu/data /odom/wheel

# Воспроизведение
ros2 bag play <имя_файла>
```

### Математика одометрии

**Дифференциальная кинематика:**
```python
# Скорости колес из Twist
v_left = v - ω × L / 2
v_right = v + ω × L / 2

где:
v - линейная скорость робота
ω - угловая скорость робота
L - расстояние между колесами (wheel_base)
```

**Обратная задача (из энкодеров):**
```python
# Twist из скоростей колес
v = (v_left + v_right) / 2
ω = (v_right - v_left) / L
```

**Обновление позиции:**
```python
Δx = Δs × cos(θ + Δθ/2)
Δy = Δs × sin(θ + Δθ/2)
Δθ = (s_right - s_left) / L

x += Δx
y += Δy
θ += Δθ
```

---

## Материалы для занятия

### Демонстрационные материалы
- Схема архитектуры (Архитектура_2.png)
- Фотографии реального робота
- Видео работы датчиков

### Файлы
- Все Python скрипты
- Launch-файлы
- RViz конфигурации

---

## Заметки для преподавателя

### Типичные проблемы

**1. Не понимают, зачем STM32**

Объяснение:
- Linux - не real-time
- Моторы требуют точного PWM (миллисекунды важны)
- Датчики нужно читать с высокой частотой
- STM32 гарантирует timing

**2. Путаются в системах координат**

Решение:
- Рисовать на доске
- Показать на роботе
- Правило правой руки

**3. Одометрия "уплывает"**

Это нормально! Объяснить:
- Проскальзывание колес
- Ошибки округления
- Накопление ошибок
- Решение: sensor fusion с IMU, GPS

**4. LaserScan кажется сложным**

Упростить:
- Это просто массив расстояний
- Каждый элемент = луч под углом
- angle_min + i × angle_increment = угол луча

### Управление временем

**Если опережаем:**
- Показать реального робота
- Демонстрация robot_localization
- Начать TF2
- Показать работу с реальным STM32

**Если отстаем:**
- Пропустить детали UART протокола
- Упростить одометрию
- Дать готовый лидар-симулятор
- Меньше математики

### Дифференциация

**Сильные:**
- Extended Kalman Filter для fusion
- Реализация UART протокола
- Работа с реальным STM32 (если есть)
- Particle filter для локализации

**Слабые:**
- Готовые шаблоны
- Только IMU и энкодеры (пропустить лидар)
- Упрощенная одометрия
- Работа в паре

### Критерии успеха

**Минимум (100%):**
- [ ] Запустили IMU simulator
- [ ] Запустили encoder simulator
- [ ] Понимают двухуровневую архитектуру
- [ ] Видели данные в RViz

**Целевой (80%):**
- [ ] Создали все симуляторы
- [ ] Вычислили одометрию
- [ ] Понимают протокол RPI↔STM32
- [ ] Визуализировали в RViz

**Продвинутый (20%):**
- [ ] Sensor fusion
- [ ] Калибровка
- [ ] Фильтрация данных
- [ ] Обнаружение ошибок

### Безопасность

**При работе с реальным роботом:**

1. **Батарея Li-Po:**
   - Может воспламениться при КЗ
   - Хранить в LiPo-bag
   - Не заряжать без присмотра

2. **Лидар:**
   - Лазер класса 1 (безопасен)
   - Но не смотреть прямо в луч

3. **Моторы:**
   - Поднять робота при тестировании
   - Начинать с малых скоростей

---

## Связь с реальным миром

**Где используется:**

**IMU:**
- Смартфоны (поворот экрана)
- Дроны (стабилизация, избежание падения)
- VR/AR гарнитуры
- Автомобили (ESP, подушки безопасности)

**Магнитные энкодеры:**
- Электровелосипеды
- Станки ЧПУ
- Роботы-пылесосы
- Принтеры 3D

**Лидары:**
- Беспилотные автомобили
- Роботы-курьеры
- Строительство (BIM сканирование)
- Археология и картография

---

## Мотивация

**В начале:**
"Сегодня вы узнаете, как устроен мозг робота изнутри. У нашего робота два процессора - один думает (RPI), другой чувствует и двигается (STM32). Это как мозг и спинной мозг!"

**В середине:**
"IMU - это электронный вестибулярный аппарат. Без него робот не знает, где верх, куда он повернут. Энкодеры - глаза робота, которые смотрят на колеса."

**В конце:**
"Поздравляю! Вы создали низкоуровневые драйверы для датчиков. Это фундамент всей робототехники. Теперь у вас есть виртуальный робот, который можно программировать дома!"