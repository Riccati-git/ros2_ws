# Занятие 12: Планирование траектории и навигационный стек Nav2

## Цели занятия

### Обучающие:
- Понять принципы планирования траектории для мобильных роботов
- Изучить алгоритмы глобального и локального планирования (A*, Dijkstra, DWA)
- Освоить концепцию карт стоимости (costmaps) для навигации
- Познакомиться с архитектурой навигационного стека Nav2
- Настроить Nav2 для автономной навигации робота
- Научиться работать с Behavior Trees для управления поведением

### Развивающие:
- Сформировать понимание различия между глобальным и локальным планированием
- Развить навыки настройки параметров навигационных алгоритмов
- Научиться диагностировать проблемы навигации
- Освоить визуализацию процесса планирования в RViz

### Воспитательные:
- Развить системное мышление при проектировании навигационных систем
- Укрепить понимание важности баланса между скоростью и безопасностью
- Сформировать подход к тестированию сложных систем

---

## Введение: От локализации к автономной навигации

**Прогресс курса:**

До сих пор мы научились:
- ✅ **Строить карты** (SLAM Toolbox на занятии 9)
- ✅ **Определять своё положение** на карте (AMCL на занятии 10)
- ✅ **Управлять железом** (драйвер STM32 на занятии 11)

Но это всё ещё не автономный робот! Чего не хватает?

**Отсутствующее звено: ПЛАНИРОВАНИЕ**

```
Вопрос: "Как роботу доехать из точки A в точку B?"

❌ Неправильный ответ: "Просто ехать по прямой"
   Проблема: На пути стена!

✅ Правильный ответ: "Спланировать путь в обход препятствий"
```

**Сегодня мы научим робота:**
1. **Планировать глобальный путь** — найти маршрут из A в B на всей карте
2. **Следовать по пути** — локально избегать препятствий и корректировать траекторию
3. **Реагировать на ситуации** — что делать, если застрял или потерялся
4. **Автоматически навигировать** — всё вместе в Nav2

---

## Структура занятия (90 минут)

### 1. Проверка домашнего задания (5 мин)

#### 1.1 Быстрый опрос
- Что делает прошивка STM32?
- Какой протокол используется для связи RPi5 ↔ STM32?
- Для чего нужен PI-регулятор скорости?

#### 1.2 Переход к новой теме

**Мотивация:**
> «Мы научили робота видеть мир (лидар), понимать где он находится (AMCL), и управлять моторами (STM32 драйвер). Теперь последний шаг — научить его **думать**, как доехать до цели!»

---

## Часть 1: Теория планирования траектории (25 минут)

### 2. Глобальное планирование пути (10 мин)

#### 2.1 Задача глобального планирования

**Определение:**
Найти оптимальный путь из стартовой точки в целевую на всей карте.

**Входные данные:**
- Карта помещения (occupancy grid)
- Стартовая позиция робота `(x_start, y_start)`
- Целевая позиция `(x_goal, y_goal)`

**Выходные данные:**
- Последовательность точек (waypoints) от старта до цели
- Путь должен:
  - ✅ Избегать препятствий
  - ✅ Быть максимально коротким (или оптимальным по другому критерию)
  - ✅ Быть физически возможным для робота

#### 2.2 Карты стоимости (Costmaps)

**Что это такое?**

Представьте карту помещения, где каждой клетке присвоена "стоимость" прохождения:

```
Легенда:
█ = 255 (летальное препятствие) — робот не может проехать
▓ = 200 (опасная зона) — слишком близко к стене
▒ = 100 (нежелательная зона) — лучше объезжать
░ = 50 (предпочтительно) — безопасно
· = 0 (свободно) — идеальный путь

Пример карты:
█████████████
█···········█
█··░░░░·····█
█··░▒▒░·····█  ← Робот раздувает препятствия
█··░▓█▓░····█     для безопасности
█··░▒▒░·····█
█···········█
█████████████
```

**Зачем "раздувать" препятствия?**

1. **Физический размер робота:**
   - Робот не точка, а объект с размерами
   - Нужен запас для манёвров

2. **Погрешности локализации:**
   - Робот знает своё положение с точностью ±5 см
   - Лучше держаться подальше от стен

3. **Динамические объекты:**
   - Люди, другие роботы
   - Временные препятствия

#### 2.3 Алгоритм A* (A-star)

**Самый популярный алгоритм для планирования на сетке.**

**Основная идея:**

Ищем путь, минимизируя функцию:
```
f(n) = g(n) + h(n)

где:
g(n) — стоимость пути от старта до клетки n
h(n) — эвристическая оценка расстояния от n до цели
```

**Псевдокод A*:**

```python
def a_star(start, goal, costmap):
    # Очередь с приоритетом (открытые узлы)
    open_set = PriorityQueue()
    open_set.put((0, start))
    
    # Откуда пришли в каждую клетку
    came_from = {}
    
    # Стоимость пути до каждой клетки
    g_score = {start: 0}
    
    # Оценка общей стоимости через клетку
    f_score = {start: heuristic(start, goal)}
    
    while not open_set.empty():
        current = open_set.get()[1]
        
        # Достигли цели!
        if current == goal:
            return reconstruct_path(came_from, current)
        
        # Проверяем соседей (8 направлений)
        for neighbor in get_neighbors(current):
            # Стоимость шага
            tentative_g = g_score[current] + cost(current, neighbor, costmap)
            
            # Нашли лучший путь к соседу
            if tentative_g < g_score.get(neighbor, infinity):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f_score[neighbor] = tentative_g + heuristic(neighbor, goal)
                open_set.put((f_score[neighbor], neighbor))
    
    return None  # Путь не найден
```

**Эвристическая функция (для сетки):**

```python
def heuristic(a, b):
    # Евклидово расстояние
    dx = abs(a.x - b.x)
    dy = abs(a.y - b.y)
    return math.sqrt(dx*dx + dy*dy)
    
    # ИЛИ Манхэттенское расстояние (быстрее)
    # return abs(a.x - b.x) + abs(a.y - b.y)
```

**Свойства A*:**
- ✅ **Оптимальный**: находит кратчайший путь (если эвристика допустимая)
- ✅ **Полный**: всегда находит путь, если он существует
- ⚠️ **Медленный на больших картах**: требует много памяти

**Визуализация работы A*:**

```
Этап 1: Старт      Этап 2: Расширение    Этап 3: Путь найден
█████████████      █████████████          █████████████
█S··········█      █S12········█          █S→→→→······█
█···········█      █1234·······█          █····→······█
█·····█·····█  →  █2345█······█  →       █····→█·····█
█···········█      █345678·····█          █····↓↓↓····█
█··········G█      █45678910··G█          █·······↓↓↓G█
█████████████      █████████████          █████████████

S = start          Числа = g_score       → = финальный путь
G = goal           Алгоритм расширяется   
                   от старта к цели
```

#### 2.4 Альтернативные алгоритмы

**Dijkstra:**
- Частный случай A* с `h(n) = 0`
- Гарантированно оптимальный
- Медленнее A*, т.к. исследует больше клеток

**Theta*:**
- Расширение A* для smooth paths
- Учитывает прямую видимость между клетками
- Путь более естественный (меньше зигзагов)

**RRT (Rapidly-exploring Random Tree):**
- Вероятностный алгоритм
- Быстрый на больших пространствах
- Путь не оптимальный, но находится быстро

---

### 3. Локальное планирование (10 мин)

#### 3.1 Зачем нужно локальное планирование?

**Проблема с глобальным путём:**

Глобальный планировщик строит путь на **статической карте**:
- ❌ Не учитывает динамические препятствия (люди, движущиеся объекты)
- ❌ Не учитывает кинематику робота (робот не может мгновенно повернуть)
- ❌ Работает на дискретной сетке (путь имеет зигзаги)

**Решение: Локальный планировщик**

Берёт глобальный путь и корректирует его в реальном времени:
- ✅ Объезжает неожиданные препятствия
- ✅ Сглаживает траекторию
- ✅ Учитывает ограничения скорости и ускорения робота

#### 3.2 Dynamic Window Approach (DWA)

**Основная идея:**

На каждом шаге выбрать лучшую команду скорости `(v, ω)` из множества безопасных вариантов.

**Алгоритм DWA:**

**Шаг 1: Построить Dynamic Window**

Множество возможных команд скорости, достижимых за один шаг:

```python
# Ограничения робота
v_max = 0.5  # м/с
ω_max = 1.0  # рад/с
a_max = 0.3  # м/с²

# Динамическое окно (что достижимо за dt=0.1 сек)
v_min = max(0, v_current - a_max * dt)
v_max = min(v_max, v_current + a_max * dt)
ω_min = max(-ω_max, ω_current - α_max * dt)
ω_max = min(ω_max, ω_current + α_max * dt)

# Дискретизация окна
velocities = []
for v in np.linspace(v_min, v_max, 10):
    for ω in np.linspace(ω_min, ω_max, 10):
        velocities.append((v, ω))
```

**Шаг 2: Симуляция траекторий**

Для каждой пары `(v, ω)` предсказать траекторию на 1-3 секунды вперёд:

```python
def simulate_trajectory(v, ω, duration=2.0, dt=0.1):
    trajectory = []
    x, y, θ = current_pose
    
    for t in np.arange(0, duration, dt):
        # Дифференциальная кинематика
        x += v * math.cos(θ) * dt
        y += v * math.sin(θ) * dt
        θ += ω * dt
        
        trajectory.append((x, y, θ))
    
    return trajectory
```

**Шаг 3: Оценка траекторий**

Для каждой траектории вычислить оценку:

```python
def evaluate_trajectory(trajectory, global_path, obstacles):
    score = 0.0
    
    # 1. Близость к глобальному пути (хотим идти по плану)
    path_distance = min_distance_to_path(trajectory, global_path)
    score -= α * path_distance
    
    # 2. Близость к цели (хотим приближаться)
    goal_distance = distance(trajectory[-1], goal)
    score -= β * goal_distance
    
    # 3. Скорость (хотим ехать быстрее)
    score += γ * velocity
    
    # 4. Безопасность (не врезаться!)
    min_obstacle_distance = min_distance_to_obstacles(trajectory, obstacles)
    if min_obstacle_distance < safety_margin:
        return -infinity  # Траектория опасная!
    score += δ * min_obstacle_distance
    
    return score
```

**Шаг 4: Выбрать лучшую траекторию**

```python
best_velocity = None
best_score = -infinity

for v, ω in dynamic_window:
    trajectory = simulate_trajectory(v, ω)
    score = evaluate_trajectory(trajectory)
    
    if score > best_score:
        best_score = score
        best_velocity = (v, ω)

# Отправить команду роботу
publish_cmd_vel(best_velocity)
```

**Визуализация DWA:**

```
Вид сверху:

        Глобальный путь
            ║
            ║
       Робот ▼
       ┌─┐
       │◉│ ←─ текущая позиция
       └─┘
      /│|│\
     / │|│ \
    /  │|│  \  ←─ Рассматриваемые траектории
   ───────────
   
   Цвета траекторий:
   🟢 Зелёная = лучшая (выбрана)
   🟡 Жёлтые = допустимые
   🔴 Красные = столкновение с препятствием
```

**Преимущества DWA:**
- ✅ Работает в реальном времени (10-50 Гц)
- ✅ Учитывает динамические препятствия
- ✅ Учитывает кинематику робота
- ✅ Плавные траектории

---

### 4. Карты стоимости: детали реализации (5 мин)

#### 4.1 Слои карты стоимости

Nav2 использует многослойную архитектуру:

```
ИТОГОВАЯ КАРТА = Комбинация слоёв

Слой 1: Static Layer
│ █████████████
│ █···········█  ← Статические препятствия из SLAM карты
│ █······█····█
│ █████████████

Слой 2: Obstacle Layer  
│ ····☺·······  ← Динамические препятствия из лидара
│ ·············     (люди, коробки)

Слой 3: Inflation Layer
│ ··░▒▓█▓▒░··  ← "Раздутые" препятствия
│ ··░▒▒▒▒░··      для безопасности

       ↓
  MAX(слой1, слой2, слой3)
       ↓
   █░▒▓█▓▒░█   ← Финальная costmap
```

#### 4.2 Параметры inflation (раздутия)

```yaml
inflation_layer:
  inflation_radius: 0.55      # Радиус раздутия (метры)
  cost_scaling_factor: 3.0    # Коэффициент спада стоимости
```

**Формула стоимости:**

```python
def compute_cost(distance_to_obstacle, inflation_radius, scaling_factor):
    if distance_to_obstacle < inscribed_radius:
        return 254  # Летальное препятствие
    
    if distance_to_obstacle >= inflation_radius:
        return 0  # Свободное пространство
    
    # Экспоненциальный спад
    factor = (inflation_radius - distance_to_obstacle) / (inflation_radius - inscribed_radius)
    cost = 252 * math.exp(-1.0 * scaling_factor * factor)
    return int(cost)
```

**Влияние `cost_scaling_factor`:**

```
scaling_factor = 1.0         scaling_factor = 5.0
(пологий спад)               (резкий спад)

█ препятствие                █
▓▓▓▓ стоимость              ▓ стоимость быстро падает
▒▒▒▒▒▒                       ▒
░░░░░░░░                     ░░░░░░
········                     ············

Робот держится далеко        Робот может ближе подъезжать
```

---

## Часть 2: Навигационный стек Nav2 (30 минут)

### 5. Архитектура Nav2 (10 мин)

#### 5.1 Компоненты Nav2

**Nav2** — это не один узел, а целая экосистема из ~15 компонентов!

```
┌─────────────────────────────────────────────────────────────┐
│                        NAV2 STACK                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐         ┌────────────────────────────┐   │
│  │  BT Navigator│◄───────►│  Behavior Tree Executor    │   │
│  │  (BT Server) │         │  (XML дерево поведения)    │   │
│  └──────────────┘         └────────────────────────────┘   │
│         │                                                   │
│         ├─────┬──────────┬─────────┬─────────┐             │
│         ▼     ▼          ▼         ▼         ▼             │
│    ┌─────┐ ┌────┐   ┌─────┐  ┌──────┐ ┌──────────┐        │
│    │Planner│Map │   │Controller│Smoother│Recoveries│        │
│    │Server │Server  │Server │Server│  Behaviors│        │
│    └─────┘ └────┘   └─────┘  └──────┘ └──────────┘        │
│         │     │          │         │         │             │
│         ▼     ▼          ▼         ▼         ▼             │
│    Global  Costmaps  Local    Smooth   Spin, Backup,       │
│    Planner  (Static, Planner  Path     Wait, etc.         │
│    (A*)    Obstacle, (DWA)                                 │
│            Inflation)                                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Ключевые серверы:**

1. **Planner Server** — глобальное планирование
   - Вход: стартовая и целевая позиции, карта
   - Выход: глобальный путь (последовательность waypoints)
   - Алгоритмы: A*, Smac Hybrid, Theta*

2. **Controller Server** — локальное следование
   - Вход: глобальный путь, текущая позиция, данные лидара
   - Выход: команды скорости `/cmd_vel`
   - Алгоритмы: DWA, TEB, Regulated Pure Pursuit

3. **Smoother Server** — сглаживание пути
   - Делает глобальный путь более плавным
   - Убирает зигзаги и острые углы
   - Алгоритмы: Simple Smoother, Savitzky-Golay

4. **Behavior Tree Navigator** — управление логикой
   - Координирует работу всех серверов
   - Реагирует на ошибки (recovery behaviors)
   - Управляется XML деревом поведения

5. **Costmap 2D** — карты стоимости
   - Global costmap для глобального планирования
   - Local costmap для локального планирования
   - Обновляются в реальном времени

#### 5.2 Behavior Trees (Деревья поведения)

**Что это?**

Дерево поведения — это структура для управления последовательностью действий робота.

**Основные типы узлов:**

```
1. Sequence (→) — выполнить по очереди
   ├─ Действие 1
   ├─ Действие 2  ← выполнится только если 1 успешно
   └─ Действие 3

2. Fallback (?) — попробовать варианты
   ├─ Вариант 1  ← пробуем сначала
   ├─ Вариант 2  ← если 1 не сработал
   └─ Вариант 3

3. Parallel (∥) — выполнить одновременно
   ├─ Задача 1
   └─ Задача 2
```

**Пример BT для навигации:**

```xml
<root main_tree_to_execute="MainTree">
  <BehaviorTree ID="MainTree">
    <Sequence>
      <!-- 1. Спланировать глобальный путь -->
      <ComputePathToPose goal="{goal}"/>
      
      <!-- 2. Следовать по пути -->
      <FollowPath path="{path}"/>
      
      <!-- Если что-то пошло не так: -->
      <Fallback>
        <!-- Попытка 1: Пересчитать путь -->
        <ComputePathToPose goal="{goal}"/>
        
        <!-- Попытка 2: Recovery behaviors -->
        <Sequence>
          <Spin/>  <!-- Покрутиться -->
          <Wait duration="5.0"/>
          <ComputePathToPose goal="{goal}"/>
        </Sequence>
        
        <!-- Попытка 3: Сдаться -->
        <ReportFailure/>
      </Fallback>
    </Sequence>
  </BehaviorTree>
</root>
```

**Как это работает:**

```
Пользователь:  "Поезжай в точку (5, 3)"
       ↓
BT Navigator запускает дерево
       ↓
[ComputePathToPose] → Planner Server → Путь найден ✓
       ↓
[FollowPath] → Controller Server → Едем по пути...
       ↓
Неожиданное препятствие! FollowPath возвращает FAILURE
       ↓
[Fallback] активируется
       ↓
[ComputePathToPose] → Пересчитываем путь → Успех ✓
       ↓
[FollowPath] → Продолжаем ехать
       ↓
GOAL REACHED! ✓
```

---

### 6. Установка Nav2 (5 мин)

#### 6.1 Установка пакетов

```bash
# В Docker контейнере
sudo apt update
sudo apt install -y ros-humble-nav2-bringup \
                     ros-humble-navigation2 \
                     ros-humble-nav2-msgs \
                     ros-humble-tf2-tools

# Проверка установки
ros2 pkg list | grep nav2
```

Вы должны увидеть список пакетов:
```
nav2_amcl
nav2_behaviors
nav2_bt_navigator
nav2_controller
nav2_costmap_2d
nav2_lifecycle_manager
nav2_map_server
nav2_planner
nav2_recoveries
nav2_smoother
nav2_util
...
```

#### 6.2 Создание пакета для навигации

```bash
cd ~/ros2_ws/src
ros2 pkg create --build-type ament_python my_nav2_config --dependencies nav2_bringup

cd my_nav2_config
mkdir -p config maps launch
```

**Структура пакета:**

```
my_nav2_config/
├── config/
│   ├── nav2_params.yaml       # Параметры навигации
│   └── rviz_nav2.rviz         # Конфигурация RViz
├── maps/
│   ├── my_map.yaml            # Описание карты
│   └── my_map.pgm             # Изображение карты
├── launch/
│   └── navigation.launch.py   # Launch-файл
└── package.xml
```

---

### 7. Практика: Настройка Nav2 для виртуального робота (15 мин)

#### 7.1 Конфигурация параметров Nav2

Создайте `config/nav2_params.yaml`:

```yaml
# Основные параметры Nav2
amcl:
  ros__parameters:
    use_sim_time: True
    # (параметры из занятия 10)

bt_navigator:
  ros__parameters:
    use_sim_time: True
    global_frame: map
    robot_base_frame: base_link
    odom_topic: /odom
    bt_loop_duration: 10
    default_server_timeout: 20
    enable_groot_monitoring: True
    groot_zmq_publisher_port: 1666
    groot_zmq_server_port: 1667
    # путь к XML файлу дерева поведения
    default_nav_to_pose_bt_xml: ""
    # использовать встроенное дерево
    default_nav_through_poses_bt_xml: ""
    
controller_server:
  ros__parameters:
    use_sim_time: True
    controller_frequency: 20.0
    min_x_velocity_threshold: 0.001
    min_y_velocity_threshold: 0.5
    min_theta_velocity_threshold: 0.001
    failure_tolerance: 0.3
    progress_checker_plugin: "progress_checker"
    goal_checker_plugins: ["general_goal_checker"]
    controller_plugins: ["FollowPath"]
    
    # Progress checker - проверка движения
    progress_checker:
      plugin: "nav2_controller::SimpleProgressChecker"
      required_movement_radius: 0.5
      movement_time_allowance: 10.0
    
    # Goal checker - проверка достижения цели
    general_goal_checker:
      stateful: True
      plugin: "nav2_controller::SimpleGoalChecker"
      xy_goal_tolerance: 0.25        # 25 см до цели
      yaw_goal_tolerance: 0.25       # ~14 градусов
    
    # Контроллер DWA
    FollowPath:
      plugin: "dwb_core::DWBLocalPlanner"
      debug_trajectory_details: True
      min_vel_x: 0.0
      min_vel_y: 0.0
      max_vel_x: 0.5                 # 50 см/с макс
      max_vel_y: 0.0                 # дифф. привод
      max_vel_theta: 1.0             # 1 рад/с макс
      min_speed_xy: 0.0
      max_speed_xy: 0.5
      min_speed_theta: 0.0
      # Ускорения
      acc_lim_x: 0.5
      acc_lim_y: 0.0
      acc_lim_theta: 1.0
      decel_lim_x: -0.5
      decel_lim_y: 0.0
      decel_lim_theta: -1.0
      # Параметры DWA
      vx_samples: 20                 # Количество скоростей v
      vy_samples: 0
      vtheta_samples: 40             # Количество угл. скоростей
      sim_time: 1.7                  # Время симуляции (сек)
      linear_granularity: 0.05
      angular_granularity: 0.025
      transform_tolerance: 0.2
      xy_goal_tolerance: 0.25
      trans_stopped_velocity: 0.25
      short_circuit_trajectory_evaluation: True
      stateful: True
      # Критерии оценки траектории
      critics: [
        "RotateToGoal",
        "Oscillation", 
        "BaseObstacle",
        "GoalAlign",
        "PathAlign",
        "PathDist",
        "GoalDist"
      ]
      BaseObstacle.scale: 0.02       # Важность избегания препятствий
      PathAlign.scale: 32.0          # Важность следования пути
      PathAlign.forward_point_distance: 0.1
      GoalAlign.scale: 24.0          # Важность ориентации к цели
      PathDist.scale: 32.0           # Важность близости к пути
      GoalDist.scale: 24.0           # Важность близости к цели
      RotateToGoal.scale: 32.0
      RotateToGoal.slowing_factor: 5.0
      RotateToGoal.lookahead_time: -1.0

planner_server:
  ros__parameters:
    use_sim_time: True
    planner_plugins: ["GridBased"]
    GridBased:
      plugin: "nav2_navfn_planner/NavfnPlanner"
      tolerance: 0.5                 # Допуск до цели
      use_astar: true                # Использовать A*
      allow_unknown: true            # Планировать через неизвестные области

smoother_server:
  ros__parameters:
    use_sim_time: True
    smoother_plugins: ["simple_smoother"]
    simple_smoother:
      plugin: "nav2_smoother::SimpleSmoother"
      tolerance: 1.0e-10
      max_its: 1000
      do_refinement: True

behavior_server:
  ros__parameters:
    use_sim_time: True
    costmap_topic: local_costmap/costmap_raw
    footprint_topic: local_costmap/published_footprint
    cycle_frequency: 10.0
    behavior_plugins: ["spin", "backup", "drive_on_heading", "wait"]
    spin:
      plugin: "nav2_behaviors/Spin"
    backup:
      plugin: "nav2_behaviors/BackUp"
    drive_on_heading:
      plugin: "nav2_behaviors/DriveOnHeading"
    wait:
      plugin: "nav2_behaviors/Wait"
    
    # Параметры recovery поведений
    global_frame: odom
    robot_base_frame: base_link
    transform_tolerance: 0.1
    use_sim_time: true
    simulate_ahead_time: 2.0
    max_rotational_vel: 1.0
    min_rotational_vel: 0.4
    rotational_acc_lim: 3.2

# Глобальная costmap (для планирования пути)
global_costmap:
  global_costmap:
    ros__parameters:
      use_sim_time: True
      robot_base_frame: base_link
      global_frame: map
      update_frequency: 1.0          # Обновление 1 Гц
      publish_frequency: 1.0
      robot_radius: 0.22             # Радиус робота (м)
      resolution: 0.05               # 5 см на пиксель
      track_unknown_space: true
      plugins: ["static_layer", "obstacle_layer", "inflation_layer"]
      
      # Статические препятствия из карты
      static_layer:
        plugin: "nav2_costmap_2d::StaticLayer"
        map_subscribe_transient_local: True
      
      # Динамические препятствия из сенсоров
      obstacle_layer:
        plugin: "nav2_costmap_2d::ObstacleLayer"
        enabled: True
        observation_sources: scan
        scan:
          topic: /scan
          max_obstacle_height: 2.0
          clearing: True
          marking: True
          data_type: "LaserScan"
          raytrace_max_range: 3.0
          raytrace_min_range: 0.0
          obstacle_max_range: 2.5
          obstacle_min_range: 0.0
      
      # Раздутие препятствий
      inflation_layer:
        plugin: "nav2_costmap_2d::InflationLayer"
        cost_scaling_factor: 3.0
        inflation_radius: 0.55       # Радиус раздутия

# Локальная costmap (для локального планирования)
local_costmap:
  local_costmap:
    ros__parameters:
      use_sim_time: True
      global_frame: odom
      robot_base_frame: base_link
      update_frequency: 5.0          # Обновление 5 Гц
      publish_frequency: 2.0
      robot_radius: 0.22
      resolution: 0.05
      width: 3                       # 3 метра окно
      height: 3
      rolling_window: true           # Окно следует за роботом
      plugins: ["voxel_layer", "inflation_layer"]
      
      # Динамические препятствия
      voxel_layer:
        plugin: "nav2_costmap_2d::VoxelLayer"
        enabled: True
        publish_voxel_map: True
        origin_z: 0.0
        z_resolution: 0.05
        z_voxels: 16
        max_obstacle_height: 2.0
        mark_threshold: 0
        observation_sources: scan
        scan:
          topic: /scan
          max_obstacle_height: 2.0
          clearing: True
          marking: True
          data_type: "LaserScan"
          raytrace_max_range: 3.0
          raytrace_min_range: 0.0
          obstacle_max_range: 2.5
          obstacle_min_range: 0.0
      
      # Раздутие
      inflation_layer:
        plugin: "nav2_costmap_2d::InflationLayer"
        cost_scaling_factor: 3.0
        inflation_radius: 0.55

# Менеджер жизненного цикла
lifecycle_manager:
  ros__parameters:
    use_sim_time: True
    autostart: True
    node_names: [
      'controller_server',
      'planner_server',
      'recoveries_server',
      'bt_navigator',
      'waypoint_follower'
    ]
```

#### 7.2 Launch-файл для навигации

Создайте `launch/navigation.launch.py`:

```python
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    # Пути к файлам
    pkg_share = get_package_share_directory('my_nav2_config')
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')
    
    map_yaml_file = os.path.join(pkg_share, 'maps', 'my_map.yaml')
    nav2_params_file = os.path.join(pkg_share, 'config', 'nav2_params.yaml')
    rviz_config_file = os.path.join(pkg_share, 'config', 'rviz_nav2.rviz')
    
    # Аргументы
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    autostart = LaunchConfiguration('autostart', default='true')
    
    declare_use_sim_time_cmd = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation (Gazebo) clock if true'
    )
    
    # Запуск Map Server
    map_server_cmd = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[
            {'use_sim_time': use_sim_time},
            {'yaml_filename': map_yaml_file}
        ]
    )
    
    # Запуск AMCL (локализация)
    amcl_cmd = Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[nav2_params_file]
    )
    
    # Запуск Nav2 (все компоненты)
    nav2_bringup_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'navigation_launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'autostart': autostart,
            'params_file': nav2_params_file
        }.items()
    )
    
    # Запуск RViz
    rviz_cmd = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_file],
        parameters=[{'use_sim_time': use_sim_time}],
        output='screen'
    )
    
    # Lifecycle manager для Map Server и AMCL
    lifecycle_manager_cmd = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_localization',
        output='screen',
        parameters=[
            {'use_sim_time': use_sim_time},
            {'autostart': autostart},
            {'node_names': ['map_server', 'amcl']}
        ]
    )
    
    ld = LaunchDescription()
    
    # Добавляем действия
    ld.add_action(declare_use_sim_time_cmd)
    ld.add_action(map_server_cmd)
    ld.add_action(amcl_cmd)
    ld.add_action(lifecycle_manager_cmd)
    ld.add_action(nav2_bringup_cmd)
    ld.add_action(rviz_cmd)
    
    return ld
```

#### 7.3 Тестирование навигации

**Шаг 1: Подготовка карты**

Используйте карту, построенную на занятии 9 (SLAM):

```bash
# Скопируйте карту в папку maps/
cp ~/ros2_ws/src/my_robot_controller/maps/slam_map.yaml \
   ~/ros2_ws/src/my_nav2_config/maps/my_map.yaml

cp ~/ros2_ws/src/my_robot_controller/maps/slam_map.pgm \
   ~/ros2_ws/src/my_nav2_config/maps/my_map.pgm
```

**Шаг 2: Сборка пакета**

```bash
cd ~/ros2_ws
colcon build --packages-select my_nav2_config
source install/setup.bash
```

**Шаг 3: Запуск симуляции робота**

```bash
# Терминал 1: Симуляция робота с лидаром
ros2 launch my_robot_controller robot_simulation.launch.py
```

**Шаг 4: Запуск Nav2**

```bash
# Терминал 2: Nav2 стек
ros2 launch my_nav2_config navigation.launch.py
```

**Что должно запуститься:**
- ✅ Map Server (загружает карту)
- ✅ AMCL (локализация)
- ✅ Planner Server (глобальное планирование)
- ✅ Controller Server (локальное планирование)
- ✅ BT Navigator (управление поведением)
- ✅ Behavior Server (recovery поведения)
- ✅ Lifecycle Manager (управление узлами)
- ✅ RViz (визуализация)

**Шаг 5: Установка начальной позиции в RViz**

1. В RViz нажмите кнопку **"2D Pose Estimate"** (сверху на панели)
2. Кликните на карте примерно там, где находится робот
3. Потяните мышь, чтобы указать направление
4. Вы должны увидеть зелёное облако частиц AMCL

**Шаг 6: Отправка цели навигации**

1. Нажмите кнопку **"Nav2 Goal"** в RViz
2. Кликните на карте в желаемую точку
3. Потяните, чтобы указать ориентацию

**Что должно произойти:**

```
[Planner Server] Planning path...
[Planner Server] Path found! Length: 5.4 meters, 54 waypoints
[Smoother Server] Smoothing path...
[Controller Server] Following path...
[Controller Server] Current velocity: v=0.35 m/s, ω=0.12 rad/s
...
[BT Navigator] Goal reached!
```

**В RViz вы увидите:**
- 🔵 Синяя линия = глобальный путь (A*)
- 🟢 Зелёная линия = сглаженный путь (smoother)
- 🔴 Красная траектория = локальный план (DWA)
- 🟣 Фиолетовые точки = траектории, которые рассматривает DWA
- 🟡 Жёлтая зона = local costmap
- 🟠 Оранжевая зона = global costmap (inflation)

---

## Часть 3: Отладка и оптимизация (10 минут)

### 8. Диагностика проблем навигации (5 мин)

#### 8.1 Типичные проблемы

**Проблема 1: "Робот не двигается"**

**Симптомы:**
- Глобальный путь построен
- Робот стоит на месте
- В логах: `[Controller] Failed to find valid control`

**Причины и решения:**

```yaml
# 1. Слишком консервативные параметры DWA
controller_server:
  ros__parameters:
    FollowPath:
      max_vel_x: 0.5           # Увеличьте если было меньше
      min_vel_x: -0.1          # Разрешите движение назад
      acc_lim_x: 0.5           # Увеличьте ускорение

# 2. Слишком большое раздутие препятствий
local_costmap:
  local_costmap:
    ros__parameters:
      inflation_layer:
        inflation_radius: 0.35  # Уменьшите (было 0.55)
        cost_scaling_factor: 5.0 # Увеличьте (был 3.0)

# 3. Окно DWA слишком маленькое
controller_server:
  ros__parameters:
    FollowPath:
      vx_samples: 30           # Было 20
      vtheta_samples: 50       # Было 40
      sim_time: 2.0            # Было 1.7
```

**Проблема 2: "Робот крутится на месте"**

**Симптомы:**
- Робот постоянно вращается
- Не двигается вперёд
- В RViz видно, что путь найден

**Решение:**

```yaml
controller_server:
  ros__parameters:
    FollowPath:
      # Уменьшите важность точной ориентации
      GoalAlign.scale: 10.0    # Было 24.0
      RotateToGoal.scale: 10.0 # Было 32.0
      
      # Увеличьте важность движения вперёд
      PathDist.scale: 50.0     # Было 32.0
      GoalDist.scale: 40.0     # Было 24.0
```

**Проблема 3: "Робот врезается в препятствия"**

**Симптомы:**
- Робот подъезжает слишком близко к стенам
- Иногда задевает препятствия

**Решение:**

```yaml
# Увеличьте раздутие
global_costmap:
  global_costmap:
    ros__parameters:
      robot_radius: 0.25       # Было 0.22
      inflation_layer:
        inflation_radius: 0.65  # Было 0.55

local_costmap:
  local_costmap:
    ros__parameters:
      robot_radius: 0.25
      inflation_layer:
        inflation_radius: 0.65

# Увеличьте штраф за близость к препятствиям
controller_server:
  ros__parameters:
    FollowPath:
      BaseObstacle.scale: 0.05 # Было 0.02
```

**Проблема 4: "Путь не находится"**

**Симптомы:**
- `[Planner Server] Failed to create plan`
- Робот не двигается

**Решение:**

```yaml
planner_server:
  ros__parameters:
    GridBased:
      tolerance: 1.0           # Увеличьте (было 0.5)
      allow_unknown: true      # Разрешите неизвестные области
      use_final_approach_orientation: false
```

#### 8.2 Инструменты диагностики

**1. Топики для мониторинга:**

```bash
# Глобальный путь
ros2 topic echo /plan

# Локальная траектория
ros2 topic echo /local_plan

# Команды скорости
ros2 topic echo /cmd_vel

# Статус навигации
ros2 topic echo /behavior_tree_log
```

**2. RViz визуализация:**

Добавьте следующие displays:
- `Map` → `/map` (статическая карта)
- `Map` → `/global_costmap/costmap` (глобальная costmap)
- `Map` → `/local_costmap/costmap` (локальная costmap)
- `Path` → `/plan` (глобальный путь)
- `Path` → `/local_plan` (локальный план)
- `Path` → `/received_global_plan` (путь от планировщика)
- `MarkerArray` → `/local_costmap/voxel_marked_cloud` (вокселы)

**3. Логи для отладки:**

```bash
# Логи Planner Server
ros2 topic echo /planner_server/transition_event

# Логи Controller Server
ros2 topic echo /controller_server/transition_event

# Подробные логи (в другом терминале при запуске)
ros2 launch my_nav2_config navigation.launch.py \
  log_level:=debug
```

---

### 9. Оптимизация параметров (5 мин)

#### 9.1 Настройка для разных сценариев

**Сценарий 1: Узкие коридоры**

```yaml
# Уменьшаем раздутие
inflation_radius: 0.35
cost_scaling_factor: 10.0  # Резкий спад

# Более аккуратное движение
controller_server:
  ros__parameters:
    FollowPath:
      max_vel_x: 0.3         # Медленнее
      PathAlign.scale: 50.0  # Строго по пути
```

**Сценарий 2: Открытое пространство**

```yaml
# Можем ехать быстрее
controller_server:
  ros__parameters:
    FollowPath:
      max_vel_x: 0.7         # Быстрее
      max_vel_theta: 1.5
      sim_time: 2.5          # Дальше смотрим
```

**Сценарий 3: Динамические препятствия (люди)**

```yaml
# Частое обновление локальной costmap
local_costmap:
  local_costmap:
    ros__parameters:
      update_frequency: 10.0  # Было 5.0
      
      voxel_layer:
        obstacle_max_range: 3.0 # Дальше видим

# Быстрое реагирование
controller_server:
  ros__parameters:
    controller_frequency: 30.0 # Было 20.0
```

#### 9.2 Эксперименты с параметрами

**Создайте несколько конфигураций:**

```bash
config/
├── nav2_params_default.yaml     # Базовая конфигурация
├── nav2_params_narrow.yaml      # Узкие коридоры
├── nav2_params_fast.yaml        # Быстрое движение
└── nav2_params_crowded.yaml     # Людное место
```

**Тестируйте с разными файлами:**

```bash
ros2 launch my_nav2_config navigation.launch.py \
  params_file:=config/nav2_params_fast.yaml
```

---

## Домашнее задание

### Задание 1: Базовая навигация (обязательно)

**Требования:**
1. Настройте Nav2 для вашего виртуального робота
2. Загрузите карту, построенную на занятии 9
3. Протестируйте навигацию к 5 разным целям
4. Запишите rosbag с траекториями:

```bash
ros2 bag record -o navigation_test \
  /plan /local_plan /cmd_vel /odom /scan /map
```

5. Создайте отчёт с:
   - Скриншотами траекторий в RViz
   - Логами (успех/неудача для каждой цели)
   - Временем достижения каждой цели

### Задание 2: Оптимизация параметров (обязательно)

**Эксперимент с параметрами DWA:**

Создайте таблицу результатов для разных значений:

| Параметр | Значение 1 | Значение 2 | Значение 3 | Лучший |
|----------|------------|------------|------------|--------|
| max_vel_x | 0.3 | 0.5 | 0.7 | ? |
| vx_samples | 10 | 20 | 30 | ? |
| sim_time | 1.0 | 1.7 | 2.5 | ? |
| PathAlign.scale | 16.0 | 32.0 | 64.0 | ? |

**Критерии оценки:**
- Время достижения цели
- Плавность траектории
- Безопасность (минимальное расстояние до препятствий)

### Задание 3: Создание собственного Behavior Tree (обязательно)

Создайте XML файл `my_navigation_bt.xml`:

**Требования:**
1. Навигация к цели с попытками recovery
2. Если застрял — покрутиться
3. Если не помогло — попятиться назад
4. Если всё равно застрял — запросить помощь (publish в топик `/help`)

**Пример структуры:**

```xml
<root main_tree_to_execute="MyNavigationTree">
  <BehaviorTree ID="MyNavigationTree">
    <Sequence>
      <!-- TODO: ваш код -->
    </Sequence>
  </BehaviorTree>
</root>
```

### Задание 4: Навигация по waypoints (обязательно)

Создайте узел `waypoint_navigator.py`:

**Функциональность:**
- Читает список waypoints из YAML файла
- Последовательно навигирует к каждой точке
- Ждёт 5 секунд в каждой точке
- Логирует прогресс
- В конце возвращается к старту

**Файл waypoints.yaml:**

```yaml
waypoints:
  - {x: 2.0, y: 1.0, theta: 0.0}
  - {x: 4.0, y: 3.0, theta: 1.57}
  - {x: 2.0, y: 5.0, theta: 3.14}
  - {x: 0.0, y: 3.0, theta: -1.57}
  - {x: 0.0, y: 0.0, theta: 0.0}  # Старт
```

### Задание 5: Тестирование на разных картах (дополнительно)

**Создайте 3 тестовые карты:**

1. **simple_maze.pgm** — простой лабиринт
2. **narrow_corridor.pgm** — узкий коридор
3. **open_space_with_obstacles.pgm** — открытое пространство с препятствиями

**Протестируйте:**
- Какие параметры лучше для каждой карты?
- Создайте оптимальные конфигурации

### Задание 6: Динамические препятствия (дополнительно, сложное)

Создайте узел `moving_obstacle.py`:

**Функциональность:**
- Симулирует движущееся препятствие (человека)
- Публикует PointCloud2 в топик `/obstacles`
- Движется по случайной траектории

**Требования:**
- Nav2 должен объезжать движущееся препятствие
- Запишите видео с RViz
- Проанализируйте поведение робота

### Задание 7: Документация (обязательно)

Создайте `NAVIGATION_GUIDE.md`:

```markdown
# Руководство по навигации робота

## Архитектура Nav2
[Схема компонентов]

## Конфигурация
[Описание важных параметров]

## Тестирование
[Процедура тестирования]

## Результаты экспериментов
[Таблицы, графики]

## Проблемы и решения
[Troubleshooting]
```

### Задание 8: Git (обязательно)

```bash
git checkout -b lesson-12-nav2
git add .
git commit -m "Add Nav2 navigation: params, launch files, experiments"
git push origin lesson-12-nav2
```

### Задание 9: Подготовка к следующему занятию

**Изучить:**
- Основы компьютерного зрения
- ROS 2 пакеты для работы с камерами
- OpenCV для обработки изображений
- PTZ камеры и их управление

**Вопросы для размышления:**
- Как интегрировать зрение с навигацией?
- Что такое калибровка камеры?
- Как детектировать объекты в изображении?

---

## Справочные материалы

### Полезные команды

```bash
# Проверить статус Nav2
ros2 lifecycle get /controller_server
ros2 lifecycle get /planner_server

# Отправить цель программно
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  "{pose: {header: {frame_id: 'map'}, \
           pose: {position: {x: 2.0, y: 1.0, z: 0.0}, \
                  orientation: {w: 1.0}}}}"

# Отменить навигацию
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose --cancel

# Мониторинг BT
ros2 topic echo /behavior_tree_log
```

### Типы сообщений

```bash
# Глобальный путь
ros2 interface show nav_msgs/msg/Path

# Локальная траектория
ros2 interface show nav_msgs/msg/Path

# Команды скорости
ros2 interface show geometry_msgs/msg/Twist

# Цель навигации (action)
ros2 interface show nav2_msgs/action/NavigateToPose
```

### Математика планирования

**Формула стоимости A*:**
```python
f(n) = g(n) + h(n)
g(n) = стоимость пути от старта до n
h(n) = эвристика (например, Евклидово расстояние до цели)
```

**DWA оценка траектории:**
```python
score = α × heading(v, ω) +         # Направление к цели
        β × velocity(v) +            # Скорость
        γ × distance_to_obstacles +  # Безопасность
        δ × path_distance            # Близость к глобальному пути
```

**Inflation стоимости:**
```python
cost(d) = 252 × exp(-k × (d - r_inscribed) / (r_inflation - r_inscribed))
где d — расстояние до препятствия
    k — cost_scaling_factor
```

---

## Заметки для преподавателя

### Подготовка к занятию

**Необходимо проверить:**
- Nav2 установлен во всех контейнерах
- Карты из занятия 9 сохранены
- RViz конфигурация для Nav2 готова
- Примеры YAML файлов подготовлены

**Типичные проблемы студентов:**

1. **"Nav2 не запускается"**
   - Проверить, установлены ли все пакеты
   - Проверить путь к файлу параметров
   - Посмотреть логи lifecycle_manager

2. **"Робот не реагирует на цели"**
   - Проверить, установлена ли начальная позиция (2D Pose Estimate)
   - Проверить, правильно ли настроен AMCL
   - Посмотреть топик `/cmd_vel` — публикуются ли команды

3. **"RViz не показывает costmaps"**
   - Проверить Fixed Frame (должен быть map или odom)
   - Добавить Map displays для costmap топиков
   - Проверить, публикуются ли costmaps (ros2 topic list)

### Критерии успеха

**Минимум (100%):**
- Запустили Nav2 без ошибок
- Робот доезжает до цели в простых ситуациях
- Понимают разницу между глобальным и локальным планированием

**Целевой (80%):**
- Настроили параметры для своего робота
- Протестировали на нескольких картах
- Создали собственный Behavior Tree
- Waypoint navigation работает

**Продвинутый (20%):**
- Оптимизировали параметры для разных сценариев
- Реализовали обход динамических препятствий
- Глубокое понимание алгоритмов A* и DWA

---

## Связь с реальным миром

**Где используется автономная навигация:**

1. **Складские роботы:**
   - Amazon Robotics (Kiva robots)
   - Яндекс Робот Dilectus
   - Автоматизация логистики

2. **Сервисные роботы:**
   - Роботы-официанты в ресторанах
   - Роботы-уборщики в торговых центрах
   - Медицинские роботы в больницах

3. **Доставка:**
   - Яндекс.Ровер (доставка еды)
   - Starship Technologies
   - Роботы-курьеры в кампусах

4. **Беспилотный транспорт:**
   - Waymo, Cruise
   - Яндекс.Такси беспилотники
   - Автоматические шаттлы

**Ключевые особенности промышленных систем:**
- Высокая надёжность (99.9%+ uptime)
- Работа в людных местах
- Интеграция с системами управления зданием
- Зарядка и обслуживание
- Fleet management (управление флотом роботов)

---

## Мотивационные моменты

**В начале:**
> «Сегодня робот становится по-настоящему автономным! Больше не нужно управлять джойстиком — скажи роботу, куда ехать, и он сам найдёт путь!»

**В середине (при первой успешной навигации):**
> «Видите? Робот сам объехал препятствие и пересчитал путь! Именно так работают роботы-курьеры Яндекса!»

**В конце:**
> «Теперь у нас есть мозг (ROS 2), глаза (лидар), память (карта SLAM), понимание где мы (AMCL), и умение планировать (Nav2). На следующем занятии добавим ещё и зрение с камеры!»

---

## Дополнительные ресурсы

**Официальная документация:**
- [Nav2 Documentation](https://navigation.ros.org/)
- [Nav2 Configuration Guide](https://navigation.ros.org/configuration/index.html)
- [Nav2 Tuning Guide](https://navigation.ros.org/tuning/index.html)

**Видео туториалы:**
- [Nav2 First-Time Robot Setup Guide](https://youtu.be/QB7lOKp3ZDQ)
- [Nav2 Overview (ROSCon 2019)](https://vimeo.com/378682692)

**Статьи:**
- [A* Pathfinding Tutorial](https://www.redblobgames.com/pathfinding/a-star/introduction.html)
- [Dynamic Window Approach Paper](https://ieeexplore.ieee.org/document/580977)

**Behavior Trees:**
- [Introduction to Behavior Trees](https://www.behaviortree.dev/)
- [BehaviorTree.CPP](https://github.com/BehaviorTree/BehaviorTree.CPP)

**Инструменты визуализации:**
- [Groot — BT визуализатор](https://github.com/BehaviorTree/Groot)
- [Foxglove Studio](https://foxglove.dev/)

---