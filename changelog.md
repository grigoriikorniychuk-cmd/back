# Changelog

## 2026-01-29 — Безопасность, очистка, рефакторинг

### Безопасность

- Добавлен API Key middleware (`app/middleware/api_key_auth.py`) — все эндпоинты кроме `/api/status`, `/docs`, `/redoc` требуют заголовок `X-API-Key`
- Добавлена OpenAPI security scheme — кнопка Authorize в Swagger UI
- Telegram-бот (`bot/utils/api.py`) — все запросы к API теперь отправляют `X-API-Key`
- Cron-скрипт `scripts/daily_sync.py` — добавлен `X-API-Key` в заголовки
- Cron-скрипт `scripts/auto_sync_all_clinics.py` — добавлен `X-API-Key` через httpx default headers
- `docker-compose.yml` — подготовлена MongoDB аутентификация (`MONGO_INITDB_ROOT_USERNAME`/`PASSWORD`) для нового сервера

### Удалено (мусор из корня)

- `test_prompt.txt`, `test_prompt_old.txt`, `test_prompt2.txt` — старые промпты для анализа
- `check_single_call.py`, `debug_admin_issue.py`, `test_admin_prompt.py`, `test_fuzzy_simple.py`, `test_single_call.py`, `test_sync_debug.py` — отладочные скрипты
- `api.json`, `response_1758128688118.json` — результаты тестов
- `fix_stuck_transcriptions.py` — одноразовый фикс-скрипт
- `schedule_postgres_sync.py` — одноразовый скрипт синхронизации PostgreSQL
- `RECALCULATE_ADMINS_GUIDE.md` — устаревшая инструкция
- `CURRENT_ARCHITECTURE.md` — устаревший документ (заменён на `docs/ARCHITECTURE.md`)

### Удалено из Docker

- Сервис `prometheus` — не использовался
- Сервис `mongo-exporter` — нужен был только для Prometheus
- Volume `prometheus_data`
- Exporter-переменные из сервиса `api`

### Рефакторинг

- `amo_credentials.py` перенесён из корня в `app/services/amo_credentials.py`
- Обновлены импорты в 6 файлах: `app/routers/admin.py`, `app/routers/calls.py`, `app/routers/calls_parallel.py`, `app/routers/calls_parallel_bulk.py`, `app/services/amo_service.py`, `app/services/amo_sync_service.py`
- В корне оставлена обёртка для обратной совместимости тестов

### Документация

- Создан `README.md` — актуальная структура проекта, стек, эндпоинты, инструкции по запуску
- Создан `docs/ARCHITECTURE.md` — детальная архитектура, сервисы, Docker, коллекции MongoDB
