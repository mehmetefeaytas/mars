# SPDX-License-Identifier: AGPL-3.0-only
"""RSS haber akislari — piyasa haberlerini ceker ve hisseyle eslestirir.

Tasarim:
  * Standart kutuphane (xml.etree) ile RSS 2.0 parse — agir bagimlilik yok.
  * HTTP icin requests + makul timeout; bir akis dusse digerleri calismaya devam
    eder (kismi basari kabul edilir).
  * Eslestirme: haber metninde sirket adi/ticker aramasi (tickers.py).
"""

from __future__ import annotations

import json
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from ..config import Settings, load_settings
from .sources import NewsItem
from .tickers import match_ticker, match_text_for_ticker

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MARS/0.1; research project)"}

# Akis onbellegi: (feed imzasi) -> (zaman damgasi, haberler, hatalar)
_MEMORY_CACHE: dict[str, tuple[float, list[NewsItem], list[str]]] = {}


@dataclass
class FeedResult:
    items: list[NewsItem]
    source: str
    ok: bool
    error: str = ""


def _parse_date(raw: str | None) -> pd.Timestamp | None:
    if not raw:
        return None
    try:
        from email.utils import parsedate_to_datetime

        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return pd.Timestamp(dt).tz_localize(None)
    except Exception:  # noqa: BLE001
        return None


def parse_rss(xml_text: str | bytes, source: str = "rss") -> list[NewsItem]:
    """RSS 2.0 metnini NewsItem listesine cevirir (ag erisimi YOKTUR — test edilebilir).

    Bytes verilirse ET XML bildirimindeki kodlamayi kullanir (mojibake'i onler);
    str verilirse dogrudan parse eder.
    """
    root = ET.fromstring(xml_text)
    items: list[NewsItem] = []
    for node in root.iter("item"):
        title = (node.findtext("title") or "").strip()
        desc = (node.findtext("description") or "").strip()
        link = (node.findtext("link") or "").strip() or None
        pub = _parse_date(node.findtext("pubDate"))
        if not title:
            continue
        items.append(
            NewsItem(
                headline=title,
                body=desc,
                source=source,
                url=link,
                timestamp=pub,
            )
        )
    return items


def fetch_feed(url: str, source: str | None = None, timeout: int = 12) -> FeedResult:
    """Tek bir RSS akisini ceker ve parse eder."""
    if "//" in url:
        source = source or url.split("/")[2]
    else:
        source = source or url
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=timeout)
        resp.raise_for_status()
        # NOT: resp.text yerine content — bazi akislar charset bildirmez ve
        # requests latin-1'e duser; ET XML bildiriminden dogru cozer.
        items = parse_rss(resp.content, source=source)
        return FeedResult(items=items, source=source, ok=True)
    except Exception as exc:  # noqa: BLE001
        return FeedResult(items=[], source=source, ok=False, error=f"{type(exc).__name__}: {exc}")


def _feed_signature(settings: Settings) -> str:
    return f"{settings.rss_feeds.strip()}|{settings.rss_max_items}"


def _news_cache_path(settings: Settings) -> Path:
    return settings.data_dir / "cache" / "news_feeds.json"


def _news_to_row(item: NewsItem) -> dict:
    return {
        "headline": item.headline,
        "body": item.body,
        "source": item.source,
        "ticker": item.ticker,
        "url": item.url,
        "timestamp": None if item.timestamp is None else pd.Timestamp(item.timestamp).isoformat(),
        "official": bool(item.official),
    }


def _news_from_row(row: dict) -> NewsItem:
    ts = row.get("timestamp")
    return NewsItem(
        headline=row.get("headline", ""),
        body=row.get("body", ""),
        source=row.get("source", ""),
        ticker=row.get("ticker"),
        url=row.get("url"),
        timestamp=None if ts is None else pd.Timestamp(ts),
        official=bool(row.get("official", False)),
    )


def _read_disk_cache(settings: Settings) -> tuple[list[NewsItem], list[str]] | None:
    """Onceki surecten kalan akis onbellegi (surekli aga cikmayi onler)."""
    path = _news_cache_path(settings)
    if not path.exists():
        return None
    ttl_seconds = max(1, settings.rss_cache_minutes) * 60
    if time.time() - path.stat().st_mtime > ttl_seconds:
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("signature") != _feed_signature(settings):
            return None
        items = [_news_from_row(r) for r in payload.get("items", [])]
        return items, list(payload.get("errors", []))
    except Exception:  # noqa: BLE001
        return None


def _write_disk_cache(settings: Settings, items: list[NewsItem], errors: list[str]) -> None:
    path = _news_cache_path(settings)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "signature": _feed_signature(settings),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "errors": errors,
            "items": [_news_to_row(i) for i in items],
        }
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass  # onbellek yazilamazsa islev bozulmaz


def fetch_all_feeds(
    settings: Settings | None = None, *, force: bool = False
) -> tuple[list[NewsItem], list[str]]:
    """Tum yapilandirilmis akislari ceker. Donus: (haberler, hata listesi).

    Onbellek sirasi: bellek -> disk (`data/cache/news_feeds.json`) -> ag.
    Varsayilan TTL `rss_cache_minutes` (10 dk); `force=True` ile atlanir.
    Boylece screener gibi coklu cagiran akislar ayni RSS'i tekrar indirmez.
    """
    settings = settings or load_settings()
    signature = _feed_signature(settings)
    ttl_seconds = max(1, settings.rss_cache_minutes) * 60

    if not force:
        hit = _MEMORY_CACHE.get(signature)
        if hit is not None and time.time() - hit[0] <= ttl_seconds:
            return list(hit[1]), list(hit[2])
        disk = _read_disk_cache(settings)
        if disk is not None:
            _MEMORY_CACHE[signature] = (time.time(), disk[0], disk[1])
            return list(disk[0]), list(disk[1])

    all_items: list[NewsItem] = []
    errors: list[str] = []
    for url in [u.strip() for u in settings.rss_feeds.split(",") if u.strip()]:
        res = fetch_feed(url)
        if res.ok:
            all_items.extend(res.items)
        else:
            errors.append(f"{res.source}: {res.error}")
    # Yeniden eskiye sirala, limit uygula
    dated = [i for i in all_items if i.timestamp is not None]
    dated.sort(key=lambda i: i.timestamp, reverse=True)
    limited = dated[: settings.rss_max_items]

    _MEMORY_CACHE[signature] = (time.time(), limited, errors)
    _write_disk_cache(settings, limited, errors)
    return limited, errors


def clear_feed_cache(settings: Settings | None = None) -> None:
    """Bellek ve disk onbellegini temizler (ayarlar degistiginde)."""
    _MEMORY_CACHE.clear()
    try:
        _news_cache_path(settings or load_settings()).unlink(missing_ok=True)
    except Exception:  # noqa: BLE001
        pass


def news_for_ticker(ticker: str, items: list[NewsItem]) -> list[NewsItem]:
    """Bir ticker ile eslesen haberleri dondurur (sirket adi bazli)."""
    return [i for i in items if match_text_for_ticker(i.text, ticker)]


def auto_match(items: list[NewsItem]) -> dict[str, list[NewsItem]]:
    """Haberleri ticker'lara otomatik baglar (screener icin)."""
    out: dict[str, list[NewsItem]] = {}
    for i in items:
        t = match_ticker(i.text)
        if t:
            out.setdefault(t, []).append(i)
    return out
