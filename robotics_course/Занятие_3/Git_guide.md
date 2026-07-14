# Git для начинающих: Подробное руководство

## Что такое Git простыми словами

### Аналогия с видеоигрой

Представьте, что вы играете в видеоигру:
- **Git** = система сохранений в игре
- **Commit** = точка сохранения (save point)
- **Repository** = файл с сохранениями
- **Branch** = параллельная вселенная (можно пробовать разные варианты)
- **GitLab/GitHub** = облачное хранилище сохранений

**Зачем это нужно:**
- ✅ Можно вернуться к любой версии кода
- ✅ Не потеряете работу при сбое
- ✅ Можете работать в команде без конфликтов
- ✅ Видно, кто что изменил и когда
- ✅ Можно экспериментировать без страха сломать код

### Основная концепция

```
Ваша работа:
Понедельник → Вторник → Среда → Четверг → Пятница
   (v1)         (v2)      (v3)      (v4)      (v5)
    ↓            ↓         ↓         ↓         ↓
 [commit]    [commit]  [commit]  [commit]  [commit]
    ↓            ↓         ↓         ↓         ↓
              Git хранит все версии
```

Можно вернуться к любому дню!

---

## Установка и первоначальная настройка

### Шаг 1: Проверка установки Git

**Откройте терминал и введите:**
```bash
git --version
```

**Что вы увидите:**
```
git version 2.39.0
```

**Если появилась ошибка "command not found":**
- В контейнере ROS 2 Git уже установлен
- Если работаете на своем компьютере: https://git-scm.com/downloads

### Шаг 2: Настройка имени и email (ВАЖНО!)

Это нужно сделать только один раз.

```bash
# Установите ваше имя (замените на свое)
git config --global user.name "Иван Иванов"

# Установите ваш email (замените на свой)
git config --global user.email "ivan.ivanov@example.com"
```

**Что означают эти команды:**
- `git config` - команда для настройки Git
- `--global` - применить для всех проектов на этом компьютере
- `user.name` - ваше имя (будет видно в истории изменений)
- `user.email` - ваш email (для связи)

**Проверить настройки:**
```bash
git config --global --list
```

Должно показать:
```
user.name=Иван Иванов
user.email=ivan.ivanov@example.com
```

### Шаг 3: Настройка редактора (опционально)

```bash
# Если хотите использовать nano (самый простой)
git config --global core.editor nano

# Или vim (для продвинутых)
git config --global core.editor vim
```

---

## Основные команды: подробный разбор

### 1. Создание репозитория

#### Способ 1: Начать новый проект

```bash
# Перейдите в папку вашего проекта
cd ~/ros2_ws

# Инициализируйте Git репозиторий
git init
```

**Что происходит:**
- Git создает скрытую папку `.git`
- В ней будут храниться все сохранения
- Теперь Git "следит" за этой папкой

**Визуализация:**
```
ros2_ws/
├── .git/              ← Создана Git'ом (скрытая)
│   └── [история изменений]
├── src/
│   └── my_robot_controller/
└── README.md
```

#### Способ 2: Склонировать существующий проект

```bash
# Скачать проект с GitLab/GitHub
git clone https://gitlab.com/username/project.git

# Перейти в скачанную папку
cd project
```

**Что происходит:**
- Git скачивает весь проект
- Скачивает всю историю изменений
- Автоматически настраивает связь с сервером

---

### 2. Проверка статуса (самая важная команда!)

```bash
git status
```

**Эту команду нужно запускать ПОСТОЯННО!**

**Пример вывода (чистый репозиторий):**
```
On branch main
nothing to commit, working tree clean
```

Означает: все файлы сохранены, изменений нет.

**Пример вывода (есть изменения):**
```
On branch main
Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
        modified:   src/my_robot_controller/robot_news_station.py

Untracked files:
  (use "git add <file>..." to include in what will be committed)
        src/my_robot_controller/smartphone.py

no changes added to commit (use "git add" and/or "git commit -a")
```

**Расшифровка:**
- **modified** = файл был изменен (Git знает о нем)
- **untracked** = новый файл (Git еще не знает о нем)
- **not staged** = изменения не подготовлены к сохранению

---

### 3. Подготовка файлов к сохранению (staging)

#### Концепция staging area

```
Ваши файлы проходят 3 состояния:

1. Working Directory (рабочая папка)
   ↓ [git add]
2. Staging Area (подготовка)
   ↓ [git commit]
3. Repository (сохранено в истории)
```

**Аналогия:**
- Working Directory = ваш черновик
- Staging Area = вы собрали документы для отправки
- Repository = документы отправлены на почту

#### Добавление файлов

```bash
# Добавить один конкретный файл
git add src/my_robot_controller/smartphone.py

# Добавить все файлы в текущей папке
git add .

# Добавить все Python файлы
git add *.py

# Добавить всю папку
git add src/my_robot_controller/
```

**После git add:**
```bash
git status
```

Вывод:
```
On branch main
Changes to be committed:
  (use "git restore --staged <file>..." to unstage)
        new file:   src/my_robot_controller/smartphone.py
        modified:   src/my_robot_controller/robot_news_station.py
```

Файлы теперь в **staging area** (подготовлены к сохранению).

#### Убрать файл из staging (если добавили случайно)

```bash
# Убрать файл из подготовки (но не удалять изменения)
git restore --staged smartphone.py

# Или (старый способ)
git reset HEAD smartphone.py
```

---

### 4. Сохранение изменений (commit)

```bash
# Создать точку сохранения с описанием
git commit -m "Add smartphone subscriber node"
```

**Что означает:**
- `git commit` - создать сохранение
- `-m` - добавить сообщение (message)
- `"..."` - само сообщение (что вы сделали)

**Хорошие сообщения коммитов:**
```bash
# ✅ Хорошо - понятно, что сделано
git commit -m "Add smartphone subscriber node"
git commit -m "Fix battery monitoring bug"
git commit -m "Update README with installation instructions"

# ❌ Плохо - непонятно
git commit -m "changes"
git commit -m "fix"
git commit -m "asdf"
git commit -m "работает!!!"
```

**Правила хороших сообщений:**
1. Начинайте с глагола: Add, Fix, Update, Remove
2. Пишите кратко (50 символов или меньше)
3. Описывайте ЧТО сделали, не КАК
4. На английском (для международных проектов)

**После commit:**
```bash
git status
```

Вывод:
```
On branch main
nothing to commit, working tree clean
```

Всё сохранено! ✅

---

### 5. Просмотр истории

```bash
# Подробная история
git log

# Краткая история (рекомендуется)
git log --oneline

# История с графом веток
git log --oneline --graph

# Последние 5 коммитов
git log --oneline -5
```

**Пример вывода git log --oneline:**
```
a1b2c3d Add smartphone subscriber node
e4f5g6h Add robot news station publisher
i7j8k9l Initial commit with first node
```

**Расшифровка:**
- `a1b2c3d` - уникальный ID коммита (hash)
- `Add smartphone...` - сообщение коммита
- Сверху = новые, снизу = старые

---

## Работа с GitLab: пошаговая инструкция

### Шаг 1: Создание репозитория на GitLab

1. Откройте https://gitlab.com
2. Войдите в аккаунт (или создайте новый)
3. Нажмите "New project" (зеленая кнопка)
4. Выберите "Create blank project"
5. Заполните:
   - **Project name:** `robotics-course` (или свое название)
   - **Visibility:** Private (только вы видите) или Public
   - **Initialize with README:** ☑️ поставьте галочку
6. Нажмите "Create project"

### Шаг 2: Подключение локального репозитория к GitLab

**GitLab покажет URL вашего репозитория:**
```
https://gitlab.com/username/robotics-course.git
```

**В терминале:**

```bash
# Перейдите в ваш проект
cd ~/ros2_ws

# Добавьте связь с GitLab (если это новый проект)
git remote add origin https://gitlab.com/username/robotics-course.git

# Проверьте, что связь добавлена
git remote -v
```

**Вывод git remote -v:**
```
origin  https://gitlab.com/username/robotics-course.git (fetch)
origin  https://gitlab.com/username/robotics-course.git (push)
```

**Что такое origin:**
- `origin` - это имя удаленного репозитория
- Можно назвать по-другому, но `origin` - стандарт
- Это как контакт в телефоне: "Сервер GitLab"

### Шаг 3: Отправка кода на GitLab (push)

```bash
# Отправить код на сервер
git push -u origin main
```

**Что означает:**
- `git push` - отправить коммиты на сервер
- `-u` - установить связь (нужно только первый раз)
- `origin` - куда отправлять (на GitLab)
- `main` - какую ветку отправлять

**Первый раз может попросить логин и пароль:**
```
Username for 'https://gitlab.com': ваш_username
Password for 'https://username@gitlab.com': ваш_пароль
```

**ВАЖНО:** GitLab больше не принимает пароль аккаунта!
Нужно использовать **Personal Access Token**.

#### Создание Personal Access Token

1. GitLab → Settings → Access Tokens
2. Token name: `My Computer`
3. Expiration date: выберите дату через год
4. Select scopes: ☑️ `api`, ☑️ `read_repository`, ☑️ `write_repository`
5. Create token
6. **СКОПИРУЙТЕ ТОКЕН** (показывается только один раз!)

**Используйте токен вместо пароля:**
```
Username: ваш_username
Password: [вставьте токен]
```

**После успешного push:**
```
Enumerating objects: 10, done.
Counting objects: 100% (10/10), done.
Writing objects: 100% (10/10), 2.50 KiB | 2.50 MiB/s, done.
To https://gitlab.com/username/robotics-course.git
 * [new branch]      main -> main
Branch 'main' set up to track remote branch 'main' from 'origin'.
```

Теперь обновите страницу GitLab - ваш код там! 🎉

### Шаг 4: Получение изменений с GitLab (pull)

```bash
# Скачать изменения с сервера
git pull origin main
```

**Когда это нужно:**
- Работаете с командой (кто-то добавил код)
- Редактировали файл на сайте GitLab
- Работаете с разных компьютеров

---

## Типичный рабочий процесс (workflow)

### Ежедневная работа с Git

```bash
# 1. Начало работы
cd ~/ros2_ws
git status                    # Проверить статус

# 2. Создали/изменили файлы
# ... пишете код ...

# 3. Проверяем, что изменилось
git status                    # Какие файлы изменены
git diff                      # Что именно изменилось в файлах

# 4. Подготовка к сохранению
git add .                     # Добавить все изменения
git status                    # Проверить, что добавилось

# 5. Сохранение
git commit -m "Описание изменений"

# 6. Отправка на сервер
git push origin main

# 7. Проверка истории
git log --oneline
```

### Работа в течение дня

**Утро:**
```bash
git pull origin main          # Получить последние изменения
```

**В процессе работы (каждые 30-60 минут):**
```bash
git add .
git commit -m "Work in progress: добавил функцию X"
```

**Конец дня:**
```bash
git add .
git commit -m "Complete feature X"
git push origin main          # Отправить всё на сервер
```

---

## Создание .gitignore

### Зачем нужен .gitignore

Git по умолчанию следит за ВСЕМИ файлами. Но некоторые не нужно сохранять:
- Временные файлы
- Скомпилированный код
- Большие файлы
- Файлы с паролями

### Создание файла

```bash
# В корне проекта
cd ~/ros2_ws
nano .gitignore
```

**Содержимое .gitignore для ROS 2:**

```gitignore
# Файл .gitignore для проекта ROS 2

# ========================================
# ROS 2 (не сохраняем сборку и установку)
# ========================================
build/
install/
log/

# ========================================
# Python (не сохраняем кэш)
# ========================================
__pycache__/
*.py[cod]
*$py.class
*.so
.Python

# ========================================
# IDE (редакторы кода)
# ========================================
.vscode/
.idea/
*.swp
*.swo

# ========================================
# Операционная система
# ========================================
.DS_Store
Thumbs.db
*.tmp

# ========================================
# Временные файлы
# ========================================
*.log
*.bak
*~
```

**Сохраните файл:**
- В nano: `Ctrl+X`, затем `Y`, затем `Enter`
- В vim: `Esc`, затем `:wq`, затем `Enter`

**Добавьте .gitignore в Git:**
```bash
git add .gitignore
git commit -m "Add gitignore file"
git push origin main
```

**Проверка:**
```bash
# Создайте файл в папке build/
echo "test" > build/test.txt

# Проверьте статус
git status
```

Файл `build/test.txt` НЕ должен появиться в выводе!

---

## Визуализация состояний Git

### Три состояния файлов

```
┌─────────────────────────────────────────────────────────────┐
│                    ВАШ КОМПЬЮТЕР                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐   git add   ┌──────────────┐            │
│  │   Working    │ ───────────> │   Staging    │            │
│  │  Directory   │              │     Area     │            │
│  │              │              │              │            │
│  │ Ваши файлы   │              │ Подготовлены │            │
│  │ с изменениями│              │ к сохранению │            │
│  └──────────────┘              └──────────────┘            │
│         │                             │                     │
│         │                             │ git commit          │
│         │                             ↓                     │
│         │                      ┌──────────────┐            │
│         │                      │ Local Repo   │            │
│         │                      │              │            │
│         │                      │ Сохранено    │            │
│         │                      │ в истории    │            │
│         │                      └──────────────┘            │
│         │                             │                     │
│         │                             │ git push            │
│         │                             ↓                     │
└─────────────────────────────────────────────────────────────┘
                                        │
                                        ↓
┌─────────────────────────────────────────────────────────────┐
│                    GITLAB/GITHUB                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│                      ┌──────────────┐                       │
│                      │ Remote Repo  │                       │
│                      │              │                       │
│                      │ Код на       │                       │
│                      │ сервере      │                       │
│                      └──────────────┘                       │
│                             ↑                                │
│                             │ git pull                       │
└─────────────────────────────────────────────────────────────┘
```

### Жизненный цикл файла

```
┌─────────────┐
│ Untracked   │ ← Новый файл
│ (Git не     │
│  знает)     │
└─────────────┘
      │ git add
      ↓
┌─────────────┐
│  Staged     │ ← Подготовлен к сохранению
│ (В staging  │
│  area)      │
└─────────────┘
      │ git commit
      ↓
┌─────────────┐
│ Committed   │ ← Сохранён в истории
│ (В repo)    │
└─────────────┘
      │ изменили файл
      ↓
┌─────────────┐
│  Modified   │ ← Изменён (Git видит разницу)
│ (Есть       │
│  изменения) │
└─────────────┘
      │ git add
      ↓
    (снова Staged)
```

---

## Работа с ветками (branches)

### Что такое ветки

**Аналогия:**
Вы пишете книгу. Хотите попробовать два разных варианта развития сюжета:
- **main** - основная версия
- **alternative-ending** - альтернативная концовка

Можете работать над обеими, не мешая друг другу!

**В программировании:**
```
main:     A ─ B ─ C ─ D ─ E ─ F
                   │
                   └─ G ─ H    ← feature-branch (новая фича)
```

### Основные команды веток

```bash
# Посмотреть все ветки
git branch

# Создать новую ветку
git branch feature-battery-monitor

# Переключиться на другую ветку
git checkout feature-battery-monitor

# Создать И переключиться (быстрый способ)
git checkout -b feature-battery-monitor

# Проверить, на какой ветке вы находитесь
git branch
# Текущая ветка отмечена звездочкой *

# Вернуться на main
git checkout main
```

### Практический пример: добавление новой фичи

```bash
# 1. Убедитесь, что на main и всё закоммичено
git checkout main
git status

# 2. Создайте ветку для новой фичи
git checkout -b add-battery-monitor

# 3. Работайте над фичей
# ... создаёте battery_monitor.py ...

# 4. Коммиты в новой ветке
git add src/my_robot_controller/battery_monitor.py
git commit -m "Add battery monitor subscriber"

# 5. Отправьте ветку на GitLab
git push -u origin add-battery-monitor

# 6. Когда фича готова, вернитесь на main
git checkout main

# 7. Слейте изменения (merge)
git merge add-battery-monitor

# 8. Отправьте обновлённый main
git push origin main

# 9. Удалите ненужную ветку (опционально)
git branch -d add-battery-monitor
git push origin --delete add-battery-monitor
```

---

## Решение проблем (Troubleshooting)

### Проблема 1: "Your branch is ahead of origin/main"

**Что значит:**
У вас есть коммиты, которых нет на сервере.

**Решение:**
```bash
git push origin main
```

### Проблема 2: "Your branch is behind origin/main"

**Что значит:**
На сервере есть коммиты, которых нет у вас.

**Решение:**
```bash
git pull origin main
```

### Проблема 3: Merge conflict (конфликт слияния)

**Что значит:**
Вы и кто-то другой изменили одну и ту же строку файла.

**Как выглядит:**
```python
def calculate_speed():
<<<<<<< HEAD
    speed = 10  # Ваша версия
=======
    speed = 20  # Версия с сервера
>>>>>>> origin/main
    return speed
```

**Решение:**
1. Откройте файл в редакторе
2. Удалите маркеры `<<<<<<<`, `=======`, `>>>>>>>`
3. Оставьте нужный код (или объедините оба варианта)
4. Сохраните файл
5. Добавьте и закоммитьте:
```bash
git add .
git commit -m "Resolve merge conflict"
git push origin main
```

### Проблема 4: Случайно добавили неправильный файл

**Если ещё не сделали commit:**
```bash
# Убрать из staging area
git restore --staged wrong_file.txt
```

**Если уже сделали commit:**
```bash
# Отменить последний коммит (но сохранить изменения)
git reset HEAD~1

# Удалить файл и сделать новый коммит
git rm wrong_file.txt
git commit -m "Remove wrong file"
```

### Проблема 5: Хочу отменить все изменения в файле

```bash
# Вернуть файл к последнему сохранению
git restore filename.py

# Или (старый способ)
git checkout -- filename.py
```

**ВНИМАНИЕ:** Это удалит все несохранённые изменения!

### Проблема 6: Забыл что-то добавить в последний коммит

```bash
# Добавьте забытый файл
git add forgotten_file.py

# Исправьте последний коммит
git commit --amend

# Откроется редактор с сообщением коммита
# Можете изменить сообщение или оставить как есть
# Сохраните и закройте
```

### Проблема 7: Не могу сделать push - rejected

**Полное сообщение:**
```
! [rejected]        main -> main (fetch first)
error: failed to push some refs to 'https://gitlab.com/...'
hint: Updates were rejected because the remote contains work that you do
hint: not have locally. This is usually caused by another repository pushing
hint: to the same ref. You may want to first integrate the remote changes
hint: (e.g., 'git pull ...') before pushing again.
```

**Решение:**
```bash
# Сначала получите изменения с сервера
git pull origin main

# Если есть конфликты - разрешите их
# Затем попробуйте снова
git push origin main
```

### Проблема 8: Всё сломалось, хочу начать заново

**Сохранить текущую работу:**
```bash
# Создайте копию папки (на всякий случай)
cp -r ~/ros2_ws ~/ros2_ws_backup

# Отменить все изменения до последнего коммита
git reset --hard HEAD

# Получить чистую версию с сервера
git fetch origin
git reset --hard origin/main
```

---

## Полезные команды для ежедневной работы

### Шпаргалка команд

```bash
# ===== СТАТУС И ИНФОРМАЦИЯ =====
git status                    # Текущее состояние
git log --oneline            # История коммитов
git diff                     # Что изменилось (детально)
git diff --staged            # Что в staging area

# ===== ОСНОВНОЙ РАБОЧИЙ ПРОЦЕСС =====
git add .                    # Добавить все изменения
git add filename.py          # Добавить конкретный файл
git commit -m "message"      # Сохранить изменения
git push origin main         # Отправить на сервер
git pull origin main         # Получить с сервера

# ===== ВЕТКИ =====
git branch                   # Список веток
git branch name              # Создать ветку
git checkout name            # Переключиться на ветку
git checkout -b name         # Создать и переключиться
git merge name               # Слить ветку в текущую

# ===== ОТМЕНА ДЕЙСТВИЙ =====
git restore filename         # Отменить изменения в файле
git restore --staged file    # Убрать из staging
git reset HEAD~1             # Отменить последний коммит
git reset --hard HEAD        # Отменить ВСЁ (опасно!)

# ===== УДАЛЁННЫЕ РЕПОЗИТОРИИ =====
git remote -v                # Список удалённых репозиториев
git remote add origin URL    # Добавить удалённый репозиторий
git fetch origin             # Получить информацию (без merge)

# ===== ПОЛЕЗНОЕ =====
git stash                    # Временно спрятать изменения
git stash pop                # Вернуть спрятанное
git clean -fd                # Удалить untracked файлы (осторожно!)
```

---

## Практические упражнения

### Упражнение 1: Первый репозиторий

**Задание:**
1. Создайте папку для практики
2. Инициализируйте Git
3. Создайте файл README.md
4. Сделайте первый коммит

**Решение:**
```bash
# 1. Создать папку
mkdir ~/git-practice
cd ~/git-practice

# 2. Инициализировать Git
git init

# 3. Создать README
echo "# My First Git Project" > README.md

# 4. Проверить статус
git status

# 5. Добавить файл
git add README.md

# 6. Проверить статус снова
git status

# 7. Сделать коммит
git commit -m "Initial commit with README"

# 8. Проверить историю
git log --oneline
```

### Упражнение 2: Работа с несколькими файлами

**Задание:**
1. Создайте 3 файла: main.py, utils.py, config.py
2. Добавьте в каждый по строчке кода
3. Сделайте один коммит со всеми файлами

**Решение:**
```bash
# 1-2. Создать файлы с содержимым
echo "def main(): pass" > main.py
echo "def helper(): pass" > utils.py
echo "DEBUG = True" > config.py

# 3. Проверить статус
git status

# 4. Добавить все файлы
git add .

# 5. Проверить что добавилось
git status

# 6. Коммит
git commit -m "Add main, utils, and config files"

# 7. Проверить историю
git log --oneline
```

### Упражнение 3: Отправка на GitLab

**Задание:**
1. Создайте репозиторий на GitLab
2. Подключите локальный репозиторий
3. Отправьте код

**Решение:**
```bash
# После создания репозитория на GitLab

# 1. Добавить удалённый репозиторий
git remote add origin https://gitlab.com/username/git-practice.git

# 2. Проверить
git remote -v

# 3. Отправить код
git push -u origin main

# Введите логин и токен при запросе
```

### Упражнение 4: Работа с ветками

**Задание:**
1. Создайте ветку `feature-login`
2. Добавьте файл login.py
3. Сделайте коммит в этой ветке
4. Вернитесь на main
5. Слейте изменения

**Решение:**
```bash
# 1. Создать и переключиться на ветку
git checkout -b feature-login

# 2. Проверить текущую ветку
git branch

# 3. Создать файл
echo "def login(): pass" > login.py

# 4. Коммит
git add login.py
git commit -m "Add login functionality"

# 5. Вернуться на main
git checkout main

# 6. Проверить - файла login.py нет!
ls

# 7. Слить ветку
git merge feature-login

# 8. Проверить - теперь файл есть!
ls
```

### Упражнение 5: Исправление ошибки

**Задание:**
1. Создайте файл с ошибкой
2. Сделайте коммит
3. Исправьте ошибку
4. Сделайте новый коммит
5. Посмотрите разницу между коммитами

**Решение:**
```bash
# 1. Создать файл с ошибкой
echo "def calculatre(): pass" > calculator.py

# 2. Коммит
git add calculator.py
git commit -m "Add calculator (with typo)"

# 3. Исправить ошибку
echo "def calculate(): pass" > calculator.py

# 4. Коммит исправления
git add calculator.py
git commit -m "Fix typo in calculator function name"

# 5. Посмотреть последние 2 коммита
git log --oneline -2

# 6. Посмотреть что изменилось
git diff HEAD~1 HEAD
```

---

## Работа с ROS 2 проектом: Best Practices

### Структура коммитов для курса

**Рекомендуемая схема:**

```bash
# После каждого занятия
git add .
git commit -m "Lesson 3: Add Publisher and Subscriber nodes"
git push origin main

# После выполнения домашнего задания
git add .
git commit -m "Homework 3: Traffic light system complete"
git push origin main

# Если делаете дополнительное задание
git checkout -b homework-3-extra
# ... работаете ...
git add .
git commit -m "Extra: Custom message for robot status"
git push -u origin homework-3-extra
```

### Организация репозитория

```
robotics-course/
├── README.md                    # Описание проекта
├── .gitignore                   # Игнорируемые файлы
├── docs/                        # Документация
│   ├── lesson-1-notes.md
│   ├── lesson-2-notes.md
│   └── homework-guidelines.md
├── src/                         # Исходный код ROS 2
│   └── my_robot_controller/
│       ├── my_robot_controller/
│       │   ├── __init__.py
│       │   ├── robot_news_station.py
│       │   └── smartphone.py
│       ├── package.xml
│       └── setup.py
└── scripts/                     # Полезные скрипты
    └── setup_environment.sh
```

### Примеры хороших коммитов для курса

```bash
git commit -m "Lesson 1: Setup Docker container and first node"
git commit -m "Lesson 2: Add VS Code configuration and colcon setup"
git commit -m "Lesson 3: Implement Publisher/Subscriber pattern"

git commit -m "Fix: Resolve subscriber callback error"
git commit -m "Refactor: Improve publisher code structure"
git commit -m "Docs: Add README for lesson 3"

git commit -m "HW 3.1: Traffic light system with pedestrian"
git commit -m "HW 3.2: Number counter with sum tracking"
git commit -m "HW 3.3: Battery monitor with warnings"
```

---

## Командная работа в Git

### Работа в команде 2-3 человека

**Рекомендуемый workflow:**

#### Вариант 1: Все работают в main (для начинающих)

```bash
# Перед началом работы
git pull origin main

# Работаете...

# Часто коммитьте
git add .
git commit -m "Описание"

# Перед push - получите последние изменения
git pull origin main

# Если конфликты - разрешите

# Отправьте свои изменения
git push origin main
```

**Правила:**
- Каждый работает над РАЗНЫМИ файлами
- Часто делайте pull (каждые 30 минут)
- Коммитьте маленькими порциями
- Общайтесь, кто над чем работает

#### Вариант 2: Каждый в своей ветке (рекомендуется)

```bash
# Студент 1: работает над узлом camera
git checkout -b feature-camera-node
# ... работает ...
git commit -m "Add camera node"
git push -u origin feature-camera-node

# Студент 2: работает над узлом lidar
git checkout -b feature-lidar-node
# ... работает ...
git commit -m "Add lidar node"
git push -u origin feature-lidar-node

# Когда оба готовы - сливаем в main
git checkout main
git merge feature-camera-node
git merge feature-lidar-node
git push origin main
```

### Распределение задач

**Пример для команды из 3 человек:**

**Задание:** Создать систему мониторинга робота

**Разделение:**
- **Студент A:** `battery_monitor.py` (ветка: `feature-battery`)
- **Студент B:** `temperature_monitor.py` (ветка: `feature-temperature`)
- **Студент C:** `status_display.py` (ветка: `feature-display`)

**Workflow:**
```bash
# Все трое:
git checkout main
git pull origin main

# Студент A:
git checkout -b feature-battery
# ... работает над battery_monitor.py ...
git push -u origin feature-battery

# Студент B:
git checkout -b feature-temperature
# ... работает над temperature_monitor.py ...
git push -u origin feature-temperature

# Студент C:
git checkout -b feature-display
# ... работает над status_display.py ...
git push -u origin feature-display

# Когда все готовы - один человек (например, A) сливает:
git checkout main
git merge feature-battery
git merge feature-temperature
git merge feature-display
git push origin main

# Остальные обновляют свои main:
git checkout main
git pull origin main
```

---

## Словарь терминов Git

| Термин | Значение | Аналогия |
|--------|----------|----------|
| **Repository** | Хранилище кода с историей | Папка с файлом сохранений игры |
| **Commit** | Точка сохранения | Save point в игре |
| **Push** | Отправить на сервер | Загрузить сохранение в облако |
| **Pull** | Получить с сервера | Скачать сохранение из облака |
| **Branch** | Ветка разработки | Параллельная вселенная |
| **Merge** | Слияние веток | Объединить две версии |
| **Clone** | Скопировать репозиторий | Скачать проект целиком |
| **Fork** | Создать свою копию | Взять чужой проект и доработать |
| **Staging Area** | Подготовка к коммиту | Корзина перед покупкой |
| **Working Directory** | Ваша рабочая папка | Ваш стол с документами |
| **Remote** | Удалённый сервер | GitLab/GitHub |
| **Origin** | Имя основного сервера | Контакт "GitLab сервер" |
| **HEAD** | Текущая позиция | Где вы сейчас находитесь |
| **Conflict** | Конфликт изменений | Два человека изменили одно место |

---

## Частые вопросы (FAQ)

### Вопрос 1: Когда делать commit?

**Ответ:**
- ✅ Каждый раз, когда что-то работает
- ✅ После добавления новой функции
- ✅ После исправления бага
- ✅ В конце рабочей сессии
- ❌ Не делайте commit, если код не компилируется/не работает

**Правило:** Коммит = логическая единица работы.

### Вопрос 2: Что писать в сообщении коммита?

**Ответ:**
```bash
# ✅ Хорошо:
git commit -m "Add subscriber for battery status"
git commit -m "Fix division by zero in speed calculation"
git commit -m "Update README with installation steps"

# ❌ Плохо:
git commit -m "changes"
git commit -m "stuff"
git commit -m "asdf"
git commit -m "!!!finally!!!"
```

**Шаблон:** `[Глагол] [что сделано]`

### Вопрос 3: Как часто делать push?

**Ответ:**
- Минимум в конце каждого дня
- После завершения задачи/фичи
- Перед уходом с работы/учёбы
- Когда хотите поделиться кодом с командой

### Вопрос 4: Что делать, если забыл, на какой ветке я?

**Ответ:**
```bash
git branch

# Текущая ветка будет отмечена звёздочкой:
  feature-battery
* main           ← вы здесь
  feature-camera
```

### Вопрос 5: Можно ли удалить коммит?

**Ответ:**
Да, но осторожно:
```bash
# Отменить последний коммит (но сохранить изменения)
git reset HEAD~1

# Удалить последний коммит И изменения (опасно!)
git reset --hard HEAD~1
```

**НО:** Если уже сделали push - сложнее!

### Вопрос 6: Как посмотреть, что изменилось в файле?

**Ответ:**
```bash
# Что изменилось (но ещё не в staging)
git diff

# Что изменилось в конкретном файле
git diff filename.py

# Что изменилось в staging area
git diff --staged
```

### Вопрос 7: Случайно удалил файл, как вернуть?

**Ответ:**
```bash
# Если файл был закоммичен
git restore filename.py

# Или
git checkout HEAD -- filename.py
```

### Вопрос 8: Хочу временно спрятать изменения

**Ответ:**
```bash
# Спрятать все изменения
git stash

# Посмотреть что спрятано
git stash list

# Вернуть спрятанное
git stash pop

# Удалить спрятанное
git stash drop
```

**Когда использовать:**
Хотите переключиться на другую ветку, но текущие изменения не готовы для коммита.

---

## Чек-лист ежедневной работы

### Начало дня
```bash
☐ cd ~/ros2_ws
☐ git status                 # Проверить состояние
☐ git pull origin main       # Получить последние изменения
☐ Начать работу
```

### В процессе работы
```bash
☐ Написали код
☐ Протестировали
☐ git status                 # Что изменилось
☐ git add .                  # Добавить изменения
☐ git commit -m "..."        # Сохранить
☐ Повторять каждые 30-60 минут
```

### Конец дня
```bash
☐ git status                 # Всё ли сохранено
☐ git log --oneline -5       # Проверить коммиты
☐ git push origin main       # Отправить на сервер
```

### Перед сдачей домашнего задания
```bash
☐ Весь код работает
☐ Все файлы добавлены в Git
☐ Есть .gitignore
☐ Есть README.md с описанием
☐ git status                 # Ничего не осталось uncommitted
☐ git log --oneline          # Проверить историю
☐ git push origin main       # Отправить финальную версию
```

---

## Полезные ресурсы

### Официальная документация
- **Git Documentation:** https://git-scm.com/doc
- **GitLab Docs:** https://docs.gitlab.com/

### Интерактивное обучение
- **Learn Git Branching:** https://learngitbranching.js.org/?locale=ru_RU
- **GitHub Skills:** https://skills.github.com/
- **Git How To (RU):** https://githowto.com/ru

### Шпаргалки
- **Git Cheat Sheet (Atlassian):** https://www.atlassian.com/git/tutorials/atlassian-git-cheatsheet
- **GitHub Cheat Sheet:** https://education.github.com/git-cheat-sheet-education.pdf

### Видео
- **The Net Ninja - Git Tutorial:** https://www.youtube.com/playlist?list=PL4cUxeGkcC9goXbgTDQ0n_4TBzOO0ocPR

### Книги
- **Pro Git (бесплатно онлайн):** https://git-scm.com/book/ru/v2

---

## Практические задания для закрепления

### Задание 1: Создайте свою историю коммитов

1. Создайте папку `git-story`
2. Создайте 5 файлов: `chapter1.txt` ... `chapter5.txt`
3. В каждом напишите по предложению
4. Сделайте отдельный коммит для каждого файла
5. Посмотрите историю с помощью `git log --oneline`

### Задание 2: Практика с ветками

1. Создайте ветку `feature-hero`
2. Добавьте файл `hero.txt` с описанием героя
3. Создайте ветку `feature-villain`
4. Добавьте файл `villain.txt` с описанием злодея
5. Слейте обе ветки в `main`

### Задание 3: Работа с GitLab

1. Создайте репозиторий `git-practice` на GitLab
2. Подключите локальный проект
3. Сделайте 3 коммита с разными файлами
4. Отправьте всё на GitLab
5. Сделайте изменение через веб-интерфейс GitLab
6. Получите это изменение на локальный компьютер

### Задание 4: Разрешение конфликта

1. Создайте файл `config.py` с переменной
2. Сделайте коммит
3. Создайте ветку `version-a`, измените переменную
4. Вернитесь в `main`, создайте ветку `version-b`
5. Измените ту же переменную по-другому
6. Попробуйте слить `version-a` в `version-b`
7. Разрешите конфликт

### Задание 5: Командная работа (с товарищем)

1. Один создаёт репозиторий на GitLab
2. Добавляет второго как collaborator
3. Оба клонируют репозиторий
4. Каждый создаёт свою ветку и файл
5. Оба делают push
6. Один сливает обе ветки в main

---

## Итоговая памятка

### 5 Главных команд Git

```bash
git status    # Проверить состояние (используйте постоянно!)
git add .     # Подготовить все изменения
git commit    # Сохранить изменения
git push      # Отправить на сервер
git pull      # Получить с сервера
```

### 3 Золотых правила

1. **Часто проверяйте `git status`**
   - Перед добавлением файлов
   - После добавления файлов
   - Перед коммитом
   - После коммита

2. **Делайте маленькие, логические коммиты**
   - Один коммит = одна задача
   - Пишите понятные сообщения
   - Коммитьте работающий код

3. **Часто синхронизируйтесь с сервером**
   - Pull в начале работы
   - Push в конце работы
   - Push после каждой важной фичи

### Что делать, если страшно

```bash
# Перед любым рискованным действием:

# 1. Проверьте статус
git status

# 2. Посмотрите историю
git log --oneline

# 3. Создайте резервную ветку
git branch backup-$(date +%Y%m%d)

# 4. Делайте что планировали

# 5. Если что-то пошло не так:
git checkout backup-20241110
```

---

## Поддержка

Если что-то не работает или непонятно:

1. **Прочитайте сообщение об ошибке** - Git обычно подсказывает решение
2. **Проверьте `git status`** - он покажет текущее состояние
3. **Посмотрите в это руководство** - возможно, проблема уже описана
4. **Спросите товарища** - у него могла быть та же проблема
5. **Спросите преподавателя** - лучше спросить, чем сломать код

**Помните:** Git создан, чтобы защищать ваш код, а не усложнять жизнь!

---

## Заключение

Git кажется сложным только в начале. После нескольких дней практики команды `add`, `commit`, `push`, `pull` станут такими же естественными, как `cd` и `ls`.

**Главное:**
- ✅ Практикуйтесь ежедневно
- ✅ Не бойтесь ошибок (Git можно "откатить")
- ✅ Читайте сообщения Git'а внимательно
- ✅ Задавайте вопросы

**Успехов в освоении Git!** 🚀