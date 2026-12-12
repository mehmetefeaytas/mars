#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""MARS tanitim videosu — CANLI DEMO kaydi ve kurgusu.

Ne yapar?
  1. Uygulamayi gercek Chrome'da acar (headless), 1920x1080.
  2. CDP screencast ile ekrani kaydeder (~60 kare/sn, sadece degisim aninda kare).
  3. beats.json'daki her sahne icin, sesin basladigi ana senkronize eylemleri
     uygular: imlec kayisi, ilgili alanin vurgulanmasi (spotlight + halka),
     gercek tik, kaydirma, sayfa gecisi.
  4. Sahneleri birlestirir: canli kareler + 3 tam-kare grafik (baslik, esik
     matematigi, kapanis) — grafikler HAREKETSIZ (ken-burns yok).
  5. Sesi sahne sahne yerlestirir (gercek olculen surelerden).

Neden CDP screencast?
  Geleneksel "screenshot dongusu" 20-50 ms/kare yer; 30 fps icin yetmez ve
  zamanla kayar. CDP, Chrome'un kendi boyama dongusune baglanir: her kare
  boyandigi anda zaman damgasiyla gelir. Boylece kayit gercek zamanla birebir
  hizali kalir ve soz ile eylem kaymaz.

Kullanim:
    .venv/bin/python scripts/record_demo.py                # kaydet + kodla
    .venv/bin/python scripts/record_demo.py --probe        # sadece ornek kareler
    .venv/bin/python scripts/record_demo.py --keep-frames  # kareleri silme
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "docs" / "video" / "demo"
BEATS_JSON = DEMO / "beats.json"
# Kartlar `make_video_cards.py` ile ayni kaynaktan okunmali: o betik
# MARS_VIDEO_ASSETS'e yaziyor. Burasi da ayni degiskeni okumazsa kayit eski
# kartlarla yapilir (bir kez tam olarak bu oldu: kapanis karti OZATD 54,65
# gosterirken video IEYHO 73 anlatiyordu).
STAGE = Path(os.environ.get(
    "MARS_VIDEO_STAGE",
    "/private/var/folders/v_/vcr_n0s153d9mxt1fgnb2fyw0000gn/T/mars-demo",
))
# Kartlar: once gecici dizin (make_video_cards.py'nin varsayilan ciktisi),
# yoksa depo kopyasi. Depo oncelikli olsaydi, kart yeniden uretilip gecici
# dizine yazildiginda render ESKI karti kullanirdi (bir kez oldu: baslik
# kartinda %9 kaldi, anlatim %9,5 diyordu).
ASSETS = Path(os.environ.get("MARS_VIDEO_ASSETS", STAGE / "assets"))
if not os.environ.get("MARS_VIDEO_ASSETS") and not (ASSETS / "card-title.png").exists():
    ASSETS = ROOT / "video" / "assets"
FRAMES = STAGE / "frames"
OUT = STAGE / "MARS_tanitim.mp4"

APP = os.environ.get("MARS_APP_URL", "http://127.0.0.1:4173")
W, H, FPS = 1920, 1080, 30
ZOOM = 1.12

STATIC_MEDIA = {
    "title": ASSETS / "card-title.png",
    "threshold": ASSETS / "card-threshold.png",
    "closing": ASSETS / "card-closing.png",
}

# --------------------------------------------------------------------------
# Sayfa icine enjekte edilen katman: imlec, spotlight, halka, tik dalgasi
# --------------------------------------------------------------------------
OVERLAY_JS = r"""
(() => {
  if (window.__mars) return true;
  const ov = document.createElement('div');
  ov.id = '__ov';
  ov.style.cssText = 'position:fixed;inset:0;z-index:2147483647;pointer-events:none;';
  ov.innerHTML = `
    <div id="__dimwrap" style="position:absolute;inset:0;opacity:0;transition:opacity .26s ease">
      <div class="__d" style="position:absolute;left:0;right:0;top:0;background:rgba(3,6,11,.52)"></div>
      <div class="__d" style="position:absolute;left:0;right:0;bottom:0;background:rgba(3,6,11,.52)"></div>
      <div class="__d" style="position:absolute;left:0;background:rgba(3,6,11,.52)"></div>
      <div class="__d" style="position:absolute;right:0;background:rgba(3,6,11,.52)"></div>
    </div>
    <div id="__ring" style="position:absolute;border:2px solid #F7941D;border-radius:14px;
         opacity:0;transition:opacity .26s ease;box-sizing:border-box;
         box-shadow:0 0 0 1px rgba(247,148,29,.30),0 0 30px 5px rgba(247,148,29,.22)"></div>
    <div id="__cur" style="position:absolute;left:0;top:0;width:30px;height:30px;
         transition:transform .62s cubic-bezier(.22,.61,.36,1);will-change:transform;
         filter:drop-shadow(0 3px 6px rgba(0,0,0,.55))">
      <svg viewBox="0 0 24 24" width="30" height="30">
        <path d="M5.2 2.6 20.2 12.2l-6.9.7 2.7 7.1-2.9 1.1-2.7-7.2-5.2 3.8z"
              fill="#ffffff" stroke="#0b0d12" stroke-width="1.15" stroke-linejoin="round"/>
      </svg>
    </div>`;
  document.body.appendChild(ov);

  const cur = ov.querySelector('#__cur');
  const ring = ov.querySelector('#__ring');
  const dwrap = ov.querySelector('#__dimwrap');
  const dBars = ov.querySelectorAll('.__d');
  const pos = { x: 1180, y: 600 };

  const el = (sel) => {
    if (typeof sel !== 'string') return sel;
    const [base, idx] = sel.split('::');
    const list = document.querySelectorAll(base);
    return idx === undefined ? list[0] : list[parseInt(idx, 10)];
  };
  const rectOf = (sel) => { const e = el(sel); return e ? e.getBoundingClientRect() : null; };
  const paint = () => { cur.style.transform = `translate3d(${pos.x}px,${pos.y}px,0)`; };
  paint();

  window.__mars = {
    cursorTo(x, y, ms) {
      cur.style.transitionDuration = (ms == null ? 620 : ms) + 'ms';
      pos.x = x; pos.y = y; paint();
    },
    cursorToEl(sel, fx, fy, ms) {
      const r = rectOf(sel); if (!r) return null;
      const x = r.left + r.width * (fx == null ? 0.5 : fx);
      const y = r.top + r.height * (fy == null ? 0.5 : fy);
      window.__mars.cursorTo(x, y, ms); return { x: Math.round(x), y: Math.round(y) };
    },
    center(sel) { const r = rectOf(sel); return r ? { x: r.left + r.width/2, y: r.top + r.height/2 } : null; },
    spot(sel, pad) {
      const r = rectOf(sel); if (!r) return null;
      pad = pad == null ? 10 : pad;
      const x = Math.max(0, r.left - pad), y = Math.max(0, r.top - pad);
      const w = Math.min(innerWidth - x, r.width + pad * 2);
      const h = Math.min(innerHeight - y, r.height + pad * 2);
      ring.style.left = x + 'px'; ring.style.top = y + 'px';
      ring.style.width = w + 'px'; ring.style.height = h + 'px';
      // Deligin etrafindaki dort bant: maske yerine duz dikdortgenler.
      // (SVG mask bazi Chrome surumlerinde uygulanmiyordu -> karartma
      //  hic gorunmuyordu; bu yontem her yerde calisir.)
      const [top, bot, left, right] = dBars;
      top.style.height = y + 'px';
      bot.style.top = (y + h) + 'px'; bot.style.height = Math.max(0, innerHeight - y - h) + 'px';
      left.style.top = y + 'px'; left.style.height = h + 'px'; left.style.width = x + 'px';
      right.style.top = y + 'px'; right.style.height = h + 'px';
      right.style.left = (x + w) + 'px'; right.style.width = Math.max(0, innerWidth - x - w) + 'px';
      ring.style.opacity = '1'; dwrap.style.opacity = '1';
      return { x: Math.round(x), y: Math.round(y), w: Math.round(w), h: Math.round(h) };
    },
    unspot() { ring.style.opacity = '0'; dwrap.style.opacity = '0'; },
    press() { cur.style.width = '25px'; cur.style.height = '25px'; },
    release() { cur.style.width = '30px'; cur.style.height = '30px'; },
    ripple() {
      const d = document.createElement('div');
      d.style.cssText = `position:absolute;left:${pos.x - 19}px;top:${pos.y - 19}px;
        width:38px;height:38px;border:2.5px solid #F7941D;border-radius:50%;opacity:.95;
        box-shadow:0 0 24px 5px rgba(247,148,29,.42)`;
      ov.appendChild(d);
      d.animate([{ transform: 'scale(.5)', opacity: .95 }, { transform: 'scale(2.6)', opacity: 0 }],
                { duration: 760, easing: 'cubic-bezier(.2,.7,.3,1)' }).onfinish = () => d.remove();
    },
    boot(zoom) {
      const s = document.createElement('style'); s.id = '__fit';
      s.textContent = `#root{zoom:${zoom}} #root .app-shell{height:calc(100vh / ${zoom}) !important}`;
      document.head.appendChild(s);
    },
  };
  return true;
})()
"""


# =========================================================== eylemler
class Rec:
    """Kayit saati: t0 + saniye. Tum eylemler bu saatle hizalanir."""

    def __init__(self, page, t0: float):
        self.pg = page
        self.t0 = t0

    async def at(self, sec: float) -> None:
        d = self.t0 + sec - time.monotonic()
        if d > 0:
            await asyncio.sleep(d)

    async def wait(self, sec: float) -> None:
        if sec > 0:
            await asyncio.sleep(sec)

    async def js(self, script: str, *args):
        """Playwright Python `evaluate` TEK arguman alir.

        Bu yuzden tum argumanlar tek bir dizi olarak gecilir ve sayfa
        tarafinda `([a, b]) => ...` seklinde acilir. Ilk surumde argumanlar
        ayri ayri gecildigi icin her cagri sessizce TypeError verdi: imlec,
        spotlight ve halka hic calismadi, ekran da boyanmadigi icin kayit
        1.3 kare/sn'ye dustu.
        """
        try:
            return await self.pg.evaluate(script, list(args) if args else None)
        except Exception as exc:  # noqa: BLE001
            print(f"    ! js hatasi: {exc}")
            return None

    async def spot(self, sel: str, pad: float = 10) -> None:
        await self.js("([s,p])=>window.__mars.spot(s,p)", sel, pad)

    async def unspot(self) -> None:
        await self.js("()=>window.__mars.unspot()")

    async def move(self, sel: str, fx=None, fy=None, ms=620) -> None:
        await self.js("([s,x,y,m])=>window.__mars.cursorToEl(s,x,y,m)", sel, fx, fy, ms)

    async def movexy(self, x: float, y: float, ms=620) -> None:
        await self.js("([x,y,m])=>window.__mars.cursorTo(x,y,m)", x, y, ms)

    async def click(self, sel_or_pos, settle: float = 0.35) -> None:
        """Gercek tik + gorsel geri bildirim (press -> ripple -> release)."""
        await self.js("()=>window.__mars.press()")
        await asyncio.sleep(0.09)
        await self.js("()=>window.__mars.ripple()")
        await asyncio.sleep(0.05)
        await self.js("()=>window.__mars.release()")
        if isinstance(sel_or_pos, str):
            await self.pg.locator(sel_or_pos).first.click(timeout=15000)
        elif isinstance(sel_or_pos, tuple):
            x, y = sel_or_pos
            await self.pg.mouse.click(x, y)
        else:
            await sel_or_pos.click(timeout=15000)
        await asyncio.sleep(settle)

    async def scroll(self, dy: int, ms: int = 700) -> None:
        await self.js(
            """async ([dy, ms]) => {
                 const el = document.querySelector('.content');
                 if (!el) return;
                 const start = el.scrollTop, t0 = performance.now();
                 await new Promise(res => {
                   const step = (now) => {
                     const k = Math.min(1, (now - t0) / ms);
                     const e = k < .5 ? 4*k*k*k : 1 - Math.pow(-2*k + 2, 3) / 2;
                     el.scrollTop = start + dy * e;
                     if (k < 1) requestAnimationFrame(step); else res();
                   };
                   requestAnimationFrame(step);
                 });
               }""", dy, ms)

    async def nav(self, index: int) -> None:
        await self.pg.locator(".nav-item").nth(index).click(timeout=15000)

    async def hover(self, sel: str) -> None:
        try:
            await self.pg.locator(sel).first.hover(timeout=5000)
        except Exception:  # noqa: BLE001
            pass


# ------------------------------------------------------------- sahne eylemleri
def _cue(b: dict, default: float) -> float:
    """Anlatimdaki isaret zamani (varsa) — yoksa varsayilan oran.

    "Satira tikliyorum" cumlesi kaydin neresinde soylendiyse ekran eylemi
    tam o anda olmali. Metne bagli isaret (cue_ratio) bu yuzden tercih edilir.
    """
    c = b.get("cue_ratio")
    return float(c) if c is not None else default


def _at(b: dict, frac: float) -> float:
    """Sahne icindeki eylemi SLOT ORANINA baglar (mutlak saniye degil).

    Neden? Metin seslendirilirken sahne suresi sesin gercek uzunlugundan
    gelir. Eylemler mutlak saniyeye bagliysa, anlatici yavas okudugunda
    eylemler sahnenin sonunu asar ve bir sonraki sahneye tasar; hizli
    okudugunda ise eylemler bitmeden sahne kapanir. Oran kullanildiginda
    kurgu hangi tempoda okunursa okunsun kendi icine sigar.
    """
    return b["rec_start"] + b["slot"] * frac



async def a_idle(rec: Rec, b: dict) -> None:
    await rec.at(b["rec_start"] + 0.2)
    await rec.unspot()


async def a_prepare_screener(rec: Rec, b: dict) -> None:
    """Kart gosterilirken canli sayfa taramaya hazirlanir."""
    await rec.at(_at(b, 0.02))
    await rec.unspot()
    await rec.movexy(1290, 620, 1500)
    await rec.at(_at(b, 0.96))


async def a_table_scan(rec: Rec, b: dict) -> None:
    await rec.at(_at(b, 0.03))
    await rec.spot("table.table", 8)
    await rec.move("tbody tr::1", 0.35, 0.5, 700)
    await rec.at(_at(b, 0.24))
    await rec.move("tbody tr::3", 0.30, 0.5, 900)
    await rec.at(_at(b, 0.44))
    await rec.hover("tbody tr:nth-child(4)")
    await rec.at(_at(b, 0.55))
    await rec.unspot()
    await rec.at(_at(b, 0.96))


async def a_screener_tour(rec: Rec, b: dict) -> None:
    await rec.at(_at(b, 0.02))
    # 1) siralama basligi: skor sutunu
    await rec.spot("thead", 6)
    await rec.move("thead th::3", 0.5, 0.5, 800)
    await rec.at(_at(b, 0.25))
    # 2) ilk satirlar
    await rec.unspot()
    await rec.move("tbody tr", 0.10, 0.5, 700)
    await rec.hover("tbody tr:nth-child(1)")
    await rec.at(_at(b, 0.35))
    await rec.move("tbody tr::2", 0.10, 0.5, 900)
    await rec.hover("tbody tr:nth-child(3)")
    await rec.at(_at(b, 0.48))
    # 3) elli iki hisse: asagi kaydir, sonra yukari
    await rec.movexy(1500, 700, 600)
    await rec.scroll(620, 1500)
    await rec.at(_at(b, 0.72))
    await rec.scroll(-620, 1200)
    await rec.at(_at(b, 0.90))
    # 4) tekrar en ust satira don
    await rec.move("tbody tr", 0.16, 0.5, 900)
    await rec.hover("tbody tr:nth-child(1)")
    await rec.at(_at(b, 0.97))


async def a_click_top_row(rec: Rec, b: dict) -> None:
    t_click = _cue(b, 0.55)
    await rec.at(_at(b, 0.03))
    await rec.spot("tbody tr", 6)
    await rec.move("tbody tr", 0.14, 0.5, 700)
    await rec.at(_at(b, max(0.05, t_click - 0.18)))
    await rec.move("tbody tr", 0.14, 0.5, 500)
    await rec.at(_at(b, t_click))
    await rec.click("tbody tr:nth-child(1)", settle=0.5)
    await rec.at(_at(b, min(0.97, t_click + 0.06)))
    await rec.unspot()
    # analiz sayfasi yuklenene kadar bekle
    try:
        await rec.pg.wait_for_selector(".kpi-grid", timeout=30000)
    except Exception as exc:  # noqa: BLE001
        print(f"    ! analiz yuklenmedi: {exc}")
    await rec.at(_at(b, 0.96))


async def a_spot_kpis(rec: Rec, b: dict) -> None:
    """Gerekce sahnesi: 6 KPI kartini sirayla vurgular.

    Anlatim sirasi uygulamanin KPI sirasiyla ayni olmali:
      0 Suphe Skoru · 1 Veri Guveni · 2 Gunluk Getiri
      3 Endekse Gore Fazlasi · 4 Haber Etkisi · 5 Tahta Baglami
    Ilk surumde yalnizca ilk 4 kart geziliyordu; anlatim "haber etkisi birden"
    derken ekranda vurgu yoktu. 6 kart / kalan sure = adil yayilim.
    """
    order = [0, 1, 2, 3, 4, 5]
    # Anlatimda KPI'lar sirayla anilir ("suphe skoru 73", "veri guveni %100"...).
    # Isaretler (kpi_marks) o sozcuklerin sahne icindeki oranini verir; vurgu
    # tam o anda gelir. Isaret yoksa esit yayilima dusulur.
    marks = b.get("kpi_marks") or []
    for k, idx in enumerate(order):
        if k < len(marks):
            frac = max(0.02, float(marks[k]) - 0.01)
        elif marks:
            frac = min(0.92, float(marks[-1]) + 0.04 * (k - len(marks) + 1))
        else:
            frac = 0.04 + (0.84 / len(order)) * k
        await rec.at(_at(b, frac))
        await rec.spot(f".kpi::{idx}", 7)
        await rec.move(f".kpi::{idx}", 0.6, 0.5, 560)
    await rec.at(_at(b, 0.93))
    await rec.unspot()
    await rec.at(_at(b, 0.97))


async def _goto_day(rec: Rec, date: str, settle: float = 0.5) -> None:
    """Sayfayi belirli bir gune getir (tarih alanini doldurarak).

    Grafikte serbest bir yere tiklamak hangi gune denk gelecegini
    belirsiz birakiyor; bir kez 2025-01-10'a (skor 5/100) tiklandi ve
    sonraki sahne o gunun sinyallerini gosterdi, anlatim ise 73 diyordu.
    """
    try:
        await rec.pg.fill("input[type=date]", date)
        await rec.pg.evaluate("() => document.activeElement.blur()")
        await rec.wait(settle)
    except Exception:  # noqa: BLE001
        pass


async def a_chart_click(rec: Rec, b: dict) -> None:
    await rec.at(_at(b, 0.03))
    await rec.spot(".chart-wrap", 6)
    await rec.move(".chart-wrap", 0.52, 0.42, 900)
    await rec.at(_at(b, 0.25))
    # Sona yakin bir gune tikla. Tiklama noktasinin hangi gune denk
    # geldigi pikselden kesin bilinmedigi icin hemen ardindan gunu
    # 2026-11-17'ye sabitliyoruz (skor 73/100, getiri %9,5): anlatim
    # "o gunun butun hesabi aciliyor" derken ekrandaki sayilar tutarli
    # kalsin. MARS_ASOF_DATE=2026-12-01 sabit oldugu icin bu gun sabit.
    tk = await rec.js("""() => {
        const r = document.querySelector('.chart-wrap > div').getBoundingClientRect();
        return { x: r.left + r.width * 0.93, y: r.top + r.height * 0.42 };
    }""")
    if tk:
        await rec.movexy(tk["x"], tk["y"], 700)
        await rec.at(_at(b, max(0.10, _cue(b, 0.37) - 0.02)))
        await rec.click((tk["x"], tk["y"]), settle=0.4)
    await rec.at(_at(b, 0.42))
    await _goto_day(rec, "2026-11-17", settle=0.7)
    await rec.at(_at(b, 0.53))
    await rec.spot(".kpi", 7)
    await rec.at(_at(b, 0.74))
    await rec.unspot()
    # Sahne sonunda son gune don: sinyal sahnesi 2026-12-01'in
    # cubuklarini (19,8 adim / +14,9 puan) gostermeli.
    await rec.at(_at(b, 0.90))
    last = await rec.js("""() => {
        const el = document.querySelector('input[type=date]');
        return el ? el.max : null;
    }""")
    if last:
        await _goto_day(rec, last, settle=0.6)
    await rec.at(_at(b, 0.97))


async def a_signals_click(rec: Rec, b: dict) -> None:
    t_open = _cue(b, 0.45)
    await rec.at(_at(b, 0.03))
    # Once son gune don: "islem hacmi"nin 19,8 adim / +14,9 puan dedigi
    # gun 2026-12-01. Baska bir gunde cubuklar farkli cikar ve anlatim
    # ekrandaki sayilarla celisir.
    last = await rec.js("""() => {
        const el = document.querySelector('input[type=date]');
        return el ? el.max : null;
    }""")
    if last:
        await _goto_day(rec, last, settle=0.5)
    await rec.spot(".sig-row", 8)
    await rec.move(".sig-row .name", 0.5, 0.5, 800)
    await rec.at(_at(b, max(0.08, t_open - 0.03)))
    await rec.click(".sig-row", settle=0.6)
    await rec.at(_at(b, min(0.90, t_open + 0.10)))
    # acilan aciklamayi goster
    await rec.spot(".sig-detail", 8)
    await rec.at(_at(b, min(0.93, t_open + 0.30)))
    await rec.unspot()
    await rec.at(_at(b, 0.97))


async def a_explain_llm(rec: Rec, b: dict) -> None:
    await rec.at(_at(b, 0.02))
    await rec.unspot()
    # sol menuden "LLM Aciklama"
    await rec.move(".nav-item::3", 0.5, 0.5, 700)
    await rec.at(_at(b, 0.10))
    await rec.spot(".nav-item::3", 6)
    await rec.at(_at(b, 0.16))
    await rec.nav(3)
    await rec.at(_at(b, 0.21))
    await rec.unspot()
    try:
        await rec.pg.wait_for_selector("button.btn", timeout=15000)
    except Exception:  # noqa: BLE001
        pass
    await rec.at(_at(b, 0.04))
    btn = rec.pg.locator("button.btn").filter(has_text="Açıkla").first
    try:
        box = await btn.bounding_box()
        if box:
            await rec.movexy(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, 700)
            await rec.at(_at(b, 0.12))
            await rec.click(btn, settle=0.4)
    except Exception as exc:  # noqa: BLE001
        print(f"    ! Acikla dugmesi: {exc}")
    # yorum gelene kadar bekle
    try:
        await rec.pg.wait_for_selector(".llm-box", timeout=40000)
    except Exception as exc:  # noqa: BLE001
        print(f"    ! llm kutusu gelmedi: {exc}")
    await rec.at(_at(b, 0.60))
    await rec.spot(".llm-box", 9)
    await rec.move(".llm-box", 0.5, 0.3, 800)
    await rec.at(_at(b, 0.96))


async def a_explain_reasons(rec: Rec, b: dict) -> None:
    await rec.at(_at(b, 0.02))
    await rec.unspot()
    # "Gerekceler" kartina in
    await rec.scroll(520, 1100)
    await rec.at(_at(b, 0.16))
    await rec.spot(".reason", 8)
    await rec.move(".reason .head", 0.4, 0.5, 800)
    await rec.at(_at(b, 0.39))
    await rec.move(".reason::2 .head", 0.4, 0.5, 900)
    await rec.at(_at(b, 0.57))
    await rec.scroll(360, 900)
    await rec.at(_at(b, 0.74))
    await rec.unspot()
    await rec.at(_at(b, 0.96))


async def a_news_browse(rec: Rec, b: dict) -> None:
    await rec.at(_at(b, 0.02))
    await rec.unspot()
    await rec.move(".nav-item::2", 0.5, 0.5, 700)
    await rec.at(_at(b, 0.08))
    await rec.spot(".nav-item::2", 6)
    await rec.at(_at(b, 0.13))
    await rec.nav(2)
    await rec.at(_at(b, 0.18))
    await rec.unspot()
    try:
        await rec.pg.wait_for_selector(".news-card", timeout=25000)
    except Exception:  # noqa: BLE001
        pass
    await rec.at(_at(b, 0.26))
    await rec.spot(".news-card", 8)
    await rec.move(".news-card .t", 0.45, 0.5, 800)
    await rec.at(_at(b, 0.46))
    await rec.scroll(420, 1200)
    await rec.at(_at(b, 0.65))
    await rec.spot(".news-card::2", 8)
    await rec.at(_at(b, 0.79))
    await rec.unspot()
    await rec.at(_at(b, 0.96))


async def a_settings_spot(rec: Rec, b: dict) -> None:
    await rec.at(_at(b, 0.02))
    await rec.unspot()
    await rec.move(".nav-item::4", 0.5, 0.5, 700)
    await rec.at(_at(b, 0.09))
    await rec.spot(".nav-item::4", 6)
    await rec.at(_at(b, 0.15))
    await rec.nav(4)
    await rec.at(_at(b, 0.22))
    await rec.unspot()
    try:
        await rec.pg.wait_for_selector(".card", timeout=20000)
    except Exception:  # noqa: BLE001
        pass
    await rec.at(_at(b, 0.29))
    await rec.spot(".card::0", 6)
    await rec.move(".card::0", 0.5, 0.55, 800)
    await rec.at(_at(b, 0.50))
    await rec.scroll(520, 1100)
    await rec.at(_at(b, 0.66))
    await rec.spot(".card::2", 6)
    await rec.move(".card::2", 0.5, 0.5, 900)
    await rec.at(_at(b, 0.89))
    await rec.unspot()
    await rec.at(_at(b, 0.96))


ACTIONS = {
    "idle": a_idle,
    "prepare_screener": a_prepare_screener,
    "table_scan": a_table_scan,
    "screener_tour": a_screener_tour,
    "click_top_row": a_click_top_row,
    "spot_kpis": a_spot_kpis,
    "chart_click": a_chart_click,
    "signals_click": a_signals_click,
    "explain_llm": a_explain_llm,
    "explain_reasons": a_explain_reasons,
    "news_browse": a_news_browse,
    "settings_spot": a_settings_spot,
}


# =========================================================== kayit
async def record(beats: dict) -> tuple[list[tuple[float, Path]], float]:
    from playwright.async_api import async_playwright

    if FRAMES.exists():
        shutil.rmtree(FRAMES)
    FRAMES.mkdir(parents=True, exist_ok=True)

    frames: list[tuple[float, Path]] = []
    plan = beats["beats"]

    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True,
                                          args=["--force-device-scale-factor=1",
                                                "--hide-scrollbars"])
        ctx = await browser.new_context(viewport={"width": W, "height": H},
                                        device_scale_factor=1)
        page = await ctx.new_page()
        page.on("console", lambda m: None)

        print("uygulama aciliyor…")
        await page.goto(f"{APP}/screener", wait_until="domcontentloaded", timeout=120000)
        await page.wait_for_selector("table.table tbody tr", timeout=300000)

        # --- isinma: her ucu bir kez gercekten cagir ki kayit sirasinda
        # sunucu onbellegi dolu olsun. Aksi halde ilk tarama ~40 sn, ilk LLM
        # yorumu ~10 sn surer ve kayit sirasinda ekran bos kalir.
        print("isinma: uclar dolduruluyor…")
        tw = time.monotonic()
        try:
            await page.locator("tbody tr").first.click(timeout=20000)
            await page.wait_for_selector(".kpi-grid", timeout=120000)
            await page.locator(".nav-item").nth(3).click(timeout=20000)
            await page.locator("button.btn", has_text="Açıkla").first.click(timeout=20000)
            await page.wait_for_selector(".llm-box", timeout=180000)
            await page.locator(".nav-item").nth(2).click(timeout=20000)
            await page.wait_for_selector(".news-card", timeout=60000)
            print(f"isinma tamam ({time.monotonic() - tw:.0f} sn)")
        except Exception as exc:  # noqa: BLE001
            print(f"! isinma eksik: {exc}")

        await page.goto(f"{APP}/screener", wait_until="domcontentloaded", timeout=120000)
        await page.wait_for_selector("table.table tbody tr", timeout=300000)
        await page.evaluate(OVERLAY_JS)
        await page.evaluate("(z)=>window.__mars.boot(z)", ZOOM)
        await page.wait_for_timeout(1200)

        cdp = await ctx.new_cdp_session(page)
        idx = 0

        async def on_frame(params):
            nonlocal idx
            t = time.monotonic() - t0
            path = FRAMES / f"f{idx:05d}.png"
            idx += 1
            path.write_bytes(base64.b64decode(params["data"]))
            frames.append((t, path))
            try:
                await cdp.send("Page.screencastFrameAck",
                               {"sessionId": params["sessionId"]})
            except Exception:  # noqa: BLE001
                pass

        cdp.on("Page.screencastFrame",
               lambda params: asyncio.create_task(on_frame(params)))

        t0 = time.monotonic()
        await cdp.send("Page.startScreencast",
                       {"format": "png", "maxWidth": W, "maxHeight": H,
                        "everyNthFrame": 1})
        print(f"kayit basladi · {len(plan)} sahne · {beats['total']:.1f} sn")

        rec = Rec(page, t0)
        for b in plan:
            fn = ACTIONS.get(b["action"], a_idle)
            print(f"  · {b['i']:2d} {b['id']:14s} {b['action']:18s} "
                  f"{b['rec_start']:6.1f}s")
            try:
                await fn(rec, b)
            except Exception as exc:  # noqa: BLE001
                print(f"    ! sahne hatasi ({b['id']}): {exc}")

        # son sahnenin boslugunu de kaydet
        end = beats["total"] + 0.8
        await rec.at(end)
        await cdp.send("Page.stopScreencast")
        elapsed = time.monotonic() - t0
        print(f"kayit bitti · {len(frames)} kare · {elapsed:.1f} sn "
              f"({len(frames)/max(elapsed, .1):.1f} kare/sn)")
        await ctx.close()
        await browser.close()

    return frames, elapsed


# =========================================================== ses
def build_audio(beats: dict) -> Path:
    """Sahne seslerini birlestirir, fon muzigini ducking ile altina koyar.

    NEDEN AYRI ADIMLAR?
        Tek bir dev filter_complex'te `sidechaincompress` cikisini SIDECHAIN
        girdisinin suresine kirpiyor (bu ffmpeg surumunde olculdu: 190 sn main
        + 8 sn sidechain -> 8 sn cikti). Sonuc: 3 dakikalik video, 8 saniyelik
        ses. Bu yuzden her adim ayri calistirilir ve her cikti T'ye sabitlenir.
    """
    out = STAGE / "audio.wav"
    total = round(beats["total"] + 0.8, 3)
    voice = STAGE / "voice.wav"

    # --- 1) sahne sesleri -> tek parca
    inputs: list[str] = []
    filters: list[str] = []
    labels: list[str] = []
    for b in beats["beats"]:
        name = b.get("audio_file") or f"beat_{b['i']:02d}_{b['id']}.mp3"
        p = DEMO / name
        if not p.exists():
            raise SystemExit(f"ses yok: {p}\n  once build_demo_script.py calistirin")
        inputs += ["-i", str(p)]
        ms = int(round(b["audio_start"] * 1000))
        filters.append(f"[{len(labels)}:a]aresample=48000,adelay={ms}|{ms}[a{len(labels)}]")
        labels.append(f"[a{len(labels)}]")

    filt = (";".join(filters) + ";"
            + "".join(labels)
            + f"amix=inputs={len(labels)}:normalize=0:duration=longest[mix];"
            + f"[mix]highpass=f=80,apad,atrim=0:{total:.3f},asetpts=N/SR/TB,"
              "aformat=sample_fmts=flt:channel_layouts=mono[v]")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    *inputs, "-filter_complex", filt, "-map", "[v]",
                    "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", str(voice)],
                   check=True)

    # Fon muzigi: once gecici dizin (hazir 48k wav), yoksa DEPODAKI dosya
    # (video/muzik/arkafon.mp3). Ikincisi surum kontrolunde durur; boylece
    # baska bir makinede de ayni video uretilebilir.
    music_src = STAGE / "muzik.wav"
    if not music_src.exists():
        repo_music = ROOT / "video" / "muzik" / "arkafon.mp3"
        if repo_music.exists():
            music_src = STAGE / "muzik.wav"
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                            "-i", str(repo_music), "-ac", "1", "-ar", "48000",
                            str(music_src)], check=True)
        else:
            music_src = DEMO / "muzik.wav"

    # --- 2) konusmayi KENDI BASINA mastarla
    # TUM karisimi loudnorm'a vermek yanlisti: muzik kesintisiz oldugu icin
    # toplam enerjiyi domine ediyor, konusma kisiliyordu (olculdu: boslukta
    # RMS 0.20, konusmada 0.16 — yani muzik konusmadan YUKSEK).
    voice_m = STAGE / "voice_mast.wav"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(voice), "-af",
                    f"loudnorm=I=-16:TP=-1.5:LRA=11,atrim=0:{total:.3f}",
                    "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", str(voice_m)],
                   check=True)

    if os.environ.get("MARS_NO_MUSIC") or not music_src.exists():
        shutil.copy(voice_m, out)
        return out

    # --- 3) muzigi T'ye getir (gerekirse crossfade ile dongu)
    loop = STAGE / "muzik_loop.wav"
    dur_src = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(music_src)], capture_output=True, text=True,
        check=True).stdout.strip())
    xf = 6.0
    if dur_src < total:
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(music_src), "-i", str(music_src),
                        "-filter_complex",
                        f"[0:a]atrim=0:{dur_src - xf / 2:.3f}[a];"
                        f"[1:a]atrim=0:{dur_src - xf / 2:.3f}[b];"
                        f"[a][b]acrossfade=d={xf}:c1=tri:c2=tri[o]",
                        "-map", "[o]", "-c:a", "pcm_s16le", "-ar", "48000",
                        "-ac", "1", str(loop)], check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(music_src), "-c:a", "pcm_s16le", "-ar", "48000",
                        "-ac", "1", str(loop)], check=True)

    # --- 4) muzik seviyesi: konusmanin 18 dB alti (olculerek, tahmin degil)
    r_voice = _rms(voice_m)
    r_music = _rms(loop)
    if r_music <= 0:
        shutil.copy(voice_m, out)
        return out
    gain = (r_voice * 10 ** (-18 / 20)) / r_music
    print(f"  mizik: konusma RMS {20*np.log10(r_voice+1e-12):.1f} dBFS, "
          f"muzik {20*np.log10(r_music+1e-12):.1f} dBFS -> gain x{gain:.4f}")

    mus = STAGE / "muzik_T.wav"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-stream_loop", "-1", "-i", str(loop), "-af",
                    f"atrim=0:{total:.3f},asetpts=N/SR/TB,"
                    f"highpass=f=55,lowpass=f=7000,volume={gain:.5f}",
                    "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", str(mus)],
                   check=True)

    # --- 5) ducking: konusma varken 7 dB daha kis
    ducked = STAGE / "muzik_duck.wav"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(mus), "-i", str(voice_m),
                    "-filter_complex",
                    "[0:a][1:a]sidechaincompress=threshold=0.010:ratio=4:"
                    "attack=15:release=350:makeup=1[d];"
                    f"[d]apad,atrim=0:{total:.3f},asetpts=N/SR/TB[o]",
                    "-map", "[o]", "-c:a", "pcm_s16le", "-ar", "48000",
                    "-ac", "1", str(ducked)], check=True)

    # --- 6) karistir; loudnorm YOK (oran korunsun), sadece tepe sinirlayici
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(voice_m), "-i", str(ducked),
                    "-filter_complex",
                    "[0:a][1:a]amix=inputs=2:normalize=0:duration=longest[m];"
                    f"[m]alimiter=limit=0.89,atrim=0:{total:.3f}[o]",
                    "-map", "[o]", "-c:a", "pcm_s16le", "-ar", "48000",
                    "-ac", "1", str(out)], check=True)
    print(f"  fon muzigi: {music_src.name} · {dur_src:.0f} sn kaynak · ducking")
    return out


def _rms(path: Path) -> float:
    """Dosyanin RMS seviyesi (0..1). Muzik seviyesini olcmek icin."""
    import wave as _w

    with _w.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return float(np.sqrt((x ** 2).mean())) if len(x) else 0.0


# =========================================================== kurgu
def compose(beats: dict, frames: list[tuple[float, Path]], audio: Path) -> Path:
    from PIL import Image

    total = beats["total"] + 0.8
    nframes = int(round(total * FPS))

    # sahne -> medya
    spans: list[tuple[float, float, str]] = []
    for b in beats["beats"]:
        spans.append((b["rec_start"], b["rec_start"] + b["slot"], b["media"]))
    spans[-1] = (spans[-1][0], total, spans[-1][2])

    static_cache: dict[str, Image.Image] = {}

    def static_img(name: str) -> Image.Image:
        if name not in static_cache:
            im = Image.open(STATIC_MEDIA[name]).convert("RGB")
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            static_cache[name] = im
        return static_cache[name]

    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
         "-i", str(audio),
         "-vf", f"fade=t=in:st=0:d=0.55,fade=t=out:st={total - 1.0:.3f}:d=1.0",
         "-c:v", "libx264", "-preset", "slow", "-crf", "18",
         "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "1",
         "-movflags", "+faststart", "-shortest",
         str(OUT)],
        stdin=subprocess.PIPE)

    src = 0
    cur = None
    cur_key = None
    last_media = None
    try:
        for n in range(nframes):
            t = n / FPS
            media = "app"
            for a, b_, m in spans:
                if a <= t < b_:
                    media = m
                    break

            if media != "app":
                # Hareketsiz tam-kare grafik: ken-burns YOK.
                if media != last_media:
                    cur = static_img(media)
                    last_media = media
                    cur_key = None
            else:
                last_media = None
                # t anindan once uretilmis EN SON kareyi kullan. Kare gelmemis
                # araliklarda onceki kare gecerli kalir (statik icerik dogru).
                while src + 1 < len(frames) and frames[src + 1][0] <= t:
                    src += 1
                if src < len(frames):
                    key = frames[src][1]
                    if key != cur_key:
                        cur = Image.open(key).convert("RGB")
                        cur_key = key
                if cur is None:
                    cur = static_img("title")

            ff.stdin.write(cur.tobytes())
            if n % 600 == 0:
                print(f"  kurgu %{100 * n / nframes:5.1f} ({n}/{nframes})")
    finally:
        ff.stdin.close()
        ff.wait()

    return OUT


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true", help="sadece kaydet, kodla")
    ap.add_argument("--keep-frames", action="store_true")
    ap.add_argument("--silent", action="store_true", help="sesi karistirmadan sessiz video")
    args = ap.parse_args()

    if not BEATS_JSON.exists():
        raise SystemExit("beats.json yok — once scripts/build_demo_script.py calistirin")
    beats = json.loads(BEATS_JSON.read_text(encoding="utf-8"))

    STAGE.mkdir(parents=True, exist_ok=True)
    frames, elapsed = asyncio.run(record(beats))

    if args.probe:
        # ornek kareler
        probe = STAGE / "probe"
        probe.mkdir(exist_ok=True)
        for b in beats["beats"]:
            t = b["rec_start"] + min(b["slot"] * 0.55, b["slot"] - 0.2)
            pick = max((f for f in frames if f[0] <= t), key=lambda x: x[0], default=None)
            if pick:
                shutil.copy(pick[1], probe / f"{b['i']:02d}_{b['id']}.png")
        print(f"ornek kareler: {probe}")
        return 0

    audio = build_audio(beats)
    print(f"ses: {audio}")
    out = compose(beats, frames, audio)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(out)],
                         capture_output=True, text=True).stdout.strip()
    size = out.stat().st_size / 1e6
    print(f"\ncikti : {out}")
    print(f"sure  : {float(dur):.1f} sn ({int(float(dur)//60)}:{int(float(dur)%60):02d})")
    print(f"boyut : {size:.1f} MB")

    if not args.keep_frames:
        shutil.rmtree(FRAMES, ignore_errors=True)
        print("kareler silindi")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
