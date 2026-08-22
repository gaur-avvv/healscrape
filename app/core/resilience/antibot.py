import logging
import time
from typing import Optional
from enum import Enum
import httpx

logger = logging.getLogger("healscrape.antibot")


class BotStatus(str, Enum):
    ALLOWED = "allowed"
    BLOCKED = "blocked"
    CAPTCHA = "captcha"
    RATE_LIMITED = "rate_limited"
    UNKNOWN = "unknown"


class CloudflareBypass:
    BROWSER_TARGETS = ["chrome120", "chrome116", "chrome110", "safari15_5", "firefox120"]

    def __init__(self, proxy_manager=None):
        self.proxy_manager = proxy_manager

    async def fetch(self, url: str, max_retries: int = 3) -> tuple[Optional[str], BotStatus, int]:
        for attempt in range(max_retries):
            try:
                from curl_cffi import requests as cffi_requests
                proxy = None
                proxy_url = None

                if self.proxy_manager:
                    proxy = await self.proxy_manager.get_proxy()
                    if proxy:
                        proxy_url = proxy.url

                impersonate = self.BROWSER_TARGETS[attempt % len(self.BROWSER_TARGETS)]

                kwargs = {
                    "url": url,
                    "impersonate": impersonate,
                    "timeout": 15.0,
                    "verify": True,
                }
                if proxy_url:
                    kwargs["proxies"] = {"http": proxy_url, "https": proxy_url}

                resp = cffi_requests.get(**kwargs)

                if resp.status_code == 200:
                    if proxy and self.proxy_manager:
                        await self.proxy_manager.mark_success(proxy)
                    return resp.text, BotStatus.ALLOWED, 200

                if resp.status_code == 403:
                    if proxy and self.proxy_manager:
                        await self.proxy_manager.mark_failed(proxy)
                    if attempt < max_retries - 1:
                        continue
                    return None, BotStatus.BLOCKED, 403

                if resp.status_code == 429:
                    if proxy and self.proxy_manager:
                        await self.proxy_manager.mark_failed(proxy)
                    time.sleep(2 ** attempt)
                    if attempt < max_retries - 1:
                        continue
                    return None, BotStatus.RATE_LIMITED, 429

                if resp.status_code == 503:
                    if proxy and self.proxy_manager:
                        await self.proxy_manager.mark_failed(proxy)
                    if attempt < max_retries - 1:
                        continue
                    return None, BotStatus.CAPTCHA, 503

                return None, BotStatus.UNKNOWN, resp.status_code

            except Exception as e:
                logger.warning(f"Cloudflare bypass attempt {attempt + 1} failed: {e}")
                if proxy and self.proxy_manager:
                    await self.proxy_manager.mark_failed(proxy)
                if attempt < max_retries - 1:
                    continue

        return None, BotStatus.UNKNOWN, 0


class AntiBotDetector:
    BLOCK_INDICATORS = [
        "cf-browser-verification",
        "cf-chl-widget",
        "challenge-platform",
        "cf_captcha_kind",
        "ddos-protection",
        "distilCaptchaForm",
        "perimeterx",
        "datadome",
        "arkose",
    ]

    @staticmethod
    def detect(html: str, status_code: int) -> BotStatus:
        if status_code == 403:
            return BotStatus.BLOCKED
        if status_code == 429:
            return BotStatus.RATE_LIMITED
        if status_code == 503:
            return BotStatus.CAPTCHA

        if not html:
            return BotStatus.UNKNOWN

        html_lower = html.lower()
        for indicator in AntiBotDetector.BLOCK_INDICATORS:
            if indicator.lower() in html_lower:
                return BotStatus.BLOCKED

        return BotStatus.ALLOWED
