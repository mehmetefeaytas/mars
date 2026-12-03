#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""Canli demoda gosterilen hissenin selalesini kapanis karti icin kaydeder.

Neden gerekli?
    Kapanis kartindaki selale `docs/figures/case.json`'dan geliyordu ve orada
    OZATD.IS / 54,65 yaziyor. Video ise bastan sona IEYHO (skor 73) uzerinden
    anlatiyor; kapanista baska bir hisse ve baska bir skor cikmasi tutarsizlik.

    `case.json` sunum ve makale tarafindan da okunuyor, o yuzden ona
    dokunulmuyor. Bu betik demo icin AYRI bir kaynak yazar:
        docs/video/demo/case.json

    Sayilar API'den gelir; hicbiri elle yazilmaz.

Kullanim:
    .venv/bin/python scripts/make_demo_case.py
    .venv/bin/python scripts/make_demo_case.py --ticker IEYHO.IS
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "video" / "demo" / "case.json"
API = "http://127.0.0.1:8010"

# Kartta yer var: bes katki + "Diger sinyaller" satiri. Bu yuzden ilk 5 alinir,
# kalan puanlar tek satirda toplanir (kartin kendi mantigi da boyle calisiyor).
TOP_N = 5


def fetch(ticker: str) -> dict:
    url = f"{API}/api/analyze?ticker={urllib.parse.quote(ticker)}"
    try:
        with urllib.request.urlopen(url, timeout=180) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise SystemExit(
            f"API'ye ulasilamadi ({API}). Once sunucuyu baslatin:\n"
            f"  PYTHONPATH=src .venv/bin/uvicorn mars.api:app --port 8010\n"
            f"Hata: {exc}") from exc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker", default="IEYHO.IS",
                    help="canli demoda gosterilen hisse (varsayilan: IEYHO.IS)")
    args = ap.parse_args()

    data = fetch(args.ticker)
    last = len(data["dates"]) - 1
    score = float(data["suspicion"][last])
    ticker = data["ticker"]
    date = data["dates"][last]

    wf = sorted(data.get("waterfall") or [], key=lambda w: -float(w["points"]))
    if not wf:
        raise SystemExit("waterfall bos — analiz uretilemedi")
    # Yalnizca ilk 5 katki yazilir. Kalanini kartin kendisi "Diger sinyaller"
    # satirinda (skor - gosterilen toplam) hesapliyor; buraya da bir satir
    # eklenince kartta IKI adet "Diger sinyaller" cikiyordu.
    rows = [{"signal": w["signal"], "points": round(float(w["points"]), 2)}
            for w in wf[:TOP_N]]

    payload = {
        "ticker": ticker,
        "date": date,
        "score": round(score, 2),
        "waterfall": rows,
        "source": f"{API}/api/analyze?ticker={ticker}",
        "note": ("Canli demo kapanis karti icin uretildi; sayilar API'den gelir. "
                 "Sunum/makale docs/figures/case.json kullanmaya devam eder."),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")

    print(f"{ticker} · {date} · skor {score:.2f}")
    for r in rows:
        print(f"  {r['signal']:32s} {r['points']:6.2f}")
    print(f"yazildi: {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
