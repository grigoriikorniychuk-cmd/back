#!/bin/bash

# Скрипт для запуска синхронизации транскрипций в Docker контейнере medai-api

echo "=========================================="
echo "🚀 Синхронизация транскрипций с AmoCRM"
echo "=========================================="
echo ""

# Шаг 1: Скопировать скрипт в контейнер
echo "📦 Копирование скрипта в контейнер medai-api..."
docker cp sync_transcriptions_server.py medai-api:/app/

if [ $? -ne 0 ]; then
    echo "❌ Ошибка копирования скрипта в контейнер"
    exit 1
fi

echo "✅ Скрипт скопирован"
echo ""

# Шаг 2: Запустить скрипт внутри контейнера
echo "🔄 Запуск синхронизации..."
echo "⚠️  Это займёт ~18 минут для 2194 транскрипций"
echo ""

docker exec -it medai-api python3 /app/sync_transcriptions_server.py

echo ""
echo "✅ Готово!"
