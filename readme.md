# Описание пакета my_robot_controller v1.3
## Список всех узлов и их назначение

- my_first_node - отработка создания и модфикации узла
- my_second_node.py - добавление еще одного узла в пакет 
- robot_news_station.py - отработка работы с топиком: создание издателя
- smartphone.py - создание подписчика
- traffic_light.py - создание издателя системы Светофор
- car.py - создание подписчика системы Светофор

## Список топиков
- robot_news
- traffic_light

## Инструкция по запуску

### Регистрация узлов
После добавления в папку проекта всех файлов, добавляем `enrty_points` для всех узлов в файл `setup.py`
```
    entry_points={
        'console_scripts': [
        'my_first_node = my_robot_controller.my_first_node:main',
        'my_second_node = my_robot_controller.my_second_node:main',
        'robot_news_station = my_robot_controller.robot_news_station:main',
        'smartphone = my_robot_controller.smartphone:main',
        'traffic_light = my_robot_controller.traffic_light:main',        
        'car = my_robot_controller.car:main',        
        ],
    },
```

### Сборка пакета
```bash
cd ~/ros2_ws
colcon build --packages-select my_robot_controller --symlink-install
source install/setup.bash
```

### Запуск узла
```bash
ros2 run my_robot_controller robot_news_station
```

Примечания:
- В случае внесения изменений в код какого-либо узла необходимо повторить сборку пакета
- Без команды chmod +x ... работает

## Работа с Git
``` bash
# Инициализируйте Git репозиторий
git init
# Добавить все файлы в текущей папке (кроме .gitignore)
git add .
# Создать точку сохранения с описанием
git commit -m "Add smartphone subscriber node"
# Проверка статуса
git status
# Краткая история (рекомендуется)
git log --oneline
# Добавьте связь с GitLab (если это новый проект)
git remote add origin https://gitlab.com/username/robotics-course.git
# Отправить код на сервер
git push -u origin main
# Скачать проект с GitLab/GitHub
git clone https://gitlab.com/username/project.git
# Скачать изменения с сервера
git pull origin main
```