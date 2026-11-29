import uuid

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import InventoryStock, OccupancyForecast, ProcessedEvent


class ForecastRepository:
    def __init__(self, db: Session):
        self.db = db

    def is_event_processed(self, event_id: uuid.UUID) -> bool:
        return self.db.get(ProcessedEvent, event_id) is not None

    def mark_event_processed(self, event_id: uuid.UUID, event_type: str, property_id: int) -> None:
        self.db.add(
            ProcessedEvent(
                event_id=event_id,
                typ_zdarzenia=event_type,
                id_obiektu=property_id,
            )
        )

    def get_stock_for_property(self, tenant_id: uuid.UUID, property_id: int) -> list[InventoryStock]:
        stmt = (
            select(InventoryStock)
            .options(joinedload(InventoryStock.artykul))
            .where(
                and_(
                    InventoryStock.tenant_id == tenant_id,
                    InventoryStock.id_obiektu == property_id,
                )
            )
        )
        return list(self.db.scalars(stmt).all())

    def save_forecasts(self, forecasts: list[OccupancyForecast]) -> list[OccupancyForecast]:
        self.db.add_all(forecasts)
        self.db.commit()
        return forecasts
