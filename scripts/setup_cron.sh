#!/bin/bash
# Скрипт для настройки cron-задачи для ежедневной синхронизации

# Путь к Python-интерпретатору (используем тот же, что и в виртуальном окружении)
PYTHON_PATH=$(which python3)

# Путь к директории проекта
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Путь к скрипту
SCRIPT_PATH="$PROJECT_DIR/scripts/daily_sync.py"

# Путь к лог-файлу
LOG_FILE="$PROJECT_DIR/logs/daily_sync.log"

# Создаем директорию для логов, если её нет
mkdir -p "$(dirname "$LOG_FILE")"

# Создаем временный файл для cron-задачи
CRON_TEMP_FILE=$(mktemp)

# Получаем текущие задачи crontab
crontab -l > "$CRON_TEMP_FILE" 2>/dev/null || true

# Удаляем старые версии нашей задачи, если они есть
sed -i.bak '/daily_sync\.py/d' "$CRON_TEMP_FILE"

# Добавляем новую задачу (ежедневно в 00:00)
# Используем nohup для того, чтобы задача продолжала работать после выхода из терминала
# и перенаправляем вывод в лог-файл
CRON_JOB="0 0 * * * cd $PROJECT_DIR && $PYTHON_PATH $SCRIPT_PATH >> $LOG_FILE 2>&1"

echo "Добавляем задачу в cron:"
echo "$CRON_JOB"
echo ""

# Добавляем задачу в crontab
echo "$CRON_JOB" >> "$CRON_TEMP_FILE"

# Устанавливаем обновленный crontab
crontab "$CRON_TEMP_FILE"

# Удаляем временный файл
rm -f "$CRON_TEMP_FILE"

echo "Cron задача успешно добавлена!"
echo "Логи будут записываться в: $LOG_FILE"
echo ""
echo "Текущие задачи crontab:"
crontab -l
