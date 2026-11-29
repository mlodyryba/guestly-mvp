from datetime import datetime
from decimal import Decimal
import logging
import uuid

from sqlalchemy.orm import Session

from app.repositories.forecast_repository import ForecastRepository
from app.schemas.forecast import StockStatusDTO

logger = logging.getLogger(__name__)

# Poprawka BUG-04: jawna mapa obsługiwanych typów zdarzeń
EVENT_DIRECTION = {
    "reservation.created": Decimal("-1"),
    "reservation.cancelled": Decimal("1"),
}


class ResourceService:
    def __init__(self, db: Session, repo: ForecastRepository | None = None):
        self.db = db
        self.repo = repo or ForecastRepository(db)

    def handle_reservation_event(self, event_id: str, event_type: str, data: dict) -> None:
        if event_type not in EVENT_DIRECTION:
            logger.info("Zdarzenie typu %s nie wpływa na stany magazynowe — pominięto.", event_type)
            return

        parsed_event_id = uuid.UUID(event_id)
        if self.repo.is_event_processed(parsed_event_id):
            logger.info("Pominięto zduplikowane zdarzenie %s (Idempotent Consumer).", event_id)
            return

        tenant_id = uuid.UUID(data["tenant_id"])
        property_id = int(data["property_id"])
        guests_count = int(data["guests_count"])
        rooms_count = int(data["rooms_count"])
        nights = int(data["nights"])

        direction = EVENT_DIRECTION[event_type]
        stocks = self.repo.get_stock_for_property(tenant_id, property_id)

        for stock in stocks:
            item = stock.artykul
            consumption = (
                item.norma_na_osobe_dobe * Decimal(guests_count * nights)
                + item.norma_na_sprzatanie * Decimal(rooms_count)
            )
            stock.ilosc_dostepna = max(Decimal("0.00"), stock.ilosc_dostepna + (direction * consumption))
            stock.ostatnia_aktualizacja = datetime.utcnow()

            if stock.ilosc_dostepna < stock.prog_minimalny:
                logger.warning(
                    "ALERT ZAOPATRZENIOWY [obiekt=%s]: %s poniżej progu (%s < %s %s)",
                    property_id,
                    item.nazwa,
                    stock.ilosc_dostepna,
                    stock.prog_minimalny,
                    item.jednostka,
                )

        self.repo.mark_event_processed(parsed_event_id, event_type, property_id)
        self.db.commit()

    def get_stock_status(self, tenant_id: uuid.UUID, property_id: int) -> list[StockStatusDTO]:
        stocks = self.repo.get_stock_for_property(tenant_id, property_id)
        return [
            StockStatusDTO(
                id_stanu=s.id_stanu,
                id_obiektu=s.id_obiektu,
                nazwa_artykulu=s.artykul.nazwa,
                jednostka=s.artykul.jednostka,
                ilosc_dostepna=s.ilosc_dostepna,
                prog_minimalny=s.prog_minimalny,
                alert_zaopatrzeniowy=s.ilosc_dostepna < s.prog_minimalny,
                ostatnia_aktualizacja=s.ostatnia_aktualizacja,
            )
            for s in stocks
        ]
