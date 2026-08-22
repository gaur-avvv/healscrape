import random
import json
import os
from typing import Optional


class SessionVault:
    def __init__(self, profiles_path: Optional[str] = None):
        self._profiles: list[dict] = []
        self._current_index = 0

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
                    "cookies": "",
                },
                {
                    "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "headers": {
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "en-US,en;q=0.9",
                        "Sec-Fetch-Mode": "navigate",
                    },
                    "cookies": "",
                },
                {
                    "user_agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "headers": {
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "en-US,en;q=0.9",
                        "Sec-Fetch-Mode": "navigate",
                    },
                    "cookies": "",
                },
                {
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
                    "headers": {
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "en-US,en;q=0.9",
                    },
                    "cookies": "",
                },
            ]

    def get_session(self) -> dict:
        if not self._profiles:
            return {}
        return self._profiles[self._current_index % len(self._profiles)]

    def rotate(self):
        self._current_index = (self._current_index + 1) % len(self._profiles)
