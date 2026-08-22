import hashlib
import re
from typing import Optional
from bs4 import BeautifulSoup


def compute_fingerprint(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    tags = [tag.name for tag in soup.find_all(True)]
    classes = []
    for tag in soup.find_all(True):
        cls = tag.get("class", [])
        if cls:
            classes.extend(cls)
    structure = " ".join(tags[:200])
    class_sig = " ".join(sorted(set(classes)))[:500]
    raw = structure + "|" + class_sig
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def compute_drift(old_fingerprint: str, new_fingerprint: str) -> float:
    if old_fingerprint == new_fingerprint:
        return 0.0
    max_len = max(len(old_fingerprint), len(new_fingerprint))
    if max_len == 0:
        return 0.0
    matches = sum(1 for a, b in zip(old_fingerprint, new_fingerprint) if a == b)
    return 1.0 - (matches / max_len)
