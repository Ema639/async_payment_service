from datetime import datetime, timezone

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Outbox


class OutboxService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_unpublished_events(self, limit: int = 100) -> list[Outbox]:
        stmt: Select[tuple[Outbox]] = (
            select(Outbox)
            .where(Outbox.published_at.is_(None))
            .order_by(Outbox.created_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def mark_published(self, event: Outbox) -> None:
        event.published_at = datetime.now(timezone.utc)
        await self.session.commit()
