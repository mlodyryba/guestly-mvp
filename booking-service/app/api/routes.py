from datetime import date
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.messaging.publisher import RabbitMQPublisher
from app.models.entities import Guest, Property, Room, RoomType
from app.repositories.booking_repository import BookingRepository
from app.schemas.booking import (
    ReservationCreateDTO,
    ReservationResponseDTO,
    RoomDTO,
    StatusResponseDTO,
)
from app.services.booking_service import BookingService

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])

DEFAULT_TENANT_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")


def get_booking_service(db: Session = Depends(get_db)) -> BookingService:
    return BookingService(repo=BookingRepository(db), publisher=RabbitMQPublisher())


@router.get("/health")
def health_check():
    return {"service": "booking-service", "status": "ok"}


@router.post("/seed")
def seed_sample_data(db: Session = Depends(get_db)):
    """Tworzy przykładowe dane sieci obiektów (Multi-tenant) do szybkiego testowania."""
    existing = db.query(Property).filter(Property.tenant_id == DEFAULT_TENANT_ID).first()
    if existing:
        return {
            "message": "Dane testowe już istnieją.",
            "tenant_id": str(DEFAULT_TENANT_ID),
            "property_id": existing.id_obiektu,
        }

    prop1 = Property(
        tenant_id=DEFAULT_TENANT_ID,
        nazwa="Guestly Grand Kraków",
        miasto="Kraków",
        adres="ul. Floriańska 15",
    )
    prop2 = Property(
        tenant_id=DEFAULT_TENANT_ID,
        nazwa="Guestly Seaside Gdańsk",
        miasto="Gdańsk",
        adres="ul. Nadmorska 8",
    )
    db.add_all([prop1, prop2])
    db.flush()

    rt_std = RoomType(
        tenant_id=DEFAULT_TENANT_ID,
        nazwa="Standard 2-osobowy",
        liczba_miejsc=2,
        cena_za_noc=Decimal("280.00"),
        opis="Pokój dwuosobowy z łazienką i Wi-Fi",
    )
    rt_apt = RoomType(
        tenant_id=DEFAULT_TENANT_ID,
        nazwa="Apartament Rodzinny",
        liczba_miejsc=4,
        cena_za_noc=Decimal("490.00"),
        opis="Apartament z aneksem kuchennym",
    )
    db.add_all([rt_std, rt_apt])
    db.flush()

    rooms = [
        Room(id_obiektu=prop1.id_obiektu, id_typu=rt_std.id_typu, numer="101", pietro=1),
        Room(id_obiektu=prop1.id_obiektu, id_typu=rt_apt.id_typu, numer="201", pietro=2),
        Room(id_obiektu=prop2.id_obiektu, id_typu=rt_std.id_typu, numer="101", pietro=1),
    ]
    guest = Guest(
        tenant_id=DEFAULT_TENANT_ID,
        imie="Jan",
        nazwisko="Kowalski",
        telefon="+48600100200",
        email="jan.kowalski@example.com",
        kraj="Polska",
    )
    db.add_all(rooms + [guest])
    db.commit()

    return {
        "message": "Utworzono dane testowe dla booking-service.",
        "tenant_id": str(DEFAULT_TENANT_ID),
        "property_ids": [prop1.id_obiektu, prop2.id_obiektu],
        "room_ids": [r.id_pokoju for r in rooms],
        "guest_id": guest.id_goscia,
    }


@router.get("/rooms/available", response_model=list[RoomDTO])
def get_available_rooms(
    tenant_id: uuid.UUID = Query(...),
    property_id: int = Query(..., gt=0),
    date_from: date = Query(...),
    date_to: date = Query(...),
    service: BookingService = Depends(get_booking_service),
):
    return service.get_available_rooms(tenant_id, property_id, date_from, date_to)


@router.get("/reservations", response_model=list[ReservationResponseDTO])
def list_reservations(
    tenant_id: uuid.UUID = Query(...),
    property_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    repo = BookingRepository(db)
    return repo.list_by_tenant(tenant_id, property_id)


@router.post("/reservations", response_model=ReservationResponseDTO, status_code=201)
def create_reservation(
    dto: ReservationCreateDTO,
    service: BookingService = Depends(get_booking_service),
):
    return service.create_booking(dto)


@router.patch("/reservations/{reservation_id}/cancel", response_model=StatusResponseDTO)
def cancel_reservation(
    reservation_id: int,
    tenant_id: uuid.UUID = Query(...),
    service: BookingService = Depends(get_booking_service),
):
    updated = service.cancel_booking(reservation_id, tenant_id)
    return StatusResponseDTO(
        id_rezerwacji=updated.id_rezerwacji,
        status=updated.status,
        message="Rezerwacja została anulowana, a zdarzenie ReservationCancelled wysłane do RabbitMQ.",
    )
