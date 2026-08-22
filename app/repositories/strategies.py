from datetime import datetime
from typing import Optional
from app.database.models import Strategy, StrategyVersion, RepairEvent, Snapshot, Field, Site, StrategyTypeEnum


class StrategyRepository:
    def __init__(self, session):
        self.session = session

    async def get_active(self, site_id: str, strategy_type: StrategyTypeEnum | None = None) -> list[Strategy]:
        from sqlalchemy import select
        stmt = select(Strategy).where(Strategy.site_id == site_id, Strategy.active == True)
        if strategy_type:
            stmt = stmt.where(Strategy.strategy_type == strategy_type)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, site_id: str, strategy_type: StrategyTypeEnum, config: dict, priority: int = 0) -> Strategy:
        import uuid
        strategy = Strategy(
            id=str(uuid.uuid4()),
            site_id=site_id,
            strategy_type=strategy_type,
            priority=priority,
            active=True,
        )
        self.session.add(strategy)
        await self.session.flush()
        version = StrategyVersion(
            id=str(uuid.uuid4()),
            strategy_id=strategy.id,
            version=1,
            config=config,
            quality_score=0.0,
        )
        self.session.add(version)
        await self.session.commit()
        return strategy

    async def update_selector(self, strategy_id: str, new_config: dict, quality_score: float) -> StrategyVersion:
        from sqlalchemy import select
        stmt = select(StrategyVersion).where(StrategyVersion.strategy_id == strategy_id).order_by(StrategyVersion.version.desc()).limit(1)
        result = await self.session.execute(stmt)
        latest = result.scalar_one_or_none()
        new_version = StrategyVersion(
            id=str(__import__('uuid').uuid4()),
            strategy_id=strategy_id,
            version=(latest.version + 1) if latest else 1,
            config=new_config,
            quality_score=quality_score,
        )
        self.session.add(new_version)
        await self.session.commit()
        return new_version

    async def increment_success(self, strategy_id: str):
        from sqlalchemy import select
        stmt = select(Strategy).where(Strategy.id == strategy_id)
        result = await self.session.execute(stmt)
        strategy = result.scalar_one_or_none()
        if strategy:
            strategy.success_count += 1
            strategy.avg_quality_score = (
                (strategy.avg_quality_score * (strategy.success_count - 1) + 1.0) / strategy.success_count
            )
            strategy.last_used = datetime.utcnow()
            await self.session.commit()

    async def increment_failure(self, strategy_id: str):
        from sqlalchemy import select
        stmt = select(Strategy).where(Strategy.id == strategy_id)
        result = await self.session.execute(stmt)
        strategy = result.scalar_one_or_none()
        if strategy:
            strategy.failure_count += 1
            await self.session.commit()
