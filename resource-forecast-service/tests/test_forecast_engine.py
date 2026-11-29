from decimal import Decimal
import uuid
from unittest.mock import MagicMock

from app.services.forecast_engine import OccupancyForecastEngine
from app.services.resource_service import ResourceService


def test_generate_forecast_returns_expected_horizon():
    engine = OccupancyForecastEngine()
    tenant_id = uuid.uuid4()

    summary, entities = engine.generate_forecast(
        tenant_id=tenant_id,
        property_id=1,
        horizon_days=14,
    )

    assert summary.horizon_days == 14
    assert len(summary.daily_forecasts) == 14
    assert len(entities) == 14
    assert summary.total_predicted_guests > 0
    assert summary.total_housekeeping_hours > 0


def test_resource_service_ignores_unknown_event_type():
    """Test regresyjny dla BUG-04: nieznany typ zdarzenia nie modyfikuje stanów magazynowych."""
    mock_db = MagicMock()
    mock_repo = MagicMock()
    service = ResourceService(db=mock_db, repo=mock_repo)

    service.handle_reservation_event(
        event_id=str(uuid.uuid4()),
        event_type="reservation.updated",
        data={
            "tenant_id": str(uuid.uuid4()),
            "property_id": 1,
            "guests_count": 2,
            "rooms_count": 1,
            "nights": 3,
        },
    )

    mock_repo.get_stock_for_property.assert_not_called()
    mock_db.commit.assert_not_called()
