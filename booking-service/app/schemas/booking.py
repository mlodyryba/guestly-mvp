from datetime import date, datetime
from decimal import Decimal
import uuid

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReservationCreateDTO(BaseModel):
    tenant_id: uuid.UUID
    property_id: int = Field(..., gt=0)
    guest_id: int = Field(..., gt=0)
    room_ids: list[int] = Field(..., min_length=1)
    date_from: date
    date_to: date
    guests_count: int = Field(..., gt=0)
    source: str = Field(default="strona_www")

    @model_validator(mode="after")
    def validate_dates(self):
        if self.date_to <= self.date_from:
            raise ValueError("Data wymeldowania (date_to) musi być późniejsza niż data zameldowania (date_from).")
        return self


class ReservationRoomResponseDTO(BaseModel):
    id_pokoju: int
    cena_za_noc: Decimal

    model_config = ConfigDict(from_attributes=True)


class ReservationResponseDTO(BaseModel):
    id_rezerwacji: int
    tenant_id: uuid.UUID
    id_obiektu: int
    id_goscia: int
    data_utworzenia: datetime
    data_od: date
    data_do: date
    liczba_osob: int
    status: str
    zrodlo: str
    pokoje_rezerwacji: list[ReservationRoomResponseDTO] = []

    model_config = ConfigDict(from_attributes=True)


class RoomDTO(BaseModel):
    id_pokoju: int
    id_obiektu: int
    id_typu: int
    numer: str
    pietro: int
    stan: str
    czysty: bool

    model_config = ConfigDict(from_attributes=True)


class StatusResponseDTO(BaseModel):
    id_rezerwacji: int
    status: str
    message: str
