import httpx
from enum import Enum
from typing import Optional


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
    def __init__(self, vault=None):
        self.vault = vault
        self._client: Optional[httpx.AsyncClient] = None
        self._stealth_client = None
        self._use_stealth = False

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            if self.vault:
                profile = self.vault.get_session()
                headers["User-Agent"] = profile["user_agent"]
                headers.update(profile.get("headers", {}))
            self._client = httpx.AsyncClient(
                timeout=30.0,
                follow_redirects=True,
                headers=headers,
            )
        return self._client

    async def fetch(self, url: str) -> tuple[Optional[str], StatusClass, int]:
        try:
            client = self._get_client()
            resp = await client.get(url)
            status = classify_status(resp.status_code)

            if status == StatusClass.blocked and self.vault and not self._use_stealth:
                self.vault.rotate()
                self._use_stealth = True
                return await self._fetch_stealth(url)

            return resp.text if status == StatusClass.success else None, status, resp.status_code
        except httpx.TimeoutException:
            return None, StatusClass.retryable, 0
        except Exception:
            return None, StatusClass.fatal, 0

    async def _fetch_stealth(self, url: str) -> tuple[Optional[str], StatusClass, int]:
        try:
            from curl_cffi import requests as cffi_requests
            profile = self.vault.get_session() if self.vault else None
            headers = profile.get("headers", {}) if profile else {}
            resp = cffi_requests.get(
                url,
                headers=headers,
                impersonate="chrome120",
                timeout=15.0,
            )
            if resp.status_code == 200:
                return resp.text, StatusClass.success, 200
            return None, classify_status(resp.status_code), resp.status_code
        except Exception:
            return None, StatusClass.fatal, 0

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
