from datetime import datetime
from typing import Optional
from app.database.models import RepairEvent


class RepairEventRepository:
    def __init__(self, session):
        self.session = session

    async def create(
        self,
        site_id: str,
        field_name: Optional[str],
        failure_type: str,
        drift_score: float,
        status: str,
        explanation: Optional[str] = None,
        quality_before: Optional[float] = None,
        quality_after: Optional[float] = None,
        old_strategy_id: Optional[str] = None,
        new_strategy_id: Optional[str] = None,
    ) -> RepairEvent:
        import uuid
        event = RepairEvent(
            id=str(uuid.uuid4()),
            site_id=site_id,
            field_name=field_name,
            failure_type=failure_type,
            drift_score=drift_score,
            status=status,
            explanation=explanation,
            quality_before=quality_before,
            quality_after=quality_after,
            old_strategy_id=old_strategy_id,
            new_strategy_id=new_strategy_id,
        )
        self.session.add(event)
        await self.session.commit()
        return event

    async def get_by_site(self, site_id: str, limit: int = 50) -> list[RepairEvent]:
        from sqlalchemy import select
        stmt = (
            select(RepairEvent)
            .where(RepairEvent.site_id == site_id)
            .order_by(RepairEvent.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
