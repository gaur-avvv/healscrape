import random
import json
import os
from typing import Optional
from urllib.parse import urlparse


class SessionVault:
    def __init__(self, profiles_path: Optional[str] = None):
        self._profiles: list[dict] = []
        self._current_index = 0
        self._current_domain: Optional[str] = None

        if profiles_path and os.path.exists(profiles_path):
            with open(profiles_path) as f:
                data = json.load(f)
                self._profiles = data.get("profiles", [])
        else:
            self._profiles = [
                {
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "headers": {
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "en-US,en;q=0.9",
                        "Sec-Fetch-Mode": "navigate",
                    },
                    "cookies": {},
                },
                {
                    "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "headers": {
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "en-US,en;q=0.9",
                        "Sec-Fetch-Mode": "navigate",
                    },
                    "cookies": {},
                },
                {
                    "user_agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "headers": {
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "en-US,en;q=0.9",
                        "Sec-Fetch-Mode": "navigate",
                    },
                    "cookies": {},
                },
                {
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
                    "headers": {
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "en-US,en;q=0.9",
                    },
                    "cookies": {},
                },
            ]

    def get_session(self) -> dict:
        if not self._profiles:
            return {}
        return self._profiles[self._current_index % len(self._profiles)]

    def rotate(self):
        self._current_index = (self._current_index + 1) % len(self._profiles)

    def set_domain(self, url: str):
        parsed = urlparse(url)
        self._current_domain = parsed.netloc

    def set_cookie(self, name: str, value: str, domain: Optional[str] = None):
        profile = self.get_session()
        cookies = profile.setdefault("cookies", {})
        target_domain = domain or self._current_domain or ""
        if target_domain not in cookies:
            cookies[target_domain] = {}
        cookies[target_domain][name] = value

    def get_cookies_for(self, url: str) -> dict:
        parsed = urlparse(url)
        domain = parsed.netloc
        profile = self.get_session()
        cookies = profile.get("cookies", {})
        return cookies.get(domain, {})

    def get_cookie_header(self, url: str) -> str:
        cookies = self.get_cookies_for(url)
        if not cookies:
            return ""
        return "; ".join(f"{k}={v}" for k, v in cookies.items())
