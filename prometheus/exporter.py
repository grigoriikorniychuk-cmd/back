import logging
import os
import pymongo
from prometheus_client import Gauge, CollectorRegistry, start_http_server
from prometheus_client.core import REGISTRY #, PROCESS_COLLECTOR, PLATFORM_COLLECTOR
from datetime import datetime, timedelta, timezone, date # Добавлена 'date'
import time

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Параметры подключения к MongoDB из переменных окружения
MONGO_URI = os.getenv("MONGO_URI_EXPORTER", "mongodb://localhost:27017/")
DB_NAME = os.getenv("MONGO_DB_NAME_EXPORTER", "medai")
COLLECTION_NAME = os.getenv("MONGO_COLLECTION_NAME_EXPORTER", "calls")
EXPORTER_PORT = int(os.getenv("EXPORTER_PORT", 9876))

# Общие метки для большинства метрик
COMMON_LABELS = ["client_id", "subdomain", "call_direction", "source", "administrator"]
# Новые метки для анализа по типам звонков
NEW_LABELS_CALL_TYPE = COMMON_LABELS + ["call_type", "date_for_metric"]


class MongoMetricsCollector:
    def __init__(self):
        self.registry = CollectorRegistry()
        try:
            self.client = pymongo.MongoClient(MONGO_URI)
            self.db = self.client[DB_NAME]
            self.calls_collection = self.db[COLLECTION_NAME]
            self.client.admin.command('ping')
            logging.info(f"Successfully connected to MongoDB: {MONGO_URI}")

            # Определяем все метрики здесь, один раз
            self.g_calls_count = Gauge(
                "medai_daily_calls_count",
                "Number of calls for the previous day",
                ["client_id", "subdomain", "call_direction", "source", "administrator", "transcription_status"],
                registry=self.registry
            )
            self.g_calls_with_processing_speed_count = Gauge(
                "medai_daily_calls_with_processing_speed_count",
                "Number of calls with processing_speed > 0 for the previous day per common labels",
                COMMON_LABELS,
                registry=self.registry
            )
            self.g_total_calls_duration_sum = Gauge(
                "medai_daily_calls_duration_seconds_sum",
                "Total duration of calls for the previous day in seconds per common labels",
                COMMON_LABELS,
                registry=self.registry
            )
            self.g_total_calls_processing_speed_sum = Gauge(
                "medai_daily_calls_processing_speed_seconds_sum",
                "Total processing speed of calls for the previous day in seconds per common labels",
                COMMON_LABELS,
                registry=self.registry
            )
            self.g_total_calls_for_group_count = Gauge(
                "medai_daily_calls_total_for_group_count",
                "Total number of calls for the previous day per common labels",
                COMMON_LABELS,
                registry=self.registry
            )
            self.g_converted_calls_for_group_count = Gauge(
                "medai_daily_converted_calls_for_group_count",
                "Number of converted calls for the previous day per common labels",
                COMMON_LABELS,
                registry=self.registry
            )
            self.g_overall_score_sum = Gauge(
                "medai_daily_overall_score_for_group_sum",
                "Sum of overall scores for the previous day per common labels",
                COMMON_LABELS,
                registry=self.registry
            )
            self.g_scored_calls_for_group_count = Gauge(
                "medai_daily_scored_calls_for_group_count",
                "Number of calls with an overall score for the previous day per common labels",
                COMMON_LABELS,
                registry=self.registry
            )

            # <<< START UNIFIED METRICS FOR CRITERIA ANALYSIS BY CALL TYPE >>>
            self.g_criterion_score_sum = Gauge(
                'medai_criterion_score_sum',
                'Sum of scores for a specific criterion and call type for a day',
                COMMON_LABELS + ['criterion_name', 'date', 'week_start_date', 'call_type'],
                registry=self.registry
            )
            self.g_criterion_scored_calls_count = Gauge(
                'medai_criterion_scored_calls_count',
                'Count of scored calls for a specific criterion and call type for a day',
                COMMON_LABELS + ['criterion_name', 'date', 'week_start_date', 'call_type'],
                registry=self.registry
            )
            # <<< END UNIFIED METRICS FOR CRITERIA ANALYSIS BY CALL TYPE >>>

        except Exception as e:
            logging.error(f"Failed to connect to MongoDB or define Prometheus gauges: {e}")
            self.calls_collection = None
            # Если метрики не могут быть созданы, self.registry может остаться пустым
            # или можно установить флаг, чтобы collect() не пытался их использовать.

    def collect(self):
        if self.calls_collection is None:
            logging.warning("MongoDB connection not available. Skipping metrics collection.")
            return

        CRITERIA_FIELDS = [
            "greeting", "patient_name", "needs_identification", "service_presentation",
            "clinic_presentation", "doctor_presentation", "patient_booking", "clinic_address",
            "passport", "price", "expertise", "next_step", "appointment",
            "emotional_tone", "speech", "initiative"
        ]

        CRITERIA_DISPLAY_NAMES = {
            "greeting": "01. Приветствие",
            "patient_name": "02. Имя пациента",
            "needs_identification": "03. Потребность",
            "service_presentation": "04. Презентация услуги",
            "clinic_presentation": "05. Презентация клиники",
            "doctor_presentation": "06. Презентация врача",
            "patient_booking": "07. Запись",
            "clinic_address": "08. Адрес клиники",
            "passport": "09. Паспорт",
            "price": "10. Цена ОТ",
            "expertise": "11. Экспертность",
            "next_step": "12. Следующий шаг",
            "appointment": "13. Записался на прием",
            "emotional_tone": "14. Эмоциональный окрас",
            "speech": "15. Речь",
            "initiative": "16. Инициатива"
        }

        # Определяем недели для обработки
        # Для примера, возьмем две недели мая 2025
        # week1: 2025-05-19 to 2025-05-25 (week_start_date: 2025-05-19)
        # week2: 2025-05-26 to 2025-05-31 (week_start_date: 2025-05-26)
        target_weeks_definitions = [
            {"start_date_str": "2025-05-19", "end_date_str": "2025-05-25"},
            {"start_date_str": "2025-05-26", "end_date_str": "2025-05-31"},
        ]

        # Типы звонков, по которым будем собирать метрики (можно расширить)
        target_call_types = ["первичка"] # Пока только один, как вы просили

        # --- СБОР ЕДИНЫХ ЕЖЕДНЕВНЫХ МЕТРИК С МЕТКАМИ ДНЯ И НЕДЕЛИ ---
        for week_def in target_weeks_definitions:
            start_date_obj = datetime.strptime(week_def["start_date_str"], "%Y-%m-%d").date()
            end_date_obj = datetime.strptime(week_def["end_date_str"], "%Y-%m-%d").date()
            current_day_obj = start_date_obj

            while current_day_obj <= end_date_obj:
                target_date_str = current_day_obj.strftime("%Y-%m-%d")
                
                # Вычисляем дату начала недели для текущего дня (понедельник как 0)
                week_start_date_obj = current_day_obj - timedelta(days=current_day_obj.weekday())
                week_start_date_str = week_start_date_obj.strftime("%Y-%m-%d")

                for call_type_filter in target_call_types:
                    logging.info(f"Processing unified metrics for date: {target_date_str}, call_type: {call_type_filter}")
                    
                    match_stage = {
                        "created_date_for_filtering": target_date_str,
                        "metrics.call_type_classification": call_type_filter
                    }
                    group_stage = {
                        "_id": {
                            "client_id": "$client_id",
                            "subdomain": "$subdomain",
                            "administrator": "$administrator",
                            "call_direction": "$call_direction",
                            "source": "$source",
                        }
                    }
                    for field in CRITERIA_FIELDS:
                        group_stage[f"sum_{field}"] = {"$sum": f"$metrics.{field}"}
                        group_stage[f"count_{field}"] = {
                            "$sum": {
                                "$cond": [{"$ne": [f"$metrics.{field}", None]}, 1, 0]
                            }
                        }
                    
                    pipeline = [
                        {"$match": match_stage},
                        {"$group": group_stage}
                    ]

                    try:
                        results = list(self.calls_collection.aggregate(pipeline))
                    except Exception as e:
                        logging.error(f"Error during MongoDB aggregation for {target_date_str}, call_type {call_type_filter}: {e}")
                        results = []

                    for record in results:
                        labels_group = record["_id"]
                        base_labels = {
                            "client_id": str(labels_group.get("client_id", "unknown")),
                            "subdomain": str(labels_group.get("subdomain", "unknown")),
                            "administrator": str(labels_group.get("administrator", "unknown")),
                            "call_direction": str(labels_group.get("call_direction", "unknown")),
                            "source": str(labels_group.get("source", "unknown")),
                            "date": target_date_str, # Метка конкретного дня
                            "week_start_date": week_start_date_str, # Метка начала недели для этого дня
                            "call_type": call_type_filter
                        }
                        for field in CRITERIA_FIELDS:
                            criterion_labels = base_labels.copy()
                            criterion_labels['criterion_name'] = CRITERIA_DISPLAY_NAMES.get(field, field)
                            sum_val = record.get(f"sum_{field}", 0) or 0
                            count_val = record.get(f"count_{field}", 0)
                            self.g_criterion_score_sum.labels(**criterion_labels).set(sum_val)
                            self.g_criterion_scored_calls_count.labels(**criterion_labels).set(count_val)
                
                current_day_obj += timedelta(days=1)
        
        return self.registry.collect()

if __name__ == '__main__':
    # REGISTRY.unregister(PROCESS_COLLECTOR) # Пример удаления стандартных коллекторов
    # REGISTRY.unregister(PLATFORM_COLLECTOR)
    
    REGISTRY.register(MongoMetricsCollector())
    start_http_server(EXPORTER_PORT)
    logging.info(f"Prometheus exporter started on port {EXPORTER_PORT}")
    
    # Keep the process alive.

    try:
        while True:
            time.sleep(1) # Нужен import time в начале файла
    except KeyboardInterrupt:
        logging.info("Exporter shutting down.")