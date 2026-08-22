import logging
import time
from enum import Enum
from typing import Optional
from urllib.parse import urlparse
import httpx
from app.core.resilience.proxy_manager import RotatingProxyManager
from app.core.resilience.antibot import CloudflareBypass, AntiBotDetector, BotStatus
from app.core.collection.vault import SessionVault

logger = logging.getLogger("healscrape.transport")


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


class StealthTransport:
    def __init__(
        self,
        vault: Optional[SessionVault] = None,
        proxy_manager: Optional[RotatingProxyManager] = None,
        cf_bypass: Optional[CloudflareBypass] = None,
    ):
        self.vault = vault
        self.proxy_manager = proxy_manager
        self.cf_bypass = cf_bypass
        self._client: Optional[httpx.AsyncClient] = None
        self._use_stealth = False

    async def _get_proxy_dict(self) -> Optional[dict]:
        if not self.proxy_manager:
            return None
        proxy = await self.proxy_manager.get_proxy()
        if proxy:
            return proxy.dict
        return None

    def _build_headers(self, url: Optional[str] = None) -> dict:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
        if self.vault:
            profile = self.vault.get_session()
            headers["User-Agent"] = profile.get("user_agent", headers["User-Agent"])
            headers.update(profile.get("headers", {}))
            if url:
                cookies = self.vault.get_cookies_for(url)
                if cookies:
                    headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())
        return headers

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = self._build_headers()
            self._client = httpx.AsyncClient(timeout=30.0, follow_redirects=True, headers=headers)
        return self._client

    async def fetch(self, url: str) -> tuple[Optional[str], StatusClass, int]:
        max_retries = 3
        last_status = StatusClass.fatal
        last_code = 0

        for attempt in range(max_retries):
            client = None
            try:
                headers = self._build_headers(url)
                proxy_dict = await self._get_proxy_dict()

                if proxy_dict:
                    client = httpx.AsyncClient(timeout=30.0, follow_redirects=True, headers=headers, proxies=proxy_dict)
                else:
                    client = self._get_client()

                resp = await client.get(url)
                status = classify_status(resp.status_code)
                bot_status = AntiBotDetector.detect(resp.text or "", resp.status_code)

                if bot_status == BotStatus.BLOCKED and self.cf_bypass and not self._use_stealth:
                    self._use_stealth = True
                    text, cf_status, code = await self.cf_bypass.fetch(url)
                    if text:
                        return text, StatusClass.success if cf_status == BotStatus.ALLOWED else StatusClass.blocked, code
                    return text, StatusClass.blocked, code

                if status == StatusClass.blocked and self.vault:
                    self.vault.rotate()

                if proxy_dict and status in (StatusClass.blocked, StatusClass.retryable):
                    proxy = await self.proxy_manager.get_proxy()
                    if proxy:
                        await self.proxy_manager.mark_failed(proxy)
                    if attempt < max_retries - 1:
                        continue

                if proxy_dict and status == StatusClass.success:
                    proxy = await self.proxy_manager.get_proxy()
                    if proxy:
                        await self.proxy_manager.mark_success(proxy)

                last_status = status
                last_code = resp.status_code
                return (resp.text if status == StatusClass.success else None, status, resp.status_code)

            except httpx.TimeoutException:
                last_status = StatusClass.retryable
                if proxy_dict:
                    proxy = await self.proxy_manager.get_proxy()
                    if proxy:
                        await self.proxy_manager.mark_failed(proxy)
            except Exception:
                last_status = StatusClass.fatal
                if proxy_dict:
                    proxy = await self.proxy_manager.get_proxy()
                    if proxy:
                        await self.proxy_manager.mark_failed(proxy)
            finally:
                if client and client is not self._client:
                    await client.aclose()

        return None, last_status, last_code

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
