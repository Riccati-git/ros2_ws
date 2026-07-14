# Занятие 18: Распознавание и синтез речи

## Цели занятия

### Обучающие:
- Понять принципы работы систем распознавания речи (ASR)
- Освоить интеграцию Yandex SpeechKit API в ROS 2
- Научиться обрабатывать голосовые команды на естественном языке
- Реализовать синтез речи для обратной связи робота

### Развивающие:
- Сформировать понимание NLP для робототехнических команд
- Развить навыки работы с облачными API
- Освоить обработку аудиопотоков в реальном времени

### Воспитательные:
- Показать важность естественного интерфейса человек-робот
- Продемонстрировать применение AI в реальных системах
- Сформировать понимание ограничений и возможностей голосового управления

---

## Введение: От кнопок к голосу

**Прогресс курса:**

```
┌─────────────────────────────────────────────────────────────┐
│                    ГДЕ МЫ СЕЙЧАС                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ✅ Модуль 1: Основы ROS 2                                  │
│  ✅ Модуль 2: Навигация                                     │
│  ✅ Модуль 3: Компьютерное зрение                          │
│     - Детекция объектов (YOLO)                             │
│     - Локализация объектов в пространстве                  │
│     - Интеграция CV + навигация                            │
│                                                             │
│  🔵 Модуль 4: Речевое управление ← НАЧИНАЕМ СЕГОДНЯ        │
│     ┌─────────────────────────────────────────┐            │
│     │  Занятие 18: ASR и TTS                  │ ← СЕГОДНЯ  │
│     │  Занятие 19: Полная интеграция          │            │
│     │  Занятие 20: Финальная демонстрация     │            │
│     └─────────────────────────────────────────┘            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Эволюция управления роботом:**

До сегодняшнего дня мы управляли роботом через:
1. **Занятия 1-6:** Код и команды в терминале
2. **Занятия 7-12:** Навигационные цели через Foxglove
3. **Занятия 13-17:** Детекция объектов и автоматическая навигация

Но ЛУЧШИЙ интерфейс — это ГОЛОС:

```
┌─────────────────────────────────────────────────────────────┐
│               ЭВОЛЮЦИЯ ИНТЕРФЕЙСА                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  2024: Терминал                                             │
│  ┌────────────────────┐                                     │
│  │ $ ros2 topic pub   │  ← Сложно                          │
│  │   /cmd_vel ...     │                                     │
│  └────────────────────┘                                     │
│                                                             │
│  2024: GUI                                                  │
│  ┌────────────────────┐                                     │
│  │  [→] [↑] [←]      │  ← Удобнее                         │
│  │  [Start] [Stop]    │                                     │
│  └────────────────────┘                                     │
│                                                             │
│  2025: Голос ← МЫ ЗДЕСЬ                                     │
│  ┌────────────────────┐                                     │
│  │ "Найди красную     │  ← ЕСТЕСТВЕННО!                    │
│  │  чашку на кухне"   │                                     │
│  └────────────────────┘                                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Почему голосовое управление важно:**

1. **Естественность:** Говорить проще, чем печатать
2. **Hands-free:** Можно управлять, держа предметы
3. **Доступность:** Подходит для людей с ограничениями
4. **Интуитивность:** Не нужно учить команды

**Что мы создадим сегодня:**

```
Пользователь: "Робот, найди синий куб и подъехай к нему"
              ↓
         [Микрофон]
              ↓
         [SpeechKit] ← Распознавание речи
              ↓
    "робот найди синий куб и подъехай к нему"
              ↓
         [NLP Parser] ← Извлечение команды
              ↓
    {action: "find_and_approach", object: "куб", color: "синий"}
              ↓
         [Робот выполняет]
              ↓
    "Синий куб найден, подъезжаю"
              ↓
         [TTS Synthesis] ← Синтез речи
              ↓
         [Динамик]
              ↓
    Пользователь слышит ответ
```

---

## Структура занятия (90 минут)

| Время | Этап | Описание |
|-------|------|----------|
| 0-5 мин | Введение | Зачем роботу голосовое управление |
| 5-20 мин | Теория 1 | Основы ASR и TTS |
| 20-40 мин | Практика 1 | Интеграция SpeechKit в ROS 2 |
| 40-55 мин | Теория 2 | NLP для робототехнических команд |
| 55-75 мин | Практика 2 | Парсинг команд и интеграция |
| 75-85 мин | Демонстрация | Полный цикл голосового управления |
| 85-90 мин | Итоги | Домашнее задание и вопросы |

---

## Часть 1: Основы распознавания и синтеза речи (15 минут)

### 1.1 Что такое ASR и TTS?

**ASR (Automatic Speech Recognition):**

Преобразование звука в текст.

```
Звуковая волна → Текст
[~~~~~~]     →  "привет робот"
```

**Компоненты ASR:**

```
┌──────────────────────────────────────────────────────────┐
│                   ASR PIPELINE                           │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  Микрофон                                                │
│     ↓                                                    │
│  Оцифровка (ADC)                                         │
│     ↓                                                    │
│  Предобработка (noise reduction, normalization)          │
│     ↓                                                    │
│  Feature Extraction (MFCC, mel-spectrogram)              │
│     ↓                                                    │
│  Акустическая модель (Deep Learning)                     │
│     ↓                                                    │
│  Языковая модель (NLP)                                   │
│     ↓                                                    │
│  Декодирование                                           │
│     ↓                                                    │
│  Текст: "привет робот"                                   │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

**TTS (Text-to-Speech):**

Преобразование текста в речь.

```
Текст → Звуковая волна
"привет"  →  [~~~~~~]
```

**Компоненты TTS:**

```
┌──────────────────────────────────────────────────────────┐
│                   TTS PIPELINE                           │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  Текст: "синий куб найден"                               │
│     ↓                                                    │
│  Text Analysis (токенизация, ударения)                   │
│     ↓                                                    │
│  Фонетическое представление                              │
│     ↓                                                    │
│  Просодическая модель (интонация, ритм)                  │
│     ↓                                                    │
│  Акустическая модель (mel-spectrogram)                   │
│     ↓                                                    │
│  Vocoder (WaveGlow, HiFi-GAN)                            │
│     ↓                                                    │
│  Аудиопоток                                              │
│     ↓                                                    │
│  Динамик                                                 │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

### 1.2 Облачные vs локальные решения

**Облачные (SpeechKit, Google Speech, AWS Transcribe):**

✅ Высокая точность (обучены на огромных данных)  
✅ Поддержка многих языков  
✅ Постоянное улучшение  
❌ Требуют интернет  
❌ Задержка из-за сети  
❌ Стоимость API вызовов  

**Локальные (Vosk, Whisper, PocketSphinx):**

✅ Работают оффлайн  
✅ Низкая латентность  
✅ Бесплатны  
❌ Ниже точность  
❌ Требуют ресурсов RPi  
❌ Ограниченный функционал  

**Наш выбор: Yandex SpeechKit**

Почему именно SpeechKit:
- Отличное качество распознавания русского языка
- Поддержка streaming распознавания
- Естественный синтез речи
- Интеграция с Yandex Cloud
- Бесплатный tier для разработки

### 1.3 Форматы аудио и потоки

**Основные параметры аудио:**

```python
# Параметры записи
SAMPLE_RATE = 16000  # Гц (частота дискретизации)
CHANNELS = 1         # Моно
FORMAT = 'LINEAR16'  # 16-бит PCM
CHUNK_SIZE = 1024    # Размер буфера
```

**Почему 16 кГц?**
- Достаточно для речи (человеческий голос 80-8000 Гц)
- Баланс между качеством и размером данных
- Стандарт для ASR систем

**Streaming vs Batch:**

```
Batch (целиком):
[Запись 5 секунд] → [Отправка] → [Результат]
Долго ждать первого ответа

Streaming (потоком):
[Кусок 100мс] → [Результат частичный]
[Кусок 100мс] → [Результат уточнённый]
[Кусок 100мс] → [Результат финальный]
Быстрый отклик
```

Мы будем использовать **streaming** для интерактивности!

---

## Часть 2: Интеграция SpeechKit в ROS 2 (20 минут)

### 2.1 Настройка Yandex Cloud

**Шаг 1: Получение API ключа**

```bash
# 1. Зарегистрируйтесь в Yandex Cloud
# https://cloud.yandex.ru

# 2. Создайте сервисный аккаунт
yc iam service-account create --name robot-voice

# 3. Назначьте роли
yc resource-manager folder add-access-binding <folder-id> \
  --role ai.speechkit-stt.user \
  --service-account-name robot-voice

yc resource-manager folder add-access-binding <folder-id> \
  --role ai.speechkit-tts.user \
  --service-account-name robot-voice

# 4. Создайте API ключ
yc iam api-key create --service-account-name robot-voice
```

**Шаг 2: Сохранение ключа**

```bash
# Создайте файл с ключом
cat > ~/.yandex/api_key.txt << EOF
ваш-api-ключ-здесь
EOF

chmod 600 ~/.yandex/api_key.txt
```

**Шаг 3: Установка SDK**

```bash
pip install --break-system-packages grpcio grpcio-tools
pip install --break-system-packages yandex-cloud-speechkit
```

### 2.2 Создание ROS 2 узла для ASR

**Структура пакета:**

```bash
cd ~/ros2_ws/src
ros2 pkg create voice_control \
  --build-type ament_python \
  --dependencies rclpy std_msgs geometry_msgs

cd voice_control
mkdir voice_control/audio
```

**Файл `voice_control/asr_node.py`:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import pyaudio
import queue
import threading
from yandexcloud import SDK
from yandex.cloud.ai.stt.v2 import stt_service_pb2_grpc, stt_service_pb2

class ASRNode(Node):
    def __init__(self):
        super().__init__('asr_node')
        
        # Параметры
        self.declare_parameter('api_key_file', '~/.yandex/api_key.txt')
        self.declare_parameter('language', 'ru-RU')
        self.declare_parameter('sample_rate', 16000)
        
        # Загрузка API ключа
        api_key_file = self.get_parameter('api_key_file').value
        with open(api_key_file, 'r') as f:
            self.api_key = f.read().strip()
        
        # Publisher для распознанного текста
        self.text_pub = self.create_publisher(
            String,
            'voice/recognized_text',
            10
        )
        
        # Параметры аудио
        self.CHUNK = 1024
        self.FORMAT = pyaudio.paInt16
        self.CHANNELS = 1
        self.RATE = self.get_parameter('sample_rate').value
        
        # Очередь для аудио чанков
        self.audio_queue = queue.Queue()
        
        # Инициализация PyAudio
        self.audio = pyaudio.PyAudio()
        
        # Запуск потоков
        self.recording = True
        self.record_thread = threading.Thread(target=self.record_audio)
        self.recognize_thread = threading.Thread(target=self.recognize_stream)
        
        self.record_thread.start()
        self.recognize_thread.start()
        
        self.get_logger().info('ASR Node started')
    
    def record_audio(self):
        """Запись аудио с микрофона"""
        stream = self.audio.open(
            format=self.FORMAT,
            channels=self.CHANNELS,
            rate=self.RATE,
            input=True,
            frames_per_buffer=self.CHUNK
        )
        
        self.get_logger().info('Recording started...')
        
        while self.recording:
            try:
                data = stream.read(self.CHUNK, exception_on_overflow=False)
                self.audio_queue.put(data)
            except Exception as e:
                self.get_logger().error(f'Recording error: {e}')
        
        stream.stop_stream()
        stream.close()
    
    def audio_generator(self):
        """Генератор аудио чанков для streaming"""
        while self.recording:
            try:
                chunk = self.audio_queue.get(timeout=1.0)
                yield stt_service_pb2.StreamingRecognitionRequest(
                    audio_content=chunk
                )
            except queue.Empty:
                continue
    
    def recognize_stream(self):
        """Streaming распознавание через SpeechKit"""
        
        # Создание SDK клиента
        sdk = SDK(iam_token=self.api_key)
        
        # Подключение к сервису
        channel = sdk.client(stt_service_pb2_grpc.SttServiceStub)
        
        # Конфигурация распознавания
        config = stt_service_pb2.RecognitionConfig(
            specification=stt_service_pb2.RecognitionSpec(
                language_code=self.get_parameter('language').value,
                model='general',
                audio_encoding='LINEAR16_PCM',
                sample_rate_hertz=self.RATE,
                partial_results=True  # Промежуточные результаты
            )
        )
        
        # Первый запрос с конфигурацией
        streaming_config = stt_service_pb2.StreamingRecognitionRequest(
            config=config
        )
        
        def request_generator():
            yield streaming_config
            for audio_request in self.audio_generator():
                yield audio_request
        
        # Streaming распознавание
        try:
            responses = channel.StreamingRecognize(request_generator())
            
            for response in responses:
                if not response.chunks:
                    continue
                
                for chunk in response.chunks:
                    if chunk.final:
                        # Финальный результат
                        text = chunk.alternatives[0].text
                        if text:
                            self.get_logger().info(f'Recognized: {text}')
                            
                            # Публикация
                            msg = String()
                            msg.data = text
                            self.text_pub.publish(msg)
                    else:
                        # Частичный результат (можно игнорировать)
                        text = chunk.alternatives[0].text
                        self.get_logger().debug(f'Partial: {text}')
        
        except Exception as e:
            self.get_logger().error(f'Recognition error: {e}')
    
    def destroy_node(self):
        """Корректное завершение"""
        self.recording = False
        self.record_thread.join()
        self.recognize_thread.join()
        self.audio.terminate()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = ASRNode()
    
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

**Пояснения к коду:**

1. **Многопоточность:**
   - Поток 1: Запись с микрофона
   - Поток 2: Отправка в SpeechKit
   - Главный поток: ROS 2 callbacks

2. **Очередь audio_queue:**
   - Буферизация между записью и отправкой
   - Предотвращает потерю данных

3. **Streaming API:**
   - Непрерывная отправка чанков
   - Получение промежуточных и финальных результатов

4. **Обработка ошибок:**
   - Try-catch на запись
   - Try-catch на распознавание
   - Корректное завершение потоков

### 2.3 Создание узла для TTS

**Файл `voice_control/tts_node.py`:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import pyaudio
import wave
import io
from yandexcloud import SDK
from yandex.cloud.ai.tts.v3 import tts_service_pb2_grpc, tts_pb2

class TTSNode(Node):
    def __init__(self):
        super().__init__('tts_node')
        
        # Параметры
        self.declare_parameter('api_key_file', '~/.yandex/api_key.txt')
        self.declare_parameter('voice', 'alena')  # filipp, ermil, jane, madiru, omazh, zahar, dasha, julia
        self.declare_parameter('emotion', 'neutral')  # good, neutral, evil
        self.declare_parameter('speed', 1.0)
        
        # Загрузка API ключа
        api_key_file = self.get_parameter('api_key_file').value
        with open(api_key_file, 'r') as f:
            self.api_key = f.read().strip()
        
        # Subscriber на текст для озвучивания
        self.text_sub = self.create_subscription(
            String,
            'voice/text_to_speak',
            self.speak_callback,
            10
        )
        
        # PyAudio для воспроизведения
        self.audio = pyaudio.PyAudio()
        
        # SDK клиент
        self.sdk = SDK(iam_token=self.api_key)
        self.tts_client = self.sdk.client(tts_service_pb2_grpc.SynthesizerStub)
        
        self.get_logger().info('TTS Node started')
    
    def speak_callback(self, msg):
        """Синтез и воспроизведение речи"""
        text = msg.data
        
        if not text:
            return
        
        self.get_logger().info(f'Speaking: {text}')
        
        try:
            # Синтез речи
            audio_data = self.synthesize_speech(text)
            
            # Воспроизведение
            self.play_audio(audio_data)
            
        except Exception as e:
            self.get_logger().error(f'TTS error: {e}')
    
    def synthesize_speech(self, text):
        """Синтез речи через SpeechKit"""
        
        # Параметры синтеза
        request = tts_pb2.UtteranceSynthesisRequest(
            text=text,
            output_audio_spec=tts_pb2.AudioFormatOptions(
                container_audio=tts_pb2.ContainerAudio(
                    container_audio_type=tts_pb2.ContainerAudio.WAV
                )
            ),
            hints=[
                tts_pb2.Hints(
                    voice=self.get_parameter('voice').value,
                    role='default'
                )
            ],
            loudness_normalization_type=tts_pb2.UtteranceSynthesisRequest.LUFS
        )
        
        # Получение аудио потока
        response_stream = self.tts_client.UtteranceSynthesis(request)
        
        # Сборка аудио
        audio_data = b''
        for response in response_stream:
            audio_data += response.audio_chunk.data
        
        return audio_data
    
    def play_audio(self, audio_data):
        """Воспроизведение аудио"""
        
        # Парсинг WAV
        with io.BytesIO(audio_data) as audio_file:
            with wave.open(audio_file, 'rb') as wf:
                # Параметры аудио
                channels = wf.getnchannels()
                sample_width = wf.getsampwidth()
                framerate = wf.getframerate()
                
                # Открытие потока
                stream = self.audio.open(
                    format=self.audio.get_format_from_width(sample_width),
                    channels=channels,
                    rate=framerate,
                    output=True
                )
                
                # Воспроизведение
                chunk_size = 1024
                data = wf.readframes(chunk_size)
                
                while data:
                    stream.write(data)
                    data = wf.readframes(chunk_size)
                
                # Закрытие потока
                stream.stop_stream()
                stream.close()
    
    def destroy_node(self):
        """Корректное завершение"""
        self.audio.terminate()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = TTSNode()
    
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

### 2.4 Тестирование ASR и TTS

**Launch файл `voice_control/launch/voice.launch.py`:**

```python
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='voice_control',
            executable='asr_node',
            name='asr',
            parameters=[{
                'api_key_file': '~/.yandex/api_key.txt',
                'language': 'ru-RU',
                'sample_rate': 16000
            }],
            output='screen'
        ),
        Node(
            package='voice_control',
            executable='tts_node',
            name='tts',
            parameters=[{
                'api_key_file': '~/.yandex/api_key.txt',
                'voice': 'alena',
                'emotion': 'neutral'
            }],
            output='screen'
        )
    ])
```

**Запуск:**

```bash
# Сборка пакета
cd ~/ros2_ws
colcon build --packages-select voice_control
source install/setup.bash

# Запуск
ros2 launch voice_control voice.launch.py

# В другом терминале - проверка ASR
# Скажите что-нибудь в микрофон
ros2 topic echo /voice/recognized_text

# Проверка TTS
ros2 topic pub --once /voice/text_to_speak std_msgs/msg/String \
  "data: 'Привет, я робот!'"
```

---

## Часть 3: NLP для робототехнических команд (15 минут)

### 3.1 Проблема естественного языка

Пользователь может сказать:
- "Найди синий куб"
- "Робот, покажи где синий куб"
- "Где находится куб синего цвета?"
- "Подъедь к синему кубу"

Все эти фразы означают ОДНО И ТО ЖЕ, но выражены по-разному!

**Задача NLP:**
Извлечь структурированную команду из естественного языка.

```
Вход:  "Робот, найди красную кружку на кухне"
Выход: {
    "action": "find_object",
    "object": "кружка",
    "color": "красный",
    "location": "кухня"
}
```

### 3.2 Подходы к парсингу команд

**Подход 1: Регулярные выражения (простой)**

```python
import re

def parse_command_regex(text):
    """Парсинг через regex"""
    
    # Паттерны команд
    patterns = {
        'find': r'найди?\s+(\w+)\s+(\w+)',
        'goto': r'(?:подъедь|поезжай|иди)\s+(?:к|в|на)\s+(\w+)',
        'stop': r'(?:стоп|остановись|останов)',
    }
    
    text_lower = text.lower()
    
    # Поиск action
    for action, pattern in patterns.items():
        match = re.search(pattern, text_lower)
        if match:
            if action == 'find':
                return {
                    'action': 'find_object',
                    'color': match.group(1),
                    'object': match.group(2)
                }
            elif action == 'goto':
                return {
                    'action': 'navigate_to',
                    'location': match.group(1)
                }
            elif action == 'stop':
                return {'action': 'stop'}
    
    return None
```

✅ Быстро и просто  
✅ Не требует ML  
❌ Не гибко  
❌ Сложно масштабировать  

**Подход 2: Intent Classification (ML)**

Используем предобученную модель для классификации намерений.

```python
from transformers import pipeline

class IntentClassifier:
    def __init__(self):
        # Можно использовать ru-BERT или другие русские модели
        self.classifier = pipeline(
            "zero-shot-classification",
            model="joeddav/xlm-roberta-large-xnli"
        )
        
        self.candidate_labels = [
            "найти объект",
            "подъехать к месту",
            "остановиться",
            "следовать за объектом",
            "вернуться домой"
        ]
    
    def classify(self, text):
        """Классификация намерения"""
        result = self.classifier(
            text,
            self.candidate_labels,
            multi_label=False
        )
        
        intent = result['labels'][0]
        confidence = result['scores'][0]
        
        return intent, confidence
```

✅ Гибкость  
✅ Обобщение на новые фразы  
❌ Требует GPU  
❌ Латентность  

**Подход 3: Гибридный (наш выбор)**

Комбинируем regex для извлечения параметров и простую классификацию для действий.

```python
import re
from enum import Enum

class CommandAction(Enum):
    FIND_OBJECT = "find_object"
    NAVIGATE_TO = "navigate_to"
    FOLLOW = "follow"
    STOP = "stop"
    GO_HOME = "go_home"
    UNKNOWN = "unknown"

class CommandParser:
    def __init__(self):
        # Словари ключевых слов
        self.action_keywords = {
            CommandAction.FIND_OBJECT: ['найди', 'найти', 'покажи', 'где'],
            CommandAction.NAVIGATE_TO: ['подъедь', 'поезжай', 'иди', 'езжай'],
            CommandAction.FOLLOW: ['следуй', 'иди за', 'следи'],
            CommandAction.STOP: ['стоп', 'останов', 'хватит'],
            CommandAction.GO_HOME: ['домой', 'назад', 'верн']
        }
        
        self.colors = {
            'красный': 'red',
            'синий': 'blue',
            'зелёный': 'green',
            'зеленый': 'green',
            'жёлтый': 'yellow',
            'желтый': 'yellow',
            'белый': 'white',
            'чёрный': 'black',
            'черный': 'black'
        }
        
        self.objects = {
            'куб': 'cube',
            'кубик': 'cube',
            'кружка': 'cup',
            'чашка': 'cup',
            'бутылка': 'bottle',
            'коробка': 'box',
            'человек': 'person',
            'стул': 'chair',
            'стол': 'table'
        }
    
    def parse(self, text):
        """Парсинг команды"""
        text_lower = text.lower().strip()
        
        # 1. Определение действия
        action = self._detect_action(text_lower)
        
        # 2. Извлечение параметров
        params = {}
        
        if action == CommandAction.FIND_OBJECT:
            params = self._extract_object_params(text_lower)
        elif action == CommandAction.NAVIGATE_TO:
            params = self._extract_location_params(text_lower)
        elif action == CommandAction.FOLLOW:
            params = self._extract_object_params(text_lower)
        
        return {
            'action': action.value,
            'params': params,
            'raw_text': text
        }
    
    def _detect_action(self, text):
        """Определение действия по ключевым словам"""
        for action, keywords in self.action_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    return action
        
        return CommandAction.UNKNOWN
    
    def _extract_object_params(self, text):
        """Извлечение цвета и объекта"""
        params = {}
        
        # Поиск цвета
        for ru_color, en_color in self.colors.items():
            if ru_color in text:
                params['color'] = en_color
                break
        
        # Поиск объекта
        for ru_object, en_object in self.objects.items():
            if ru_object in text:
                params['object'] = en_object
                break
        
        return params
    
    def _extract_location_params(self, text):
        """Извлечение локации"""
        # Простая реализация - можно расширить
        locations = {
            'кухня': 'kitchen',
            'гостиная': 'living_room',
            'спальня': 'bedroom',
            'коридор': 'corridor'
        }
        
        for ru_loc, en_loc in locations.items():
            if ru_loc in text:
                return {'location': en_loc}
        
        return {}
```

### 3.3 Создание узла-командного центра

**Файл `voice_control/command_processor.py`:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json

from voice_control.command_parser import CommandParser, CommandAction

class CommandProcessor(Node):
    def __init__(self):
        super().__init__('command_processor')
        
        # Парсер команд
        self.parser = CommandParser()
        
        # Subscriber на распознанный текст
        self.text_sub = self.create_subscription(
            String,
            'voice/recognized_text',
            self.text_callback,
            10
        )
        
        # Publisher для структурированных команд
        self.command_pub = self.create_publisher(
            String,
            'robot/command',
            10
        )
        
        # Publisher для ответов робота
        self.response_pub = self.create_publisher(
            String,
            'voice/text_to_speak',
            10
        )
        
        self.get_logger().info('Command Processor started')
    
    def text_callback(self, msg):
        """Обработка распознанного текста"""
        text = msg.data
        
        self.get_logger().info(f'Processing: "{text}"')
        
        # Парсинг команды
        command = self.parser.parse(text)
        
        if command['action'] == CommandAction.UNKNOWN.value:
            self.get_logger().warn(f'Unknown command: {text}')
            self.speak("Не понял команду. Повторите пожалуйста.")
            return
        
        # Валидация параметров
        if not self.validate_command(command):
            self.speak("Команда неполная. Уточните параметры.")
            return
        
        # Публикация команды
        cmd_msg = String()
        cmd_msg.data = json.dumps(command)
        self.command_pub.publish(cmd_msg)
        
        # Ответ пользователю
        response = self.generate_response(command)
        self.speak(response)
    
    def validate_command(self, command):
        """Проверка корректности команды"""
        action = command['action']
        params = command['params']
        
        if action == 'find_object':
            return 'object' in params
        elif action == 'navigate_to':
            return 'location' in params or 'object' in params
        elif action in ['stop', 'go_home']:
            return True
        
        return False
    
    def generate_response(self, command):
        """Генерация ответа робота"""
        action = command['action']
        params = command['params']
        
        if action == 'find_object':
            obj = params.get('object', 'объект')
            color = params.get('color', '')
            if color:
                return f"Ищу {color} {obj}"
            else:
                return f"Ищу {obj}"
        
        elif action == 'navigate_to':
            location = params.get('location', 'цель')
            return f"Еду к {location}"
        
        elif action == 'follow':
            obj = params.get('object', 'объект')
            return f"Следую за {obj}"
        
        elif action == 'stop':
            return "Останавливаюсь"
        
        elif action == 'go_home':
            return "Возвращаюсь на базу"
        
        return "Команда принята"
    
    def speak(self, text):
        """Отправка текста на синтез речи"""
        msg = String()
        msg.data = text
        self.response_pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = CommandProcessor()
    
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

---

## Часть 4: Интеграция с системой робота (20 минут)

### 4.1 Архитектура системы с голосовым управлением

```
┌────────────────────────────────────────────────────────────┐
│              ПОЛНАЯ АРХИТЕКТУРА СИСТЕМЫ                    │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  Пользователь                                              │
│       │                                                    │
│       ├──> [Микрофон] ──┐                                  │
│       │                 │                                  │
│       └<── [Динамик] <──┘                                  │
│                         │                                  │
│                   ┌─────┴─────┐                            │
│                   │           │                            │
│              ┌────▼────┐ ┌────▼────┐                       │
│              │ ASR     │ │ TTS     │                       │
│              │ Node    │ │ Node    │                       │
│              └────┬────┘ └────▲────┘                       │
│                   │           │                            │
│        /recognized_text  /text_to_speak                    │
│                   │           │                            │
│              ┌────▼───────────┴────┐                       │
│              │ Command Processor   │                       │
│              │  (NLP парсинг)      │                       │
│              └────┬────────────────┘                       │
│                   │                                        │
│            /robot/command (JSON)                           │
│                   │                                        │
│              ┌────▼────────────────┐                       │
│              │ Mission Controller  │                       │
│              │  (State Machine)    │                       │
│              └────┬────────────────┘                       │
│                   │                                        │
│        ┌──────────┼──────────┐                             │
│        │          │          │                             │
│   ┌────▼───┐ ┌───▼────┐ ┌───▼────┐                        │
│   │ YOLO   │ │ Object │ │ Nav2   │                        │
│   │ Node   │ │ Localiz│ │ Client │                        │
│   └────┬───┘ └───┬────┘ └───┬────┘                        │
│        │         │          │                             │
│        └─────────┴──────────┘                             │
│                  │                                         │
│            Сенсоры и актуаторы                            │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

### 4.2 Mission Controller

Создадим узел, который получает команды и управляет миссией робота.

**Файл `voice_control/mission_controller.py`:**

```python
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from geometry_msgs.msg import PoseStamped
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
import json
from enum import Enum

class RobotState(Enum):
    IDLE = "idle"
    SEARCHING = "searching"
    NAVIGATING = "navigating"
    FOLLOWING = "following"

class MissionController(Node):
    def __init__(self):
        super().__init__('mission_controller')
        
        # Текущее состояние
        self.state = RobotState.IDLE
        self.current_command = None
        
        # Subscriber на команды
        self.command_sub = self.create_subscription(
            String,
            'robot/command',
            self.command_callback,
            10
        )
        
        # Publisher для ответов
        self.response_pub = self.create_publisher(
            String,
            'voice/text_to_speak',
            10
        )
        
        # Action client для навигации
        self.nav_client = ActionClient(
            self,
            NavigateToPose,
            'navigate_to_pose'
        )
        
        # Publisher для целевого объекта (для YOLO)
        self.target_pub = self.create_publisher(
            String,
            'vision/target_object',
            10
        )
        
        self.get_logger().info('Mission Controller started')
    
    def command_callback(self, msg):
        """Обработка команды"""
        try:
            command = json.loads(msg.data)
            self.current_command = command
            
            action = command['action']
            params = command['params']
            
            self.get_logger().info(f'Executing: {action} with {params}')
            
            if action == 'find_object':
                self.execute_find_object(params)
            elif action == 'navigate_to':
                self.execute_navigate_to(params)
            elif action == 'stop':
                self.execute_stop()
            elif action == 'go_home':
                self.execute_go_home()
        
        except json.JSONDecodeError as e:
            self.get_logger().error(f'Invalid command format: {e}')
    
    def execute_find_object(self, params):
        """Поиск объекта"""
        self.state = RobotState.SEARCHING
        
        # Формируем целевой объект для YOLO
        target = {
            'class': params.get('object', ''),
            'color': params.get('color', '')
        }
        
        # Публикуем цель
        msg = String()
        msg.data = json.dumps(target)
        self.target_pub.publish(msg)
        
        self.get_logger().info(f'Searching for: {target}')
    
    def execute_navigate_to(self, params):
        """Навигация к цели"""
        self.state = RobotState.NAVIGATING
        
        # Получаем координаты цели
        # (в реальности из занятия 16 - локализация объекта)
        goal_pose = self.get_goal_pose(params)
        
        if goal_pose:
            self.send_navigation_goal(goal_pose)
        else:
            self.speak("Не могу определить цель навигации")
    
    def execute_stop(self):
        """Остановка"""
        self.state = RobotState.IDLE
        
        # Отмена текущей навигации
        if self.nav_client.server_is_ready():
            # Здесь можно отменить goal
            pass
        
        self.get_logger().info('Stopped')
    
    def execute_go_home(self):
        """Возврат на базу"""
        self.state = RobotState.NAVIGATING
        
        # Координаты базы (0, 0)
        goal_pose = PoseStamped()
        goal_pose.header.frame_id = 'map'
        goal_pose.pose.position.x = 0.0
        goal_pose.pose.position.y = 0.0
        goal_pose.pose.orientation.w = 1.0
        
        self.send_navigation_goal(goal_pose)
    
    def get_goal_pose(self, params):
        """Получение координат цели"""
        # Здесь интеграция с занятием 16
        # Пока заглушка
        return None
    
    def send_navigation_goal(self, pose):
        """Отправка цели в Nav2"""
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose = pose
        
        self.nav_client.wait_for_server()
        
        future = self.nav_client.send_goal_async(
            goal_msg,
            feedback_callback=self.nav_feedback_callback
        )
        
        future.add_done_callback(self.nav_goal_response_callback)
    
    def nav_goal_response_callback(self, future):
        """Обработка ответа от Nav2"""
        goal_handle = future.result()
        
        if not goal_handle.accepted:
            self.get_logger().warn('Navigation goal rejected')
            self.speak("Не могу построить путь к цели")
            return
        
        self.get_logger().info('Navigation goal accepted')
        
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.nav_result_callback)
    
    def nav_feedback_callback(self, feedback_msg):
        """Обработка прогресса навигации"""
        feedback = feedback_msg.feedback
        # Можно логировать прогресс
        pass
    
    def nav_result_callback(self, future):
        """Обработка результата навигации"""
        result = future.result().result
        
        if result:
            self.get_logger().info('Navigation succeeded')
            self.speak("Цель достигнута")
        else:
            self.get_logger().warn('Navigation failed')
            self.speak("Не удалось достичь цели")
        
        self.state = RobotState.IDLE
    
    def speak(self, text):
        """Синтез речи"""
        msg = String()
        msg.data = text
        self.response_pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = MissionController()
    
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

### 4.3 Полный launch файл

```python
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # ASR
        Node(
            package='voice_control',
            executable='asr_node',
            name='asr',
            output='screen'
        ),
        
        # TTS
        Node(
            package='voice_control',
            executable='tts_node',
            name='tts',
            output='screen'
        ),
        
        # Command Processor
        Node(
            package='voice_control',
            executable='command_processor',
            name='command_processor',
            output='screen'
        ),
        
        # Mission Controller
        Node(
            package='voice_control',
            executable='mission_controller',
            name='mission_controller',
            output='screen'
        )
    ])
```

---

## Часть 5: Демонстрация и отладка (10 минут)

### 5.1 Полный тестовый сценарий

```bash
# Terminal 1: Запуск голосовой системы
ros2 launch voice_control full_system.launch.py

# Terminal 2: Мониторинг топиков
ros2 topic echo /voice/recognized_text

# Terminal 3: Мониторинг команд
ros2 topic echo /robot/command

# Foxglove: Визуализация
# - Изображение с камеры + YOLO bbox
# - TF маркеры найденных объектов
# - Траектория робота
```

**Тестовые команды:**

1. "Робот, найди синий куб"
   - ASR → "робот найди синий куб"
   - Parser → {action: "find_object", params: {object: "cube", color: "blue"}}
   - TTS → "Ищу синий куб"
   - YOLO → Детектит куб
   - Object Localizer → Вычисляет координаты
   - Nav2 → Едет к кубу

2. "Стоп"
   - ASR → "стоп"
   - Parser → {action: "stop"}
   - TTS → "Останавливаюсь"
   - Nav2 → Отменяет цель

3. "Вернись домой"
   - ASR → "вернись домой"
   - Parser → {action: "go_home"}
   - TTS → "Возвращаюсь на базу"
   - Nav2 → Едет к (0, 0)

### 5.2 Типичные проблемы и решения

**Проблема 1: ASR не распознаёт**

```bash
# Проверка микрофона
arecord -l

# Тест записи
arecord -d 5 test.wav
aplay test.wav

# Проверка уровня
alsamixer

# Если тихо
amixer set 'Capture' 80%
```

**Проблема 2: Задержка в распознавании**

- Используйте streaming ASR (уже реализовано)
- Уменьшите chunk size (100мс вместо 1000мс)
- Проверьте интернет

**Проблема 3: Плохое качество TTS**

```python
# Попробуйте другой голос
parameters=[{
    'voice': 'filipp',  # мужской
    # или
    'voice': 'jane',    # женский
    'emotion': 'good'   # более позитивный
}]
```

**Проблема 4: Команды не распознаются**

```python
# Добавьте логирование в parser
self.get_logger().info(f'Parsing: {text_lower}')
self.get_logger().info(f'Action detected: {action}')
self.get_logger().info(f'Params extracted: {params}')

# Расширьте словарь синонимов
self.objects = {
    'куб': 'cube',
    'кубик': 'cube',
    'кубичек': 'cube',  # детские варианты
    ...
}
```

---

## Итоги занятия

### Что мы изучили

1. **ASR и TTS:**
   - Принципы распознавания речи
   - Yandex SpeechKit API
   - Streaming vs batch processing
   - Синтез речи с параметрами

2. **NLP для робототехники:**
   - Извлечение намерений (intents)
   - Парсинг параметров из текста
   - Гибридный подход (regex + классификация)

3. **Интеграция:**
   - Голосовое управление + CV + навигация
   - Архитектура многоуровневой системы
   - Обработка команд через state machine

4. **Практические навыки:**
   - Работа с PyAudio
   - gRPC API Yandex Cloud
   - Многопоточность в ROS 2
   - Обработка аудиопотоков

### Навыки

После этого занятия вы можете:
- ✅ Интегрировать ASR/TTS в ROS 2
- ✅ Парсить естественноязыковые команды
- ✅ Создавать голосовой интерфейс для робота
- ✅ Объединять голос, зрение и навигацию

### Связь с реальными проектами

**Yandex.Rover:**
```
Пользователь: "Привет, робот!"
Rover: "Здравствуйте! Ваш заказ в пути."
Пользователь: "Сколько осталось?"
Rover: "Прибуду через 2 минуты."
```

**Голосовые помощники в складской робототехнике:**
```
Оператор: "Робот, привези палету A-15"
Робот: "Принято, еду к палете A-15"
[Через минуту]
Робот: "Палета A-15 доставлена"
```

**Социальные роботы:**
```
Пациент: "Мне плохо"
Робот: "Сейчас позову медсестру. Вам нужна вода?"
```

---

## Домашнее задание

### Обязательная часть (3 балла)

Расширьте систему голосового управления:

1. Добавьте команду "Следуй за мной"
   - Парсинг команды
   - Детекция человека
   - Следование на расстоянии 1м

2. Реализуйте подтверждение команды
   - Робот переспрашивает: "Найти синий куб?"
   - Пользователь: "Да" или "Нет"

3. Добавьте обработку ошибок
   - "Объект не найден"
   - "Путь заблокирован"
   - Озвучка проблем через TTS

### Дополнительная часть (2 балла)

4. Мультикомандный парсинг
   - "Найди куб И подъедь к нему"
   - Разбивка на последовательность действий

5. Контекстный диалог
   - Пользователь: "Найди куб"
   - Робот: "Какого цвета?"
   - Пользователь: "Синий"
   - Сохранение контекста беседы

### Бонус (+3 балла)

6. Локальное распознавание с Vosk
   - Установка Vosk
   - Оффлайн ASR
   - Сравнение с SpeechKit

7. Визуальная обратная связь
   - Анимация "слушаю" на экране
   - Индикация состояния через LED
   - Foxglove панель с диалогом

---

## Контрольные вопросы

1. В чём разница между ASR и TTS?
2. Почему мы используем streaming распознавание?
3. Как извлечь намерение из естественноязыковой команды?
4. Какие параметры важны для качества синтеза речи?
5. Как обрабатывать команды с несколькими объектами?
6. Зачем нужен Command Processor между ASR и роботом?
7. Как реализовать подтверждение команд?
8. Что делать при ошибке распознавания?

---

## Дополнительные материалы

### Документация
- [Yandex SpeechKit](https://cloud.yandex.ru/docs/speechkit/)
- [PyAudio Documentation](https://people.csail.mit.edu/hubert/pyaudio/docs/)
- [gRPC Python](https://grpc.io/docs/languages/python/)

### Альтернативные решения
- [Vosk (оффлайн ASR)](https://alphacephei.com/vosk/)
- [Whisper от OpenAI](https://github.com/openai/whisper)
- [Google Cloud Speech](https://cloud.google.com/speech-to-text)

### Видео
- "Building Voice Interfaces for Robots" - ROS Developers
- "Speech Recognition in Python" - Corey Schafer

---

## Следующее занятие

**Занятие 19: Полная интеграция системы**

Объединим ВСЁ:
- Голосовое управление (занятие 18)
- Компьютерное зрение (занятия 14-16)
- Навигация (занятия 7-12)
- State Machine для сложных миссий
- Обработка граничных случаев
- Финальная демонстрация

Это КУЛЬМИНАЦИЯ курса - полностью автономный робот с голосовым управлением!
