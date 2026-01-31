from typing import Any, Dict, Optional, List
from .base_repository import BaseRepository
from app.models.efficiency_criteria import EfficiencyCriteria
from app.services.mongodb_service import MongoDBService

class EfficiencyCriteriaRepository(BaseRepository[EfficiencyCriteria, str]):
    """Репозиторий для работы с критериями эффективности в MongoDB."""

    def __init__(self, mongodb_service: MongoDBService):
        super().__init__(collection_name="efficiency_criteria", mongodb_service=mongodb_service)

    async def to_entity(self, data: Dict[str, Any]) -> EfficiencyCriteria:
        """Преобразует данные из MongoDB в EfficiencyCriteria."""
        if "_id" in data:
            data["id"] = str(data.pop("_id"))
        return EfficiencyCriteria(**data)

    async def to_document(self, entity: EfficiencyCriteria) -> Dict[str, Any]:
        """Преобразует EfficiencyCriteria в документ MongoDB."""
        data = entity.model_dump(by_alias=True)
        if data.get("id"):
            data["_id"] = data.pop("id")
        return data

    async def find_by_clinic_id(self, clinic_id: str) -> List[EfficiencyCriteria]:
        """Находит все настройки для конкретной клиники."""
        return await self.find_by_query({"clinic_id": clinic_id})

    async def find_by_clinic_and_type(self, clinic_id: str, call_type: str) -> Optional[EfficiencyCriteria]:
        """Находит настройки для клиники и конкретного типа звонка."""
        documents = await self.find_by_query({
            "clinic_id": clinic_id,
            "call_type": call_type
        })
        return documents[0] if documents else None

    async def update_by_clinic_and_type(self, clinic_id: str, call_type: str, criteria: EfficiencyCriteria) -> bool:
        """Обновляет или создает настройки для клиники и типа звонка."""
        document = await self.to_document(criteria)
        if "_id" in document:
            del document["_id"]
            
        result = await self.mongodb_service.update_one(
            collection=self.collection_name,
            query={"clinic_id": clinic_id, "call_type": call_type},
            update={"$set": document},
            upsert=True
        )
        return result > 0
