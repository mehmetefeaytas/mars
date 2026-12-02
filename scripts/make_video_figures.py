#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""Video icin koyu temali, 1920x1080 veri grafikleri.

Neden ayri bir betik?
---------------------
`docs/figures/*.png` beyaz zeminli ve baski icin uretildi. Koyu temali bir
videoda beyaz grafik kopuk durur; ayrica Ken Burns kirpmasi eksen
etiketlerini keser. Bu betik AYNI VERIYI koyu temayla, tam 16:9 tuvalde,
kenar bosluklari korunarak ve altyazi icin ayrilmis alt bantla yeniden cizer.

Yerlesim sozlesmesi (piksel, 1920x1080 @ dpi=100)
-------------------------------------------------
  sol kenar        96 px  (0.050 fig orani)
  sag kenar        96 px  (0.950)
  baslik ustu      72 px  (0.933)
  alt bos bant     324 px  (y < 0.30 -> altyazi seridi)
Bu yuzden HER eksen etiketi, x-tick etiketi ve dipnot y > 0.30 bolgesinde
kalir. `blank_band_check()` bunu her PNG icin sayisal olarak dogrular.

Tipografi
---------
Tek kaynak: /System/Library/Fonts/Avenir Next.ttc. Matplotlib .ttc icinde
yuz secmedigi icin fonttools ile iki yuz ayri .ttf'ye cikarilir (index 2 =
Demi Bold basliklar, index 5 = Medium govde). Isim tablosu benzersiz
aile adlarina yazilir; aksi halde macOS'un kendi "Avenir Next Demi Bold"
kaydi findfont tarafindan secilir ve .ttc index'i kaybolur.

Kullanim
--------
    MPLCONFIGDIR=/tmp/mplcache MARS_VIDEO_ASSETS=... \\
        .venv/bin/python scripts/make_video_figures.py

Sinyal grafigi pahali (12 sentetik kosum) oldugu icin sonuc
`<assets>/../sinyal-kontrast.json` altina onbelleklenir. Yeniden hesaplamak
icin MARS_REFRESH_SIGNALS=1 verin.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.font_manager as fm  # noqa: E402
import matplotlib.image as mpimg  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

# font_manager, .ttc icindeki yuzleri isterken "weight normal bulunamadi"
# uyarisi basar; bu gurultu bilincli olarak susturulur.
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

OUT = Path(
    os.environ.get(
        "MARS_VIDEO_ASSETS",
        "/private/var/folders/v_/vcr_n0s153d9mxt1fgnb2fyw0000gn/T/mars-video/assets",
    )
)
OUT.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------ palet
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
FAINT = "#2A3140"        # "MARS" filigrani
NORMAL_BAR = "#39414F"   # notr seri (normal gun / varsayilan agirlik)

W, H, DPI = 19.2, 10.8, 100
MARGIN = 0.05            # 96 px
ACCENT_W = 56 / 1920     # 56 px amber vurgu cizgisi
YMIN = 0.70              # AUC ekseninin kirpik tabani
BAND_Y = 0.30            # alt bos bandin ust siniri


# ------------------------------------------------------------------ font
def setup_fonts() -> tuple[str, str]:
    """Avenir Next Demi Bold + Medium yuzlerini .ttf olarak kaydeder.

    Donen: (baslik ailesi, govde ailesi).
    """
    cache = Path(os.environ.get("MPLCONFIGDIR", "/tmp/mplcache")) / "mars-fonts"
    cache.mkdir(parents=True, exist_ok=True)

    # index -> (dosya adi, benzersiz aile adi)
    faces = {
        2: ("AvenirNextDisplay", "AvenirNextDisplay"),  # Demi Bold
        5: ("AvenirNextText", "AvenirNextText"),        # Medium
    }
    ttc = Path("/System/Library/Fonts/Avenir Next.ttc")
    if not ttc.exists():
        raise SystemExit(f"Avenir Next bulunamadi: {ttc}")

    from fontTools.ttLib import TTCollection

    collection = TTCollection(str(ttc))
    for index, (filename, family) in faces.items():
        target = cache / f"{filename}.ttf"
        if not target.exists():
            font = collection.fonts[index]
            # Aile adini benzersiz yap; yoksa sistemdeki .ttc kaydi kazanir.
            for record in font["name"].names:
                if record.nameID in (1, 16):
                    record.string = family
                elif record.nameID == 4:
                    record.string = f"{family} Regular"
                elif record.nameID == 6:
                    record.string = family
            font.save(str(target))
        fm.fontManager.addfont(str(target))

    return faces[2][1], faces[5][1]


FONT_BOLD, FONT_TEXT = setup_fonts()
# Ok (U+2192) Avenir'de yok; aile listesi DejaVu'ya duserek glifi tamamlar.
BOLD_FAMILY = [FONT_BOLD, "DejaVu Sans"]
TEXT_FAMILY = [FONT_TEXT, "DejaVu Sans"]

plt.rcParams.update(
    {
        "font.family": [FONT_TEXT, "DejaVu Sans"],  # DejaVu yalnizca ok glifi icin
        "figure.facecolor": BG,
        "axes.facecolor": BG,
        "savefig.facecolor": BG,
        "text.color": TEXT,
        "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.labelsize": 15,
        "ytick.labelsize": 15,
        "axes.grid": False,
        "legend.frameon": False,
    }
)


# ------------------------------------------------------------------ yardimcilar
def frame(title: str, subtitle: str) -> plt.Figure:
    """Baslik + alt baslik + amber vurgu cizgisi olan bos tuval."""
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    fig.text(MARGIN, 0.945, title, fontsize=31, color=TEXT,
             va="top", ha="left", fontfamily=BOLD_FAMILY)
    fig.text(MARGIN, 0.882, subtitle, fontsize=16, color=MUTED,
             va="top", ha="left", fontfamily=TEXT_FAMILY)
    fig.patches.append(
        Rectangle((MARGIN, 0.845), ACCENT_W, 6 / 1080,
                  transform=fig.transFigure, facecolor=AMBER, edgecolor="none")
    )
    # Sag alt kose filigrani: 0.30 bandinin hemen USTUNDE durur.
    fig.text(0.95, 0.307, "MARS", fontsize=11, color=FAINT,
             ha="right", va="bottom", fontfamily=BOLD_FAMILY)
    return fig


def style_axes(ax, grid_axis: str = "y") -> None:
    """Sol/alt/sag/ust cizgileri kaldirir; sadece ince izgara birakir."""
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=1.1)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0, pad=10, labelsize=15)


def y_label(fig: plt.Figure, y: float, text: str) -> None:
    """Dondurulmus eksen etiketi; 96 px sol bosluga hizali.

    x=0.030 bilincli: dondurulmus metin ~20 px genisliginde, boylece
    eksenin sag-hizali y-tick etiketlerinin (x>=0.054) ALTINA binmez.
    """
    fig.text(0.030, y, text, rotation=90, fontsize=15, color=MUTED,
             va="center", ha="center", fontfamily=TEXT_FAMILY)


def save(fig: plt.Figure, name: str) -> Path:
    path = OUT / f"{name}.png"
    fig.savefig(path, dpi=DPI, facecolor=BG)
    plt.close(fig)
    print(f"  {path.name}")
    return path


# ------------------------------------------------------------------ 1) AUC
def fig_auc() -> Path:
    data = json.loads((ROOT / "docs/figures/auc-ci.json").read_text(encoding="utf-8"))
    kinds = ["pump", "news_legit", "subtle"]
    tick_labels = ["pump\nbelirgin hacim", "news_legit\nmeşru haber", "subtle\nsığ tahta"]
    methods = [
        ("baseline", "Tekil hacim eşiği", NORMAL_BAR),
        ("mars_weighted", "MARS füzyonu", AMBER),
        ("mars_ds", "MARS (D–S)", BLUE),
    ]

    fig = frame(
        "Ayrım gücü: üç senaryoda ROC-AUC",
        "10 tohum · %95 bootstrap güven aralığı (B=1000) · eksen 0.70–1.04",
    )
    ax = fig.add_axes([0.090, 0.378, 0.563, 0.397])
    style_axes(ax, "y")
    y_label(fig, 0.5765, "ROC-AUC")

    x = np.arange(len(kinds))
    width = 0.245
    for j, (key, _label, color) in enumerate(methods):
        vals, los, his = [], [], []
        for kind in kinds:
            v = data[kind]["auc_pooled"][key]
            lo, hi = data[kind]["ci"][key]
            vals.append(v)
            los.append(v - lo)
            his.append(hi - v)
        xs = x + (j - 1) * width
        # Eksen 0.70'te kirpik oldugu icin cubuklar da 0.70 tabanindan
        # cizilir; aksi halde uzunluk yanlis oran verir.
        ax.bar(xs, [v - YMIN for v in vals], width * 0.88, bottom=YMIN,
               color=color, zorder=3)
        ax.errorbar(xs, vals, yerr=[los, his], fmt="none", ecolor=TEXT,
                    elinewidth=1.6, capsize=5, capthick=1.6, alpha=0.75, zorder=4)
        for xi, v, hi in zip(xs, vals, his):
            ax.text(xi, v + hi + 0.008, f"{v:.3f}", ha="center", va="bottom",
                    fontsize=13.5, color=MUTED, fontfamily=TEXT_FAMILY)

    ax.set_xticks(x)
    ax.set_xticklabels(tick_labels, fontsize=15, linespacing=1.35)
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylim(YMIN, 1.045)
    ax.set_yticks([0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.00])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.2f"))
    # Kirpik ekseni isareti: taban cizgisi kesikli.
    ax.axhline(YMIN, color=MUTED, linewidth=1.2, linestyle=(0, (4, 4)), zorder=5)

    handles = [Rectangle((0, 0), 1, 1, facecolor=c) for _, _, c in methods]
    ax.legend(handles, [lab for _, lab, _ in methods],
              loc="lower left", bbox_to_anchor=(0.0, 1.015), ncol=3,
              fontsize=15, handlelength=1.0, handleheight=0.9,
              columnspacing=2.0, labelcolor=MUTED)

    # ---- Kritik bulgu paneli (sag ust, 0.30 bandinin cok ustunde)
    px, py, pw, ph = 0.678, 0.395, 0.272, 0.380
    fig.patches.append(
        Rectangle((px, py), pw, ph, transform=fig.transFigure,
                  facecolor=PANEL, edgecolor=GRID, linewidth=1.2)
    )
    subtle = data["subtle"]
    lo_b, hi_b = subtle["ci"]["baseline"]
    lo_m, hi_m = subtle["ci"]["mars_weighted"]
    fig.text(px + 0.022, py + ph - 0.030, "KRİTİK BULGU", fontsize=14,
             color=AMBER, va="top", ha="left", fontfamily=BOLD_FAMILY)
    fig.text(px + 0.022, py + ph - 0.088,
             f"{subtle['auc_pooled']['baseline']:.3f} → "
             f"{subtle['auc_pooled']['mars_weighted']:.3f}",
             fontsize=35, color=TEXT, va="top", ha="left", fontfamily=BOLD_FAMILY)
    fig.text(px + 0.022, py + ph - 0.175,
             "subtle senaryosunda MARS füzyonu\ntekil hacim eşiğini 10 puan aşıyor.",
             fontsize=15.5, color=TEXT, va="top", ha="left",
             fontfamily=TEXT_FAMILY, linespacing=1.5)
    fig.text(px + 0.022, py + ph - 0.278,
             "İki %95 güven aralığı örtüşmüyor:",
             fontsize=13.5, color=MUTED, va="top", ha="left", fontfamily=TEXT_FAMILY)
    fig.text(px + 0.022, py + ph - 0.320,
             f"{lo_b:.3f}–{hi_b:.3f}  vs  {lo_m:.3f}–{hi_m:.3f}",
             fontsize=14, color=TEXT, va="top", ha="left", fontfamily=TEXT_FAMILY)

    return save(fig, "fig-auc")


# ------------------------------------------------------------------ 2) ablation
ABLATION_LABELS = {
    "sig_volume": "Hacim z-skoru",
    "sig_mahalanobis": "Mahalanobis",
    "sig_ml": "Makine öğrenmesi",
    "sig_index_divergence": "Endeks sapması",
    "sig_isolation_forest": "İzolasyon ormanı",
    "sig_evt": "EVT kuyruk",
    "sig_changepoint": "Rejim kırılması",
    "sig_pump_pattern": "Pump deseni",
    "sig_liquidity": "Likidite",
    "sig_volatility": "Oynaklık",
    "sig_close_location": "Kapanış konumu",
}


def parse_ablation() -> list[tuple[str, float]]:
    """docs/results.md icindeki ablation markdown tablosunu okur."""
    text = (ROOT / "docs/results.md").read_text(encoding="utf-8")
    match = re.search(r"^## Ablation.*?$(.*?)(?=^## |\Z)", text,
                      flags=re.MULTILINE | re.DOTALL)
    if not match:
        raise RuntimeError("results.md icinde ablation tablosu bulunamadi")
    rows: list[tuple[str, float]] = []
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 4 or cells[0] in ("signal", "") or set(cells[0]) <= set(":- "):
            continue
        try:
            rows.append((cells[0], float(cells[3])))
        except ValueError:
            continue
    if not rows:
        raise RuntimeError("ablation tablosu bos")
    return rows


def fig_ablation() -> Path:
    rows = parse_ablation()
    # En onemliden en az onemliye dogru; barh asagidan yukari cizdigi icin ters.
    rows = sorted(rows, key=lambda r: r[1])
    labels = [ABLATION_LABELS.get(sig, sig.replace("sig_", "")) for sig, _ in rows]
    vals = [v for _, v in rows]

    fig = frame(
        "Sinyal katkısı: bir sinyal çıkarılınca skor ne kadar değişiyor?",
        "Ablation · pump senaryosu · 10 tohum · ortalama şüphe puanı",
    )
    ax = fig.add_axes([0.150, 0.452, 0.760, 0.318])
    # Yatay grafikte "ince yatay izgara" kategori cizgileridir.
    style_axes(ax, "y")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=15)
    ax.tick_params(axis="y", pad=12)
    ax.set_ylim(-0.7, len(labels) - 0.3)

    # Pozitifler amber (guclu) / mavi (zayif), negatifler kirmizi.
    colors = []
    for v in vals:
        if v < 0:
            colors.append(RED)
        elif v >= 2.5:
            colors.append(AMBER)
        else:
            colors.append(BLUE)
    ax.barh(range(len(labels)), vals, height=0.62, color=colors, zorder=3)
    ax.axvline(0, color=MUTED, linewidth=1.3, zorder=4)

    lim = max(abs(min(vals)), abs(max(vals))) * 1.28
    ax.set_xlim(-lim, lim)
    for i, v in enumerate(vals):
        ax.text(v + (0.12 if v >= 0 else -0.12), i, f"{v:+.2f}",
                va="center", ha="left" if v >= 0 else "right",
                fontsize=14, color=MUTED, fontfamily=TEXT_FAMILY)

    ax.set_xlabel("Ortalama şüphe değişimi (puan)", fontsize=14.5,
                  color=MUTED, labelpad=12, fontfamily=TEXT_FAMILY)
    ax.set_xticks([-4, -2, 0, 2, 4])

    fig.text(MARGIN, BAND_Y + 0.006,
             "Pozitif değer sinyalin pump günlerini ayırmaya yaptığı net katkı. "
             "Negatif değer hata değil:\nsinyal çıkarılınca skor yükseliyor, "
             "yani o sinyal bu senaryoda gürültü ekliyor.",
             fontsize=14, color=MUTED, va="bottom", ha="left",
             fontfamily=TEXT_FAMILY, linespacing=1.55)
    return save(fig, "fig-ablation")


# ------------------------------------------------------------------ 3) kalibrasyon
WEIGHT_LABELS = {
    "volume_z": "Hacim",
    "index_divergence": "Endeks sapması",
    "volatility": "Oynaklık",
    "mahalanobis": "Mahalanobis",
    "isolation_forest": "İzolasyon ormanı",
    "liquidity": "Likidite",
    "ml": "Makine öğr.",
    "close_location": "Kapanış konumu",
    "pump_pattern": "Pump deseni",
    "evt": "EVT kuyruk",
    "changepoint": "Rejim kırılması",
}


def fig_calibration() -> Path:
    path = ROOT / "data/models/mars_weights.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    weights: dict[str, float] = data["weights"]
    defaults: dict[str, float] = data["default_weights"]
    # Grafikte siralama: kalibre agirliga gore azalan.
    keys = sorted(weights, key=lambda k: -weights[k])

    fig = frame(
        "Ağırlık kalibrasyonu: köşe çözümden kararlı dağılıma",
        "11 sinyal · SLSQP · Σw=1, w≥0 · κ=0.02 Tikhonov çekimi",
    )
    ax = fig.add_axes([0.084, 0.452, 0.560, 0.318])
    style_axes(ax, "y")
    y_label(fig, 0.611, "Füzyon ağırlığı")

    x = np.arange(len(keys))
    width = 0.34
    ax.bar(x - width / 2, [defaults[k] for k in keys], width,
           color=NORMAL_BAR, zorder=3)
    ax.bar(x + width / 2, [weights[k] for k in keys], width,
           color=AMBER, zorder=3)

    vmax = max(max(defaults.values()), max(weights.values()))
    ax.set_ylim(0, vmax * 1.30)
    ax.set_xticks(x)
    ax.set_xticklabels([WEIGHT_LABELS.get(k, k) for k in keys], rotation=38,
                       ha="right", rotation_mode="anchor", fontsize=13,
                       linespacing=1.2)
    ax.set_yticks([0.00, 0.05, 0.10, 0.15, 0.20])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.2f"))

    for xi, k in zip(x, keys):
        # Gri etiket cubugun ICINDE: amber cubuk hemen yaninda oldugu icin
        # ustune yazmak carpismaya yol acardi.
        ax.text(xi - width / 2, defaults[k] - vmax * 0.022, f"{defaults[k]:.2f}",
                ha="center", va="top", fontsize=11, color="#AEB8C8",
                fontfamily=TEXT_FAMILY, zorder=5)
        # Sifir agirlikta cubuk yok; etiketi taban cizgisinin ustune koy.
        zero = weights[k] <= 0.0
        ax.text(xi + width / 2,
                vmax * 0.022 if zero else weights[k] + vmax * 0.018,
                f"{weights[k]:.2f}", ha="center", va="bottom", fontsize=11.5,
                color=MUTED if zero else AMBER, fontfamily=TEXT_FAMILY)

    handles = [Rectangle((0, 0), 1, 1, facecolor=NORMAL_BAR, alpha=0.95),
               Rectangle((0, 0), 1, 1, facecolor=AMBER)]
    ax.legend(handles, ["Varsayılan (uzman önseli)", "Kalibre (κ=0.02)"],
              loc="lower left", bbox_to_anchor=(0.0, 1.015), ncol=2,
              fontsize=15, handlelength=1.0, handleheight=0.9,
              columnspacing=2.0, labelcolor=MUTED)

    # ---- Sag metin blogu: 0.30 bandinin ustunde biter.
    n_zero = sum(1 for v in weights.values() if v == 0.0)
    px, py, pw, ph = 0.664, 0.452, 0.286, 0.296
    fig.patches.append(
        Rectangle((px, py), pw, ph, transform=fig.transFigure,
                  facecolor=PANEL, edgecolor=GRID, linewidth=1.2)
    )
    fig.text(px + 0.020, py + ph - 0.028, "ÖNSELE ÇEKİM NEDEN?", fontsize=14,
             color=AMBER, va="top", ha="left", fontfamily=BOLD_FAMILY)

    # Her blok: kalin baslik + TEK satir govde. Iki satirlik govde panelin
    # 0.452 alt kenarini asiyordu; tek satir + 0.062 aralik siginir.
    blocks = [
        ("Çubuklar: κ=0.02 çözümü", f"11 ağırlığın yalnızca {n_zero}'si sıfır."),
        ("κ=0 (klasik) ne yapıyordu?", "11 ağırlığın 7'si tam sıfıra çöküyordu."),
        ("Köşe çözüm yerel minimum değil", "Kısıt yüzeyinin köşesi; sorun amaç fonksiyonu."),
    ]
    y = py + ph - 0.070
    for head, body in blocks:
        fig.text(px + 0.018, y, head, fontsize=14.5, color=TEXT, va="top",
                 ha="left", fontfamily=BOLD_FAMILY)
        fig.text(px + 0.018, y - 0.030, body, fontsize=12.5, color=MUTED,
                 va="top", ha="left", fontfamily=TEXT_FAMILY)
        y -= 0.064

    return save(fig, "fig-kalibrasyon")


# ------------------------------------------------------------------ 4) sinyaller
SIGNAL_LABELS = {
    "sig_volume": "Hacim",
    "sig_volatility": "Oynaklık",
    "sig_liquidity": "Likidite",
    "sig_index_divergence": "Endeks sapması",
    "sig_mahalanobis": "Mahalanobis",
    "sig_isolation_forest": "İzol. ormanı",
    "sig_close_location": "Kapanış konumu",
    "sig_pump_pattern": "Pump deseni",
    "sig_evt": "EVT kuyruk",
    "sig_changepoint": "Rejim kırılması",
    "sig_ml": "Makine öğr.",
}

N_SEEDS = 6
N_INJECTIONS = 8
N_DAYS = 400


def compute_signal_contrast() -> dict[str, dict[str, float]]:
    """seed x senaryo -> enjeksiyon ortalamasi / normal medyani.

    Pahali oldugu icin onbelleklenir; `MARS_REFRESH_SIGNALS=1` ile zorlanir.
    """
    cache = OUT.parent / "sinyal-kontrast.json"
    if cache.exists() and os.environ.get("MARS_REFRESH_SIGNALS") != "1":
        print(f"  (onbellek: {cache.name})")
        return json.loads(cache.read_text(encoding="utf-8"))

    from mars.config import load_settings
    from mars.ingestion import align_stock_market
    from mars.signals import SIGNAL_COLUMNS, compute_signals
    from mars.synthetic import SyntheticConfig, generate_market, generate_stock

    settings = load_settings()
    print("  sinyaller hesaplaniyor (12 sentetik kosum) ...")
    acc: dict[str, dict[str, list[float]]] = {
        "normal": {c: [] for c in SIGNAL_COLUMNS},
        "pump": {c: [] for c in SIGNAL_COLUMNS},
        "subtle": {c: [] for c in SIGNAL_COLUMNS},
    }
    for seed in range(1, N_SEEDS + 1):
        for kind in ("pump", "subtle"):
            cfg = SyntheticConfig(n_days=N_DAYS, seed=seed)
            stock = generate_stock(cfg, n_injections=N_INJECTIONS,
                                   injection_kind=kind)
            sf = compute_signals(align_stock_market(stock, generate_market(cfg)),
                                 settings)
            df = sf.frame
            inj = np.array([i for i in stock.attrs["injection_idx"] if i < len(df)])
            normal_mask = np.ones(len(df), dtype=bool)
            normal_mask[inj] = False
            for c in SIGNAL_COLUMNS:
                v = df[c].to_numpy(dtype=float)
                inj_v = v[inj]
                inj_v = inj_v[np.isfinite(inj_v)]
                norm_v = v[normal_mask]
                norm_v = norm_v[np.isfinite(norm_v)]
                if len(inj_v):
                    acc[kind][c].append(float(np.mean(inj_v)))
                if len(norm_v):
                    acc["normal"][c].append(float(np.median(norm_v)))

    result = {
        series: {c: float(np.mean(vals)) for c, vals in per.items() if vals}
        for series, per in acc.items()
    }
    cache.write_text(json.dumps(result, indent=2, ensure_ascii=False),
                     encoding="utf-8")
    return result


def fig_signals() -> Path:
    data = compute_signal_contrast()
    keys = sorted(data["pump"], key=lambda k: -(data["pump"][k] - data["normal"][k]))

    fig = frame(
        "Sinyal ayırt ediciliği: enjeksiyon günü ile normal gün",
        "Sentetik pump ve subtle · 6 tohum × 8 enjeksiyon · [0,1] normalize",
    )
    ax = fig.add_axes([0.086, 0.418, 0.866, 0.346])
    style_axes(ax, "y")
    y_label(fig, 0.591, "Sinyal değeri [0,1]")

    x = np.arange(len(keys))
    width = 0.26
    series = [
        ("normal", "Normal gün (medyan)", NORMAL_BAR),
        ("pump", "Pump günü (ort.)", AMBER),
        ("subtle", "Subtle günü (ort.)", BLUE),
    ]
    # Etiketler cubugun KENDI kenarina hizalanir. Ortadan hizalama, komsu
    # cubuklarin yuksekligi yakinken (or. 1.00 / 0.96) cakisiyordu.
    bar_w = width * 0.9
    align = [(0, "right", -bar_w / 2), (1, "center", 0.0),
             (2, "left", bar_w / 2)]
    for j, (key, _label, color) in enumerate(series):
        vals = [data[key][k] for k in keys]
        xs = x + (j - 1) * width
        ax.bar(xs, vals, bar_w, color=color, zorder=3)
        _, ha, dx = align[j]
        for xi, v in zip(xs, vals):
            ax.text(xi + dx, v + 0.014, f"{v:.2f}", ha=ha, va="bottom",
                    fontsize=12, color=MUTED, fontfamily=TEXT_FAMILY)

    ax.set_xticks(x)
    ax.set_xticklabels([SIGNAL_LABELS.get(k, k.replace("sig_", "")) for k in keys],
                       rotation=35, ha="right", rotation_mode="anchor",
                       fontsize=14, linespacing=1.2)
    ax.set_xlim(-0.65, len(keys) - 0.35)
    vmax = max(max(data[s][k] for s, _, _ in series) for k in keys)
    ax.set_ylim(0, vmax * 1.18)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])

    handles = [Rectangle((0, 0), 1, 1, facecolor=c) for _, _, c in series]
    ax.legend(handles, [lab for _, lab, _ in series],
              loc="lower left", bbox_to_anchor=(0.0, 1.015), ncol=3,
              fontsize=15, handlelength=1.0, handleheight=0.9,
              columnspacing=2.0, labelcolor=MUTED)

    return save(fig, "fig-sinyaller")


# ------------------------------------------------------------------ kalite kontrol
def blank_band_check(paths: list[Path]) -> None:
    """Alt 324 px bandin zeminden farkli piksel icermedigini dogrular."""
    target = np.array(matplotlib.colors.to_rgb(BG))
    print("\nAlt 324 px band kontrolu:")
    for path in paths:
        img = mpimg.imread(path)
        band = img[-324:, :, :3]                      # y < 0.30
        diff = np.abs(band - target).max(axis=2) > 0.02
        n = int(diff.sum())
        print(f"  {path.name:22s} {img.shape[1]}x{img.shape[0]}  "
              f"kirli piksel: {n}")
        if n:
            raise SystemExit(f"  ! {path.name}: alt bant temiz degil")


def main() -> None:
    print(f"Cikti: {OUT}")
    paths = [
        fig_auc(),
        fig_ablation(),
        fig_calibration(),
        fig_signals(),
    ]
    # Stop filigrani metni alt bandin ustunde kalmali; kontrol bunu yakalar.
    blank_band_check(paths)


if __name__ == "__main__":
    main()
