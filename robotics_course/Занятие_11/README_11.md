# Занятие 11: Знакомство с реальным роботом — архитектура и прошивка

## Цели занятия

### Обучающие:
- Понять двухпроцессорную архитектуру робота (Raspberry Pi 5 + STM32)
- Изучить структуру и принципы работы прошивки микроконтроллера
- Освоить протокол обмена данными между ROS 2 и микроконтроллером
- Создать ROS 2 драйвер для связи с реальным железом

### Развивающие:
- Сформировать понимание разделения задач между процессорами
- Развить навыки работы с бинарными протоколами
- Научиться читать и анализировать код на C для микроконтроллеров
- Освоить отладку межпроцессорного взаимодействия

### Воспитательные:
- Развить инженерное мышление при работе с реальным железом
- Укрепить понимание важности надёжности в робототехнике
- Сформировать ответственный подход к работе с физическим оборудованием

---

## Введение: От симуляции к реальности

**Переходный момент курса:**

До сих пор мы работали с симуляторами — виртуальными датчиками и моторами. Сегодня начинается новый этап: **реальный робот**. 

Но реальный робот — это не просто «включить и поехать». Это сложная система из множества компонентов, которые должны работать вместе с точностью до миллисекунд.

**Почему это важно:**
- В симуляции ошибка — это просто неправильные числа на экране
- На реальном роботе ошибка — это врезавшийся в стену робот или сгоревший мотор
- Понимание архитектуры — ключ к успешной отладке

---

## Структура занятия (90 минут)

### 1. Проверка домашнего задания (5 мин)

#### 1.1 Быстрый опрос
- Что такое AMCL?
- Как работает localization на готовой карте?
- Что показывает «облако частиц» в RViz?

#### 1.2 Переход к новой теме

**Мотивация:**
> «Мы научились локализоваться на карте в симуляции. Теперь пора перенести эти навыки на реальный робот. Но прежде чем управлять — нужно понять, как он устроен изнутри.»

---

### 2. Архитектура робота MicroROS-Pi5 (20 мин)

#### 2.1 Двухпроцессорная архитектура

**Почему два процессора?**

Робот использует разделение задач между двумя вычислительными блоками:

```
┌─────────────────────────────────────────────────────────────────┐
│                    РОБОТ MicroROS-Pi5                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────┐    ┌─────────────────────────────┐ │
│  │   RASPBERRY PI 5        │    │      STM32F405RG            │ │
│  │   (Бортовой компьютер)  │    │   (Микроконтроллер)         │ │
│  │                         │    │                             │ │
│  │  • ROS 2 Humble         │    │  • Прошивка на C            │ │
│  │  • Навигация Nav2       │◄──►│  • PI-регулятор скорости    │ │
│  │  • SLAM Toolbox         │UART│  • Чтение энкодеров         │ │
│  │  • Компьютерное зрение  │    │  • Чтение IMU               │ │
│  │  • Высокоуровневая      │    │  • Управление моторами      │ │
│  │    логика               │    │  • 100 Hz control loop      │ │
│  └─────────────────────────┘    └─────────────────────────────┘ │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Аналогия для понимания:**

Представьте автомобиль:
- **Водитель (Raspberry Pi)** — решает куда ехать, смотрит на карту, планирует маршрут
- **Двигатель и трансмиссия (STM32)** — выполняет команды с точностью до оборота колеса

Водитель говорит «поверни направо», а трансмиссия обеспечивает точное вращение каждого колеса.

#### 2.2 Зачем такое разделение?

**Raspberry Pi 5:**
- Мощный процессор (4 ядра ARM Cortex-A76)
- Много памяти (8 GB RAM)
- Полноценная ОС Linux
- **Но:** не гарантирует точное время отклика (не real-time)

**STM32F405RG:**
- Микроконтроллер ARM Cortex-M4
- Минимум ресурсов (192 KB RAM)
- Нет операционной системы
- **Зато:** гарантированное время отклика (real-time, 100 Hz)

**Критический момент:**

```
Регулятор скорости работает на 100 Hz (каждые 10 мс)

Если Linux «задумается» на 50 мс (обычное дело!):
- Пропущено 5 циклов регулятора
- Мотор без управления
- Робот теряет контроль

Микроконтроллер НИКОГДА не «задумывается» —
он выполняет свой код с точностью до микросекунд
```

#### 2.3 Аппаратная схема робота

**Основные компоненты:**

```
                           ┌──────────────┐
         SPI/EXTI ────────►│  IMU         │
                           │  MPU9250     │
                           └──────────────┘
                           
┌──────────────┐   UART    ┌──────────────┐   PWM/GPIO   ┌──────────────┐
│  LDROBOT     │──────────►│              │─────────────►│ Драйверы     │
│  D500        │           │   STM32      │              │ моторов      │
│  (LiDAR)     │           │  F405RG      │              └──────┬───────┘
└──────────────┘           │              │                     │
                           │              │   I2C        ┌──────▼───────┐
┌──────────────┐   I2C     │              │◄────────────►│ Энкодеры     │
│  VL53L0X     │◄─────────►│              │              │ MT6701 (×2)  │
│  ToF (×2)    │           └──────┬───────┘              └──────────────┘
└──────────────┘                  │
                                  │ UART (115200 baud)
                                  │
                           ┌──────▼───────┐
                           │              │   WiFi/BT   ┌──────────────┐
                           │ Raspberry    │◄───────────►│   Роутер/    │
                           │ Pi 5         │             │   Телефон    │
                           │              │             └──────────────┘
                           │              │
                           │              │   I2C/SSI   ┌──────────────┐
                           │              │◄───────────►│ PTZ Камера   │
                           └──────────────┘             └──────────────┘
```

**Датчики робота:**

| Компонент | Интерфейс | Назначение | Частота |
|-----------|-----------|------------|---------|
| MPU9250 | SPI | 9-осевой IMU (акселерометр, гироскоп, магнитометр) | 1000 Hz |
| MT6701 (×2) | I2C | Магнитные энкодеры колёс | 100 Hz |
| VL53L0X (×2) | I2C | ToF лидары (0-2м) | ~30 Hz |
| LDROBOT D500 | UART | 2D лидар 360° | 10 Hz |
| PTZ камера | I2C/SSI | Компьютерное зрение | 30 fps |

---

### 3. Разбор прошивки STM32 (30 мин)

#### 3.1 Структура проекта прошивки

**Репозиторий:** https://github.com/KissOfTheVoid/YDX_Rover_1_study

```
YDX_Rover_1_study/
├── Core/
│   ├── Src/
│   │   ├── main.c           # Главный цикл и инициализация (987 строк)
│   │   ├── encoder.c        # Управление моторами, PI-регулятор (321 строка)
│   │   ├── stm32f1xx_it.c   # Обработчики прерываний (461 строка)
│   │   ├── MPU9250.c        # Драйвер IMU (392 строки)
│   │   ├── IMU_Filter.c     # Фильтр Madgwick (151 строка)
│   │   └── VL53L0X.c        # Драйвер ToF лидаров (1023 строки)
│   └── Inc/                 # Заголовочные файлы
├── Drivers/                 # HAL и CMSIS библиотеки
└── YDX_Rover_1.ioc         # Конфигурация STM32CubeMX
```

#### 3.2 Главный цикл программы

**Файл main.c — сердце прошивки:**

```c
// Упрощённая схема главного цикла
int main(void) {
    // 1. Инициализация системы
    HAL_Init();
    SystemClock_Config();    // Настройка тактирования 32 MHz
    
    // 2. Инициализация периферии
    MX_GPIO_Init();          // Светодиоды, направление моторов
    MX_I2C1_Init();          // Энкодер левого колеса
    MX_I2C2_Init();          // Энкодер правого колеса
    MX_SPI1_Init();          // IMU MPU9250
    MX_USART1_Init();        // Связь с Raspberry Pi
    MX_TIM2_Init();          // PWM для моторов (~2 kHz)
    MX_TIM3_Init();          // Прерывание 100 Hz для энкодеров
    MX_IWDG_Init();          // Сторожевой таймер
    
    // 3. Главный цикл (выполняется каждые 10 мс)
    while (1) {
        // Чтение IMU
        MPU9250_GetData(&mpu1);
        
        // Обновление фильтра ориентации
        MadgwickAHRSupdate(...);
        
        // PI-регулятор скорости колёс
        go_to_velocity();
        
        // Формирование и отправка телеметрии
        // [39 байт данных]
        HAL_UART_Transmit(&huart1, txd_buffer, 39, 1);
        
        // Сброс сторожевого таймера
        HAL_IWDG_Refresh(&hiwdg);
        
        // Ожидание (10 мс цикл)
        HAL_Delay(10);
    }
}
```

**Временная диаграмма выполнения:**

```
Время (мс)  │ Что происходит
────────────┼──────────────────────────────────────────────────
0           │ ┌─ TIM3 ISR (прерывание 100 Hz)
            │ │  └─ Чтение энкодеров по I2C
            │ │  └─ Вычисление скорости колёс
            │ └──────────────────────────────────────────────
────────────┼──────────────────────────────────────────────────
~1 мс       │ ┌─ Main Loop (основной цикл)
            │ │  ├─ Чтение IMU по SPI (~200 мкс)
            │ │  ├─ Фильтр Madgwick (~50 мкс)
            │ │  ├─ PI-регулятор go_to_velocity() (~100 мкс)
            │ │  ├─ Отправка телеметрии UART (~1 мс)
            │ │  └─ Сброс Watchdog
            │ └──────────────────────────────────────────────
────────────┼──────────────────────────────────────────────────
~N мс       │ ◄─ USART1 ISR (асинхронно, по приходу данных)
            │    └─ Приём команд скорости от Raspberry Pi
────────────┼──────────────────────────────────────────────────
10          │ HAL_Delay завершается → следующий цикл
```

#### 3.3 PI-регулятор скорости

**Зачем нужен регулятор?**

Простая логика «подать PWM = желаемая скорость» не работает:
- Разные моторы имеют разные характеристики
- Нагрузка меняется (подъём, неровности)
- Трение зависит от скорости

**PI-регулятор решает эту проблему:**

```
Закон управления:

error[k] = v_target - v_actual           // Ошибка
integral[k] = integral[k-1] + Ki × error  // Накопленная ошибка
control[k] = Kff × v_target              // Feed-forward (предсказание)
           + Kp × error                  // Пропорциональная часть
           + integral[k]                 // Интегральная часть
```

**Код из encoder.c:**

```c
void go_to_velocity(void) {
    // Левое колесо
    float error_left = target_vel_left - actual_vel_left;
    
    // Интегральная составляющая с антивиндапом
    if (target_vel_left == 0) {
        integral_left = 0;  // Сброс при остановке
    } else {
        integral_left += ki_left * error_left;
    }
    
    // Закон управления
    float control = target_vel_left * k_vel_rad_left  // Feed-forward
                  + kp_left * error_left              // P-часть
                  + integral_left;                    // I-часть
    
    // Ограничение (сатурация)
    if (control > 126) control = 126;
    if (control < -126) control = -126;
    
    // Применение к мотору
    set_motor_pwm(MOTOR_LEFT, control);
}
```

**Блок-схема системы управления:**

```
  Команда              PI-регулятор             Мотор
  v_target ──►(Σ)──► [Kff + Kp + Ki/s] ──► PWM ──► [Привод] ──┐
               │-                                              │
               │                                               │
               └──────────────────────────────────────────────┐│
                                                              ││
  Скорость                       Энкодер                     ││
  v_actual ◄─────────── d(θ)/dt ◄── MT6701 ◄─────────────────┘│
                                      ▲                        │
                                      └────────────────────────┘
```

**Параметры по умолчанию:**

| Параметр | Левое колесо | Правое колесо | Назначение |
|----------|--------------|---------------|------------|
| Kp | 2.0 | 2.0 | Пропорциональный коэффициент |
| Ki | 0.5 | 0.5 | Интегральный коэффициент |
| Kff | 1.6 | 1.625 | Feed-forward (компенсация асимметрии) |

#### 3.4 Обработчики прерываний

**TIM3_IRQHandler — чтение энкодеров 100 раз в секунду:**

```c
void TIM3_IRQHandler(void) {
    if (__HAL_TIM_GET_FLAG(&htim3, TIM_FLAG_UPDATE)) {
        // Чтение энкодеров
        update_encoder_val(0);  // Левый
        update_encoder_val(1);  // Правый
        
        __HAL_TIM_CLEAR_FLAG(&htim3, TIM_FLAG_UPDATE);
    }
}
```

**USART1_IRQHandler — приём команд от Raspberry Pi:**

```c
// Конечный автомат приёма данных
void USART1_IRQHandler(void) {
    uint8_t byte = USART1->DR;  // Чтение принятого байта
    
    switch(rxd_state) {
        case 0:  // Ожидание стартового байта
            if (byte == 0x7E) rxd_state = 1;
            break;
            
        case 1:  // Тип сообщения
            if (byte == 0xA0) {      // Команда скорости
                rxd_state = 2;
                rxd_index = 0;
            } else if (byte == 0x0F) { // Параметры PI
                rxd_state = 10;
                rxd_index = 0;
            }
            break;
            
        case 2 ... 9:  // Накопление данных скорости
            rxd_buffer[rxd_index++] = byte;
            if (rxd_index >= 10) {
                // Проверка CRC и применение команды
                if (check_crc8(rxd_buffer, 9) == byte) {
                    apply_velocity_command();
                }
                rxd_state = 0;
            }
            break;
    }
}
```

#### 3.5 Сторожевой таймер (Watchdog)

**Зачем нужен:**

Если программа «зависнет» (бесконечный цикл, ошибка), робот станет неуправляемым. Watchdog — это защита:

```
┌─────────────────────────────────────────────────────────┐
│  Нормальная работа:                                     │
│                                                         │
│  ┌──────┐ refresh ┌──────┐ refresh ┌──────┐ refresh    │
│  │ Loop │────────►│ Loop │────────►│ Loop │───────►... │
│  └──────┘  10ms   └──────┘  10ms   └──────┘            │
│                                                         │
│  Watchdog: 👍 Всё хорошо, таймер сбрасывается          │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│  Зависание программы:                                   │
│                                                         │
│  ┌──────┐ refresh ┌────────────────────────────────     │
│  │ Loop │────────►│ while(bug) { /* бесконечный */ }   │
│  └──────┘         └─────────────────────────────────    │
│                              ▼                          │
│  Watchdog: 🚨 Нет refresh > 100ms → RESET системы!     │
└─────────────────────────────────────────────────────────┘
```

---

### 4. Протокол связи Raspberry Pi ↔ STM32 (15 мин)

#### 4.1 Физический уровень

**UART 115200 8N1:**
- Скорость: 115200 бит/с
- Данные: 8 бит
- Чётность: нет (N)
- Стоп-бит: 1

**Подключение:**
```
Raspberry Pi 5          STM32F405RG
GPIO14 (TX) ──────────► PB7 (RX)
GPIO15 (RX) ◄────────── PB6 (TX)
GND ─────────────────── GND
```

#### 4.2 Формат команды скорости (Raspberry Pi → STM32)

**Тип 0xA0: Команда скорости (11 байт)**

```
┌──────┬──────┬──────────────────┬──────────────────┬─────┬──────┐
│ 0x7E │ 0xA0 │   v_left (4B)    │   v_right (4B)   │ LED │ CRC8 │
└──────┴──────┴──────────────────┴──────────────────┴─────┴──────┘
Байт:  0      1      2-5              6-9            10     11

v_left, v_right: float в рад/с (IEEE 754, little-endian)
LED: резерв для управления светодиодами
CRC8: контрольная сумма (полином 0x31, init 0xFF)
```

**Пример команды «ехать вперёд со скоростью 1.0 рад/с»:**

```python
import struct

v_left = 1.0   # рад/с
v_right = 1.0  # рад/с

# Формирование пакета
packet = bytearray()
packet.append(0x7E)                        # Start byte
packet.append(0xA0)                        # Message type
packet.extend(struct.pack('<f', v_left))   # Left velocity (little-endian float)
packet.extend(struct.pack('<f', v_right))  # Right velocity
packet.append(0x00)                        # LED state
packet.append(calculate_crc8(packet[2:]))  # CRC8

# Результат: 7E A0 00 00 80 3F 00 00 80 3F 00 XX
```

#### 4.3 Формат телеметрии (STM32 → Raspberry Pi)

**Пакет телеметрии (39 байт @ 100 Hz)**

```
┌──────┬─────────────────────┬─────────────────────┬─────────────────────┐
│ 0x7E │ Акселерометр X,Y,Z  │ Гироскоп X,Y,Z      │ Магнитометр X,Y,Z   │
│      │ (3 × int16)         │ (3 × int16)         │ (3 × int16)         │
└──────┴─────────────────────┴─────────────────────┴─────────────────────┘
Байты: 0       1-6                 7-12                 13-18

┌─────────────────────┬─────────────────────┬─────────────────────┐
│ pos_left, pos_right │ vel_left, vel_right │ lidar_L, lidar_R    │
│ (2 × float)         │ (2 × float)         │ (2 × int16)         │
└─────────────────────┴─────────────────────┴─────────────────────┘
Байты:   19-26              27-34                35-38
```

**Таблица полей:**

| Байты | Тип | Данные | Единицы |
|-------|-----|--------|---------|
| 0 | uint8 | Стартовый байт | 0x7E |
| 1-2 | int16 | Акселерометр X | LSB (сырые данные) |
| 3-4 | int16 | Акселерометр Y | LSB |
| 5-6 | int16 | Акселерометр Z | LSB |
| 7-8 | int16 | Гироскоп X | LSB |
| 9-10 | int16 | Гироскоп Y | LSB |
| 11-12 | int16 | Гироскоп Z | LSB |
| 13-14 | int16 | Магнитометр X | LSB |
| 15-16 | int16 | Магнитометр Y | LSB |
| 17-18 | int16 | Магнитометр Z | LSB |
| 19-22 | float | Позиция левого колеса | радианы |
| 23-26 | float | Позиция правого колеса | радианы |
| 27-30 | float | Скорость левого колеса | рад/с |
| 31-34 | float | Скорость правого колеса | рад/с |
| 35-36 | int16 | ToF лидар левый | мм |
| 37-38 | int16 | ToF лидар правый | мм |

#### 4.4 Алгоритм CRC8

**Реализация на Python:**

```python
def calculate_crc8(data: bytes) -> int:
    """
    CRC8 с полиномом 0x31 и начальным значением 0xFF.
    Используется для проверки целостности данных.
    """
    crc = 0xFF  # Начальное значение
    
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ 0x31) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
    
    return crc
```

**Проверка целостности:**

```python
# Отправитель
data = bytes([0xA0, 0x00, 0x00, 0x80, 0x3F, ...])
crc = calculate_crc8(data)
packet = bytes([0x7E]) + data + bytes([crc])

# Получатель
received_data = packet[1:-1]
received_crc = packet[-1]
calculated_crc = calculate_crc8(received_data)

if received_crc == calculated_crc:
    print("Данные корректны")
else:
    print("Ошибка передачи — данные повреждены!")
```

---

### 5. Практика: ROS 2 драйвер для STM32 (15 мин)

#### 5.1 Структура драйвера

Создадим ROS 2 узел, который:
- Принимает команды `/cmd_vel`
- Отправляет их на STM32 по UART
- Читает телеметрию и публикует в топики

```bash
cd ~/ros2_ws/src/my_robot_controller/my_robot_controller
touch stm32_bridge.py
chmod +x stm32_bridge.py
```

#### 5.2 Код драйвера

```python
#!/usr/bin/env python3
"""
ROS 2 мост для связи с прошивкой STM32.
Обеспечивает обмен данными между ROS 2 и микроконтроллером.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Imu
from nav_msgs.msg import Odometry
from std_msgs.msg import Float32MultiArray
import serial
import struct
import threading
import math


class STM32Bridge(Node):
    """
    Мост между ROS 2 и микроконтроллером STM32.
    """
    
    def __init__(self):
        super().__init__('stm32_bridge')
        
        # Параметры робота
        self.wheel_radius = 0.033    # Радиус колеса (м)
        self.wheel_base = 0.14       # Колёсная база (м)
        
        # Параметры UART
        self.declare_parameter('serial_port', '/dev/ttyAMA0')
        self.declare_parameter('baud_rate', 115200)
        
        port = self.get_parameter('serial_port').value
        baud = self.get_parameter('baud_rate').value
        
        # Открытие порта
        try:
            self.serial = serial.Serial(port, baud, timeout=0.1)
            self.get_logger().info(f'Connected to STM32 on {port} @ {baud}')
        except serial.SerialException as e:
            self.get_logger().error(f'Failed to open serial port: {e}')
            self.serial = None
        
        # Подписчики
        self.cmd_sub = self.create_subscription(
            Twist, '/cmd_vel', self.cmd_vel_callback, 10)
        
        # Публикаторы
        self.imu_pub = self.create_publisher(Imu, '/imu/data_raw', 10)
        self.odom_pub = self.create_publisher(Odometry, '/odom/wheel', 10)
        self.wheels_pub = self.create_publisher(
            Float32MultiArray, '/wheel_velocities', 10)
        
        # Состояние одометрии
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0
        self.prev_pos_left = 0.0
        self.prev_pos_right = 0.0
        self.first_reading = True
        
        # Запуск потока чтения телеметрии
        if self.serial:
            self.read_thread = threading.Thread(target=self.read_telemetry)
            self.read_thread.daemon = True
            self.read_thread.start()
        
        self.get_logger().info('STM32 Bridge initialized')
    
    def cmd_vel_callback(self, msg: Twist):
        """
        Преобразует команды /cmd_vel в скорости колёс и отправляет на STM32.
        """
        if not self.serial:
            return
        
        # Дифференциальная кинематика
        v_linear = msg.linear.x
        v_angular = msg.angular.z
        
        # Скорости колёс (м/с → рад/с)
        v_left = (v_linear - v_angular * self.wheel_base / 2) / self.wheel_radius
        v_right = (v_linear + v_angular * self.wheel_base / 2) / self.wheel_radius
        
        # Формирование пакета
        packet = self.build_velocity_packet(v_left, v_right)
        
        try:
            self.serial.write(packet)
        except serial.SerialException as e:
            self.get_logger().error(f'UART write error: {e}')
    
    def build_velocity_packet(self, v_left: float, v_right: float) -> bytes:
        """
        Формирует пакет команды скорости для STM32.
        """
        packet = bytearray()
        packet.append(0x7E)                          # Start byte
        packet.append(0xA0)                          # Message type
        packet.extend(struct.pack('<f', v_left))     # Left velocity
        packet.extend(struct.pack('<f', v_right))    # Right velocity
        packet.append(0x00)                          # LED state
        packet.append(self.calculate_crc8(packet[2:]))  # CRC8
        
        return bytes(packet)
    
    def calculate_crc8(self, data: bytes) -> int:
        """
        Вычисляет CRC8 с полиномом 0x31.
        """
        crc = 0xFF
        for byte in data:
            crc ^= byte
            for _ in range(8):
                if crc & 0x80:
                    crc = ((crc << 1) ^ 0x31) & 0xFF
                else:
                    crc = (crc << 1) & 0xFF
        return crc
    
    def read_telemetry(self):
        """
        Поток чтения телеметрии от STM32.
        """
        buffer = bytearray()
        
        while rclpy.ok():
            try:
                # Чтение доступных данных
                if self.serial.in_waiting > 0:
                    data = self.serial.read(self.serial.in_waiting)
                    buffer.extend(data)
                
                # Поиск пакета (начинается с 0x7E, длина 39 байт)
                while len(buffer) >= 39:
                    # Поиск стартового байта
                    start_idx = buffer.find(0x7E)
                    
                    if start_idx == -1:
                        buffer.clear()
                        break
                    
                    if start_idx > 0:
                        buffer = buffer[start_idx:]
                    
                    if len(buffer) < 39:
                        break
                    
                    # Извлечение пакета
                    packet = bytes(buffer[:39])
                    buffer = buffer[39:]
                    
                    # Парсинг и публикация
                    self.parse_telemetry(packet)
                    
            except serial.SerialException as e:
                self.get_logger().error(f'UART read error: {e}')
                break
    
    def parse_telemetry(self, packet: bytes):
        """
        Парсит телеметрию от STM32 и публикует в ROS 2 топики.
        """
        if len(packet) != 39 or packet[0] != 0x7E:
            return
        
        # Распаковка данных
        # IMU (сырые данные)
        accel_x = struct.unpack('<h', packet[1:3])[0]
        accel_y = struct.unpack('<h', packet[3:5])[0]
        accel_z = struct.unpack('<h', packet[5:7])[0]
        
        gyro_x = struct.unpack('<h', packet[7:9])[0]
        gyro_y = struct.unpack('<h', packet[9:11])[0]
        gyro_z = struct.unpack('<h', packet[11:13])[0]
        
        # Энкодеры
        pos_left = struct.unpack('<f', packet[19:23])[0]
        pos_right = struct.unpack('<f', packet[23:27])[0]
        vel_left = struct.unpack('<f', packet[27:31])[0]
        vel_right = struct.unpack('<f', packet[31:35])[0]
        
        # ToF лидары
        tof_left = struct.unpack('<h', packet[35:37])[0]
        tof_right = struct.unpack('<h', packet[37:39])[0]
        
        # Публикация IMU
        self.publish_imu(accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z)
        
        # Публикация одометрии
        self.publish_odometry(pos_left, pos_right, vel_left, vel_right)
        
        # Публикация скоростей колёс
        wheels_msg = Float32MultiArray()
        wheels_msg.data = [vel_left, vel_right]
        self.wheels_pub.publish(wheels_msg)
    
    def publish_imu(self, ax, ay, az, gx, gy, gz):
        """
        Публикует данные IMU.
        """
        msg = Imu()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'imu_link'
        
        # Преобразование сырых данных
        # Акселерометр: LSB → м/с² (при ±16G: 2048 LSB/g)
        accel_scale = 9.81 / 2048.0
        msg.linear_acceleration.x = ax * accel_scale
        msg.linear_acceleration.y = ay * accel_scale
        msg.linear_acceleration.z = az * accel_scale
        
        # Гироскоп: LSB → рад/с (при ±250°/s: 131 LSB/(°/s))
        gyro_scale = math.radians(1.0) / 131.0
        msg.angular_velocity.x = gx * gyro_scale
        msg.angular_velocity.y = gy * gyro_scale
        msg.angular_velocity.z = gz * gyro_scale
        
        self.imu_pub.publish(msg)
    
    def publish_odometry(self, pos_left, pos_right, vel_left, vel_right):
        """
        Вычисляет и публикует одометрию.
        """
        if self.first_reading:
            self.prev_pos_left = pos_left
            self.prev_pos_right = pos_right
            self.first_reading = False
            return
        
        # Изменение позиции колёс (рад → м)
        delta_left = (pos_left - self.prev_pos_left) * self.wheel_radius
        delta_right = (pos_right - self.prev_pos_right) * self.wheel_radius
        
        self.prev_pos_left = pos_left
        self.prev_pos_right = pos_right
        
        # Дифференциальная одометрия
        delta_s = (delta_left + delta_right) / 2.0
        delta_theta = (delta_right - delta_left) / self.wheel_base
        
        # Обновление позиции
        self.x += delta_s * math.cos(self.theta + delta_theta / 2)
        self.y += delta_s * math.sin(self.theta + delta_theta / 2)
        self.theta += delta_theta
        
        # Нормализация угла
        self.theta = math.atan2(math.sin(self.theta), math.cos(self.theta))
        
        # Линейная и угловая скорости
        v_linear = (vel_left + vel_right) * self.wheel_radius / 2.0
        v_angular = (vel_right - vel_left) * self.wheel_radius / self.wheel_base
        
        # Формирование сообщения
        msg = Odometry()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'odom'
        msg.child_frame_id = 'base_link'
        
        msg.pose.pose.position.x = self.x
        msg.pose.pose.position.y = self.y
        msg.pose.pose.position.z = 0.0
        
        # Кватернион из угла
        msg.pose.pose.orientation.z = math.sin(self.theta / 2)
        msg.pose.pose.orientation.w = math.cos(self.theta / 2)
        
        msg.twist.twist.linear.x = v_linear
        msg.twist.twist.angular.z = v_angular
        
        self.odom_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = STM32Bridge()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node.serial:
            node.serial.close()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 5.3 Тестирование (на реальном роботе)

**Запуск драйвера:**

```bash
# На Raspberry Pi робота
ros2 run my_robot_controller stm32_bridge

# Проверка топиков
ros2 topic list
# Должны появиться:
# /cmd_vel
# /imu/data_raw
# /odom/wheel
# /wheel_velocities
```

**Тест движения:**

```bash
# Движение вперёд
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist \
    "{linear: {x: 0.1}, angular: {z: 0.0}}"

# Поворот на месте
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist \
    "{linear: {x: 0.0}, angular: {z: 0.5}}"

# Остановка
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}"
```

**Мониторинг телеметрии:**

```bash
# IMU данные
ros2 topic echo /imu/data_raw

# Одометрия
ros2 topic echo /odom/wheel

# Скорости колёс
ros2 topic echo /wheel_velocities
```

---

### 6. Практическое задание в классе (5 мин)

**Задание: Анализ протокола**

1. Рассчитайте скорости колёс для команды `v_linear = 0.2 м/с`, `v_angular = 0.5 рад/с`:
   - Используйте формулы дифференциальной кинематики
   - `wheel_radius = 0.033 м`, `wheel_base = 0.14 м`

2. Сформируйте байты пакета команды (без CRC):
   - Стартовый байт
   - Тип сообщения
   - v_left как float
   - v_right как float

**Решение:**

```python
# Расчёт
v_linear = 0.2   # м/с
v_angular = 0.5  # рад/с
r = 0.033        # м
L = 0.14         # м

# Скорости колёс (м/с)
v_left_ms = v_linear - v_angular * L / 2   # = 0.2 - 0.5 * 0.07 = 0.165 м/с
v_right_ms = v_linear + v_angular * L / 2  # = 0.2 + 0.5 * 0.07 = 0.235 м/с

# Скорости колёс (рад/с)
v_left = v_left_ms / r   # = 0.165 / 0.033 = 5.0 рад/с
v_right = v_right_ms / r # = 0.235 / 0.033 = 7.12 рад/с
```

---

## Домашнее задание

### Задание 1: Изучение прошивки (обязательно)

**Клонируйте репозиторий и изучите код:**

```bash
git clone https://github.com/KissOfTheVoid/YDX_Rover_1_study.git
cd YDX_Rover_1_study
```

**Найдите в коде и опишите:**
1. Где настраивается частота PWM для моторов? (файл, строка, значение)
2. Как вычисляется скорость колеса в `update_encoder_val()`?
3. Какие параметры PI-регулятора можно изменить через UART?

### Задание 2: Симулятор прошивки (обязательно)

Создайте `stm32_simulator.py` — узел, который **имитирует** поведение STM32:

**Требования:**
- Принимает команды скорости по протоколу прошивки
- Моделирует простую динамику колёс (с задержкой)
- Генерирует телеметрию в формате прошивки
- Работает через виртуальный последовательный порт (`socat`)

**Подсказка для виртуального порта:**

```bash
# Создание пары виртуальных портов
socat -d -d pty,raw,echo=0,link=/tmp/ttyV0 pty,raw,echo=0,link=/tmp/ttyV1

# Теперь /tmp/ttyV0 и /tmp/ttyV1 связаны
# Симулятор использует /tmp/ttyV0
# ROS 2 драйвер использует /tmp/ttyV1
```

### Задание 3: Расширение драйвера (обязательно)

Добавьте в `stm32_bridge.py`:

1. **Публикацию ToF данных** в топик `/tof_sensors` (Float32MultiArray)
2. **Диагностику связи:**
   - Счётчик принятых пакетов
   - Счётчик ошибок CRC
   - Публикация статистики в `/stm32/diagnostics`

### Задание 4: Параметры PI-регулятора (дополнительно)

Создайте сервис ROS 2 для настройки параметров PI-регулятора:

**Интерфейс:**
```
# srv/SetPIDParams.srv
float32 kp_left
float32 ki_left
float32 kff_left
float32 kp_right
float32 ki_right
float32 kff_right
---
bool success
string message
```

**Реализация:**
- Сервис `/set_pid_params`
- Формирование пакета типа 0x0F
- Отправка на STM32

### Задание 5: Документация (обязательно)

Создайте `FIRMWARE_INTEGRATION.md`:

1. **Описание протокола** (таблицы байтов)
2. **Схема подключения** (GPIO Raspberry Pi ↔ STM32)
3. **Инструкция по запуску** драйвера
4. **Troubleshooting** типичных проблем

### Задание 6: Git (обязательно)

```bash
git checkout -b lesson-11-firmware
git add .
git commit -m "Add STM32 bridge: UART protocol, telemetry parsing, odometry"
git push origin lesson-11-firmware
```

### Задание 7: Подготовка к следующему занятию

**Изучить:**
- Nav2 планировщики (global planner, local planner)
- Карты стоимости (costmaps)
- Алгоритмы планирования пути (A*, Dijkstra)

**Вопросы для размышления:**
- Чем глобальный планировщик отличается от локального?
- Зачем нужно «раздувать» препятствия на карте?
- Как робот объезжает динамические препятствия?

---

## Справочные материалы

### Полезные команды для работы с UART

```bash
# Просмотр доступных портов
ls -la /dev/tty*

# Мониторинг порта (raw)
screen /dev/ttyAMA0 115200

# Мониторинг с hex-выводом
hexdump -C < /dev/ttyAMA0

# Python REPL для тестов
python3 -c "import serial; s = serial.Serial('/dev/ttyAMA0', 115200); print(s.read(39).hex())"
```

### Формулы дифференциальной кинематики

```python
# Из cmd_vel в скорости колёс
v_left = (v_linear - v_angular * L / 2) / r
v_right = (v_linear + v_angular * L / 2) / r

# Из скоростей колёс в cmd_vel
v_linear = (v_left + v_right) * r / 2
v_angular = (v_right - v_left) * r / L

# Одометрия
delta_s = (delta_left + delta_right) / 2
delta_theta = (delta_right - delta_left) / L
x += delta_s * cos(theta + delta_theta / 2)
y += delta_s * sin(theta + delta_theta / 2)
theta += delta_theta
```

### Преобразования данных IMU

```python
# MPU9250 масштабирование
# Акселерометр ±16G: 2048 LSB/g
accel_scale = 9.81 / 2048.0  # LSB → м/с²

# Гироскоп ±250°/s: 131 LSB/(°/s)
gyro_scale = math.radians(1.0) / 131.0  # LSB → рад/с

# Магнитометр AK8963: 0.15 µT/LSB
mag_scale = 0.15e-6  # LSB → T
```

---

## Заметки для преподавателя

### Подготовка к занятию

**Необходимое оборудование:**
- Минимум 1 работающий робот для демонстрации
- USB-UART адаптер для отладки (опционально)
- Осциллограф или логический анализатор (опционально)

**Программная подготовка:**
- Проверить связь Raspberry Pi ↔ STM32
- Убедиться, что прошивка загружена и работает
- Подготовить виртуальные порты для симуляции

### Типичные проблемы

**1. «Нет связи с STM32»:**
- Проверить права доступа: `sudo usermod -a -G dialout $USER`
- Проверить порт: `ls -la /dev/ttyAMA0`
- Отключить консоль на UART: `sudo raspi-config` → Interfaces → Serial

**2. «Телеметрия приходит, но с ошибками»:**
- Проверить скорость порта (115200)
- Проверить выравнивание пакетов (стартовый байт 0x7E)
- Добавить логирование CRC ошибок

**3. «Робот не едет»:**
- Проверить питание моторов
- Проверить направление PWM
- Убедиться, что Watchdog не сбрасывает систему

### Критерии успеха занятия

**Минимум (100%):**
- Понимают двухпроцессорную архитектуру
- Могут объяснить назначение STM32 и Raspberry Pi
- Знают структуру протокола связи

**Целевой (80%):**
- Запустили драйвер (или симулятор)
- Видят телеметрию в топиках
- Понимают PI-регулятор на концептуальном уровне

**Продвинутый (20%):**
- Создали симулятор прошивки
- Расширили драйвер диагностикой
- Могут читать код на C в прошивке

---

## Мотивационные моменты

**В начале:**
> «Сегодня мы заглянем под капот робота. Это как изучить устройство двигателя автомобиля — без этого знания вы просто водитель, с ним — инженер.»

**При разборе прошивки:**
> «Этот код работает 100 раз в секунду, каждый день, без перезагрузки. Одна ошибка — и робот врежется в стену. Надёжность встраиваемых систем — это искусство.»

**В конце:**
> «Теперь вы понимаете, что происходит между командой 'поехали' и вращением колёс. На следующем занятии научим робота планировать путь — и он поедет сам!»

---

## Связь с реальным миром

**Где используется двухпроцессорная архитектура:**
- **Tesla Autopilot**: основной компьютер + резервный + MCU для исполнения
- **Boston Dynamics Spot**: высокоуровневое планирование + низкоуровневое управление суставами
- **DJI дроны**: flight controller (STM32) + main computer (Linux)
- **Яндекс.Ровер**: аналогичная архитектура Raspberry Pi + MCU

**Почему это важно:**
- Разделение ответственности = надёжность
- Real-time гарантии = безопасность
- Модульность = простота разработки и отладки