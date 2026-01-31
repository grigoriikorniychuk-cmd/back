from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from app.models.efficiency_criteria import EfficiencyCriteria
from app.repositories.efficiency_criteria_repository import EfficiencyCriteriaRepository
from app.services.mongodb_service import mongodb_service

router = APIRouter(prefix="/api/efficiency", tags=["Efficiency Criteria"])

def get_repository():
    return EfficiencyCriteriaRepository(mongodb_service)

@router.get("/{clinic_id}", response_model=List[EfficiencyCriteria])
async def get_all_criteria(
    clinic_id: str,
    repository: EfficiencyCriteriaRepository = Depends(get_repository)
):
    """Получить все настройки критериев для клиники."""
    return await repository.find_by_clinic_id(clinic_id)

@router.get("/{clinic_id}/{call_type}", response_model=Optional[EfficiencyCriteria])
async def get_criteria_by_type(
    clinic_id: str,
    call_type: str,
    repository: EfficiencyCriteriaRepository = Depends(get_repository)
):
    """Получить настройки критериев для конкретного типа звонка в клинике."""
    criteria = await repository.find_by_clinic_and_type(clinic_id, call_type)
    if not criteria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Настройки для типа звонка '{call_type}' не найдены"
        )
    return criteria

@router.post("/{clinic_id}/{call_type}", response_model=bool)
async def update_criteria(
    clinic_id: str,
    call_type: str,
    criteria: EfficiencyCriteria,
    repository: EfficiencyCriteriaRepository = Depends(get_repository)
):
    """Создать или обновить настройки критериев."""
    criteria.clinic_id = clinic_id
    criteria.call_type = call_type
    return await repository.update_by_clinic_and_type(clinic_id, call_type, criteria)
