# MedAI Backend

FastAPI-приложение для обработки звонков клиник из AmoCRM: транскрибация через ElevenLabs, AI-анализ через OpenAI, отчёты и Telegram-бот.

## Стек

- **Python 3.12**, FastAPI, uvicorn
- **MongoDB** — основное хранилище (звонки, клиники, токены)
- **PostgreSQL** — метрики для DataLens
- **Docker Compose** — оркестрация сервисов
- **aiogram** — Telegram-бот
- **ElevenLabs API** — транскрибация с diarization
- **OpenAI API** — AI-анализ звонков

## Структура проекта

```
app/
├── routers/                          # API эндпоинты
│   ├── calls_events.py               # Синхронизация звонков через AmoCRM Events API
│   ├── calls.py                      # Транскрибация и скачивание аудио
│   ├── call_reports.py               # Генерация PDF/Excel отчётов
│   ├── clinics.py                    # Управление клиниками и лимитами
│   ├── classification_analysis.py    # AI-анализ звонков
│   ├── calls_parallel_bulk.py        # Массовая параллельная синхронизация
│   ├── work_schedules.py             # Графики работы администраторов
│   ├── postgres_sync.py              # Синхронизация MongoDB → PostgreSQL
│   └── admin.py                      # Административные эндпоинты
├── services/                         # Бизнес-логика
│   ├── mongodb_service.py            # Работа с MongoDB
│   ├── transcription_service.py      # ElevenLabs интеграция
│   ├── amo_sync_service.py           # Синхронизация с AmoCRM
│   ├── call_analysis_service_new.py  # AI-анализ через OpenAI
│   ├── call_report_service_new.py    # Генерация отчётов
│   └── clinic_limits_service.py      # Лимиты транскрибации
├── middleware/                       # Middleware
│   └── api_key_auth.py               # Аутентификация по API ключу
├── models/                           # Pydantic модели
├── settings/                         # Конфигурация
└── utils/                            # Утилиты

bot/                                  # Telegram-бот (aiogram)
├── handlers/                         # Обработчики команд
├── keyboards/                        # Клавиатуры
└── config/                           # Конфигурация бота

scripts/                              # Cron-скрипты
├── auto_sync_all_clinics.py          # Ежедневная синхронизация всех клиник
└── daily_sync.py                     # Синхронизация одной клиники

tests/                                # Тесты
```

## Основной поток данных

```
AmoCRM Events API
  → POST /api/calls-events/export
  → detect_conversion_config()
  → enrich_calls_with_conversion()
  → MongoDB (коллекция calls)
  → POST /api/calls/transcribe
  → ElevenLabs API (транскрибация + diarization)
  → amo_sync_service (синхронизация заметок в AmoCRM)
  → POST /api/call-analysis/analyze
  → OpenAI API (анализ)
  → MongoDB (обновление результата)
```

## Запуск

### Docker (продакшен)

```bash
docker-compose up -d
```

Сервисы:
| Сервис | Порт (хост) | Описание |
|--------|-------------|----------|
| api | 8001 | FastAPI |
| mongodb | 27018 | MongoDB |
| postgres | 5432 | PostgreSQL |
| telegram-bot | — | Telegram-бот |
| prometheus | 9090 | Мониторинг |
| pgadmin | 5050 | pgAdmin |

### Локально

```bash
pip install -r requirements.txt
python run.py
```

## Переменные окружения (.env)

```bash
# API
API_KEY=...                # Ключ для доступа к API (X-API-Key header)

# Внешние сервисы
EVENLABS=...               # ElevenLabs API key
OPENAI=...                 # OpenAI API key

# MongoDB
MONGODB_URI=mongodb://mongodb:27017/
MONGODB_NAME=medai

# PostgreSQL
POSTGRES_USER=admin
POSTGRES_PASSWORD=...
POSTGRES_DB=medai_metrics

# Telegram
BOT_TOKEN=...
API_BASE_URL=https://api.mlab-electronics.ru/api

# AmoCRM
CLIENT_ID=...

# Прокси (для скачивания аудио)
PROXY_ENABLED=true
PROXY_HOST=...
PROXY_PORT=...
PROXY_TYPE=socks5
```

## API-аутентификация

Все эндпоинты (кроме `/api/status`, `/docs`, `/redoc`) требуют заголовок:

```
X-API-Key: <значение из .env>
```

Swagger UI (`/docs`) имеет кнопку Authorize для ввода ключа.

## Тесты

```bash
pytest
pytest tests/test_full_conversion_check.py -v
```

## Основные коллекции MongoDB

- **calls** — звонки с метриками, транскрипциями и анализом
- **clinics** — клиники с настройками конверсий и лимитами
- **tokens** — OAuth-токены AmoCRM
- **work_schedules** — графики работы администраторов
- **administrators** — администраторы клиник
