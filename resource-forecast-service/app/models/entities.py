from datetime import date, datetime
from decimal import Decimal
import uuid

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ResourceItem(Base):
    __tablename__ = "artykuly_zasoby"

    id_artykulu: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    nazwa: Mapped[str] = mapped_column(String(120), nullable=False)
    jednostka: Mapped[str] = mapped_column(String(30), nullable=False)
    norma_na_osobe_dobe: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=Decimal("0.00"))
    norma_na_sprzatanie: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=Decimal("0.00"))


class InventoryStock(Base):
    __tablename__ = "stany_magazynowe"

    id_stanu: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    id_obiektu: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    id_artykulu: Mapped[int] = mapped_column(ForeignKey("artykuly_zasoby.id_artykulu"), nullable=False)
    ilosc_dostepna: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    prog_minimalny: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    ostatnia_aktualizacja: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    artykul: Mapped["ResourceItem"] = relationship()


class OccupancyForecast(Base):
    __tablename__ = "prognozy_oblozenia"

    id_prognozy: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    id_obiektu: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    data_prognozy: Mapped[date] = mapped_column(Date, nullable=False)
    prognozowani_goscie: Mapped[int] = mapped_column(Integer, nullable=False)
    prognozowane_roboczogodziny: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    wygenerowano_o: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class ProcessedEvent(Base):
    """Realizacja wzorca Idempotent Consumer (mitygacja ryzyka R-04)."""
    __tablename__ = "przetworzone_zdarzenia"

    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    typ_zdarzenia: Mapped[str] = mapped_column(String(50), nullable=False)
    id_obiektu: Mapped[int] = mapped_column(Integer, nullable=False)
    przetworzono_o: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
