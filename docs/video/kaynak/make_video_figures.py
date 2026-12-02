#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""Video icin KOYU TEMALI, 1920x1080 grafikler.

Neden ayri? `docs/figures/*.png` beyaz zeminli ve baski icin uretildi. Koyu
temali bir videoda beyaz grafik kopuk duruyor; ayrica Ken Burns kirpmasi
eksen etiketlerini kesiyor. Bu betik ayni VERIYI koyu temayla, tam 16:9
tuvalde ve kenar bosluklari korunarak yeniden cizer.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import os
OUT = Path(os.environ.get("MARS_VIDEO_ASSETS",
                          "/private/var/folders/v_/vcr_n0s153d9mxt1fgnb2fyw0000gn/T/mars-video/assets"))
OUT.mkdir(parents=True, exist_ok=True)

FONT = "DejaVu Sans"
for c in ("/System/Library/Fonts/Supplemental/Arial.ttf",
          "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
    if Path(c).exists():
        fm.fontManager.addfont(c)
if any("Arial" in f.name for f in fm.fontManager.ttflist):
    FONT = "Arial"

BG = "#0A0C11"
PANEL = "#12151C"
AMBER = "#F7941D"
BLUE = "#3B82F6"
GREEN = "#3FB68B"
RED = "#EF5350"
PURPLE = "#8B7BE8"
TEXT = "#E8EBF2"
MUTED = "#8A97B0"
GRID = "#1E2430"

plt.rcParams.update({
    "font.family": FONT,
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "savefig.facecolor": BG,
    "text.color": TEXT,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 1.0,
})

W, H = 19.2, 10.8


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=100, facecolor=BG)
    plt.close(fig)
    print(f"  {name}.png")


def frame(title: str, sub: str = ""):
    """Basligi olan, kenar bosluklu bir tuval dondurur."""
    fig = plt.figure(figsize=(W, H), dpi=100)
    fig.text(0.055, 0.905, title, fontsize=27, color=TEXT, fontweight="bold")
    if sub:
        fig.text(0.055, 0.855, sub, fontsize=16, color=MUTED)
    fig.patches.append(plt.Rectangle((0.055, 0.835), 0.055, 0.004,
                                     transform=fig.transFigure,
                                     facecolor=AMBER, edgecolor="none"))

    return fig


# ---------------------------------------------------------------- AUC + GA
def fig_auc():
    auc = json.loads((ROOT / "docs/figures/auc-ci.json").read_text(encoding="utf-8"))
    kinds = ["pump", "news_legit", "subtle"]
    klabels = ["pump\n(belirgin hacim)", "news_legit\n(meşru haber)", "subtle\n(sığ tahta)"]
    methods = [("baseline", "Tekil hacim eşiği", "#5A6579"),
               ("mars_weighted", "MARS füzyonu", AMBER),
               ("mars_ds", "MARS (D–S)", BLUE)]

    fig = frame("Ayrım gücü: %95 bootstrap güven aralıkları",
                "ROC-AUC · 10 tohum · tabakalı percentile bootstrap (B=1000)")
    ax = fig.add_axes([0.075, 0.255, 0.60, 0.525])
    x = np.arange(len(kinds))
    width = 0.25
    for j, (key, label, col) in enumerate(methods):
        pts = [auc[k]["auc_pooled"][key] for k in kinds]
        los = [max(0.0, p - auc[k]["ci"][key][0]) for p, k in zip(pts, kinds)]
        his = [max(0.0, auc[k]["ci"][key][1] - p) for p, k in zip(pts, kinds)]
        xs = x + (j - 1) * width
        ax.bar(xs, pts, width * 0.90, color=col, label=label, alpha=0.92)
        ax.errorbar(xs, pts, yerr=[los, his], fmt="none", ecolor=TEXT,
                    capsize=5, linewidth=1.8)
        for xi, p in zip(xs, pts):
            ax.text(xi, p + 0.012, f"{p:.3f}", ha="center", fontsize=12,
                    color=TEXT, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(klabels, fontsize=14, color=TEXT)
    ax.set_ylim(0.60, 1.06)
    ax.set_ylabel("ROC-AUC", fontsize=15)
    ax.tick_params(labelsize=13)
    ax.axhline(0.5, color=GRID, ls="--", lw=1.5)
    ax.legend(frameon=False, fontsize=13, ncol=3, loc="lower left",
              bbox_to_anchor=(0.0, 1.005))
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)

    # sag: kritik bulgu
    fig.text(0.715, 0.66, "KRİTİK BULGU", fontsize=16, color=AMBER, fontweight="bold")
    fig.text(0.715, 0.555, "İnce/sığ tahta senaryosunda", fontsize=17, color=TEXT)
    fig.text(0.715, 0.455, "0.875", fontsize=40, color="#5A6579", fontweight="bold")
    fig.text(0.815, 0.478, "→", fontsize=30, color=MUTED)
    fig.text(0.845, 0.455, "0.977", fontsize=40, color=AMBER, fontweight="bold")
    fig.text(0.715, 0.385, "Güven aralıkları ÖRTÜŞMÜYOR.", fontsize=16, color=TEXT)
    fig.text(0.715, 0.325, "Yani fark rastlantı değil, ölçüm.", fontsize=15, color=MUTED)
    fig.text(0.715, 0.235, "[0.829, 0.914]", fontsize=15, color="#5A6579")
    fig.text(0.715, 0.185, "[0.955, 0.994]", fontsize=15, color=AMBER)
    save(fig, "fig-auc")


# ---------------------------------------------------------------- ablation
def fig_ablation():
    fig = frame("Ablation: her sinyal çıkarıldığında skor nasıl değişiyor?",
                "pump senaryosu · 10 tohum · katkı büyüklüğüne göre sıralı")
    ax = fig.add_axes([0.30, 0.255, 0.63, 0.525])
    items = [("Hacim", 4.40, AMBER), ("Genel anormallik (MCD)", 3.51, GREEN),
             ("Öğrenilmiş şüphe (ML)", 3.18, PURPLE),
             ("Endeksten kopma", 2.57, BLUE), ("Benzersiz hareket", 0.95, "#5A6579"),
             ("Kuyruk aşımı (EVT)", 0.84, "#5A6579"),
             ("Rejim kırılması (BOCPD)", -0.41, RED),
             ("Kapanış konumu", -4.81, RED)]
    labels = [i[0] for i in items][::-1]
    vals = [i[1] for i in items][::-1]
    cols = [i[2] for i in items][::-1]
    y = np.arange(len(vals))
    ax.barh(y, vals, color=cols, height=0.62, alpha=0.92)
    ax.axvline(0, color=MUTED, lw=1.6)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=14, color=TEXT)
    ax.set_xlabel("Sinyal çıkarıldığında ortalama skor değişimi (puan)", fontsize=14)
    ax.set_xlim(-6.2, 5.6)
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0)
    for yi, v in zip(y, vals):
        ax.text(v + (0.18 if v >= 0 else -0.18), yi, f"{v:+.2f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=13,
                color=TEXT, fontweight="bold")
    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_visible(False)

    fig.text(0.055, 0.15, "Negatif değer bir hata değil:", fontsize=15, color=MUTED)
    fig.text(0.055, 0.10, "skor ağırlıklı bir ortalamadır; ortalamanın altındaki", fontsize=15, color=MUTED)
    fig.text(0.055, 0.055, "bir terimin çıkarılması ortalamayı yükseltir.", fontsize=15, color=MUTED)
    save(fig, "fig-ablation")


# ---------------------------------------------------------------- kalibrasyon
def fig_calibration():
    payload = json.loads((ROOT / "data/models/mars_weights.json").read_text(encoding="utf-8"))
    w, d = payload["weights"], payload["default_weights"]
    keys = sorted(w, key=lambda k: -w[k])
    nice = {"volume_z": "Hacim", "index_divergence": "Endeks", "ml": "ML",
            "evt": "EVT", "changepoint": "BOCPD", "mahalanobis": "MCD",
            "pump_pattern": "Desen", "isolation_forest": "iForest",
            "volatility": "Oynaklık", "liquidity": "Likidite",
            "close_location": "CLV"}

    fig = frame("Kalibrasyon: neden SLSQP, neden gradyan değil?",
                "Kısıtlı en küçük kareler (Σw=1, w≥0) · κ = 0.02 önsele çekim")
    ax = fig.add_axes([0.075, 0.275, 0.56, 0.505])
    x = np.arange(len(keys))
    ax.bar(x - 0.21, [d[k] for k in keys], 0.40, label="Varsayılan (uzman)",
           color="#3A4250", alpha=1.0)
    ax.bar(x + 0.21, [w[k] for k in keys], 0.40, label="Kalibre edilmiş",
           color=AMBER, alpha=0.95)
    ax.set_xticks(x)
    ax.set_xticklabels([nice.get(k, k) for k in keys], fontsize=12, rotation=40,
                       ha="right", color=TEXT)
    ax.set_ylabel("ağırlık", fontsize=14)
    ax.tick_params(labelsize=12)
    ax.legend(frameon=False, fontsize=13, loc="upper right")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)

    fig.text(0.685, 0.70, "κ = 0 (klasik)", fontsize=15, color=RED, fontweight="bold")
    fig.text(0.685, 0.645, "11 ağırlığın 7'si", fontsize=16, color=TEXT)
    fig.text(0.685, 0.595, "tam sıfıra çöktü.", fontsize=16, color=TEXT)
    fig.text(0.685, 0.525, "AUC düşmedi,", fontsize=14, color=MUTED)
    fig.text(0.685, 0.487, "açıklanabilirlik çöktü.", fontsize=14, color=MUTED)

    fig.text(0.685, 0.505, "Yerel minimum DEĞİL.", fontsize=15, color=GREEN, fontweight="bold")
    fig.text(0.685, 0.455, "Problem dışbükey, çözüm global.", fontsize=14, color=MUTED)
    fig.text(0.685, 0.415, "Sorun amaç fonksiyonu.", fontsize=14, color=MUTED)

    fig.text(0.685, 0.335, "ÇÖZÜM", fontsize=13, color=AMBER, fontweight="bold")
    fig.text(0.685, 0.285, "κ‖w − w0‖² ile önsele çekim", fontsize=14, color=TEXT)
    fig.text(0.685, 0.242, "+ 'active: false' (öneri)", fontsize=13, color=MUTED)
    save(fig, "fig-kalibrasyon")


# ---------------------------------------------------------------- sinyal kontrast
def fig_signals():
    fig = frame("On bir sinyalin ayırt ediciliği",
                "normal gün medyanı vs enjeksiyon günü ortalaması · 6 tohum")
    ax = fig.add_axes([0.075, 0.30, 0.89, 0.48])
    items = [("Hacim", 0.065, 1.00), ("MCD", 0.563, 1.00), ("iForest", 0.161, 0.93),
             ("Endeks", 0.083, 0.99), ("BOCPD", 0.000, 0.75), ("EVT", 0.031, 0.97),
             ("Desen", 0.125, 0.88), ("CLV", 0.060, 0.21),
             ("Oynaklık", 0.070, 0.22), ("Likidite", 0.096, 0.09)]
    x = np.arange(len(items))
    ax.bar(x - 0.20, [i[1] for i in items], 0.38, label="normal gün",
           color="#2A3140")
    ax.bar(x + 0.20, [i[2] for i in items], 0.38, label="enjeksiyon günü",
           color=AMBER, alpha=0.95)
    ax.set_xticks(x)
    ax.set_xticklabels([i[0] for i in items], fontsize=14, color=TEXT)
    ax.set_ylim(0, 1.16)
    ax.set_ylabel("sinyal değeri [0,1]", fontsize=14)
    ax.tick_params(labelsize=13)
    ax.legend(frameon=False, fontsize=14, ncol=2, loc="upper right")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    save(fig, "fig-sinyaller")


def main() -> int:
    print(f"Koyu video grafikleri (font: {FONT})...")
    fig_auc()
    fig_ablation()
    fig_calibration()
    fig_signals()
    print(f"Bitti: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
