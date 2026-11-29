import json
import logging
import time
import uuid
from datetime import datetime, timezone

import pika

from app.core.config import settings

logger = logging.getLogger(__name__)


class RabbitMQPublisher:
    def __init__(self, connection_url: str | None = None, max_retries: int = 3):
        self.connection_url = connection_url or settings.RABBITMQ_URL
        self.exchange_name = settings.EXCHANGE_NAME
        self.max_retries = max_retries

    def publish_event(self, routing_key: str, payload: dict) -> str:
        event_id = str(uuid.uuid4())
        envelope = {
            "event_id": event_id,
            "event_type": routing_key,
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "data": payload,
        }

        # Poprawka BUG-03: mechanizm ponawiania (Exponential Backoff: 0.5s, 1.0s, 2.0s)
        for attempt in range(1, self.max_retries + 1):
            try:
                params = pika.URLParameters(self.connection_url)
                connection = pika.BlockingConnection(params)
                channel = connection.channel()
                channel.exchange_declare(
                    exchange=self.exchange_name, exchange_type="topic", durable=True
                )
                channel.basic_publish(
                    exchange=self.exchange_name,
                    routing_key=routing_key,
                    body=json.dumps(envelope, default=str).encode("utf-8"),
                    properties=pika.BasicProperties(
                        delivery_mode=2,  # persistent message
                        content_type="application/json",
                    ),
                )
                connection.close()
                logger.info("Published event %s (%s) on attempt %d", routing_key, event_id, attempt)
                return event_id
            except Exception as exc:
                wait_time = 0.5 * (2 ** (attempt - 1))
                logger.warning(
                    "Próba %d/%d publikacji zdarzenia %s nieudana (%s). Ponowienie za %.1f s.",
                    attempt,
                    self.max_retries,
                    routing_key,
                    exc,
                    wait_time,
                )
                if attempt < self.max_retries:
                    time.sleep(wait_time)
                else:
                    logger.error(
                        "Krytyczny błąd publikacji zdarzenia %s (%s) po %d próbach.",
                        routing_key,
                        event_id,
                        self.max_retries,
                    )
        return event_id
