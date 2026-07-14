# План занятия 7: Продвинутая одометрия и sensor fusion

## Цели занятия

### Обучающие:
- Понять источники ошибок в колесной одометрии
- Научиться калибровать параметры робота (диаметр колес, колесная база)
- Освоить детектирование и компенсацию проскальзывания
- Реализовать sensor fusion (объединение IMU и энкодеров)
- Познакомиться с комплементарным фильтром
- Получить представление о Extended Kalman Filter

### Развивающие:
- Развить понимание систематических и случайных ошибок
- Сформировать навыки экспериментальной калибровки
- Научиться оценивать качество одометрии
- Освоить методы фильтрации и fusion датчиков

### Воспитательные:
- Развить внимательность к точности измерений
- Укрепить навыки систематического подхода к отладке
- Сформировать понимание важности калибровки

---

## Структура занятия (90 минут)

### 1. Проверка домашнего задания и повторение (10 мин)

#### 1.1 Быстрая демонстрация
- Запуск системы из занятия 5
- Проверка работы одометрии
- Визуализация траектории в RViz

#### 1.2 Ключевые вопросы
**Вопросы классу:**
- Как вычисляется позиция робота из энкодеров?
- Какие формулы используются?
- Что публикуется в топик `/odom/wheel`?

#### 1.3 Эксперимент: насколько точна наша одометрия?

**Практический тест:**

```bash
# Терминал 1: запускаем симуляцию
ros2 launch my_robot_controller hardware_simulation.launch.py

# Терминал 2: команда "проехать вперед 2 метра"
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.5}}"
# Ждем 4 секунды
# Ctrl+C

# Терминал 3: проверяем позицию
ros2 topic echo /odom/wheel --once | grep "position:"
```

**Обсуждение:**
- Ожидали: x ≈ 2.0 м
- Получили: x ≈ 2.003 м (с небольшой ошибкой)
- Вопрос: "Почему есть ошибка даже в симуляции?"
- Ответ: округления, дискретизация времени

**Переход к теме:**
"Сегодня мы научимся делать одометрию максимально точной и объединять её с данными IMU для ещё большей надёжности."

---

### 2. Источники ошибок одометрии (15 мин)

#### 2.1 Систематические ошибки

**1. Неточный диаметр колес**

```
Реальный диаметр:  65.0 мм
Используем в коде: 65.5 мм (+0.5 мм ошибка)

Результат: робот думает, что проехал дальше, чем на самом деле

Через 10 метров:
Реальное расстояние: 10.0 м
Измеренное:          10.077 м (+0.77% ошибка)
```

**Причины неточности:**
- Износ покрышек
- Разное давление в колесах
- Температура (резина расширяется/сжимается)
- Нагрузка робота (колеса деформируются)

**2. Неточная колесная база (wheel base)**

```
Реальная база:     250.0 мм
Используем в коде: 252.0 мм (+2 мм ошибка)

Результат: ошибка в углах поворота

Поворот на 90°:
Реальный угол:   90.0°
Измеренный:      90.7° (+0.7° ошибка)
```

**3. Разные диаметры левого и правого колес**

```
Левое колесо:  65.0 мм
Правое колесо: 65.3 мм (+0.3 мм)

Результат: робот будет постепенно поворачивать,
даже когда должен ехать прямо
```

#### 2.2 Случайные ошибки

**1. Проскальзывание колес**

Самая большая проблема колесной одометрии!

```
Причины:
├── Скользкая поверхность (плитка, линолеум)
├── Слишком резкое ускорение/торможение
├── Повороты на месте
├── Неровности пола
└── Препятствия (порог, ковер)

Результат:
Энкодер показывает, что колесо повернулось на N градусов,
но робот фактически проехал меньше (колесо проскользнуло)
```

**Визуализация проскальзывания:**

```
Без проскальзывания:
──────────────────→
|←─── 1.0 м ────→|

С проскальзыванием:
─~~~~─────────────→
|←─── 0.8 м ────→|
  ↑
 проскользнуло 0.2 м
```

**2. Неровность пола**

```
Ровный пол:    ════════════
Реальность:    ═╱╲═╱══╲╱═
                ↑
            колесо подпрыгивает,
            энкодер считает обороты,
            но робот не двигается вперед
```

**3. Разрешение энкодеров**

```
MT6701: 16384 counts/rev
Диаметр колеса: 65 мм
Окружность: 204 мм

Минимальное расстояние: 204 / 16384 ≈ 0.0125 мм

Это очень хорошо! Ошибка квантования пренебрежимо мала.
```

**4. Накопление ошибок (дрейф)**

```
Маленькая ошибка × много шагов = БОЛЬШАЯ ошибка

Пример:
Ошибка за 1 секунду: 0.001 м (1 мм)
Через 10 минут:     0.6 м (60 см!)

Одометрия "дрейфует" со временем
```

#### 2.3 Демонстрация дрейфа

**Создадим узел, который показывает дрейф:**

```bash
cd ~/ros2_ws/src/my_robot_controller/my_robot_controller
touch odometry_error_demo.py
chmod +x odometry_error_demo.py
```

**Код odometry_error_demo.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
import math


class OdometryErrorDemo(Node):
    """
    Демонстрация накопления ошибок одометрии.
    Сравнивает "идеальную" позицию с одометрией с ошибками.
    """
    
    def __init__(self):
        super().__init__('odometry_error_demo')
        
        # Параметры "идеального" робота
        self.ideal_wheel_diameter = 0.065  # м
        self.ideal_wheel_base = 0.25  # м
        
        # Параметры "реального" робота (с ошибками)
        self.real_wheel_diameter = 0.0655  # +0.5 мм ошибка!
        self.real_wheel_base = 0.252  # +2 мм ошибка!
        
        # Идеальная позиция
        self.ideal_x = 0.0
        self.ideal_y = 0.0
        self.ideal_theta = 0.0
        
        # "Реальная" позиция (с ошибками)
        self.real_x = 0.0
        self.real_y = 0.0
        self.real_theta = 0.0
        
        # Текущие команды
        self.linear_vel = 0.0
        self.angular_vel = 0.0
        
        # Subscriber
        self.cmd_sub = self.create_subscription(
            Twist, '/cmd_vel', self.cmd_callback, 10)
        
        # Publishers
        self.ideal_odom_pub = self.create_publisher(
            Odometry, '/odom/ideal', 10)
        
        self.real_odom_pub = self.create_publisher(
            Odometry, '/odom/with_errors', 10)
        
        # Таймер
        self.timer = self.create_timer(0.01, self.update_odometry)
        
        self.get_logger().info('Odometry Error Demo started')
        self.get_logger().info('Publishing:')
        self.get_logger().info('  /odom/ideal - perfect odometry')
        self.get_logger().info('  /odom/with_errors - with systematic errors')
    
    def cmd_callback(self, msg):
        self.linear_vel = msg.linear.x
        self.angular_vel = msg.angular.z
    
    def update_odometry(self):
        dt = 0.01
        
        # Идеальная одометрия
        self.update_pose(
            dt,
            self.ideal_wheel_diameter,
            self.ideal_wheel_base,
            is_ideal=True
        )
        
        # "Реальная" одометрия (с ошибками)
        self.update_pose(
            dt,
            self.real_wheel_diameter,
            self.real_wheel_base,
            is_ideal=False
        )
        
        # Публикуем
        self.publish_odom(self.ideal_x, self.ideal_y, self.ideal_theta, True)
        self.publish_odom(self.real_x, self.real_y, self.real_theta, False)
        
        # Вычисляем ошибку
        error_x = self.real_x - self.ideal_x
        error_y = self.real_y - self.ideal_y
        error_theta = self.real_theta - self.ideal_theta
        error_distance = math.sqrt(error_x**2 + error_y**2)
        
        # Логируем только при движении
        if abs(self.linear_vel) > 0.01 or abs(self.angular_vel) > 0.01:
            self.get_logger().info(
                f'Odometry Error: Δpos={error_distance*1000:.1f}mm, '
                f'Δangle={math.degrees(error_theta):.2f}°'
            )
    
    def update_pose(self, dt, wheel_d, wheel_b, is_ideal):
        # Вычисляем приращение позиции
        dist = self.linear_vel * dt
        dtheta = self.angular_vel * dt
        
        if is_ideal:
            # Обновляем идеальную позицию
            self.ideal_x += dist * math.cos(self.ideal_theta + dtheta/2)
            self.ideal_y += dist * math.sin(self.ideal_theta + dtheta/2)
            self.ideal_theta += dtheta
        else:
            # Обновляем "реальную" позицию с ошибками параметров
            # Масштабируем расстояние и угол из-за неточных параметров
            scale_d = self.real_wheel_diameter / self.ideal_wheel_diameter
            scale_b = self.real_wheel_base / self.ideal_wheel_base
            
            dist_scaled = dist * scale_d
            dtheta_scaled = dtheta * scale_b
            
            self.real_x += dist_scaled * math.cos(self.real_theta + dtheta_scaled/2)
            self.real_y += dist_scaled * math.sin(self.real_theta + dtheta_scaled/2)
            self.real_theta += dtheta_scaled
    
    def publish_odom(self, x, y, theta, is_ideal):
        odom = Odometry()
        odom.header.stamp = self.get_clock().now().to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_link'
        
        odom.pose.pose.position.x = x
        odom.pose.pose.position.y = y
        odom.pose.pose.position.z = 0.0
        
        # Quaternion
        odom.pose.pose.orientation.w = math.cos(theta / 2)
        odom.pose.pose.orientation.z = math.sin(theta / 2)
        
        if is_ideal:
            self.ideal_odom_pub.publish(odom)
        else:
            self.real_odom_pub.publish(odom)


def main(args=None):
    rclpy.init(args=args)
    node = OdometryErrorDemo()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

**Тестирование:**

Регистрируем в setup.py:
```python
'odometry_error_demo = my_robot_controller.odometry_error_demo:main',
```

Запускаем:
```bash
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash

# Терминал 1
ros2 run my_robot_controller odometry_error_demo

# Терминал 2: едем по квадрату
ros2 run turtlesim turtle_teleop_key
```

В RViz2 добавьте два Path:
- `/odom/ideal` (зеленый) - идеальная траектория
- `/odom/with_errors` (красный) - с ошибками

После поездки по квадрату увидите расхождение!

---

### 3. Калибровка параметров робота (15 мин)

#### 3.1 Теория калибровки

**Цель:** найти реальные значения параметров робота экспериментально.

**Параметры для калибровки:**
1. `wheel_diameter` - диаметр колес
2. `wheel_base` - расстояние между колесами
3. `counts_per_revolution` - разрешение энкодера (обычно известно точно)

**Методология:**

```
1. Калибровка диаметра:
   ├── Измеряем реальное расстояние (рулеткой): L_real
   ├── Читаем одометрию: L_odom
   └── Корректируем: wheel_diameter_new = wheel_diameter_old × (L_real / L_odom)

2. Калибровка колесной базы:
   ├── Поворачиваем робота на известный угол (360°)
   ├── Измеряем реальный угол: θ_real
   ├── Читаем одометрию: θ_odom
   └── Корректируем: wheel_base_new = wheel_base_old × (θ_real / θ_odom)
```

#### 3.2 Создание узла калибровки

```bash
touch calibration_helper.py
chmod +x calibration_helper.py
```

**Код calibration_helper.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
from std_msgs.msg import String
import math


class CalibrationHelper(Node):
    """
    Помощник для калибровки параметров робота.
    """
    
    def __init__(self):
        super().__init__('calibration_helper')
        
        # Текущие параметры (из конфигурации)
        self.declare_parameter('wheel_diameter', 0.065)
        self.declare_parameter('wheel_base', 0.25)
        
        self.wheel_diameter = self.get_parameter('wheel_diameter').value
        self.wheel_base = self.get_parameter('wheel_base').value
        
        # Начальная и текущая одометрия
        self.start_odom = None
        self.current_odom = None
        
        # Режим калибровки
        self.calibration_mode = None  # 'diameter' или 'wheel_base'
        
        # Subscribers
        self.odom_sub = self.create_subscription(
            Odometry, '/odom/wheel', self.odom_callback, 10)
        
        self.cmd_sub = self.create_subscription(
            String, '/calibration/command', self.command_callback, 10)
        
        # Publisher для команд
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        
        self.get_logger().info('Calibration Helper started')
        self.get_logger().info(f'Current parameters:')
        self.get_logger().info(f'  wheel_diameter = {self.wheel_diameter} m')
        self.get_logger().info(f'  wheel_base = {self.wheel_base} m')
        self.get_logger().info('')
        self.get_logger().info('Commands (publish to /calibration/command):')
        self.get_logger().info('  "start_distance" - начать калибровку диаметра')
        self.get_logger().info('  "end_distance <real_distance_m>" - закончить')
        self.get_logger().info('  "start_rotation" - начать калибровку базы')
        self.get_logger().info('  "end_rotation <real_angle_deg>" - закончить')
    
    def odom_callback(self, msg):
        self.current_odom = msg
    
    def command_callback(self, msg):
        parts = msg.data.split()
        command = parts[0]
        
        if command == 'start_distance':
            self.start_distance_calibration()
        
        elif command == 'end_distance' and len(parts) == 2:
            real_distance = float(parts[1])
            self.end_distance_calibration(real_distance)
        
        elif command == 'start_rotation':
            self.start_rotation_calibration()
        
        elif command == 'end_rotation' and len(parts) == 2:
            real_angle = float(parts[1])
            self.end_rotation_calibration(real_angle)
        
        else:
            self.get_logger().error(f'Unknown command: {msg.data}')
    
    def start_distance_calibration(self):
        """
        Начинаем калибровку диаметра колес.
        """
        self.calibration_mode = 'diameter'
        self.start_odom = self.current_odom
        
        self.get_logger().info('═' * 70)
        self.get_logger().info('КАЛИБРОВКА ДИАМЕТРА КОЛЕС')
        self.get_logger().info('═' * 70)
        self.get_logger().info('1. Поставьте метку на текущей позиции робота')
        self.get_logger().info('2. Дайте команду двигаться вперед:')
        self.get_logger().info('   ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.3}}"')
        self.get_logger().info('3. Через несколько секунд остановите робота')
        self.get_logger().info('4. Измерьте РЕАЛЬНОЕ расстояние рулеткой (в метрах)')
        self.get_logger().info('5. Введите команду:')
        self.get_logger().info('   ros2 topic pub --once /calibration/command std_msgs/msg/String "{data: \'end_distance <real_distance>\'}"')
        self.get_logger().info('')
    
    def end_distance_calibration(self, real_distance):
        """
        Заканчиваем калибровку диаметра.
        """
        if self.calibration_mode != 'diameter' or self.start_odom is None:
            self.get_logger().error('Сначала запустите start_distance!')
            return
        
        # Вычисляем пройденное расстояние по одометрии
        dx = self.current_odom.pose.pose.position.x - self.start_odom.pose.pose.position.x
        dy = self.current_odom.pose.pose.position.y - self.start_odom.pose.pose.position.y
        odom_distance = math.sqrt(dx**2 + dy**2)
        
        # Вычисляем коррекцию
        correction_factor = real_distance / odom_distance
        new_diameter = self.wheel_diameter * correction_factor
        
        self.get_logger().info('─' * 70)
        self.get_logger().info('РЕЗУЛЬТАТЫ КАЛИБРОВКИ ДИАМЕТРА:')
        self.get_logger().info(f'  Реальное расстояние:      {real_distance:.4f} м')
        self.get_logger().info(f'  Одометрия показала:       {odom_distance:.4f} м')
        self.get_logger().info(f'  Ошибка:                   {(odom_distance - real_distance)*1000:.1f} мм')
        self.get_logger().info(f'  Коэффициент коррекции:    {correction_factor:.6f}')
        self.get_logger().info('')
        self.get_logger().info(f'  Старый диаметр колес:     {self.wheel_diameter*1000:.2f} мм')
        self.get_logger().info(f'  НОВЫЙ диаметр колес:      {new_diameter*1000:.2f} мм')
        self.get_logger().info('')
        self.get_logger().info('Обновите конфигурацию:')
        self.get_logger().info(f'  wheel_diameter: {new_diameter:.6f}')
        self.get_logger().info('═' * 70)
        
        self.calibration_mode = None
        self.start_odom = None
    
    def start_rotation_calibration(self):
        """
        Начинаем калибровку колесной базы.
        """
        self.calibration_mode = 'wheel_base'
        self.start_odom = self.current_odom
        
        self.get_logger().info('═' * 70)
        self.get_logger().info('КАЛИБРОВКА КОЛЕСНОЙ БАЗЫ')
        self.get_logger().info('═' * 70)
        self.get_logger().info('1. Отметьте начальное направление робота')
        self.get_logger().info('2. Дайте команду повернуться на 360°:')
        self.get_logger().info('   ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{angular: {z: 1.0}}"')
        self.get_logger().info('3. Подождите один полный оборот')
        self.get_logger().info('4. Остановите: Ctrl+C')
        self.get_logger().info('5. Измерьте РЕАЛЬНЫЙ угол поворота (градусы)')
        self.get_logger().info('   Например: 365° (перекрутил) или 355° (недокрутил)')
        self.get_logger().info('6. Введите команду:')
        self.get_logger().info('   ros2 topic pub --once /calibration/command std_msgs/msg/String "{data: \'end_rotation <real_angle>\'}"')
        self.get_logger().info('')
    
    def end_rotation_calibration(self, real_angle_deg):
        """
        Заканчиваем калибровку колесной базы.
        """
        if self.calibration_mode != 'wheel_base' or self.start_odom is None:
            self.get_logger().error('Сначала запустите start_rotation!')
            return
        
        # Извлекаем углы из quaternion
        def quat_to_yaw(q):
            return math.atan2(
                2 * (q.w * q.z + q.x * q.y),
                1 - 2 * (q.y**2 + q.z**2)
            )
        
        start_yaw = quat_to_yaw(self.start_odom.pose.pose.orientation)
        current_yaw = quat_to_yaw(self.current_odom.pose.pose.orientation)
        
        # Вычисляем разницу углов
        delta_yaw = current_yaw - start_yaw
        # Нормализуем
        while delta_yaw > math.pi:
            delta_yaw -= 2 * math.pi
        while delta_yaw < -math.pi:
            delta_yaw += 2 * math.pi
        
        odom_angle_deg = math.degrees(delta_yaw)
        
        # Коррекция
        correction_factor = real_angle_deg / odom_angle_deg
        new_wheel_base = self.wheel_base * correction_factor
        
        self.get_logger().info('─' * 70)
        self.get_logger().info('РЕЗУЛЬТАТЫ КАЛИБРОВКИ КОЛЕСНОЙ БАЗЫ:')
        self.get_logger().info(f'  Реальный угол:            {real_angle_deg:.2f}°')
        self.get_logger().info(f'  Одометрия показала:       {odom_angle_deg:.2f}°')
        self.get_logger().info(f'  Ошибка:                   {odom_angle_deg - real_angle_deg:.2f}°')
        self.get_logger().info(f'  Коэффициент коррекции:    {correction_factor:.6f}')
        self.get_logger().info('')
        self.get_logger().info(f'  Старая колесная база:     {self.wheel_base*1000:.2f} мм')
        self.get_logger().info(f'  НОВАЯ колесная база:      {new_wheel_base*1000:.2f} мм')
        self.get_logger().info('')
        self.get_logger().info('Обновите конфигурацию:')
        self.get_logger().info(f'  wheel_base: {new_wheel_base:.6f}')
        self.get_logger().info('═' * 70)
        
        self.calibration_mode = None
        self.start_odom = None


def main(args=None):
    rclpy.init(args=args)
    node = CalibrationHelper()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

#### 3.3 Практика калибровки

**Студенты выполняют калибровку в классе:**

1. Запускают систему + calibration_helper
2. Калибруют диаметр (едут 2-3 метра, измеряют рулеткой)
3. Калибруют колесную базу (полный оборот)
4. Записывают новые параметры

---

### 4. Детектирование проскальзывания (10 мин)

#### 4.1 Теория

**Идея:** сравниваем данные IMU (гироскоп) с энкодерами.

```
IMU гироскоп измеряет:
  ω_imu = реальная угловая скорость робота

Энкодеры вычисляют:
  ω_encoders = (v_right - v_left) / wheel_base

Если нет проскальзывания:
  ω_imu ≈ ω_encoders

Если есть проскальзывание:
  |ω_imu - ω_encoders| > порог
```

#### 4.2 Создание детектора

```bash
touch slip_detector.py
chmod +x slip_detector.py
```

**Код slip_detector.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
from nav_msgs.msg import Odometry
from std_msgs.msg import Bool
import math


class SlipDetector(Node):
    """
    Детектирует проскальзывание колес, сравнивая IMU и энкодеры.
    """
    
    def __init__(self):
        super().__init__('slip_detector')
        
        # Пороги
        self.angular_threshold = math.radians(10)  # 10°/с разница
        self.linear_threshold = 0.1  # 0.1 м/с разница
        
        # Последние данные
        self.imu_angular_z = 0.0
        self.odom_angular_z = 0.0
        self.odom_linear_x = 0.0
        
        # Subscribers
        self.imu_sub = self.create_subscription(
            Imu, '/imu/data', self.imu_callback, 10)
        
        self.odom_sub = self.create_subscription(
            Odometry, '/odom/wheel', self.odom_callback, 10)
        
        # Publisher
        self.slip_pub = self.create_publisher(
            Bool, '/slip_detected', 10)
        
        # Таймер для проверки
        self.timer = self.create_timer(0.1, self.check_slip)
        
        self.get_logger().info('Slip Detector started')
        self.get_logger().info(f'Angular threshold: {math.degrees(self.angular_threshold):.1f}°/s')
    
    def imu_callback(self, msg):
        self.imu_angular_z = msg.angular_velocity.z
    
    def odom_callback(self, msg):
        self.odom_angular_z = msg.twist.twist.angular.z
        self.odom_linear_x = msg.twist.twist.linear.x
    
    def check_slip(self):
        """
        Проверяем наличие проскальзывания.
        """
        # Сравниваем угловые скорости
        angular_diff = abs(self.imu_angular_z - self.odom_angular_z)
        
        # Детектируем проскальзывание
        is_slipping = angular_diff > self.angular_threshold
        
        # Публикуем
        msg = Bool()
        msg.data = is_slipping
        self.slip_pub.publish(msg)
        
        # Логируем при проскальзывании
        if is_slipping and abs(self.odom_linear_x) > 0.05:
            self.get_logger().warn(
                f'SLIP DETECTED! IMU={math.degrees(self.imu_angular_z):.1f}°/s, '
                f'Odom={math.degrees(self.odom_angular_z):.1f}°/s, '
                f'Diff={math.degrees(angular_diff):.1f}°/s'
            )


def main(args=None):
    rclpy.init(args=args)
    node = SlipDetector()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

---

### 5. Sensor Fusion: Комплементарный фильтр (15 мин)

#### 5.1 Теория

**Проблема:**
- Энкодеры: точны на коротких дистанциях, но дрейфуют
- IMU гироскоп: точен на коротких интервалах, но дрейфует
- IMU акселерометр: шумный, но не дрейфует (гравитация постоянна)

**Решение:** объединяем данные!

**Комплементарный фильтр:**

```python
# Для ориентации (yaw)
yaw_fused = α × yaw_gyro + (1-α) × yaw_encoders

где:
α = 0.98  # доверяем больше гироскопу на высоких частотах
```

**Почему это работает:**

```
Частотная характеристика:

Гироскоп:
  Высокие частоты (быстрые изменения): ✓ хорош
  Низкие частоты (медленный дрейф):    ✗ плохо

Энкодеры:
  Высокие частоты:                     ✗ плохо (шум, проскальзывание)
  Низкие частоты:                      ✓ хорошо

Комплементарный фильтр:
  Берет высокие частоты от гироскопа
  Берет низкие частоты от энкодеров
  → Лучшее из обоих миров!
```

#### 5.2 Extended Kalman Filter (краткое введение)

**Более продвинутый метод:**

```
EKF (Extended Kalman Filter):
├── Учитывает неопределенность каждого датчика
├── Автоматически взвешивает источники данных
├── Оптимален в статистическом смысле
└── Сложнее в реализации

Состояние:
  x = [x, y, θ, v_x, v_y, ω]ᵀ

Prediction (от энкодеров):
  x_{k+1} = f(x_k, u_k) + w_k

Update (от IMU):
  x_{k+1} = x_{k+1} + K × (z_k - h(x_{k+1}))

где K - матрица Kalman gain
```

**Для занятия:** сосредоточимся на комплементарном фильтре (проще).

---

### 6. Практика: Реализация sensor fusion узла (20 мин)

```bash
touch sensor_fusion.py
chmod +x sensor_fusion.py
```

**Код sensor_fusion.py:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Quaternion
import math


class SensorFusion(Node):
    """
    Объединяет данные IMU и энкодеров для улучшенной одометрии.
    Использует комплементарный фильтр.
    """
    
    def __init__(self):
        super().__init__('sensor_fusion')
        
        # Параметры фильтра
        self.alpha = 0.98  # вес гироскопа (0.95-0.99)
        
        # Состояние
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0  # ориентация (fused)
        
        self.vx = 0.0
        self.vy = 0.0
        self.vth = 0.0
        
        # Компоненты для fusion
        self.theta_gyro = 0.0  # от IMU
        self.theta_encoders = 0.0  # от энкодеров
        
        # Время
        self.last_time = self.get_clock().now()
        
        # Subscribers
        self.imu_sub = self.create_subscription(
            Imu, '/imu/data', self.imu_callback, 10)
        
        self.odom_sub = self.create_subscription(
            Odometry, '/odom/wheel', self.odom_callback, 10)
        
        # Publisher
        self.fused_odom_pub = self.create_publisher(
            Odometry, '/odom/fused', 10)
        
        self.get_logger().info('Sensor Fusion started')
        self.get_logger().info(f'Complementary filter alpha={self.alpha}')
        self.get_logger().info('Publishing fused odometry to /odom/fused')
    
    def imu_callback(self, msg):
        """
        Обновляем ориентацию от гироскопа.
        """
        current_time = self.get_clock().now()
        dt = (current_time - self.last_time).nanoseconds / 1e9
        
        if dt > 0:
            # Интегрируем гироскоп
            gyro_z = msg.angular_velocity.z
            self.theta_gyro += gyro_z * dt
            
            # Нормализуем
            self.theta_gyro = math.atan2(
                math.sin(self.theta_gyro),
                math.cos(self.theta_gyro)
            )
        
        self.last_time = current_time
    
    def odom_callback(self, msg):
        """
        Получаем данные от энкодеров и объединяем с IMU.
        """
        # Извлекаем позицию и ориентацию от энкодеров
        x_enc = msg.pose.pose.position.x
        y_enc = msg.pose.pose.position.y
        
        # Ориентация от энкодеров
        q = msg.pose.pose.orientation
        self.theta_encoders = math.atan2(
            2 * (q.w * q.z + q.x * q.y),
            1 - 2 * (q.y**2 + q.z**2)
        )
        
        # Скорости (берем от энкодеров)
        self.vx = msg.twist.twist.linear.x
        self.vy = msg.twist.twist.linear.y
        self.vth = msg.twist.twist.angular.z
        
        # ═══════════════════════════════════════════
        # SENSOR FUSION: Комплементарный фильтр
        # ═══════════════════════════════════════════
        
        # Объединяем ориентации
        self.theta = (
            self.alpha * self.theta_gyro +
            (1 - self.alpha) * self.theta_encoders
        )
        
        # Нормализуем
        self.theta = math.atan2(math.sin(self.theta), math.cos(self.theta))
        
        # Позиция: берем от энкодеров, но корректируем ориентацию
        # Это упрощенный подход. В полном EKF мы бы учитывали
        # ковариации и делали более сложную коррекцию.
        self.x = x_enc
        self.y = y_enc
        
        # Публикуем объединенную одометрию
        self.publish_fused_odom()
        
        # Логируем разницу
        angle_diff = math.degrees(self.theta_gyro - self.theta_encoders)
        if abs(angle_diff) > 1.0:  # больше 1°
            self.get_logger().info(
                f'Orientation: Gyro={math.degrees(self.theta_gyro):.1f}°, '
                f'Enc={math.degrees(self.theta_encoders):.1f}°, '
                f'Fused={math.degrees(self.theta):.1f}°, '
                f'Diff={angle_diff:.1f}°'
            )
    
    def publish_fused_odom(self):
        """
        Публикуем объединенную одометрию.
        """
        odom = Odometry()
        odom.header.stamp = self.get_clock().now().to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_link'
        
        # Позиция
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.position.z = 0.0
        
        # Ориентация (fused)
        q = self.yaw_to_quaternion(self.theta)
        odom.pose.pose.orientation = q
        
        # Ковариация (уменьшена благодаря fusion)
        odom.pose.covariance[0] = 0.005   # x (лучше)
        odom.pose.covariance[7] = 0.005   # y (лучше)
        odom.pose.covariance[35] = 0.01   # yaw (значительно лучше!)
        
        # Скорости
        odom.twist.twist.linear.x = self.vx
        odom.twist.twist.linear.y = self.vy
        odom.twist.twist.angular.z = self.vth
        
        odom.twist.covariance[0] = 0.001
        odom.twist.covariance[35] = 0.005  # улучшенная угловая скорость
        
        self.fused_odom_pub.publish(odom)
    
    def yaw_to_quaternion(self, yaw):
        q = Quaternion()
        q.w = math.cos(yaw / 2.0)
        q.x = 0.0
        q.y = 0.0
        q.z = math.sin(yaw / 2.0)
        return q


def main(args=None):
    rclpy.init(args=args)
    node = SensorFusion()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

**Тестирование sensor fusion:**

```bash
# Терминал 1: симуляция
ros2 launch my_robot_controller hardware_simulation.launch.py

# Терминал 2: sensor fusion
ros2 run my_robot_controller sensor_fusion

# Терминал 3: команды
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{angular: {z: 1.0}}"

# Терминал 4: сравнение
ros2 topic echo /odom/wheel  # только энкодеры
ros2 topic echo /odom/fused  # с IMU
```

В RViz добавьте Odometry visualization для обоих топиков и сравните!

---

## Домашнее задание

### Задание 1: Калибровка виртуального робота (обязательно)

Используйте `calibration_helper.py`:

1. Добавьте в `encoder_simulator.py` случайные ошибки параметров
2. Запустите калибровку диаметра
3. Запустите калибровку колесной базы
4. Создайте отчет с результатами

### Задание 2: Улучшенный slip detector (обязательно)

Модифицируйте `slip_detector.py`:

**Добавьте:**
- Детекцию линейного проскальзывания (сравнение ускорений)
- Счетчик событий проскальзывания
- Публикацию статистики

### Задание 3: Параметризация sensor fusion (обязательно)

Модифицируйте `sensor_fusion.py`:

**Требования:**
- Параметр `alpha` через ROS 2 parameters
- Возможность менять alpha в реальном времени
- Логирование качества fusion (дисперсия ошибки)

### Задание 4: Extended Kalman Filter (дополнительно, сложное)

Реализуйте простой EKF:

**Состояние:**
```python
x = [x, y, θ, v, ω]

Prediction (энкодеры):
x_pred = x + [v*cos(θ), v*sin(θ), ω, 0, 0] * dt

Update (IMU):
z = [θ_imu, ω_imu]
innovation = z - H × x_pred
x = x_pred + K × innovation
```

**Подсказка:** используйте библиотеку `filterpy`

### Задание 5: Сравнение методов (обязательно)

Создайте узел `odometry_comparison.py`:

**Требования:**
- Запускает робота по заданной траектории (квадрат 2×2 м)
- Записывает 3 траектории:
  - Только энкодеры
  - Комплементарный фильтр
  - EKF (если реализован)
- Вычисляет ошибки в конечной точке
- Строит графики в Matplotlib
- Сохраняет результаты в CSV

### Задание 6: Визуализация в RViz (обязательно)

Создайте конфигурацию RViz с:
- 3 траектории (Path) разных цветов
- Odometry arrows для всех трех
- TF frames
- Сохраните как `odometry_comparison.rviz`

### Задание 7: Документация (обязательно)

Создайте `ODOMETRY_ADVANCED.md`:

```markdown
# Продвинутая одометрия

## Калибровка

### Результаты калибровки диаметра
[Таблица с результатами]

### Результаты калибровки базы
[Таблица с результатами]

## Sensor Fusion

### Комплементарный фильтр
[Описание, формулы, параметры]

### Результаты сравнения
[Графики, таблицы точности]

## Выводы
[Какой метод лучше и почему]
```

### Задание 8: Git (обязательно)

```bash
git checkout -b lesson-7-advanced-odometry
git add .
git commit -m "Add advanced odometry: calibration, slip detection, sensor fusion"
git push origin lesson-7-advanced-odometry
```

---

## Справочные материалы

### Формулы одометрии

**Дифференциальная кинематика:**
```python
# Вперед из cmd_vel
v_left = v - ω × L / 2
v_right = v + ω × L / 2

# Обратно из колес
v = (v_left + v_right) / 2
ω = (v_right - v_left) / L
```

**Обновление позиции:**
```python
dt = время_шага
Δs = v × dt  # пройденное расстояние
Δθ = ω × dt  # изменение угла

# Метод средней точки (более точный)
Δx = Δs × cos(θ + Δθ/2)
Δy = Δs × sin(θ + Δθ/2)

x += Δx
y += Δy
θ += Δθ
```

### Комплементарный фильтр

```python
# Простейший вариант
θ_fused = α × θ_gyro + (1-α) × θ_other

# С учетом времени (более корректно)
τ = 0.5  # постоянная времени (секунды)
α = τ / (τ + dt)

θ_fused = α × (θ_prev + ω_gyro × dt) + (1-α) × θ_other
```

### Библиотеки для фильтрации

```bash
# FilterPy (Kalman filters)
pip3 install filterpy --break-system-packages

# Scipy (сигнальная обработка)
pip3 install scipy --break-system-packages
```

**Пример использования FilterPy:**
```python
from filterpy.kalman import ExtendedKalmanFilter
from filterpy.common import Q_discrete_white_noise

# Создание EKF
ekf = ExtendedKalmanFilter(dim_x=5, dim_z=2)
# dim_x: размерность состояния [x, y, θ, v, ω]
# dim_z: размерность измерений [θ, ω] от IMU

# Инициализация
ekf.x = np.array([0., 0., 0., 0., 0.])  # начальное состояние
ekf.P *= 0.1  # начальная ковариация

# Prediction
ekf.predict()

# Update
ekf.update(z)
```

---

## Критерии успеха занятия

**Минимум (100%):**
- [ ] Понимают источники ошибок одометрии
- [ ] Запустили calibration_helper
- [ ] Запустили slip_detector
- [ ] Понимают идею sensor fusion

**Целевой (80%):**
- [ ] Провели калибровку (хотя бы в симуляции)
- [ ] Реализовали sensor_fusion
- [ ] Увидели улучшение точности
- [ ] Визуализировали в RViz

**Продвинутый (20%):**
- [ ] Реализовали EKF
- [ ] Провели сравнение методов
- [ ] Построили графики точности
- [ ] Написали полную документацию

---

## Связь с реальным миром

**Где используется sensor fusion:**

**Автомобили:**
- ESP (стабилизация): IMU + скорости колес
- ABS (антиблокировка): энкодеры + акселерометры
- Autonomous vehicles: GPS + IMU + энкодеры + камеры

**Дроны:**
- IMU + барометр + GPS + оптический flow
- Complementary filter → EKF → UKF (Unscented Kalman Filter)

**Смартфоны:**
- GPS + акселерометр + гироскоп + магнетометр
- Определение ориентации и движения

**Промышленные роботы:**
- Энкодеры суставов + IMU + силовые датчики
- Точное позиционирование

---

## Мотивация

**В начале:**
"На прошлом занятии мы создали базовую одометрию. Но в реальном мире она неточна! Сегодня мы научимся делать одометрию профессионального уровня, как в беспилотных автомобилях."

**В середине:**
"Калибровка - это то, что делают ВСЕ робототехники перед запуском робота. Без калибровки ваш робот будет ездить криво!"

**При sensor fusion:**
"Вы только что реализовали технологию, которая используется в Tesla Autopilot, дронах DJI, роботах Boston Dynamics. Это настоящий профессиональный навык!"

**В конце:**
"Теперь ваш робот знает, где он находится, с точностью до сантиметров. На следующем занятии мы добавим лидар, и робот сможет строить карты!"