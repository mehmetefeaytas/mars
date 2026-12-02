#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""Video icin 1920x1080 ozel kartlari uretir (uygulama temasiyla ayni dil).

Cikti: video/assets/card-*.png
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
import os
# Cikti dizini disaridan verilebilir (iCloud yazma gecikmesini onlemek icin
# video isleri yerel bir gecici dizinde yapilir).
OUT = Path(os.environ.get("MARS_VIDEO_ASSETS", ROOT / "video" / "assets"))
OUT.mkdir(parents=True, exist_ok=True)

# --- Turkce glifli font (Arial) ---
FONT = "DejaVu Sans"
for cand in ("/System/Library/Fonts/Supplemental/Arial.ttf",
             "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
    p = Path(cand)
    if p.exists():
        fm.fontManager.addfont(str(p))
if any("Arial" in f.name for f in fm.fontManager.ttflist):
    FONT = "Arial"

BG = "#0A0C11"
PANEL = "#12151C"
AMBER = "#F7941D"
GREEN = "#3FB68B"
RED = "#EF5350"
TEXT = "#E8EBF2"
MUTED = "#8A97B0"
LINE = "#242A36"

plt.rcParams.update({
    "font.family": FONT,
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "savefig.facecolor": BG,
    "text.color": TEXT,
    "axes.edgecolor": LINE,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.labelcolor": TEXT,
})

W, H = 19.2, 10.8   # 100 dpi -> 1920x1080


def new_fig():
    return plt.figure(figsize=(W, H), dpi=100)


def save(fig, name: str) -> None:
    fig.savefig(OUT / f"{name}.png", dpi=100, facecolor=BG)
    plt.close(fig)
    print(f"  {name}.png")


def watermark(fig, label: str) -> None:
    fig.text(0.045, 0.045, label, fontsize=15, color=MUTED, alpha=0.85)
    fig.text(0.955, 0.045, "MARS · BIST", fontsize=15, color=MUTED,
             alpha=0.85, ha="right")


# ---------------------------------------------------------------- 1 esik karti
def card_threshold() -> None:
    fig = new_fig()
    ax = fig.add_axes([0.075, 0.20, 0.50, 0.60])
    x = np.linspace(-5, 5, 800)
    gauss = np.exp(-0.5 * x**2) / np.sqrt(2 * np.pi)
    from scipy import stats
    t4 = stats.t.pdf(x, df=4)
    ax.plot(x, gauss, color=MUTED, lw=3.0, label="Normal dağılım (varsayım)")
    ax.plot(x, t4, color=AMBER, lw=3.4, label="Gerçek getiri (kalın kuyruk, t-4)")
    ax.axvline(3, color=RED, lw=2.6, ls="--")
    ax.fill_between(x, 0, gauss, where=(x > 3), color=MUTED, alpha=0.55)
    ax.fill_between(x, 0, t4, where=(x > 3), color=AMBER, alpha=0.45)
    ax.text(3.12, 0.30, "eşik  z = 3", color=RED, fontsize=19, fontweight="bold")
    ax.set_xlim(-5, 5)
    ax.set_ylim(0, 0.425)
    ax.set_xlabel("standartlaştırılmış sapma", fontsize=17)
    ax.set_ylabel("yoğunluk", fontsize=17)
    ax.tick_params(labelsize=15)
    ax.legend(frameon=False, fontsize=16, loc="upper left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)

    # sag taraf: iki sayi
    fig.text(0.655, 0.80, "AYNI EŞİK, İKİ DÜNYA", fontsize=17, color=MUTED,
             fontweight="bold")
    fig.text(0.655, 0.655, "39", fontsize=82, color=MUTED, fontweight="bold")
    fig.text(0.745, 0.685, "uyarı", fontsize=25, color=MUTED)
    fig.text(0.655, 0.575, "Gauss varsayımı  P(z>3)=0.00135", fontsize=17, color=MUTED)

    fig.text(0.655, 0.435, "576", fontsize=82, color=AMBER, fontweight="bold")
    fig.text(0.795, 0.465, "uyarı", fontsize=25, color=AMBER)
    fig.text(0.655, 0.355, "kalın kuyruk    P(t4>3)=0.0200", fontsize=17, color=AMBER)

    fig.text(0.655, 0.235, "14,8× daha fazla yanlış pozitif", fontsize=21,
             color=RED, fontweight="bold")
    fig.text(0.655, 0.165, "28.800 gözlemde 39 değil 576 vaka", fontsize=17, color=TEXT)

    watermark(fig, "Aynı eşik kuralı, iki farklı dağılım")
    save(fig, "card-threshold")


# ---------------------------------------------------------------- 2 kapanis
def card_closing() -> None:
    fig = new_fig()
    fig.text(0.075, 0.855, "MARS", fontsize=30, color=AMBER, fontweight="bold")
    fig.text(0.075, 0.80, "Market Anomaly Risk Scoring", fontsize=18, color=MUTED)

    fig.text(0.075, 0.575, "On bir sinyal.", fontsize=58, color=TEXT, fontweight="bold")
    fig.text(0.075, 0.445, "Tek skor.", fontsize=58, color=TEXT, fontweight="bold")
    fig.text(0.075, 0.345, "Tam açıklama.", fontsize=58, color=AMBER, fontweight="bold")

    fig.patches.append(plt.Rectangle((0.075, 0.325), 0.10, 0.005,
                                     transform=fig.transFigure,
                                     facecolor=AMBER, edgecolor="none"))

    fig.text(0.075, 0.245, "Anomali skoru ≠ manipülasyon kanıtı",
             fontsize=23, color=MUTED)
    fig.text(0.075, 0.185, "BIST Piyasa Anomali ve Açıklanabilir Risk Skorlama Sistemi",
             fontsize=16, color=LINE)

    # sag tarafta ince bir "skor" gorseli
    axb = fig.add_axes([0.62, 0.22, 0.33, 0.55])
    axb.set_facecolor(PANEL)
    labels = ["Hacim", "MCD", "Desen", "iForest", "BOCPD"]
    vals = [15.50, 13.50, 8.90, 7.30, 4.40]
    y = np.arange(len(labels))[::-1]
    axb.barh(y, vals, color=[AMBER, GREEN, "#6D5BD0", "#3B82F6", "#F4B942"], height=0.52)
    axb.set_yticks(y)
    axb.set_yticklabels(labels, fontsize=17, color=TEXT)
    axb.set_xlim(0, 17.5)
    axb.set_xticks([])
    for sp in ("top", "right", "bottom", "left"):
        axb.spines[sp].set_visible(False)
    for yi, v in zip(y, vals):
        axb.text(v + 0.35, yi, f"{v:.2f}", va="center", fontsize=15, color=TEXT)
    axb.set_title("Katkı şelalesi · 27 Kasım 2026", fontsize=17, color=MUTED,
                  loc="left", pad=14)

    save(fig, "card-closing")


# ---------------------------------------------------------------- 3 baslik
def card_title() -> None:
    fig = new_fig()
    fig.text(0.075, 0.60, "Bir hisse %9 yükseldi.", fontsize=54, color=TEXT,
             fontweight="bold")
    fig.text(0.075, 0.475, "Haber mi? Tahta mı?", fontsize=54, color=MUTED)
    fig.text(0.075, 0.35, "Manipülasyon mu?", fontsize=54, color=AMBER,
             fontweight="bold")
    fig.patches.append(plt.Rectangle((0.075, 0.285), 0.10, 0.006,
                                     transform=fig.transFigure,
                                     facecolor=AMBER, edgecolor="none"))
    fig.text(0.075, 0.195, "Aynı gözlem · üç farklı hikâye · üç farklı müdahale",
             fontsize=24, color=MUTED)
    save(fig, "card-title")


def main() -> int:
    print(f"Kartlar üretiliyor (font: {FONT})...")
    card_title()
    card_threshold()
    card_closing()
    print(f"Bitti: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
