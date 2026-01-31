from typing import Dict, Optional, List, Union
from pydantic import Field
from .base import AuditModel, BaseModelMedAI

class ScoreRange(BaseModelMedAI):
    """Модель для диапазона баллов (например, '7-10' или '5')."""
    effective: str = Field(..., description="Диапазон или балл для эффективного звонка (например, '7-10' или '8')")
    ineffective: str = Field(..., description="Диапазон или балл для неэффективного звонка (например, '1-6' или '4')")

class EfficiencyCriteria(AuditModel):
    """Модель настроек критериев эффективности для клиники и типа звонка."""
    clinic_id: str = Field(..., description="ID клиники")
    call_type: str = Field(..., description="Тип звонка (первичка, вторичка, перезвон, подтверждение)")
    
    # Общие пороги
    overall_effective_score: str = Field(..., description="Общий средний балл эффективного звонка")
    overall_ineffective_score: str = Field(..., description="Общий средний балл неэффективного звонка")
    
    # 19 критериев оценки
    greeting: ScoreRange = Field(..., description="Приветствие")
    patient_name: ScoreRange = Field(..., description="Имя пациента")
    needs_identification: ScoreRange = Field(..., description="Выявление потребностей")
    service_presentation: ScoreRange = Field(..., description="Презентация услуги")
    clinic_presentation: ScoreRange = Field(..., description="Презентация клиники")
    doctor_presentation: ScoreRange = Field(..., description="Презентация врача")
    appointment: ScoreRange = Field(..., description="Запись")
    price: ScoreRange = Field(..., description="Цена")
    expertise: ScoreRange = Field(..., description="Экспертность")
    next_step: ScoreRange = Field(..., description="Следующий шаг")
    appointment_booking: ScoreRange = Field(..., description="Запись на прием (10 или 0)")
    emotional_tone: ScoreRange = Field(..., description="Эмоциональный окрас")
    speech: ScoreRange = Field(..., description="Речь")
    initiative: ScoreRange = Field(..., description="Инициатива")
    clinic_address: ScoreRange = Field(..., description="Адрес клиники")
    passport: ScoreRange = Field(..., description="Паспорт")
    objection_handling: ScoreRange = Field(..., description="Работа с возражениями")
    appeal: ScoreRange = Field(..., description="Апелляция")
    question_clarification: ScoreRange = Field(..., description="Уточнение вопроса")
