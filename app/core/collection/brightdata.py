import httpx
import hashlib
from typing import Optional
from app.config import get_settings

settings = get_settings()


class BrightDataClient:
    BASE_URL = "https://api.brightdata.com"

    def __init__(self):
        self.api_key = settings.bright_data_api_key
        self.zone = settings.bright_data_zone
        self.studio_id = settings.bright_data_scraper_studio_id
        self._client = httpx.AsyncClient(
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=60.0,
        )

    async def scrape(self, url: str) -> Optional[dict]:
        if not self.api_key:
            return None
        try:
            payload = {
                "url": url,
                "format": "html",
                "country": "us",
            }
            resp = await self._client.post(
                f"{self.BASE_URL}/scrape",
                json=payload,
            )
            if resp.status_code == 200:
                return {"html": resp.text, "fingerprint": hashlib.md5(resp.text.encode()).hexdigest()}
            return None
        except Exception:
            return None

    async def close(self):
        await self._client.aclose()
