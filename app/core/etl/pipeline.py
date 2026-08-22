import re
import html
import unicodedata
import logging
from datetime import datetime, timedelta
from typing import Any, Optional

logger = logging.getLogger("healscrape.etl")


def clean_text(val: Any) -> str:
    if val is None:
        return ""
    text = str(val)
    text = re.sub(r"<[^>]*>", "", text)
    text = html.unescape(text)
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_price(val: Any) -> Optional[float]:
    if val is None:
        return None
    raw = str(val).strip()
    if not raw:
        return None
    clean = re.sub(r"[^\d.,]", "", raw)
    if not clean:
        return None
    if "," in clean and "." not in clean:
        if re.search(r",\d{2}$", clean):
            clean = clean.replace(",", ".")
        else:
            clean = clean.replace(",", "")
    elif "," in clean and "." in clean:
        clean = clean.replace(",", "")
    match = re.search(r"(\d+(?:\.\d+)?)", clean)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            return None
    return None


def parse_date(val: Any) -> datetime:
    if val is None:
        return datetime.utcnow()
    date_str = str(val).lower().strip()
    if not date_str or date_str in ("now", "just now"):
        return datetime.utcnow()
    m = re.search(r"(\d+)\s+day", date_str)
    if m:
        return datetime.utcnow() - timedelta(days=int(m.group(1)))
    m = re.search(r"(\d+)\s+hour", date_str)
    if m:
        return datetime.utcnow() - timedelta(hours=int(m.group(1)))
    m = re.search(r"(\d+)\s+minute", date_str)
    if m:
        return datetime.utcnow() - timedelta(minutes=int(m.group(1)))
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%m/%d/%Y", "%b %d, %Y", "%d %B %Y"):
        try:
            return datetime.strptime(str(val).strip(), fmt)
        except (ValueError, TypeError):
            continue
    return datetime.utcnow()


def dedup_records(records: list[dict], key: str = "title") -> list[dict]:
    seen = set()
    result = []
    for r in records:
        k = r.get(key, "")
        if k and k not in seen:
            seen.add(k)
            result.append(r)
    return records if not result else result


def clean_snapshot(raw_html: str) -> dict:
    if not raw_html:
        return {"title": "", "text_length": 0, "has_content": False}
    title_match = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.DOTALL | re.IGNORECASE)
    title = clean_text(title_match.group(1)) if title_match else ""
    body_text = re.sub(r"<script[^>]*>.*?</script>", "", raw_html, flags=re.DOTALL | re.IGNORECASE)
    body_text = re.sub(r"<style[^>]*>.*?</style>", "", body_text, flags=re.DOTALL | re.IGNORECASE)
    body_text = clean_text(body_text)
    price_matches = re.findall(r"[\$£€]\s*[\d,]+\.?\d*", raw_html)
    prices = [clean_price(p) for p in price_matches]
    prices = [p for p in prices if p is not None]
    return {
        "title": title,
        "text_length": len(body_text),
        "has_content": len(body_text) > 50,
        "prices_found": prices,
        "price_count": len(prices),
        "body_preview": body_text[:500],
    }


def transform_snapshot(snapshot: dict) -> dict:
    extracted = snapshot.get("extracted_data") or {}
    raw_html = snapshot.get("raw_html") or ""
    url = snapshot.get("url", "")
    quality = snapshot.get("quality_score") or 0.0
    created = snapshot.get("created_at")
    cleaned_title = ""
    cleaned_fields = {}
    if isinstance(extracted, dict):
        cleaned_title = clean_text(extracted.get("title", ""))
        for k, v in extracted.items():
            if isinstance(v, str):
                cleaned_fields[k] = clean_text(v)
            else:
                cleaned_fields[k] = v
    html_info = clean_snapshot(raw_html)
    domain = ""
    if url:
        from urllib.parse import urlparse
        domain = urlparse(url).netloc
    return {
        "id": snapshot.get("id", ""),
        "url": url,
        "domain": domain,
        "title": cleaned_title or html_info["title"],
        "quality_score": round(quality, 2),
        "scraped_at": parse_date(created).isoformat() if created else "",
        "has_content": html_info["has_content"],
        "text_length": html_info["text_length"],
        "prices_found": html_info["prices_found"],
        "price_count": html_info["price_count"],
        "body_preview": html_info["body_preview"],
        "extracted_fields": cleaned_fields,
    }
