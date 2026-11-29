from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.api.routes import router as booking_router
from app.core.database import Base, engine

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Guestly — Booking Service",
    description="Mikroserwis obsługi rezerwacji i obiektów sieci (Multi-tenant SaaS).",
    version="1.1.0",
    lifespan=lifespan,
)

app.include_router(booking_router)
