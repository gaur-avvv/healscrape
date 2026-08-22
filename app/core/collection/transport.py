import httpx
from enum import Enum
from typing import Optional
from app.config import get_settings

settings = get_settings()


class StatusClass(str, Enum):
    success = "success"
    retryable = "retryable"
    blocked = "blocked"
    fatal = "fatal"


def classify_status(status_code: int) -> StatusClass:
    if 200 <= status_code < 300:
        return StatusClass.success
    if status_code in (429, 500, 502, 503, 504):
        return StatusClass.retryable
    if status_code == 403:
        return StatusClass.blocked
    return StatusClass.fatal


class Transport:
    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )

    async def fetch(self, url: str) -> tuple[Optional[str], StatusClass, int]:
        try:
            resp = await self.client.get(url)
            status = classify_status(resp.status_code)
            return resp.text if status == StatusClass.success else None, status, resp.status_code
        except httpx.TimeoutException:
            return None, StatusClass.retryable, 0
        except Exception:
            return None, StatusClass.fatal, 0

    async def close(self):
        await self.client.aclose()
