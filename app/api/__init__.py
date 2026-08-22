from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

router = APIRouter()


class SiteOut(BaseModel):
    id: str
    name: str
    url: str
    active: bool
    created_at: datetime


class StrategyOut(BaseModel):
    id: str
    site_id: str
    strategy_type: str
    priority: int
    active: bool
    success_count: int
    failure_count: int
    avg_quality_score: float
    created_at: Optional[datetime]
    last_used: Optional[datetime]


class RepairEventOut(BaseModel):
    id: str
    site_id: str
    field_name: Optional[str]
    failure_type: str
    drift_score: Optional[float]
    status: str
    explanation: Optional[str]
    quality_before: Optional[float]
    quality_after: Optional[float]
    created_at: datetime
    repaired_at: Optional[datetime]


class SnapshotOut(BaseModel):
    id: str
    site_id: str
    url: str
    extracted_data: Optional[dict]
    quality_score: Optional[float]
    fingerprint: Optional[str]
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    service: str


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(status="ok", service="healscrape")


@router.get("/sites", response_model=list[SiteOut])
async def list_sites():
    return []


@router.get("/sites/{site_id}/strategies", response_model=list[StrategyOut])
async def get_strategies(site_id: str):
    return []


@router.get("/sites/{site_id}/repairs", response_model=list[RepairEventOut])
async def get_repairs(site_id: str):
    return []


@router.get("/sites/{site_id}/snapshots", response_model=list[SnapshotOut])
async def get_snapshots(site_id: str):
    return []


@router.post("/sites/{site_id}/scrape")
async def trigger_scrape(site_id: str):
    return {"status": "triggered", "site_id": site_id}


@router.post("/sites/{site_id}/mutate")
async def inject_mutation(site_id: str, mutation_type: str = "class_rename"):
    return {"status": "mutated", "site_id": site_id, "mutation_type": mutation_type}


@router.get("/benchmark")
async def get_benchmark():
    return {"recovery_rate": 0.0, "total_mutations": 0, "recovered": 0}
