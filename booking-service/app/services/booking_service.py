from datetime import date
import uuid

from fastapi import HTTPException, status

from app.messaging.publisher import RabbitMQPublisher
from app.models.entities import Reservation, ReservationRoom
from app.repositories.booking_repository import BookingRepository
from app.schemas.booking import ReservationCreateDTO


class BookingService:
    def __init__(self, repo: BookingRepository, publisher: RabbitMQPublisher):
        self.repo = repo
        self.publisher = publisher

    def create_booking(self, dto: ReservationCreateDTO) -> Reservation:
        # Poprawka BUG-02: weryfikacja izolacji Multi-tenancy dla gościa
        guest = self.repo.get_guest_by_id(dto.tenant_id, dto.guest_id)
        if not guest:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Wskazany gość nie istnieje w ramach bieżącego konta sieci (tenant_id).",
            )

        rooms = self.repo.get_rooms_by_ids(dto.tenant_id, dto.property_id, dto.room_ids)
        if len(rooms) != len(set(dto.room_ids)):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Wybrane pokoje nie istnieją, należą do innego obiektu lub są wyłączone ze sprzedaży.",
            )

        # Poprawka BUG-01: walidacja sumarycznej pojemności pokoi
        total_capacity = sum(room.typ.liczba_miejsc for room in rooms)
        if dto.guests_count > total_capacity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Liczba gości ({dto.guests_count}) przekracza łączną pojemność wybranych pokoi ({total_capacity}).",
            )

        overlapping = self.repo.find_overlapping(dto.room_ids, dto.date_from, dto.date_to)
        if overlapping:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Wykryto konflikt rezerwacji (overbooking) — co najmniej jeden pokój jest zajęty w podanym terminie.",
            )

        reservation = Reservation(
            tenant_id=dto.tenant_id,
            id_obiektu=dto.property_id,
            id_goscia=dto.guest_id,
            data_od=dto.date_from,
            data_do=dto.date_to,
            liczba_osob=dto.guests_count,
            status="potwierdzona",
            zrodlo=dto.source,
        )

        for room in rooms:
            reservation.pokoje_rezerwacji.append(
                ReservationRoom(
                    id_pokoju=room.id_pokoju,
                    cena_za_noc=room.typ.cena_za_noc,
                )
            )

        saved = self.repo.save(reservation)
        nights = (saved.data_do - saved.data_od).days

        self.publisher.publish_event(
            routing_key="reservation.created",
            payload={
                "reservation_id": saved.id_rezerwacji,
                "tenant_id": str(saved.tenant_id),
                "property_id": saved.id_obiektu,
                "guests_count": saved.liczba_osob,
                "rooms_count": len(saved.pokoje_rezerwacji),
                "nights": nights,
                "date_from": str(saved.data_od),
                "date_to": str(saved.data_do),
            },
        )
        return saved

    def cancel_booking(self, reservation_id: int, tenant_id: uuid.UUID) -> Reservation:
        reservation = self.repo.find_by_id(reservation_id, tenant_id)
        if not reservation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Nie znaleziono rezerwacji dla wskazanego najemcy.",
            )
        if reservation.status == "anulowana":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rezerwacja została już wcześniej anulowana.",
            )

        reservation.status = "anulowana"
        saved = self.repo.save(reservation)
        nights = (saved.data_do - saved.data_od).days

        self.publisher.publish_event(
            routing_key="reservation.cancelled",
            payload={
                "reservation_id": saved.id_rezerwacji,
                "tenant_id": str(saved.tenant_id),
                "property_id": saved.id_obiektu,
                "guests_count": saved.liczba_osob,
                "rooms_count": len(saved.pokoje_rezerwacji),
                "nights": nights,
            },
        )
        return saved

    def get_available_rooms(
        self, tenant_id: uuid.UUID, property_id: int, date_from: date, date_to: date
    ):
        if date_to <= date_from:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="date_to musi być późniejsze niż date_from.",
            )
        return self.repo.find_available_rooms(tenant_id, property_id, date_from, date_to)
