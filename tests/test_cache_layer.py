# SPDX-License-Identifier: AGPL-3.0-only
"""Veri/haber onbellek katmani: tekrar tekrar aga cikmayi onleyen davranis."""

import os
import time

import numpy as np
import pandas as pd
import pytest

from mars.config import load_settings
from mars.ingestion import _cache_is_current, _read_cache, _write_cache, last_expected_bar
from mars.news import rss
from mars.news.sources import NewsItem


def _frame(last: str, periods: int = 30) -> pd.DataFrame:
    idx = pd.bdate_range(end=last, periods=periods)
    return pd.DataFrame({"close": np.arange(float(periods))}, index=idx)


def _make_old(path, hours: float) -> None:
    ts = time.time() - hours * 3600
    os.utime(path, (ts, ts))


# --- Piyasa verisi onbellegi ---

def test_last_expected_bar_skips_weekend():
    # Cumartesi 12:00 -> beklenen son bar Cuma
    assert last_expected_bar(pd.Timestamp("2026-12-12 12:00")) == pd.Timestamp("2026-12-11")
    # Pazartesi 09:00 (kapanis oncesi) -> Cuma
    assert last_expected_bar(pd.Timestamp("2026-12-14 09:00")) == pd.Timestamp("2026-12-11")
    # Pazartesi 20:00 (kapanis sonrasi) -> Pazartesi
    assert last_expected_bar(pd.Timestamp("2026-12-14 20:00")) == pd.Timestamp("2026-12-14")


def test_stale_cache_with_up_to_date_data_is_used(tmp_path):
    """TTL dolsa da veri son islem gunune kadarsa aga cikilmaz."""
    last = last_expected_bar().strftime("%Y-%m-%d")
    p = tmp_path / "guncel.parquet"
    _write_cache(p, _frame(last))
    _make_old(p, hours=30)  # TTL 12 saat doldu

    assert _read_cache(p, ttl_hours=12) is None  # eski davranis: reddedilir
    assert _read_cache(p, ttl_hours=12, stale_hours=96) is not None  # yeni: kabul


def test_stale_cache_with_outdated_data_falls_through(tmp_path):
    """Veri son islem gununden eskiyse yine agdan tazeleme yapilir."""
    p = tmp_path / "bayat.parquet"
    _write_cache(p, _frame("2026-01-05"))
    _make_old(p, hours=30)
    assert _read_cache(p, ttl_hours=12, stale_hours=96) is None


def test_cache_beyond_stale_window_is_rejected(tmp_path):
    p = tmp_path / "cok_bayat.parquet"
    _write_cache(p, _frame(last_expected_bar().strftime("%Y-%m-%d")))
    _make_old(p, hours=24 * 30)
    assert _read_cache(p, ttl_hours=12, stale_hours=96) is None


def test_cache_is_current_ignores_fresh_files(tmp_path):
    p = tmp_path / "taze.parquet"
    _write_cache(p, _frame("2020-01-02"))
    assert _cache_is_current(p, _frame("2020-01-02"), ttl_hours=12, stale_hours=96) is True


# --- RSS haber onbellegi ---

def test_feed_fetch_is_cached(tmp_path, monkeypatch):
    rss._MEMORY_CACHE.clear()
    settings = load_settings()
    settings.data_dir = tmp_path
    settings.rss_feeds = "https://ornek.test/rss.xml"
    settings.rss_cache_minutes = 10

    calls = {"n": 0}

    def fake_fetch(url, source=None, timeout=12):
        calls["n"] += 1
        return rss.FeedResult(
            items=[NewsItem(headline="THY rekor yolcu", body="", source="test",
                            timestamp=pd.Timestamp("2026-12-14 08:00"))],
            source="test",
            ok=True,
        )

    monkeypatch.setattr(rss, "fetch_feed", fake_fetch)

    first, errs = rss.fetch_all_feeds(settings)
    second, _ = rss.fetch_all_feeds(settings)  # bellek onbellegi
    assert calls["n"] == 1
    assert len(first) == 1 and not errs
    assert second[0].headline == "THY rekor yolcu"

    # force=True aga yeniden cikmali
    rss.fetch_all_feeds(settings, force=True)
    assert calls["n"] == 2


def test_feed_disk_cache_survives_restart(tmp_path, monkeypatch):
    rss._MEMORY_CACHE.clear()
    settings = load_settings()
    settings.data_dir = tmp_path
    settings.rss_feeds = "https://ornek.test/rss.xml"
    settings.rss_cache_minutes = 10

    calls = {"n": 0}

    def fake_fetch(url, source=None, timeout=12):
        calls["n"] += 1
        return rss.FeedResult(
            items=[NewsItem(headline="ASELS sozlesme", body="", source="test",
                            timestamp=pd.Timestamp("2026-12-14 09:00"))],
            source="test",
            ok=True,
        )

    monkeypatch.setattr(rss, "fetch_feed", fake_fetch)
    rss.fetch_all_feeds(settings)
    assert calls["n"] == 1
    assert (tmp_path / "cache" / "news_feeds.json").exists()

    rss._MEMORY_CACHE.clear()  # surec yeniden basladi gibi
    items, _ = rss.fetch_all_feeds(settings)
    assert calls["n"] == 1  # disk onbelleginden geldi
    assert items[0].headline == "ASELS sozlesme"
    assert items[0].timestamp == pd.Timestamp("2026-12-14 09:00")

    # TTL dolunca yeniden cekilir
    path = tmp_path / "cache" / "news_feeds.json"
    _make_old(path, hours=1)
    rss._MEMORY_CACHE.clear()  # bellek onbellegi de bayatlamis gibi
    rss.fetch_all_feeds(settings)
    assert calls["n"] == 2


@pytest.fixture(autouse=True)
def _clean_memory_cache():
    rss._MEMORY_CACHE.clear()
    yield
    rss._MEMORY_CACHE.clear()
