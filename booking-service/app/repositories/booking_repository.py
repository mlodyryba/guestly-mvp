from datetime import date
import uuid

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.models.entities import Guest, Property, Reservation, ReservationRoom, Room


class BookingRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_guest_by_id(self, tenant_id: uuid.UUID, guest_id: int) -> Guest | None:
        """Weryfikuje istnienie gościa w obrębie konkretnego najemcy (poprawka BUG-02)."""
        stmt = select(Guest).where(
            and_(
                Guest.tenant_id == tenant_id,
                Guest.id_goscia == guest_id,
            )
        )
        return self.db.scalar(stmt)

    def get_rooms_by_ids(self, tenant_id: uuid.UUID, property_id: int, room_ids: list[int]) -> list[Room]:
        stmt = (
            select(Room)
            .join(Property, Room.id_obiektu == Property.id_obiektu)
            .where(
                and_(
                    Property.tenant_id == tenant_id,
                    Room.id_obiektu == property_id,
                    Room.id_pokoju.in_(room_ids),
                    Room.stan != "wylaczony",
                )
            )
            .with_for_update()
        )
        return list(self.db.scalars(stmt).all())

    def find_overlapping(
        self, room_ids: list[int], date_from: date, date_to: date
    ) -> list[Reservation]:
        stmt = (
            select(Reservation)
            .join(ReservationRoom, Reservation.id_rezerwacji == ReservationRoom.id_rezerwacji)
            .where(
                and_(
                    ReservationRoom.id_pokoju.in_(room_ids),
                    Reservation.status != "anulowana",
                    Reservation.data_od < date_to,
                    Reservation.data_do > date_from,
                )
            )
        )
        return list(self.db.scalars(stmt).all())

    def save(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.commit()
        self.db.refresh(reservation)
        return reservation

    def find_by_id(self, reservation_id: int, tenant_id: uuid.UUID | None = None) -> Reservation | None:
        stmt = select(Reservation).where(Reservation.id_rezerwacji == reservation_id)
        if tenant_id is not None:
            stmt = stmt.where(Reservation.tenant_id == tenant_id)
        return self.db.scalar(stmt)

    def list_by_tenant(self, tenant_id: uuid.UUID, property_id: int | None = None) -> list[Reservation]:
        stmt = select(Reservation).where(Reservation.tenant_id == tenant_id)
        if property_id is not None:
            stmt = stmt.where(Reservation.id_obiektu == property_id)
        return list(self.db.scalars(stmt.order_by(Reservation.data_od.desc())).all())

    def find_available_rooms(
        self, tenant_id: uuid.UUID, property_id: int, date_from: date, date_to: date
    ) -> list[Room]:
        occupied_subq = (
            select(ReservationRoom.id_pokoju)
            .join(Reservation, Reservation.id_rezerwacji == ReservationRoom.id_rezerwacji)
            .where(
                and_(
                    Reservation.id_obiektu == property_id,
                    Reservation.status != "anulowana",
                    Reservation.data_od < date_to,
                    Reservation.data_do > date_from,
                )
            )
        )
        stmt = (
            select(Room)
            .join(Property, Room.id_obiektu == Property.id_obiektu)
            .where(
                and_(
                    Property.tenant_id == tenant_id,
                    Room.id_obiektu == property_id,
                    Room.stan != "wylaczony",
                    Room.id_pokoju.not_in(occupied_subq),
                )
            )
        )
        return list(self.db.scalars(stmt).all())
