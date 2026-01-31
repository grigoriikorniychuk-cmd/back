import re
from typing import Dict, Any, List, Optional, Tuple
from app.models.efficiency_criteria import EfficiencyCriteria, ScoreRange
from app.models.call_analysis import CallMetrics, CallAnalysisModel
from app.repositories.efficiency_criteria_repository import EfficiencyCriteriaRepository
from app.services.mongodb_service import mongodb_service

class CallEfficiencyService:
    """Сервис для расчета эффективности звонков на основе настроенных критериев."""

    def __init__(self, repository: EfficiencyCriteriaRepository = None):
        self.repository = repository or EfficiencyCriteriaRepository(mongodb_service)

    def parse_range(self, range_str: str) -> Tuple[Optional[int], Optional[int]]:
        """Парсит строку диапазона (например, '7-10' или '5')."""
        range_str = str(range_str).strip()
        if '-' in range_str:
            parts = range_str.split('-')
            try:
                return int(parts[0]), int(parts[1])
            except (ValueError, IndexError):
                return None, None
        else:
            try:
                val = int(range_str)
                return val, val
            except ValueError:
                return None, None

    def is_value_in_range(self, value: int, range_str: str) -> bool:
        """Проверяет, входит ли значение в указанный диапазон."""
        start, end = self.parse_range(range_str)
        if start is None or end is None:
            return False
        return start <= value <= end

    async def calculate_efficiency(self, clinic_id: str, call_type: str, metrics: CallMetrics) -> Dict[str, Any]:
        """Рассчитывает эффективность звонка на основе метрик и настроек."""
        # Получаем критерии для клиники и типа звонка
        criteria = await self.repository.find_by_clinic_and_type(clinic_id, call_type)
        
        # Если критерии не настроены, возвращаем дефолтный результат (можно расширить)
        if not criteria:
            return {
                "is_effective": None,
                "efficiency_score": metrics.overall_score,
                "label": "Критерии не настроены",
                "details": {}
            }

        details = {}
        matched_criteria = []
        
        # Список полей для проверки (19 критериев)
        check_fields = [
            ("greeting", "greeting"),
            ("patient_name", "patient_name"),
            ("needs_identification", "needs_identification"),
            ("service_presentation", "service_presentation"),
            ("clinic_presentation", "clinic_presentation"),
            ("doctor_presentation", "doctor_presentation"),
            ("appointment", "appointment"),
            ("price", "price"),
            ("expertise", "expertise"),
            ("next_step", "next_step"),
            ("appointment_booking", "appointment_booking"),
            ("emotional_tone", "emotional_tone"),
            ("speech", "speech"),
            ("initiative", "initiative"),
            ("clinic_address", "clinic_address"),
            ("passport", "passport"),
            ("objection_handling", "objection_handling"),
            ("appeal", "appeal"),
            ("question_clarification", "question_clarification")
        ]

        # Доп поля из CallMetrics
        metrics_dict = metrics.model_dump()

        for crit_field, metric_field in check_fields:
            if hasattr(criteria, crit_field) and metric_field in metrics_dict:
                crit_config: ScoreRange = getattr(criteria, crit_field)
                metric_value = metrics_dict[metric_field]
                
                is_crit_effective = self.is_value_in_range(metric_value, crit_config.effective)
                details[crit_field] = {
                    "value": metric_value,
                    "is_effective": is_crit_effective,
                    "target": crit_config.effective
                }
                if is_crit_effective:
                    matched_criteria.append(crit_field)

        # Общий расчет
        overall_score = metrics.overall_score or 0
        is_overall_effective = self.is_value_in_range(int(overall_score), criteria.overall_effective_score)
        
        label = "Эффективный" if is_overall_effective else "Неэффективный"
        
        return {
            "is_effective": is_overall_effective,
            "efficiency_score": overall_score,
            "label": label,
            "matched_criteria": matched_criteria,
            "details": details
        }
