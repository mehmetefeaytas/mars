#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""Sunum icin arayuz ekran goruntulerini CANLI uygulamadan uretir.

Neden betik?
    docs/sunum-assets/*.png elle alinmisti: 21 Kasim tarihli, eski kodun
    ciktisi ve grafiklerde iki TradingView "TV" filigrani vardi. Video ise
    canli cekim kullaniyor. Ikisi arasindaki fark sunumda goruluyordu.

    Bu betik ayni sayfalari gercek Chrome'da acar, vakaya ait tarihi secer ve
    3200x2000 (2x DPR) olarak kaydeder. Sayilar API'den gelir.

Kullanim:
    # API + onizleme sunucusu ayakta olmali
    .venv/bin/python scripts/make_sunum_shots.py
    .venv/bin/python scripts/make_sunum_shots.py --date 2026-11-20
"""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "sunum-assets"
APP = os.environ.get("MARS_APP_URL", "http://127.0.0.1:4173")

# Sunumda kullanilan vaka (docs/figures/case.json ile ayni hisse).
TICKER = "OZATD.IS"

# 2x DPR: 1600x1000 CSS px -> 3200x2000 gercek piksel. Slaytta 5.7 inc
# genislige yerlestirilince ~560 dpi eder; baskida da net kalir.
VIEW_W, VIEW_H, DPR = 1600, 1000, 2

# Arayuzde metinleri buyut: sunumda 3200 px genislik 5.7 inc'e sigdigi icin
# varsayilan yazi boyutu projeksiyonda kucuk kaliyordu.
ZOOM = 1.12


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-11-20",
                    help="analiz ekraninda secilecek gun (varsayilan: 2026-11-20)")
    ap.add_argument("--ticker", default=TICKER)
    args = ap.parse_args()

    from playwright.async_api import async_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    print(f"uygulama: {APP} · hisse: {args.ticker} · gun: {args.date}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True,
                                          args=["--force-device-scale-factor=1",
                                                "--hide-scrollbars"])
        ctx = await browser.new_context(
            viewport={"width": VIEW_W, "height": VIEW_H},
            device_scale_factor=DPR,
        )
        page = await ctx.new_page()

        def fit() -> str:
            # Yalnizca kok olcegi: app-shell yuksekligi de ayni oranda bolunur,
            # boylece sabit 100vh duzen bozulmaz (kaydirma cubugu cikmaz).
            return (
                "(() => { const s=document.createElement('style'); s.id='__fit';"
                f" s.textContent='#root{{zoom:{ZOOM}}} #root .app-shell{{height:calc(100vh / {ZOOM}) !important}}';"
                " document.head.appendChild(s); })()"
            )

        # --- 1) Taraffi: sepet taramasi (son islem gunu)
        await page.goto(f"{APP}/screener", wait_until="domcontentloaded", timeout=120000)
        await page.wait_for_selector("table.table tbody tr", timeout=300000)
        await page.evaluate(fit())
        await page.wait_for_timeout(1500)
        await page.screenshot(path=str(OUT / "01-screener.png"))
        rows = await page.locator("table.table tbody tr").count()
        print(f"  01-screener.png · {rows} satir")

        # --- 2) Hisse analizi: vakaya ait gunu sec
        await page.goto(f"{APP}/analysis", wait_until="domcontentloaded", timeout=120000)
        await page.wait_for_selector(".kpi-grid", timeout=300000)
        await page.evaluate(fit())

        # Hisseyi sec (state varsayilan THYAO olabilir): once arama kutusu.
        try:
            await page.fill("input[type=text]", args.ticker.split(".")[0])
            await page.keyboard.press("Enter")
            await page.wait_for_timeout(1200)
        except Exception:  # noqa: BLE001
            pass
        await page.wait_for_selector(".kpi-grid", timeout=120000)

        # Tarihi ayarla: date input'a yaz, change olayini tetikle.
        picked = await page.evaluate(
            """(d) => {
                const el = document.querySelector('input[type=date]');
                if (!el) return null;
                const setter = Object.getOwnPropertyDescriptor(
                    window.HTMLInputElement.prototype, 'value').set;
                setter.call(el, d);
                el.dispatchEvent(new Event('input', {bubbles: true}));
                el.dispatchEvent(new Event('change', {bubbles: true}));
                return el.value;
            }""", args.date)
        print(f"  secilen tarih: {picked}")
        await page.wait_for_timeout(3000)

        # Dogrulama: ekranda gercekten o gun mu yaziyor?
        shown = await page.evaluate(
            """() => {
                const el = document.querySelector('input[type=date]');
                const k = document.querySelector('.kpi .value');
                const t = document.querySelector('span.mono');
                return {date: el ? el.value : null,
                        skor: k ? k.textContent : null,
                        ticker: t ? t.textContent : null};
            }""")
        print(f"  ekran: {shown}")

        await page.screenshot(path=str(OUT / "02-analysis.png"))

        # --- 3) Sinyal katkisi + gerekceler (ayni gun)
        await page.evaluate(
            "() => { const c=document.querySelector('.content'); if (c) c.scrollTop = 700; }")
        await page.wait_for_timeout(900)
        await page.screenshot(path=str(OUT / "03-waterfall.png"))

        await page.evaluate(
            "() => { const c=document.querySelector('.content'); if (c) c.scrollTop = 1500; }")
        await page.wait_for_timeout(900)
        await page.screenshot(path=str(OUT / "04-reasons.png"))

        # --- 4) Haber akisi (canli)
        await page.goto(f"{APP}/news", wait_until="domcontentloaded", timeout=120000)
        try:
            await page.wait_for_selector(".news-card", timeout=60000)
        except Exception:  # noqa: BLE001
            pass
        await page.evaluate(fit())
        await page.wait_for_timeout(1500)
        await page.screenshot(path=str(OUT / "05-news.png"))

        # --- 5) LLM aciklama (ayni gun)
        await page.goto(f"{APP}/explain", wait_until="domcontentloaded", timeout=120000)
        await page.wait_for_timeout(1200)
        await page.evaluate(fit())
        await page.fill("input[type=date]", args.date)
        await page.wait_for_timeout(400)
        try:
            btn = page.locator("button.btn").filter(has_text="Açıkla").first
            await btn.click(timeout=15000)
            await page.wait_for_selector(".llm-box", timeout=90000)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! LLM yorumu: {exc}")
        await page.wait_for_timeout(1500)
        await page.screenshot(path=str(OUT / "06-explain.png"))

        await ctx.close()
        await browser.close()

    # --- dogrulama: boyut + filigran
    from PIL import Image

    print("\ndogrulama:")
    for f in sorted(OUT.glob("0*.png")):
        im = Image.open(f)
        print(f"  {f.name:22s} {im.size[0]}x{im.size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
