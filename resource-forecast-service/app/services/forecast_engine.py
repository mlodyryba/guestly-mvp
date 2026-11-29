from datetime import date, timedelta
from decimal import Decimal
import math
import uuid

import pandas as pd
from sklearn.linear_model import LinearRegression

from app.models.entities import OccupancyForecast
from app.schemas.forecast import DailyForecastDTO, ForecastSummaryResponseDTO


class OccupancyForecastEngine:
    """
    Silnik predykcyjny oparty na Pandas i Scikit-learn (LinearRegression z cechą sezonowości
    dnia tygodnia). Prognozuje napływ gości oraz wymagane roboczogodziny personelu Housekeeping.
    """

    HOURS_PER_GUEST = Decimal("0.45")
    SHIFT_HOURS = 8

    def generate_forecast(
        self,
        tenant_id: uuid.UUID,
        property_id: int,
        horizon_days: int = 14,
        historical_daily_guests: list[tuple[date, int]] | None = None,
    ) -> tuple[ForecastSummaryResponseDTO, list[OccupancyForecast]]:
        if not historical_daily_guests:
            historical_daily_guests = self._default_historical_series()

        df = pd.DataFrame(historical_daily_guests, columns=["ds", "guests"])
        df["day_index"] = range(len(df))
        df["is_weekend"] = df["ds"].apply(lambda d: 1 if d.weekday() >= 4 else 0)

        model = LinearRegression()
        model.fit(df[["day_index", "is_weekend"]], df["guests"])

        start_date = date.today() + timedelta(days=1)
        last_idx = int(df["day_index"].iloc[-1])

        daily_dtos: list[DailyForecastDTO] = []
        orm_entities: list[OccupancyForecast] = []
        total_guests = 0
        total_hours = Decimal("0.00")

        for step in range(1, horizon_days + 1):
            target_date = start_date + timedelta(days=step - 1)
            is_weekend = 1 if target_date.weekday() >= 4 else 0
            x_pred = pd.DataFrame(
                [{"day_index": last_idx + step, "is_weekend": is_weekend}]
            )
            predicted_guests = max(2, int(round(float(model.predict(x_pred)[0]))))
            hours = (Decimal(predicted_guests) * self.HOURS_PER_GUEST).quantize(Decimal("0.01"))
            shifts = max(1, math.ceil(float(hours) / self.SHIFT_HOURS))

            total_guests += predicted_guests
            total_hours += hours

            daily_dtos.append(
                DailyForecastDTO(
                    data_prognozy=target_date,
                    prognozowani_goscie=predicted_guests,
                    prognozowane_roboczogodziny=hours,
                    rekomendowany_personel_zmian=shifts,
                )
            )
            orm_entities.append(
                OccupancyForecast(
                    tenant_id=tenant_id,
                    id_obiektu=property_id,
                    data_prognozy=target_date,
                    prognozowani_goscie=predicted_guests,
                    prognozowane_roboczogodziny=hours,
                )
            )

        summary = ForecastSummaryResponseDTO(
            tenant_id=tenant_id,
            property_id=property_id,
            horizon_days=horizon_days,
            total_predicted_guests=total_guests,
            total_housekeeping_hours=total_hours,
            daily_forecasts=daily_dtos,
        )
        return summary, orm_entities

    @staticmethod
    def _default_historical_series() -> list[tuple[date, int]]:
        """Przykładowy 30-dniowy szereg historyczny (z wyraźnym pikiem weekendowym)."""
        today = date.today()
        series = []
        for i in range(30, 0, -1):
            d = today - timedelta(days=i)
            base = 26 + (30 - i) * 0.25
            weekend_boost = 16 if d.weekday() >= 4 else 0
            series.append((d, int(round(base + weekend_boost))))
        return series
