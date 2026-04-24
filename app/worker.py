import asyncio
import random
from uuid import UUID

import httpx
from faststream import FastStream

from app.broker import broker
from app.db.models import PaymentStatus
from app.db.session import SessionLocal
from app.repositories.payment_repo import PaymentRepository

MAX_ATTEMPTS = 3


def next_delay(attempt: int) -> int:
    return 2 ** (attempt - 1)


async def emulate_gateway() -> PaymentStatus:
    await asyncio.sleep(random.randint(2, 5))
    return PaymentStatus.succeeded if random.random() < 0.9 else PaymentStatus.failed


async def send_webhook_with_retry(url: str, payload: dict) -> bool:
    async with httpx.AsyncClient(timeout=10.0) as client:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = await client.post(url, json=payload)
                if response.status_code < 500:
                    return response.is_success
            except httpx.HTTPError:
                pass

            if attempt < MAX_ATTEMPTS:
                await asyncio.sleep(next_delay(attempt))

    return False


@broker.subscriber("payments.new")
async def process_payment(message: dict) -> None:
    payment_id = UUID(message["payment_id"])
    attempt = int(message.get("attempt", 1))

    async with SessionLocal() as session:
        repository = PaymentRepository(session)
        payment = await repository.get_by_id(payment_id)
        if payment is None:
            return

        if payment.status != PaymentStatus.pending:
            return

        status = await emulate_gateway()
        await repository.mark_processed(payment_id, status)

        webhook_ok = await send_webhook_with_retry(
            payment.webhook_url,
            {
                "payment_id": str(payment.id),
                "status": status.value,
                "processed_at": payment.processed_at.isoformat() if payment.processed_at else None,
            },
        )

        if webhook_ok:
            return

        if attempt >= MAX_ATTEMPTS:
            await broker.publish({"payment_id": str(payment_id), "reason": "webhook_failed"}, queue="payments.dlq")
            return

        await broker.publish({"payment_id": str(payment_id), "attempt": attempt + 1}, queue="payments.new")


app = FastStream(broker)
