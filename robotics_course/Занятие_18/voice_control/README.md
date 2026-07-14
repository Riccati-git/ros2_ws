# Voice Control для ROS 2

Система голосового управления роботом с использованием Yandex SpeechKit API v3.

## Описание

Этот пакет реализует полный цикл голосового управления роботом:
- **ASR (Automatic Speech Recognition)** - распознавание речи в реальном времени
- **NLP** - парсинг команд на естественном языке
- **TTS (Text-to-Speech)** - синтез речи для ответов робота
- **Mission Controller** - управление миссиями робота

## Архитектура

```
Пользователь
    │
    ├──> [Микрофон] ──┐
    │                 │
    └<── [Динамик] <──┘
                      │
                ┌─────┴─────┐
                │           │
           ┌────▼────┐ ┌────▼────┐
           │ ASR     │ │ TTS     │
           │ Node    │ │ Node    │
           └────┬────┘ └────▲────┘
                │           │
     /recognized_text  /text_to_speak
                │           │
           ┌────▼───────────┴────┐
           │ Command Processor   │
           │  (NLP парсинг)      │
           └────┬────────────────┘
                │
         /robot/command (JSON)
                │
           ┌────▼────────────────┐
           │ Mission Controller  │
           │  (State Machine)    │
           └─────────────────────┘
```

## Требования

### Системные зависимости

```bash
# PyAudio
sudo apt-get install portaudio19-dev python3-pyaudio

# gRPC и protobuf
pip install --break-system-packages grpcio grpcio-tools
```

### Yandex Cloud Setup

1. Зарегистрируйтесь в [Yandex Cloud](https://cloud.yandex.ru)
2. Создайте Folder и запомните его ID
3. Получите IAM токен одним из способов:

**Вариант А: Через Yandex CLI (yc)**
```bash
# Установка CLI
curl -sSL https://storage.yandexcloud.net/yandexcloud-yc/install.sh | bash

# Инициализация
yc init

# Получение IAM токена
yc iam create-token
```

**Вариант Б: Через OAuth токен**
```bash
# Получите OAuth токен здесь: https://oauth.yandex.ru/authorize?response_type=token&client_id=1a6990aa636648e9b2ef855fa7bec2fb

# Обмен на IAM токен
curl -d "{\"yandexPassportOauthToken\":\"<OAuth-токен>\"}" \
  "https://iam.api.cloud.yandex.net/iam/v1/tokens"
```

4. Установите переменные окружения:
```bash
export IAM_TOKEN="<ваш-iam-токен>"
export FOLDER_ID="<ваш-folder-id>"
```

### Генерация Python кода из proto файлов

Для работы нужны protobuf файлы Yandex SpeechKit API v3:

```bash
# Клонируйте репозиторий с proto файлами
git clone https://github.com/yandex-cloud/cloudapi.git

# Генерация Python кода
cd cloudapi
python3 -m grpc_tools.protoc -I . \
  --python_out=. \
  --grpc_python_out=. \
  yandex/cloud/ai/stt/v3/*.proto \
  yandex/cloud/ai/tts/v3/*.proto

# Скопируйте сгенерированные файлы в Python path
# или добавьте путь к cloudapi в PYTHONPATH
export PYTHONPATH=$PYTHONPATH:$(pwd)
```

## Установка

```bash
# Перейдите в рабочее пространство ROS 2
cd ~/ros2_ws/src

# Скопируйте пакет
cp -r /path/to/voice_control .

# Сборка
cd ~/ros2_ws
colcon build --packages-select voice_control

# Source
source install/setup.bash
```

## Использование

### Базовый запуск (только ASR + TTS)

```bash
# Установите переменные окружения
export IAM_TOKEN="<ваш-iam-токен>"
export FOLDER_ID="<ваш-folder-id>"

# Запуск
ros2 launch voice_control voice.launch.py
```

### Полная система (ASR + TTS + Command Processing + Mission Control)

```bash
ros2 launch voice_control full_system.launch.py
```

### Тестирование компонентов

**Тест ASR:**
```bash
# Terminal 1: Запуск ASR
ros2 run voice_control asr_node --ros-args \
  -p iam_token:="${IAM_TOKEN}" \
  -p folder_id:="${FOLDER_ID}"

# Terminal 2: Просмотр распознанного текста
ros2 topic echo /voice/recognized_text

# Говорите в микрофон
```

**Тест TTS:**
```bash
# Terminal 1: Запуск TTS
ros2 run voice_control tts_node --ros-args \
  -p iam_token:="${IAM_TOKEN}" \
  -p folder_id:="${FOLDER_ID}"

# Terminal 2: Отправка текста для озвучивания
ros2 topic pub --once /voice/text_to_speak std_msgs/msg/String \
  "data: 'Привет, я робот!'"
```

## Поддерживаемые команды

### Поиск объектов
- "Найди красный куб"
- "Покажи где синяя чашка"
- "Где находится зелёный стол?"

### Навигация
- "Подъедь к столу"
- "Поезжай на кухню"
- "Иди к дивану"

### Следование
- "Следуй за человеком"
- "Иди за мной"

### Управление
- "Стоп" / "Останов" / "Хватит"
- "Домой" / "Назад" / "Вернись"

## Параметры узлов

### ASR Node
- `iam_token` (string) - IAM токен Yandex Cloud
- `folder_id` (string) - ID папки в Yandex Cloud
- `language` (string, default: 'ru-RU') - Язык распознавания
- `sample_rate` (int, default: 8000) - Частота дискретизации

### TTS Node
- `iam_token` (string) - IAM токен Yandex Cloud
- `folder_id` (string) - ID папки в Yandex Cloud
- `voice` (string, default: 'alena') - Голос для синтеза (alena, filipp, ermil, jane)
- `speed` (float, default: 1.0) - Скорость речи

## Топики

### Публикуемые
- `/voice/recognized_text` (std_msgs/String) - Распознанный текст
- `/robot/command` (std_msgs/String) - Структурированные команды (JSON)
- `/vision/target_object` (std_msgs/String) - Целевой объект для поиска

### Подписки
- `/voice/text_to_speak` (std_msgs/String) - Текст для озвучивания

## Расширение системы

### Добавление новых команд

Отредактируйте `command_parser.py`:

```python
self.action_keywords = {
    CommandAction.YOUR_NEW_ACTION: ['ключевое', 'слово', 'фразы'],
    ...
}
```

### Добавление новых объектов

```python
self.objects = {
    'новый_объект': 'new_object',
    ...
}
```

## Troubleshooting

### Ошибка: "You have to specify folder ID for user account"
Убедитесь, что передали `folder_id` параметр или установили переменную `FOLDER_ID`.

### Ошибка: Микрофон не найден
```bash
# Проверка доступных устройств
arecord -l

# Тест записи
arecord -d 5 test.wav
aplay test.wav
```

### Ошибка: ModuleNotFoundError: No module named 'yandex'
Убедитесь, что сгенерировали proto файлы и добавили путь в PYTHONPATH:
```bash
export PYTHONPATH=$PYTHONPATH:/path/to/cloudapi
```

### Низкое качество распознавания
- Проверьте уровень входного сигнала: `alsamixer`
- Увеличьте громкость захвата: `amixer set 'Capture' 80%`
- Говорите четко и близко к микрофону
- Уменьшите фоновый шум

## Лицензия

MIT

## Автор

Создано для курса "Робототехника с ROS 2" в Яндекс.Лицее, Занятие 18.
