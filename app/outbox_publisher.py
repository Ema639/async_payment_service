import asyncio
import contextlib
import logging

from app.broker import broker
from app.db.session import SessionLocal
from app.services.outbox_service import OutboxService

logger = logging.getLogger(__name__)


async def outbox_publisher_loop(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            async with SessionLocal() as session:
                service = OutboxService(session)
                events = await service.get_unpublished_events()

                for event in events:
                    await broker.publish(event.payload, queue="payments.new")
                    await service.mark_published(event)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Outbox publish error: %s", exc)

        await asyncio.sleep(1)


@contextlib.asynccontextmanager
async def run_outbox_publisher():
    stop_event = asyncio.Event()
    task = asyncio.create_task(outbox_publisher_loop(stop_event))
    try:
        yield
    finally:
        stop_event.set()
        await task
