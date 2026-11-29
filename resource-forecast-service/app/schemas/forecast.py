from datetime import date, datetime
from decimal import Decimal
import uuid

from pydantic import BaseModel, ConfigDict, Field


class StockStatusDTO(BaseModel):
    id_stanu: int
    id_obiektu: int
    nazwa_artykulu: str
    jednostka: str
    ilosc_dostepna: Decimal
    prog_minimalny: Decimal
    alert_zaopatrzeniowy: bool
    ostatnia_aktualizacja: datetime


class ForecastRequestDTO(BaseModel):
    tenant_id: uuid.UUID
    property_id: int = Field(..., gt=0)
    horizon_days: int = Field(default=14, ge=1, le=30)


class DailyForecastDTO(BaseModel):
    data_prognozy: date
    prognozowani_goscie: int
    prognozowane_roboczogodziny: Decimal
    rekomendowany_personel_zmian: int

    model_config = ConfigDict(from_attributes=True)


class ForecastSummaryResponseDTO(BaseModel):
    tenant_id: uuid.UUID
    property_id: int
    horizon_days: int
    total_predicted_guests: int
    total_housekeeping_hours: Decimal
    daily_forecasts: list[DailyForecastDTO]
