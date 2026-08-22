import logging
from typing import Optional
from dataclasses import dataclass
import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger("healscrape.search")


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


class DuckDuckGoSearch:
    BASE_URL = "https://html.duckduckgo.com/html/"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    def __init__(self, proxy_manager=None):
        self.proxy_manager = proxy_manager

    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        results = []

        try:
            async with httpx.AsyncClient(
                timeout=30.0,
                follow_redirects=True,
                headers=self.HEADERS,
            ) as client:
                resp = await client.post(
                    self.BASE_URL,
                    data={"q": query},
                )

                if resp.status_code == 429:
                    import asyncio
                    await asyncio.sleep(2)
                    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True, headers=self.HEADERS) as client2:
                        resp = await client2.post(self.BASE_URL, data={"q": query})

                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, "lxml")
                    for result in soup.find_all("div", class_="result"):
                        title_tag = result.find("a", class_="result__a")
                        snippet_tag = result.find("a", class_="result__snippet")
                        if title_tag and title_tag.get("href"):
                            href = title_tag["href"]
                            if href.startswith("http"):
                                results.append(SearchResult(
                                    title=title_tag.get_text(strip=True),
                                    url=href,
                                    snippet=snippet_tag.get_text(strip=True) if snippet_tag else "",
                                ))
                            if len(results) >= max_results:
                                break

        except Exception as e:
            logger.warning(f"DuckDuckGo search failed: {e}")

        return results

    async def get_instant_answer(self, query: str) -> Optional[str]:
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(
                    "https://api.duckduckgo.com/",
                    params={"q": query, "format": "json", "no_redirect": 1, "skip_disambig": 1},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("AbstractText") or data.get("Answer") or None
        except Exception:
            pass
        return None
