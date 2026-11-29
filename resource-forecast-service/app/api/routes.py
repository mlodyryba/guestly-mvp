from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import InventoryStock, ResourceItem
from app.repositories.forecast_repository import ForecastRepository
from app.schemas.forecast import (
    ForecastRequestDTO,
    ForecastSummaryResponseDTO,
    StockStatusDTO,
)
from app.services.forecast_engine import OccupancyForecastEngine
from app.services.resource_service import ResourceService

router = APIRouter(tags=["Resources & Forecasts"])

DEFAULT_TENANT_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")


@router.get("/api/resources/health")
def health_check():
    return {"service": "resource-forecast-service", "status": "ok"}


@router.post("/api/resources/seed")
def seed_resources(db: Session = Depends(get_db)):
    """Tworzy katalog artykułów sanitarno-higienicznych i początkowe stany magazynowe."""
    existing = db.query(ResourceItem).filter(ResourceItem.tenant_id == DEFAULT_TENANT_ID).first()
    if existing:
        return {"message": "Zasoby testowe już istnieją.", "tenant_id": str(DEFAULT_TENANT_ID)}

    items = [
        ResourceItem(
            tenant_id=DEFAULT_TENANT_ID,
            nazwa="Zestaw kosmetyków hotelowych (mydło + szampon)",
            jednostka="szt.",
            norma_na_osobe_dobe=Decimal("1.00"),
            norma_na_sprzatanie=Decimal("0.00"),
        ),
        ResourceItem(
            tenant_id=DEFAULT_TENANT_ID,
            nazwa="Komplet ręczników kąpielowych",
            jednostka="kpl.",
            norma_na_osobe_dobe=Decimal("0.50"),
            norma_na_sprzatanie=Decimal("1.00"),
        ),
        ResourceItem(
            tenant_id=DEFAULT_TENANT_ID,
            nazwa="Środki dezynfekujące i czystości",
            jednostka="litr",
            norma_na_osobe_dobe=Decimal("0.00"),
            norma_na_sprzatanie=Decimal("0.25"),
        ),
    ]
    db.add_all(items)
    db.flush()

    stocks = [
        InventoryStock(
            tenant_id=DEFAULT_TENANT_ID,
            id_obiektu=1,
            id_artykulu=items[0].id_artykulu,
            ilosc_dostepna=Decimal("50.00"),
            prog_minimalny=Decimal("45.00"),
        ),
        InventoryStock(
            tenant_id=DEFAULT_TENANT_ID,
            id_obiektu=1,
            id_artykulu=items[1].id_artykulu,
            ilosc_dostepna=Decimal("80.00"),
            prog_minimalny=Decimal("20.00"),
        ),
        InventoryStock(
            tenant_id=DEFAULT_TENANT_ID,
            id_obiektu=1,
            id_artykulu=items[2].id_artykulu,
            ilosc_dostepna=Decimal("15.00"),
            prog_minimalny=Decimal("5.00"),
        ),
    ]
    db.add_all(stocks)
    db.commit()

    return {
        "message": "Utworzono katalog artykułów i stany magazynowe dla obiektu #1.",
        "tenant_id": str(DEFAULT_TENANT_ID),
        "property_id": 1,
    }


@router.get("/api/resources/stock", response_model=list[StockStatusDTO])
def get_property_stock(
    tenant_id: uuid.UUID = Query(...),
    property_id: int = Query(..., gt=0),
    db: Session = Depends(get_db),
):
    service = ResourceService(db)
    return service.get_stock_status(tenant_id, property_id)


@router.post("/api/forecasts/generate", response_model=ForecastSummaryResponseDTO)
def generate_occupancy_forecast(
    dto: ForecastRequestDTO,
    db: Session = Depends(get_db),
):
    engine = OccupancyForecastEngine()
    summary, entities = engine.generate_forecast(
        tenant_id=dto.tenant_id,
        property_id=dto.property_id,
        horizon_days=dto.horizon_days,
    )
    repo = ForecastRepository(db)
    repo.save_forecasts(entities)
    return summary
