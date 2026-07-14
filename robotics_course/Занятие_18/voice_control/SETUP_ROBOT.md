# Установка voice_control на робота

Полное руководство по установке и настройке пакета voice_control на роботе с учётом всех возможных ошибок.

## Предварительные требования

- ROS 2 Jazzy в Docker контейнере
- Google VoiceHAT или другое аудио устройство
- SSH доступ к роботу
- Yandex Cloud IAM токен и folder_id

## Шаг 1: Копирование пакета на робота

```bash
# На локальной машине
scp -r /Users/walker/Я.Лицей/Занятие_18/voice_control robomarvel@<IP_РОБОТА>:/tmp/
```

## Шаг 2: Установка системных зависимостей

```bash
# Подключение к роботу
ssh robomarvel@<IP_РОБОТА>

# Вход в контейнер
docker exec -it ros bash

# Обновление пакетов
apt-get update

# Установка PyAudio и зависимостей
apt-get install -y portaudio19-dev python3-pyaudio

# Установка gRPC
pip3 install --break-system-packages grpcio grpcio-tools pyaudio

# Установка ALSA утилит
apt-get install -y alsa-utils alsa-base

# Установка CycloneDDS библиотек (КРИТИЧНО!)
apt-get install -y cyclonedds-dev libcycloneddsidl0t64

# Создание симлинка для libddsc.so.0 (ОБЯЗАТЕЛЬНО!)
cd /usr/lib/aarch64-linux-gnu
ln -sf libddsc.so.0.10.4 libddsc.so.0

# Добавление root в группу audio
usermod -aG audio root
```

## Шаг 3: Генерация proto файлов Yandex SpeechKit

```bash
# Внутри контейнера
cd /tmp
rm -rf cloudapi
git clone https://github.com/yandex-cloud/cloudapi
cd cloudapi
mkdir -p output

# Генерация proto для STT (Speech-to-Text)
python3 -m grpc_tools.protoc -I . -I third_party/googleapis \
  --python_out=output \
  --grpc_python_out=output \
    google/api/http.proto \
    google/api/annotations.proto \
    yandex/cloud/api/operation.proto \
    google/rpc/status.proto \
    yandex/cloud/operation/operation.proto \
    yandex/cloud/validation.proto \
    yandex/cloud/ai/stt/v3/stt_service.proto \
    yandex/cloud/ai/stt/v3/stt.proto

# Генерация proto для TTS (Text-to-Speech)
python3 -m grpc_tools.protoc -I . -I third_party/googleapis \
  --python_out=output \
  --grpc_python_out=output \
    yandex/cloud/ai/tts/v3/tts_service.proto \
    yandex/cloud/ai/tts/v3/tts.proto

# Копирование сгенерированных файлов в Python path
cp -r /tmp/cloudapi/output/* /usr/local/lib/python3.12/dist-packages/

# Проверка импорта
python3 -c "import yandex.cloud.ai.stt.v3.stt_pb2; print('Proto import OK')"
```

## Шаг 4: Копирование и сборка пакета voice_control

```bash
# Копирование в workspace
docker cp /tmp/voice_control ros:/src/packages/

# Сборка пакета
cd /src
source /opt/ros/jazzy/setup.bash
colcon build --packages-select voice_control

# ВАЖНО! Создание симлинков для исполняемых файлов (ОБЯЗАТЕЛЬНО!)
# ROS 2 ищет исполняемые файлы в lib/voice_control/, а не в bin/
mkdir -p /src/install/voice_control/lib/voice_control
cd /src/install/voice_control/lib/voice_control
ln -sf ../../bin/* .

# Проверка
source /src/install/setup.bash
ros2 pkg executables voice_control
# Должно вывести:
# voice_control asr_node
# voice_control command_processor
# voice_control mission_controller
# voice_control tts_node
```

## Шаг 5: Проверка аудио устройств

```bash
# Проверка на хосте (вне контейнера)
arecord -l
# Должно показать доступные микрофоны

# Проверка внутри контейнера
docker exec ros bash -c 'arecord -l'
# Должно показать те же устройства

# Проверка прав доступа к /dev/snd
ls -la /dev/snd/
# Устройства должны принадлежать группе audio
# root должен быть в группе audio (проверено на шаге 2)
```

## Шаг 6: Получение credentials от Yandex Cloud

### Вариант А: Через Yandex CLI (yc)

```bash
# Установка CLI
curl -sSL https://storage.yandexcloud.net/yandexcloud-yc/install.sh | bash

# Инициализация
yc init

# Получение IAM токена
yc iam create-token

# Получение folder ID
yc config list
```

### Вариант Б: Через OAuth токен

```bash
# 1. Откройте в браузере:
# https://oauth.yandex.ru/authorize?response_type=token&client_id=1a6990aa636648e9b2ef855fa7bec2fb

# 2. Скопируйте OAuth токен из URL после авторизации

# 3. Обменяйте на IAM токен:
curl -d '{"yandexPassportOauthToken":"<OAuth-токен>"}' \
  "https://iam.api.cloud.yandex.net/iam/v1/tokens"
```

## Шаг 7: Запуск ASR ноды

### Способ 1: Прямой запуск через ros2 run (рекомендуется)

```bash
# Внутри контейнера
source /opt/ros/jazzy/setup.bash
source /src/install/setup.bash

# Замените на свои токен и folder_id
ros2 run voice_control asr_node \
  --ros-args \
  -p iam_token:="<ВАШ_IAM_TOKEN>" \
  -p folder_id:="<ВАШ_FOLDER_ID>"
```

### Способ 2: Через launch файл

```bash
# Установите переменные окружения
export IAM_TOKEN="<ВАШ_IAM_TOKEN>"
export FOLDER_ID="<ВАШ_FOLDER_ID>"

# Запуск только ASR + TTS
ros2 launch voice_control voice.launch.py

# Или запуск полной системы (ASR + TTS + Command Processor + Mission Controller)
ros2 launch voice_control full_system.launch.py
```

### Способ 3: Через SSH (с удалённой машины)

```bash
ssh robomarvel@<IP_РОБОТА> \
  "docker exec ros bash -c '\
    source /opt/ros/jazzy/setup.bash && \
    source /src/install/setup.bash && \
    ros2 run voice_control asr_node \
      --ros-args \
      -p iam_token:=\"<ВАШ_IAM_TOKEN>\" \
      -p folder_id:=\"<ВАШ_FOLDER_ID>\"'"
```

## Шаг 8: Проверка работы

### Проверка топиков

```bash
# Список топиков
ros2 topic list | grep voice
# Должно показать: /voice/recognized_text, /voice/speak

# Информация о топике
ros2 topic info /voice/recognized_text
# Должно показать: Publisher count: 1

# Просмотр распознанного текста
ros2 topic echo /voice/recognized_text
```

### Проверка логов ноды

Нода должна выводить:
```
[INFO] [asr_node]: ASR Node started (API v3)
[INFO] [asr_node]: Recording started...
[INFO] [asr_node]: Recognized: <распознанный текст>
```

## Шаг 9: Тестирование TTS (Text-to-Speech)

### Запуск TTS ноды

```bash
# Внутри контейнера
source /opt/ros/jazzy/setup.bash
source /src/install/setup.bash

# Запуск TTS ноды
ros2 run voice_control tts_node \
  --ros-args \
  -p iam_token:="<ВАШ_IAM_TOKEN>" \
  -p folder_id:="<ВАШ_FOLDER_ID>"
```

### Отправка тестового сообщения

В другом терминале или через SSH:

```bash
# Короткий тест
ssh robomarvel@192.168.1.133 "docker exec ros bash -c 'source /opt/ros/jazzy/setup.bash && source /src/install/setup.bash && ros2 topic pub --once /voice/speak std_msgs/msg/String \"{data: \\\"Привет, я робот. Тест системы синтеза речи.\\\"}\"'"

# Или внутри контейнера
ros2 topic pub --once /voice/speak std_msgs/msg/String "{data: 'Привет робот'}"
```

### Проверка TTS ноды

```bash
# Проверка что нода запущена
ros2 node list | grep tts

# Информация о ноде
ros2 node info /tts_node

# Проверка подписки на топик
ros2 topic info /voice/speak
# Должно показать: Subscription count: 1
```

### Ожидаемые логи TTS

При успешном запуске:
```
[INFO] [tts_node]: TTS Node started (API v3)
```

При получении сообщения:
```
[INFO] [tts_node]: Speaking: Привет, я робот. Тест системы синтеза речи.
```

Робот должен произнести текст через динамик Google VoiceHAT.

## Решение типовых проблем

### Ошибка: "Error getting RMW implementation identifier"

**Причина**: Отсутствует библиотека libddsc.so.0

**Решение**:
```bash
apt-get install -y cyclonedds-dev libcycloneddsidl0t64
cd /usr/lib/aarch64-linux-gnu
ln -sf libddsc.so.0.10.4 libddsc.so.0
```

### Ошибка: "No executable found"

**Причина**: Исполняемые файлы не находятся в правильной директории

**Решение**:
```bash
mkdir -p /src/install/voice_control/lib/voice_control
cd /src/install/voice_control/lib/voice_control
ln -sf ../../bin/* .
```

### Ошибка: "ModuleNotFoundError: No module named 'pyaudio'"

**Решение**:
```bash
apt-get install -y portaudio19-dev python3-pyaudio
pip3 install --break-system-packages pyaudio
```

### Ошибка: "ModuleNotFoundError: No module named 'yandex'"

**Решение**:
Повторите Шаг 3 (генерация proto файлов)

### Ошибка: "Invalid input device (no default output device)"

**Причина**: Нет доступа к аудио устройствам

**Решение**:
```bash
# Проверьте права доступа
ls -la /dev/snd/

# Убедитесь что root в группе audio
usermod -aG audio root
groups root

# Проверьте устройства
arecord -l
```

### Ошибка: "You have to specify folder ID for user account"

**Причина**: Не передан параметр folder_id

**Решение**:
Всегда указывайте оба параметра: `-p iam_token:="..."` и `-p folder_id:="..."`

## Полный пример рабочего запуска

```bash
# 1. SSH на робота
ssh robomarvel@192.168.1.133

# 2. Вход в контейнер
docker exec -it ros bash

# 3. Source окружения
source /opt/ros/jazzy/setup.bash
source /src/install/setup.bash

# 4. Запуск ноды
ros2 run voice_control asr_node \
  --ros-args \
  -p iam_token:="t1.9euelZrPyJ7LxoyZi4mVlM-Zi8yPye3rnpWansaMnZjIyMmVipuey82XmZDl9PcoMDc0-e8oKgWo3fT3aF40NPnvKCoFqM3n9euelZqSx4mQjpGclo6cm87JyMnMyO_8xeuelZqSx4mQjpGclo6cm87JyMnMyA.aCLOHapLljKj008QdIuEQUPksWZw8KS4WDLeL6zVw6iCMCAKyYB8OPd-aYPQKgV9GLOz4FqxjPxSyslHnQWlDQ" \
  -p folder_id:="b1g3urv64mi1mlriboi5"

# 5. В другом терминале - проверка
docker exec ros bash -c '\
  source /opt/ros/jazzy/setup.bash && \
  source /src/install/setup.bash && \
  ros2 topic echo /voice/recognized_text'
```

## Ожидаемый вывод

При успешном запуске вы увидите:
```
[INFO] [asr_node]: ASR Node started (API v3)
[INFO] [asr_node]: Recording started...
```

При распознавании речи:
```
[INFO] [asr_node]: Recognized: привет робот
[INFO] [asr_node]: Recognized: найди красный куб
```

Предупреждения ALSA и Jack - это нормально, они не влияют на работу.

## Автоматизация запуска

Создайте скрипт `/src/start_asr.sh`:

```bash
#!/bin/bash
source /opt/ros/jazzy/setup.bash
source /src/install/setup.bash

ros2 run voice_control asr_node \
  --ros-args \
  -p iam_token:="$IAM_TOKEN" \
  -p folder_id:="$FOLDER_ID"
```

Сделайте его исполняемым:
```bash
chmod +x /src/start_asr.sh
```

Запуск:
```bash
export IAM_TOKEN="<ваш токен>"
export FOLDER_ID="<ваш folder_id>"
/src/start_asr.sh
```

## Примечания

- IAM токен действителен 12 часов, затем нужно получить новый
- Для продакшена рекомендуется использовать Service Account вместо OAuth
- Google VoiceHAT работает на частоте 8000 Hz (настроено по умолчанию)
- Минимальная длина фразы для распознавания - около 1 секунды
- Максимальная длина сессии распознавания - 5 минут

## Поддержка

При возникновении проблем проверьте логи:
```bash
# Логи ноды
ros2 node info /asr_node

# Топики ноды
ros2 node info /asr_node --verbose

# Параметры ноды
ros2 param list /asr_node
```
