import os


class Settings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://guestly:guestly_password@localhost:5432/booking_db",
    )
    RABBITMQ_URL: str = os.getenv(
        "RABBITMQ_URL",
        "amqp://guestly:guestly_password@localhost:5672/%2F",
    )
    EXCHANGE_NAME: str = "guestly.events"


settings = Settings()
