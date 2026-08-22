from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Integer, DateTime, Text, Boolean, ForeignKey, JSON, Enum
)
from sqlalchemy.orm import declarative_base, relationship
import enum

Base = declarative_base()


class StrategyTypeEnum(str, enum.Enum):
    api = "api"
    jsonld = "jsonld"
    spa_state = "spa_state"
    css = "css"
    xpath = "xpath"
    semantic = "semantic"


class Site(Base):
    __tablename__ = "sites"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    url = Column(String, nullable=False)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    fields = relationship("Field", back_populates="site")
    strategies = relationship("Strategy", back_populates="site")
    repair_events = relationship("RepairEvent", back_populates="site")
    snapshots = relationship("Snapshot", back_populates="site")


class Field(Base):
    __tablename__ = "fields"

    id = Column(String, primary_key=True)
    site_id = Column(String, ForeignKey("sites.id"), nullable=False)
    name = Column(String, nullable=False)
    selector_type = Column(String)
    selector_value = Column(String)
    data_type = Column(String, default="string")
    nullable = Column(Boolean, default=False)

    site = relationship("Site", back_populates="fields")


class Strategy(Base):
    __tablename__ = "strategies"

    id = Column(String, primary_key=True)
    site_id = Column(String, ForeignKey("sites.id"), nullable=False)
    strategy_type = Column(Enum(StrategyTypeEnum), nullable=False)
    priority = Column(Integer, default=0)
    active = Column(Boolean, default=True)
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    avg_quality_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used = Column(DateTime)

    site = relationship("Site", back_populates="strategies")
    versions = relationship("StrategyVersion", back_populates="strategy")


class StrategyVersion(Base):
    __tablename__ = "strategy_versions"

    id = Column(String, primary_key=True)
    strategy_id = Column(String, ForeignKey("strategies.id"), nullable=False)
    version = Column(Integer, nullable=False)
    config = Column(JSON, nullable=False)
    quality_score = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

    strategy = relationship("Strategy", back_populates="versions")


class RepairEvent(Base):
    __tablename__ = "repair_events"

    id = Column(String, primary_key=True)
    site_id = Column(String, ForeignKey("sites.id"), nullable=False)
    field_name = Column(String)
    failure_type = Column(String, nullable=False)
    old_strategy_id = Column(String, ForeignKey("strategies.id"))
    new_strategy_id = Column(String, ForeignKey("strategies.id"))
    drift_score = Column(Float)
    status = Column(String, nullable=False)
    explanation = Column(Text)
    dom_region = Column(Text)
    quality_before = Column(Float)
    quality_after = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
    repaired_at = Column(DateTime)

    site = relationship("Site", back_populates="repair_events")


class Snapshot(Base):
    __tablename__ = "snapshots"

    id = Column(String, primary_key=True)
    site_id = Column(String, ForeignKey("sites.id"), nullable=False)
    url = Column(String, nullable=False)
    raw_html = Column(Text)
    strategy_id = Column(String, ForeignKey("strategies.id"))
    extracted_data = Column(JSON)
    quality_score = Column(Float)
    fingerprint = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    site = relationship("Site", back_populates="snapshots")


class ScraperRegistry(Base):
    __tablename__ = "scraper_registry"

    id = Column(String, primary_key=True)
    domain_name = Column(String, nullable=False)
    field_key = Column(String, nullable=False)
    active_selector = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class HealingAuditLog(Base):
    __tablename__ = "healing_audit_logs"

    id = Column(String, primary_key=True)
    registry_id = Column(String, ForeignKey("scraper_registry.id"))
    target_url = Column(Text, nullable=False)
    broken_selector = Column(Text, nullable=False)
    healed_selector = Column(Text, nullable=False)
    confidence_score = Column(Float, nullable=False)
    tokens_saved = Column(Integer, nullable=False)
    latency_ms = Column(Integer, nullable=False)
    healed_at = Column(DateTime, default=datetime.utcnow)
