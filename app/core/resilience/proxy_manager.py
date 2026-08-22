import asyncio
import logging
import random
import time
from dataclasses import dataclass, field
from typing import Optional
import httpx

logger = logging.getLogger("healscrape.proxy")


@dataclass
class Proxy:
    host: str
    port: int
    protocol: str = "http"
    username: str = ""
    password: str = ""
    failures: int = 0
    successes: int = 0
    last_used: float = 0.0
    last_latency: float = 0.0
    is_active: bool = True

    @property
    def url(self) -> str:
        if self.username and self.password:
            return f"{self.protocol}://{self.username}:{self.password}@{self.host}:{self.port}"
        return f"{self.protocol}://{self.host}:{self.port}"

    @property
    def dict(self) -> dict:
        return {"http": self.url, "https": self.url}

    @property
    def success_rate(self) -> float:
        total = self.successes + self.failures
        return self.successes / total if total > 0 else 0.5

    @property
    def score(self) -> float:
        latency_score = max(0.0, 1.0 - (self.last_latency / 5000.0))
        recency_score = max(0.0, 1.0 - (time.time() - self.last_used) / 3600.0)
        return (self.success_rate * 0.6) + (latency_score * 0.3) + (recency_score * 0.1)


class RotatingProxyManager:
    def __init__(self, max_failures: int = 3, cooldown: float = 60.0):
        self._proxies: list[Proxy] = []
        self._current_index = 0
        self._max_failures = max_failures
        self._cooldown = cooldown
        self._lock = asyncio.Lock()

    @property
    def proxy_count(self) -> int:
        return len(self._proxies)

    @property
    def active_count(self) -> int:
        return sum(1 for p in self._proxies if p.is_active)

    async def add_proxy(self, host: str, port: int, protocol: str = "http", username: str = "", password: str = ""):
        proxy = Proxy(host=host, port=port, protocol=protocol, username=username, password=password)
        self._proxies.append(proxy)

    async def load_free_proxies(self):
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(
                    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=5000&country=all&ssl=all&anonymity=all",
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
                )
                if resp.status_code == 200:
                    lines = resp.text.strip().split("\n")[:20]
                    for line in lines:
                        line = line.strip()
                        if ":" in line:
                            host, port_str = line.split(":", 1)
                            try:
                                port = int(port_str.strip())
                                await self.add_proxy(host.strip(), port)
                            except ValueError:
                                continue
        except Exception as e:
            logger.warning(f"Failed to load free proxies: {e}")

    async def get_proxy(self) -> Optional[Proxy]:
        async with self._lock:
            active = [p for p in self._proxies if p.is_active]
            if not active:
                return None
            proxy = max(active, key=lambda p: p.score)
            proxy.last_used = time.time()
            return proxy

    async def mark_failed(self, proxy: Proxy):
        async with self._lock:
            proxy.failures += 1
            if proxy.failures >= self._max_failures:
                proxy.is_active = False
                logger.warning(f"Proxy {proxy.host}:{proxy.port} deactivated after {proxy.failures} failures")

    async def mark_success(self, proxy: Proxy, latency: float = 0.0):
        async with self._lock:
            proxy.successes += 1
            proxy.last_latency = latency

    async def rotate(self) -> Optional[Proxy]:
        async with self._lock:
            self._current_index = (self._current_index + 1) % max(len(self._proxies), 1)
            if not self._proxies:
                return None
            return self._proxies[self._current_index]

    async def validate_proxy(self, proxy: Proxy, timeout: float = 5.0) -> bool:
        try:
            start = time.time()
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(
                    "https://httpbin.org/ip",
                    proxies=proxy.dict,
                    headers={"User-Agent": "Mozilla/5.0"},
                )
                latency = (time.time() - start) * 1000
                proxy.last_latency = latency
                return resp.status_code == 200
        except Exception:
            proxy.last_latency = 9999.0
            return False

    async def validate_all(self) -> tuple[list[Proxy], list[Proxy]]:
        tasks = [self.validate_proxy(p) for p in self._proxies]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        active = []
        dead = []
        for proxy, result in zip(self._proxies, results):
            if isinstance(result, Exception) or not result:
                proxy.is_active = False
                dead.append(proxy)
            else:
                proxy.is_active = True
                active.append(proxy)
        return active, dead

    async def get_best_proxy(self) -> Optional[Proxy]:
        async with self._lock:
            active = [p for p in self._proxies if p.is_active]
            if not active:
                return None
            return max(active, key=lambda p: p.score)

    def get_stats(self) -> dict:
        return {
            "total": len(self._proxies),
            "active": sum(1 for p in self._proxies if p.is_active),
            "dead": sum(1 for p in self._proxies if not p.is_active),
        }


_proxy_manager_singleton: Optional[RotatingProxyManager] = None


def get_proxy_manager() -> RotatingProxyManager:
    global _proxy_manager_singleton
    if _proxy_manager_singleton is None:
        _proxy_manager_singleton = RotatingProxyManager()
    return _proxy_manager_singleton
