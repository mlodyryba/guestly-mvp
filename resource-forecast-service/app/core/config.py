import os


class Settings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://guestly:guestly_password@localhost:5432/forecast_db",
    )
    RABBITMQ_URL: str = os.getenv(
        "RABBITMQ_URL",
        "amqp://guestly:guestly_password@localhost:5672/%2F",
    )
    EXCHANGE_NAME: str = "guestly.events"
    QUEUE_NAME: str = "resource_forecast.reservations"
    DLQ_NAME: str = "resource_forecast.reservations.dlq"


settings = Settings()
