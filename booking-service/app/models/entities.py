from datetime import date, datetime
from decimal import Decimal
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Property(Base):
    __tablename__ = "obiekty"

    id_obiektu: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    nazwa: Mapped[str] = mapped_column(String(150), nullable=False)
    miasto: Mapped[str] = mapped_column(String(100), nullable=False)
    adres: Mapped[str] = mapped_column(String(255), nullable=False)
    aktywny: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    pokoje: Mapped[list["Room"]] = relationship(back_populates="obiekt")
    rezerwacje: Mapped[list["Reservation"]] = relationship(back_populates="obiekt")


class RoomType(Base):
    __tablename__ = "typy_pokoi"

    id_typu: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    nazwa: Mapped[str] = mapped_column(String(100), nullable=False)
    liczba_miejsc: Mapped[int] = mapped_column(Integer, nullable=False)
    cena_za_noc: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    opis: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        CheckConstraint("liczba_miejsc > 0", name="ck_typy_pokoi_liczba_miejsc"),
        CheckConstraint("cena_za_noc > 0", name="ck_typy_pokoi_cena"),
    )


class Room(Base):
    __tablename__ = "pokoje"

    id_pokoju: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_obiektu: Mapped[int] = mapped_column(ForeignKey("obiekty.id_obiektu"), nullable=False)
    id_typu: Mapped[int] = mapped_column(ForeignKey("typy_pokoi.id_typu"), nullable=False)
    numer: Mapped[str] = mapped_column(String(20), nullable=False)
    pietro: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stan: Mapped[str] = mapped_column(String(20), nullable=False, default="wolny")
    czysty: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    obiekt: Mapped["Property"] = relationship(back_populates="pokoje")
    typ: Mapped["RoomType"] = relationship()

    __table_args__ = (
        UniqueConstraint("id_obiektu", "numer", name="uq_pokoje_obiekt_numer"),
        CheckConstraint("stan IN ('wolny', 'zajety', 'wylaczony')", name="ck_pokoje_stan"),
    )


class Guest(Base):
    __tablename__ = "goscie"

    id_goscia: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    imie: Mapped[str] = mapped_column(String(80), nullable=False)
    nazwisko: Mapped[str] = mapped_column(String(80), nullable=False)
    telefon: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[str | None] = mapped_column(String(120), nullable=True)
    kraj: Mapped[str] = mapped_column(String(60), nullable=False, default="Polska")


class Reservation(Base):
    __tablename__ = "rezerwacje"

    id_rezerwacji: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    id_obiektu: Mapped[int] = mapped_column(ForeignKey("obiekty.id_obiektu"), nullable=False)
    id_goscia: Mapped[int] = mapped_column(ForeignKey("goscie.id_goscia"), nullable=False)
    data_utworzenia: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    data_od: Mapped[date] = mapped_column(Date, nullable=False)
    data_do: Mapped[date] = mapped_column(Date, nullable=False)
    liczba_osob: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="potwierdzona")
    zrodlo: Mapped[str] = mapped_column(String(30), nullable=False, default="strona_www")

    obiekt: Mapped["Property"] = relationship(back_populates="rezerwacje")
    gosc: Mapped["Guest"] = relationship()
    pokoje_rezerwacji: Mapped[list["ReservationRoom"]] = relationship(
        back_populates="rezerwacja", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("data_do > data_od", name="ck_rezerwacje_daty"),
        CheckConstraint("liczba_osob > 0", name="ck_rezerwacje_osob"),
        CheckConstraint(
            "status IN ('wstepna', 'potwierdzona', 'zameldowana', 'wymeldowana', 'anulowana')",
            name="ck_rezerwacje_status",
        ),
    )


class ReservationRoom(Base):
    __tablename__ = "rezerwacje_pokoje"

    id_rezerwacji: Mapped[int] = mapped_column(
        ForeignKey("rezerwacje.id_rezerwacji"), primary_key=True
    )
    id_pokoju: Mapped[int] = mapped_column(ForeignKey("pokoje.id_pokoju"), primary_key=True)
    cena_za_noc: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    rezerwacja: Mapped["Reservation"] = relationship(back_populates="pokoje_rezerwacji")
    pokoj: Mapped["Room"] = relationship()
