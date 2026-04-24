from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.payments import router as payments_router
from app.broker import broker
from app.outbox_publisher import run_outbox_publisher


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with broker:
        async with run_outbox_publisher():
            yield


app = FastAPI(title="Async Payment Service", lifespan=lifespan)
app.include_router(payments_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
