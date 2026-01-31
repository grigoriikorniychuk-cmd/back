# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Обзор проекта

MedAI Backend - FastAPI приложение для обработки звонков из AmoCRM с функционалом транскрибации через ElevenLabs и AI-анализа через OpenAI. Проект включает Telegram-бота для генерации отчётов.

**Стек**: Python 3.12, FastAPI, MongoDB, PostgreSQL, Docker, aiogram, ElevenLabs API, OpenAI API

## Команды для разработки

### Запуск локально
```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск с авто-перезагрузкой
python run.py
# или
uvicorn run:app --host 127.0.0.1 --port 8001 --reload
```

### Запуск в Docker
```bash
# Запуск всех сервисов
docker-compose up -d

# Просмотр логов
docker-compose logs -f api
docker-compose logs -f telegram-bot

# Перезапуск конкретного сервиса
docker-compose restart api

# Остановка
docker-compose down
```

### Тестирование
```bash
# Запуск всех тестов
pytest

# Запуск конкретного теста
pytest tests/test_autodetect_conversion_config.py

# Запуск с выводом
pytest -v -s

# Тесты конверсий (важные)
pytest tests/test_full_conversion_check.py
```

### Форматирование кода
```bash
# Black (настройки в pyproject.toml)
black .

# Проверка без изменений
black --check .
```

## Архитектура проекта

### Основной поток данных

```
AmoCRM Events API
  → /api/calls-events/export (calls_events.py)
  → detect_conversion_config()
  → enrich_calls_with_conversion()
  → MongoDB collection 'calls'
  → /api/calls/transcribe
  → ElevenLabs API (транскрибация)
  → amo_sync_service.py (синхронизация заметок)
  → /api/call-analysis/analyze
  → OpenAI API (анализ)
  → MongoDB (обновление)
```

### Структура директорий

```
app/
├── routers/          # API эндпоинты
│   ├── calls_events.py       # ⭐ Основной роутер синхронизации звонков
│   ├── calls.py              # ⭐ Транскрибация и скачивание аудио
│   ├── call_reports.py       # Генерация отчётов
│   ├── admin.py              # Административные эндпоинты
│   └── clinics.py            # Управление клиниками и лимитами
├── services/        # Бизнес-логика
│   ├── mongodb_service.py            # ⭐ Работа с MongoDB
│   ├── transcription_service.py      # ⭐ ElevenLabs интеграция
│   ├── amo_sync_service.py           # ⭐ Синхронизация с AmoCRM
│   ├── call_analysis_service_new.py  # ⭐ AI анализ через OpenAI
│   ├── call_report_service_new.py    # Генерация PDF/Excel отчётов
│   └── clinic_limits_service.py      # Лимиты транскрибации
├── models/          # Pydantic модели
├── settings/        # Конфигурация приложения
└── utils/           # Вспомогательные функции

bot/                 # Telegram бот (aiogram)
├── handlers/        # Обработчики команд
├── keyboards/       # Клавиатуры бота
└── config/          # Конфигурация бота

scripts/             # Утилитарные скрипты
tests/               # Тесты
```

### Активные API эндпоинты (в продакшене)

**Синхронизация звонков:**
- `POST /api/calls-events/export` - Основной метод синхронизации через AmoCRM Events API
- `POST /api/calls-parallel-bulk/sync-by-date` - Массовая параллельная синхронизация

**Транскрибация:**
- `POST /api/calls/transcribe` - Скачивание + транскрибация через ElevenLabs
- `GET /api/calls/download-audio/{call_id}` - Скачивание аудиофайла

**Анализ:**
- `POST /api/call-analysis/analyze` - AI анализ транскрипций

**Отчёты:**
- `POST /api/call-reports/generate` - Генерация PDF/Excel отчётов
- `POST /api/admin-reports/generate` - Отчёты по администраторам

**Управление:**
- `GET /api/status` - Статус API
- `/api/clinics/*` - Управление клиниками и лимитами

## Ключевые концепции

### 1. Конфигурация конверсий (Conversion Config)

Каждая клиника имеет свою конфигурацию определения конверсий в MongoDB (`clinics.conversion_config`):

```python
{
  "pipeline_primary_id": int,        # ID основной воронки
  "status_primary_booked_id": int,   # ID статуса "записан"
  "pipeline_secondary_id": int,      # ID вторичной воронки
  "status_secondary_booked_id": int, # ID статуса во вторичной воронке
  "confirmation_field_id": int,      # ID поля подтверждения
  "confirmation_enum_id": int,       # ID значения подтверждения
  "detected_at": datetime,
  "manually_overridden": bool
}
```

Автоматическая детекция выполняется в `calls_events.py:detect_conversion_config()`.

### 2. Структура документа звонка в MongoDB

Коллекция `calls`:
```python
{
  "note_id": int,                    # ID заметки в AmoCRM
  "lead_id": int,                    # ID сделки
  "contact_id": int,                 # ID контакта
  "client_id": str,                  # UUID клиники
  "phone": str,
  "administrator": str,
  "call_type": {
    "direction": "incoming/outgoing",
    "status": str
  },
  "created_date": datetime,
  "created_date_for_filtering": str, # YYYY-MM-DD

  # Метрики
  "metrics": {
    "duration": int,                 # секунды
    "conversion": bool               # ⭐ конверсия или нет
  },
  "conversion_type": str,            # ⭐ тип конверсии

  # Транскрибация
  "filename_audio": str,
  "filename_transcription": str,
  "transcription_status": "pending/in_progress/success/failed",

  # Синхронизация с AmoCRM
  "amo_transcription_synced": bool,
  "amo_transcription_note_id": int,
  "amo_transcription_synced_at": datetime,

  # Анализ
  "analysis_status": "pending/success/failed",
  "analysis": {...}
}
```

### 3. Лимиты транскрибации

Каждая клиника имеет месячные лимиты транскрибации (управляется через `clinic_limits_service.py`):

```python
{
  "limits": {
    "monthly_transcription_quota": int,  # лимит в месяц
    "used_this_month": int,              # использовано
    "last_reset": datetime               # дата сброса
  }
}
```

### 4. Прокси для скачивания аудио

RT URLs требуют SOCKS5 прокси. Настройки в `.env`:
```
PROXY_ENABLED=true
PROXY_HOST=166.88.9.236
PROXY_PORT=62127
PROXY_TYPE=socks5
```

## Переменные окружения

Основные переменные в `.env`:

```bash
# API ключи
EVENLABS=...              # ElevenLabs API key
OPENAI=...                # OpenAI API key
LANGCHAIN=...             # LangChain API key

# MongoDB
MONGODB_URI=mongodb://mongodb:27017/
MONGODB_NAME=medai

# Telegram Bot
BOT_TOKEN=...
API_BASE_URL=https://api.mlab-electronics.ru/api

# AmoCRM
CLIENT_ID=...
API_KEY=...

# Прокси (для скачивания аудио с RT)
PROXY_ENABLED=true
PROXY_HOST=...
PROXY_PORT=...
PROXY_USERNAME=...
PROXY_PASSWORD=...
PROXY_TYPE=socks5
```

## Важные замечания

### Конверсии
- Логика определения конверсий в `calls_events.py:enrich_calls_with_conversion()`
- Автодетекция конфигурации в `detect_conversion_config()` анализирует первые 100 звонков клиники
- Конфигурацию можно переопределить вручную через `clinics` API

### Транскрибация
- Использует ElevenLabs Speech-to-Text с diarization (разделение говорящих)
- Аудио сохраняется в `app/data/audio/`
- Транскрипции в `app/data/transcription/`
- После транскрибации автоматически синхронизируется с AmoCRM как заметка
- Проверяйте лимиты клиники перед транскрибацией

### Работа с MongoDB
- Всегда используйте `mongodb_service.py` для работы с БД
- Основные коллекции: `calls`, `clinics`, `tokens`
- Для фильтрации по датам используйте поле `created_date_for_filtering` (строка YYYY-MM-DD)

### AmoCRM API
- Базовая работа через `amo_service.py`
- Токены хранятся в MongoDB коллекции `tokens`
- Автообновление токенов при истечении
- События получаются через `/api/v4/events` (не webhook!)

### Docker окружение
- API на порту `8001`
- MongoDB на порту `27018` (хост), `27017` (внутри Docker)
- PostgreSQL на порту `5432` (для метрик)
- Prometheus на порту `9090`

## Документация проекта

- `CURRENT_ARCHITECTURE.md` - детальная архитектура и активные эндпоинты
- `REFACTORING_GUIDE.md` - план рефакторинга и очистки кода
- `changelog.md` - история изменений
- `docs/` - дополнительная документация

## Правила разработки (из .cursor/rules)

### Работа с задачами
Проект использует Task Master для управления задачами:
- Используйте MCP сервер для интеграции с AI-инструментами
- CLI команды: `task-master list`, `task-master next`, `task-master show <id>`
- Всегда логируйте прогресс через `task-master update-subtask`
- Перед завершением задачи обновляйте правила в `.cursor/rules/`

### Структура файлов
- Используйте `[filename](mdc:path/to/file)` для ссылок в документации
- Всегда показывайте примеры DO и DON'T в коде
- Обновляйте rules при появлении новых паттернов

## Известные проблемы

1. **Старые тестовые скрипты** - в корне много `test_*.py`, `check_*.py`, `debug_*.py` файлов - они могут быть устаревшими
2. **Дублирующиеся сервисы** - есть `call_report_service.py` (старый) и `call_report_service_new.py` (активный)
3. **Неиспользуемые роутеры** - некоторые роутеры в `app/routers/` не зарегистрированы в `run.py`
4. **JSON файлы результатов** - в корне много `*.json` файлов с результатами тестов

См. `REFACTORING_GUIDE.md` для деталей по очистке.

## Типичные задачи

### Добавить новый эндпоинт
1. Создать роутер в `app/routers/`
2. Создать/использовать сервис в `app/services/`
3. Зарегистрировать роутер в `run.py`
4. Обновить `CURRENT_ARCHITECTURE.md`

### Изменить логику конверсий
1. Проверить текущую конфигурацию в `clinics.conversion_config`
2. Изменить логику в `calls_events.py:enrich_calls_with_conversion()`
3. Запустить тест: `pytest tests/test_full_conversion_check.py`
4. Обновить документацию

### Добавить новый тип отчёта
1. Изменить `call_report_service_new.py` или `call_admin_report_service.py`
2. Добавить роут в `call_reports.py`
3. Обновить Telegram бот в `bot/handlers/` если нужен доступ из бота

### Отладка транскрибации
1. Проверить логи: `docker-compose logs -f api`
2. Проверить аудио файл в `app/data/audio/`
3. Проверить лимиты клиники в MongoDB
4. Тест прокси: `pytest tests/test_socks5.py`

### Работа с базой данных
```python
# Всегда используйте mongodb_service
from app.services.mongodb_service import mongodb_service

# Получить звонок
call = await mongodb_service.get_one("calls", {"note_id": note_id})

# Обновить звонок
await mongodb_service.update_one(
    "calls",
    {"note_id": note_id},
    {"$set": {"transcription_status": "success"}}
)

# Получить клинику
clinic = await mongodb_service.get_one("clinics", {"_id": client_id})
```
