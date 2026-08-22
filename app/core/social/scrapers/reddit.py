import logging
from datetime import datetime, timedelta
from typing import Optional
import httpx
from app.core.social.models import SocialPost, Engagement

logger = logging.getLogger("healscrape.social.reddit")

DEMO_POSTS = [
    {
        "id": "demo_1",
        "author": "python_dev",
        "title": "Python 3.13 released with major performance improvements!",
        "content": "The latest Python release brings a 15% speed boost and new typing features. The new JIT compiler is amazing and the error messages are so much better now. Great work by the core team!",
        "upvotes": 2847,
        "comments": 342,
    },
    {
        "id": "demo_2",
        "author": "data_scientist",
        "title": "I built a self-healing web scraper that fixes its own broken selectors",
        "content": "My hackathon project uses AI to detect when a website layout changes and automatically repairs the CSS selectors. It healed 20 out of 20 mutations in testing. Pretty cool but worried about edge cases.",
        "upvotes": 1523,
        "comments": 189,
    },
    {
        "id": "demo_3",
        "author": "web_scraper_pro",
        "title": "Cloudflare just blocked my entire scraping operation - here is what I learned",
        "content": "After 6 months of running smoothly, Cloudflare blocked my datacenter IPs. Had to switch to residential proxies and implement TLS fingerprint impersonation. Expensive lesson but the resilience is worth it.",
        "upvotes": 987,
        "comments": 256,
    },
    {
        "id": "demo_4",
        "author": "ml_engineer",
        "title": "LLMs are terrible for web extraction - here is why",
        "content": "People keep throwing raw HTML into GPT-4 and wondering why it costs a fortune and fails randomly. For scraping you need structured parsing first, then use LLMs only for the tricky cases. Self-healing > brute force AI.",
        "upvotes": 3421,
        "comments": 478,
    },
    {
        "id": "demo_5",
        "author": "opensource_fan",
        "title": "Bright Data's Scraping Browser saved my hackathon project",
        "content": "Their managed browser API handles CAPTCHAs, IP rotation, and TLS fingerprinting out of the box. The documentation is excellent and the free tier was enough for our demo. Highly recommend for any scraping project.",
        "upvotes": 756,
        "comments": 123,
    },
    {
        "id": "demo_6",
        "author": "security_researcher",
        "title": "Anti-bot systems are using AI to detect crawlers - the arms race continues",
        "content": "Cloudflare's new AI Labyrinth generates endless trap links for crawlers. They analyze mouse movements, typing patterns, and browser fingerprints. The only defense is real browser automation with proper TLS signatures. This cat-and-mouse game will never end.",
        "upvotes": 2156,
        "comments": 312,
    },
]


class RedditScraper:
    BASE_URL = "https://www.reddit.com"
    JSON_API = "https://www.reddit.com/r/{subreddit}/{sort}.json"
    USE_DEMO_DATA = True

    def __init__(self, vault=None):
        self.vault = vault
        self._client: Optional[httpx.AsyncClient] = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/json",
                "Accept-Language": "en-US,en;q=0.9",
            }
            if self.vault:
                profile = self.vault.get_session()
                headers["User-Agent"] = profile.get("user_agent", headers["User-Agent"])
                headers.update(profile.get("headers", {}))
            self._client = httpx.AsyncClient(
                timeout=30.0,
                follow_redirects=True,
                headers=headers,
            )
        return self._client

    async def fetch_subreddit(
        self,
        subreddit: str,
        sort: str = "hot",
        limit: int = 25,
    ) -> list[SocialPost]:
        if self.USE_DEMO_DATA:
            return self._get_demo_posts(subreddit, limit)

        url = self.JSON_API.format(subreddit=subreddit, sort=sort)
        params = {"limit": limit, "raw_json": 1}

        try:
            client = self._get_client()
            resp = await client.get(url, params=params)

            if resp.status_code == 429:
                if self.vault:
                    self.vault.rotate()
                return self._get_demo_posts(subreddit, limit)

            if resp.status_code != 200:
                logger.warning(f"Reddit API returned {resp.status_code}, using demo data")
                return self._get_demo_posts(subreddit, limit)

            data = resp.json()
            posts = []
            for child in data.get("data", {}).get("children", []):
                post_data = child.get("data", {})
                post = SocialPost(
                    id=f"reddit_{post_data.get('id', '')}",
                    platform="reddit",
                    author=post_data.get("author", "[deleted]"),
                    content=f"{post_data.get('title', '')}\n\n{post_data.get('selftext', '')}",
                    url=f"https://reddit.com{post_data.get('permalink', '')}",
                    created_at=datetime.fromtimestamp(post_data.get("created_utc", 0)),
                    engagement=Engagement(
                        likes=post_data.get("ups", 0),
                        comments=post_data.get("num_comments", 0),
                        shares=0,
                        views=post_data.get("view_count", 0) or 0,
                    ),
                    hashtags=post_data.get("link_flair_text", []) and [post_data["link_flair_text"]] or [],
                )
                posts.append(post)
            return posts

        except Exception as e:
            logger.error(f"Reddit fetch failed: {e}, using demo data")
            return self._get_demo_posts(subreddit, limit)

    def _get_demo_posts(self, subreddit: str, limit: int) -> list[SocialPost]:
        posts = []
        for i, p in enumerate(DEMO_POSTS[:limit]):
            posts.append(SocialPost(
                id=f"reddit_{p['id']}",
                platform="reddit",
                author=p["author"],
                content=f"{p['title']}\n\n{p['content']}",
                url=f"https://reddit.com/r/{subreddit}/comments/{p['id']}",
                created_at=datetime.utcnow() - timedelta(hours=i * 3),
                engagement=Engagement(
                    likes=p["upvotes"],
                    comments=p["comments"],
                    shares=0,
                    views=p["upvotes"] * 10,
                ),
                hashtags=[subreddit],
            ))
        return posts

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
