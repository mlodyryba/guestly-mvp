from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.api.routes import router as forecast_router
from app.core.database import Base, engine
from app.messaging.consumer import RabbitMQConsumer

logging.basicConfig(level=logging.INFO)
consumer = RabbitMQConsumer()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    consumer.start()
    yield
    consumer.stop()


app = FastAPI(
    title="Guestly — Resource & Forecast Service",
    description="Mikroserwis zarządzania zasobami higienicznymi i predykcji obłożenia (EDA + ML).",
    version="1.1.0",
    lifespan=lifespan,
)

app.include_router(forecast_router)
