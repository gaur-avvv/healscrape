import logging
from datetime import datetime, timedelta
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from app.core.social.models import SocialPost, Engagement

logger = logging.getLogger("healscrape.social.youtube")

DEMO_VIDEOS = [
    {"id": "dQw4w9WgXcQ", "title": "Python Tutorial for Beginners - Full Course", "author": "Programming with Mosh", "views": 15200000, "likes": 420000},
    {"id": "abc123def456", "title": "I Built a Self-Healing Web Scraper in 48 Hours", "author": "TechHackathon", "views": 890000, "likes": 34000},
    {"id": "xyz789uvw012", "title": "Why Cloudflare is Winning the War on Scrapers", "author": "Security Weekly", "views": 456000, "likes": 18000},
    {"id": "demo456789", "title": "Bright Data Scraping Browser - Honest Review", "author": "DevOps Diaries", "views": 234000, "likes": 12000},
    {"id": "test999888", "title": "The Death of Static Selectors: AI-Powered Web Extraction", "author": "AI Engineering Hub", "views": 1200000, "likes": 56000},
]


class YouTubeScraper:
    BASE_URL = "https://www.youtube.com"
    USE_DEMO_DATA = True

    def __init__(self, vault=None):
        self.vault = vault
        self._client: Optional[httpx.AsyncClient] = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            }
            if self.vault:
                profile = self.vault.get_session()
                headers["User-Agent"] = profile.get("user_agent", headers["User-Agent"])
            self._client = httpx.AsyncClient(timeout=30.0, follow_redirects=True, headers=headers)
        return self._client

    async def fetch_video(self, video_id: str) -> Optional[SocialPost]:
        if self.USE_DEMO_DATA:
            for v in DEMO_VIDEOS:
                if v["id"] == video_id:
                    return SocialPost(
                        id=f"youtube_{video_id}",
                        platform="youtube",
                        author=v["author"],
                        content=v["title"],
                        url=f"{self.BASE_URL}/watch?v={video_id}",
                        created_at=datetime.utcnow() - timedelta(days=7),
                        engagement=Engagement(likes=v["likes"], comments=v["likes"] // 50, views=v["views"]),
                    )
            return None

    async def fetch_trending(self, region: str = "US") -> list[SocialPost]:
        if self.USE_DEMO_DATA:
            return [
                SocialPost(
                    id=f"youtube_{v['id']}",
                    platform="youtube",
                    author=v["author"],
                    content=v["title"],
                    url=f"{self.BASE_URL}/watch?v={v['id']}",
                    created_at=datetime.utcnow() - timedelta(hours=i * 6),
                    engagement=Engagement(likes=v["likes"], comments=v["likes"] // 50, views=v["views"]),
                )
                for i, v in enumerate(DEMO_VIDEOS)
            ]
        return []

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
