from datetime import datetime
from typing import Optional
from app.database.models import Snapshot


class SnapshotRepository:
    def __init__(self, session):
        self.session = session

    async def save(
        self,
        site_id: str,
        url: str,
        raw_html: str,
        extracted_data: Optional[dict] = None,
        quality_score: Optional[float] = None,
        fingerprint: Optional[str] = None,
        strategy_id: Optional[str] = None,
    ) -> Snapshot:
        import uuid
        snapshot = Snapshot(
            id=str(uuid.uuid4()),
            site_id=site_id,
            url=url,
            raw_html=raw_html,
            extracted_data=extracted_data,
            quality_score=quality_score,
            fingerprint=fingerprint,
            strategy_id=strategy_id,
        )
        self.session.add(snapshot)
        await self.session.commit()
        return snapshot

    async def get_latest(self, site_id: str) -> Optional[Snapshot]:
        from sqlalchemy import select
        stmt = (
            select(Snapshot)
            .where(Snapshot.site_id == site_id)
            .order_by(Snapshot.created_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_site(self, site_id: str, limit: int = 20) -> list[Snapshot]:
        from sqlalchemy import select
        stmt = (
            select(Snapshot)
            .where(Snapshot.site_id == site_id)
            .order_by(Snapshot.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
