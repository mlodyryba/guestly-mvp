from datetime import date
from decimal import Decimal
import uuid
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.models.entities import Guest, Reservation, Room, RoomType
from app.schemas.booking import ReservationCreateDTO
from app.services.booking_service import BookingService


def _build_room(tenant_id: uuid.UUID, capacity: int = 2) -> Room:
    room = Room(id_pokoju=1, id_obiektu=1, id_typu=1, numer="101", pietro=1, stan="wolny", czysty=True)
    room.typ = RoomType(
        id_typu=1,
        tenant_id=tenant_id,
        nazwa="Standard",
        liczba_miejsc=capacity,
        cena_za_noc=Decimal("250.00"),
    )
    return room


def test_create_booking_success_publishes_event():
    tenant_id = uuid.uuid4()
    mock_repo = MagicMock()
    mock_publisher = MagicMock()

    mock_repo.get_guest_by_id.return_value = Guest(id_goscia=1, tenant_id=tenant_id, imie="Jan", nazwisko="Kowalski", telefon="123")
    mock_repo.get_rooms_by_ids.return_value = [_build_room(tenant_id, capacity=2)]
    mock_repo.find_overlapping.return_value = []

    def fake_save(res: Reservation):
        res.id_rezerwacji = 42
        return res

    mock_repo.save.side_effect = fake_save

    service = BookingService(repo=mock_repo, publisher=mock_publisher)
    dto = ReservationCreateDTO(
        tenant_id=tenant_id,
        property_id=1,
        guest_id=1,
        room_ids=[1],
        date_from=date(2026, 12, 10),
        date_to=date(2026, 12, 13),
        guests_count=2,
    )

    result = service.create_booking(dto)

    assert result.id_rezerwacji == 42
    assert result.status == "potwierdzona"
    mock_publisher.publish_event.assert_called_once()
    _, kwargs = mock_publisher.publish_event.call_args
    assert kwargs["routing_key"] == "reservation.created"
    assert kwargs["payload"]["nights"] == 3


def test_create_booking_prevents_overbooking():
    tenant_id = uuid.uuid4()
    mock_repo = MagicMock()
    mock_publisher = MagicMock()

    mock_repo.get_guest_by_id.return_value = Guest(id_goscia=1, tenant_id=tenant_id, imie="Jan", nazwisko="Kowalski", telefon="123")
    mock_repo.get_rooms_by_ids.return_value = [_build_room(tenant_id, capacity=2)]
    mock_repo.find_overlapping.return_value = [Reservation(id_rezerwacji=99)]

    service = BookingService(repo=mock_repo, publisher=mock_publisher)
    dto = ReservationCreateDTO(
        tenant_id=tenant_id,
        property_id=1,
        guest_id=1,
        room_ids=[1],
        date_from=date(2026, 12, 10),
        date_to=date(2026, 12, 12),
        guests_count=2,
    )

    with pytest.raises(HTTPException) as exc:
        service.create_booking(dto)

    assert exc.value.status_code == 409
    mock_publisher.publish_event.assert_not_called()


def test_create_booking_rejects_exceeding_capacity():
    """Test regresyjny dla BUG-01: odrzucenie rezerwacji przekraczającej pojemność pokoi."""
    tenant_id = uuid.uuid4()
    mock_repo = MagicMock()
    mock_publisher = MagicMock()

    mock_repo.get_guest_by_id.return_value = Guest(id_goscia=1, tenant_id=tenant_id, imie="Jan", nazwisko="Kowalski", telefon="123")
    mock_repo.get_rooms_by_ids.return_value = [_build_room(tenant_id, capacity=2)]

    service = BookingService(repo=mock_repo, publisher=mock_publisher)
    dto = ReservationCreateDTO(
        tenant_id=tenant_id,
        property_id=1,
        guest_id=1,
        room_ids=[1],
        date_from=date(2026, 12, 10),
        date_to=date(2026, 12, 12),
        guests_count=6,
    )

    with pytest.raises(HTTPException) as exc:
        service.create_booking(dto)

    assert exc.value.status_code == 400
    mock_publisher.publish_event.assert_not_called()


def test_create_booking_enforces_guest_tenant_isolation():
    """Test regresyjny dla BUG-02: blokada podpięcia gościa z innego konta (tenant_id)."""
    tenant_id = uuid.uuid4()
    mock_repo = MagicMock()
    mock_publisher = MagicMock()

    mock_repo.get_guest_by_id.return_value = None

    service = BookingService(repo=mock_repo, publisher=mock_publisher)
    dto = ReservationCreateDTO(
        tenant_id=tenant_id,
        property_id=1,
        guest_id=999,
        room_ids=[1],
        date_from=date(2026, 12, 10),
        date_to=date(2026, 12, 12),
        guests_count=2,
    )

    with pytest.raises(HTTPException) as exc:
        service.create_booking(dto)

    assert exc.value.status_code == 404
    mock_publisher.publish_event.assert_not_called()
