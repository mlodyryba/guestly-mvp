import json
import logging
import threading
import time

import pika

from app.core.config import settings
from app.core.database import SessionLocal
from app.services.resource_service import ResourceService

logger = logging.getLogger(__name__)


class RabbitMQConsumer:
    def __init__(self):
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                params = pika.URLParameters(settings.RABBITMQ_URL)
                connection = pika.BlockingConnection(params)
                channel = connection.channel()

                channel.exchange_declare(
                    exchange=settings.EXCHANGE_NAME, exchange_type="topic", durable=True
                )
                channel.queue_declare(queue=settings.DLQ_NAME, durable=True)
                channel.queue_declare(
                    queue=settings.QUEUE_NAME,
                    durable=True,
                    arguments={
                        "x-dead-letter-exchange": "",
                        "x-dead-letter-routing-key": settings.DLQ_NAME,
                    },
                )
                channel.queue_bind(
                    exchange=settings.EXCHANGE_NAME,
                    queue=settings.QUEUE_NAME,
                    routing_key="reservation.*",
                )
                channel.basic_qos(prefetch_count=1)
                channel.basic_consume(
                    queue=settings.QUEUE_NAME,
                    on_message_callback=self._on_message,
                    auto_ack=False,
                )
                logger.info("RabbitMQConsumer nasłuchuje na kolejce %s...", settings.QUEUE_NAME)
                channel.start_consuming()
            except Exception as exc:
                logger.warning("Brak połączenia z RabbitMQ (%s). Ponowienie za 5 s...", exc)
                time.sleep(5)

    def _on_message(self, channel, method, properties, body: bytes) -> None:
        db = SessionLocal()
        try:
            envelope = json.loads(body.decode("utf-8"))
            service = ResourceService(db)
            service.handle_reservation_event(
                event_id=envelope["event_id"],
                event_type=envelope["event_type"],
                data=envelope["data"],
            )
            channel.basic_ack(delivery_tag=method.delivery_tag)
        except Exception as exc:
            logger.error("Błąd przetwarzania wiadomości — przekierowanie do DLQ: %s", exc)
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        finally:
            db.close()
