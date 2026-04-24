import uuid

from app.db.models import Outbox, Payment, PaymentStatus
from app.repositories.payment_repo import PaymentRepository
from app.schemas.payment import PaymentCreateRequest


class PaymentService:
    def __init__(self, repository: PaymentRepository) -> None:
        self.repository = repository

    async def create_payment(self, idempotency_key: str, payload: PaymentCreateRequest) -> Payment:
        existing_payment = await self.repository.get_by_idempotency_key(idempotency_key)
        if existing_payment:
            return existing_payment

        payment_id = uuid.uuid4()

        payment = Payment(
            id=payment_id,
            idempotency_key=idempotency_key,
            amount=payload.amount,
            currency=payload.currency,
            description=payload.description,
            metadata_json=payload.metadata,
            webhook_url=str(payload.webhook_url),
            status=PaymentStatus.pending,
        )

        outbox = Outbox(
            aggregate_type="payment",
            aggregate_id=str(payment_id),
            event_type="payment.created",
            payload={"payment_id": str(payment_id), "attempt": 1},
        )

        return await self.repository.create_with_outbox(payment, outbox)
