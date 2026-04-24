from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Outbox, Payment, PaymentStatus


class PaymentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_idempotency_key(self, idempotency_key: str) -> Payment | None:
        stmt: Select[tuple[Payment]] = select(Payment).where(Payment.idempotency_key == idempotency_key)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id(self, payment_id: UUID) -> Payment | None:
        stmt: Select[tuple[Payment]] = select(Payment).where(Payment.id == payment_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_with_outbox(self, payment: Payment, outbox: Outbox) -> Payment:
        self.session.add(payment)
        self.session.add(outbox)
        await self.session.commit()
        await self.session.refresh(payment)
        return payment

    async def mark_processed(self, payment_id: UUID, status: PaymentStatus) -> None:
        payment = await self.get_by_id(payment_id)
        if payment is None:
            return

        payment.status = status
        payment.processed_at = datetime.now(timezone.utc)
        await self.session.commit()
