#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""Makale ve sunum icin sekilleri uretir (docs/figures/*.png + *.pdf).

Tum sayilar CALISAN sistemden gelir; hicbir deger elle yazilmaz.
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mars.experiments import ablation, compare_methods  # noqa: E402

OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# Renk paleti — uygulamanin terminal temasiyla ayni
INK = "#182230"
MUTED = "#65738B"
LINE = "#D8DEE9"
BLUE = "#2457D6"
TEAL = "#14B8A6"
AMBER = "#D99A1B"
RED = "#C0392B"
GOLD = "#F4B942"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": LINE,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.bbox": "tight",
    "savefig.dpi": 300,
})


def save(fig, name: str) -> None:
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300)
    plt.close(fig)
    print(f"  {name}.png / .pdf")


# ---------------------------------------------------------------- 1 mimari
def fig_architecture() -> None:
    fig, ax = plt.subplots(figsize=(7.2, 2.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.2)
    ax.axis("off")

    stages = [
        ("Veri\nAlımı", "yfinance .IS\nBIST 100\nParquet önbellek", BLUE),
        ("Özellik\nMühendisliği", "log getiri\nMAD z · Amihud\nCLV · aralık", BLUE),
        ("Sinyal\n(11)", "MCD · iForest\nmarket model\nEVT · BOCPD", TEAL),
        ("Füzyon", "kısıtlı ağırlık\nΣw=1, w≥0\nhaber düzeltmesi", AMBER),
        ("Açıklama", "katkı şelalesi\nS = Σφⱼ\nsade dil + LLM", GOLD),
    ]
    w, h = 1.62, 1.55
    for i, (title, body, col) in enumerate(stages):
        x = 0.18 + i * 1.93
        ax.add_patch(FancyBboxPatch((x, 1.05), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    facecolor="white", edgecolor=LINE, linewidth=1.0))
        ax.add_patch(FancyBboxPatch((x, 1.05 + h - 0.30), w, 0.30,
                                    boxstyle="round,pad=0.02,rounding_size=0.08",
                                    facecolor=col, edgecolor="none"))
        ax.text(x + w / 2, 1.05 + h - 0.15, title, ha="center", va="center",
                color="white", fontsize=9, fontweight="bold", linespacing=1.15)
        ax.text(x + w / 2, 1.05 + (h - 0.30) / 2, body, ha="center", va="center",
                color=MUTED, fontsize=7.2, linespacing=1.45)
        if i < len(stages) - 1:
            ax.add_patch(FancyArrowPatch((x + w + 0.03, 1.83), (x + w + 0.26, 1.83),
                                         arrowstyle="-|>", mutation_scale=9,
                                         color=MUTED, linewidth=1.0))
    ax.text(0.18, 0.55, "Her aşamanın çıktısı bir sonrakinin girdisidir; her aşama tek tek denetlenebilir.\n"
                        "Sinyaller [0,1] aralığında ve yüksek = daha anormal sözleşmesine uyar.",
            fontsize=7.5, color=MUTED, linespacing=1.5)
    save(fig, "01-mimari")


# ---------------------------------------------------------------- 2 tahta onseli
def fig_tahta_prior() -> None:
    adv = np.logspace(7, 10, 200)
    log_adv = np.log10(adv)
    p = np.interp(log_adv, [7.0, 8.0, 9.0, 10.0], [1.0, 0.72, 0.42, 0.15])

    fig, ax = plt.subplots(figsize=(4.6, 2.7))
    ax.plot(log_adv, p, color=AMBER, linewidth=2.0)
    ax.fill_between(log_adv, 0, p, color=AMBER, alpha=0.10)
    for xx, lab in [(8.0, "10⁸"), (9.0, "10⁹"), (10.0, "10¹⁰")]:
        ax.axvline(xx, color=LINE, linewidth=0.8, linestyle=":")
        ax.text(xx, 0.03, lab, ha="center", fontsize=7.5, color=MUTED)
    ax.axhline(0.15, color=RED, linewidth=0.8, linestyle="--")
    ax.axhline(1.0, color=TEAL, linewidth=0.8, linestyle="--")
    ax.set_xlabel("log₁₀ (medyan günlük dolar hacim)")
    ax.set_ylabel("Tahta önseli  p")
    ax.set_ylim(0, 1.08)
    ax.set_xlim(7, 10)
    ax.set_yticks([0, 0.15, 0.5, 0.72, 1.0])
    ax.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.7)
    ax.set_title("Likidite önseli: sığ tahta → tam ağırlık", fontsize=9, color=INK, loc="left")
    save(fig, "02-tahta-onseli")


# ---------------------------------------------------------------- 3 ablation
def fig_ablation() -> None:
    df = ablation(kind="pump")
    df = df.iloc[::-1]
    labels = [s.replace("sig_", "").replace("_", " ") for s in df["signal"]]
    vals = df["importance"].to_numpy()
    colors = [BLUE if v >= 0 else RED for v in vals]

    fig, ax = plt.subplots(figsize=(5.4, 3.1))
    ax.barh(labels, vals, color=colors, height=0.62)
    ax.axvline(0, color=INK, linewidth=0.9)
    for i, v in enumerate(vals):
        ax.text(v + (0.10 if v >= 0 else -0.10), i, f"{v:+.2f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=7.5, color=INK)
    ax.set_xlabel("Sinyal çıkarıldığında ortalama şüphe değişimi (puan)")
    ax.grid(axis="x", color=LINE, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    lim = max(abs(vals)) * 1.45
    ax.set_xlim(-lim, lim)
    ax.set_title("Ablation — pump senaryosu, 10 seed", fontsize=9, loc="left")
    save(fig, "03-ablation")


# ---------------------------------------------------------------- 4 AUC + GA
def fig_auc_ci() -> None:
    kinds = ["pump", "news_legit", "subtle"]
    methods = [("baseline", "Baseline (tekil hacim)", MUTED),
               ("mars_weighted", "MARS (ağırlıklı)", BLUE),
               ("mars_ds", "MARS (D–S)", TEAL)]

    fig, ax = plt.subplots(figsize=(5.6, 2.9))
    width = 0.24
    x = np.arange(len(kinds))
    all_data = {}
    for kind in kinds:
        cmp = compare_methods(kind=kind)   # n_boot=1000 (results.md ile ayni)
        all_data[kind] = cmp

    for j, (key, label, col) in enumerate(methods):
        pts, los, his = [], [], []
        for kind in kinds:
            cmp = all_data[kind]
            # Havuzlanmis nokta tahmini: GA ile ayni orneklemden gelir.
            pts.append(cmp.auc_pooled.get(key, cmp.auc[key]))
            lo, hi = cmp.auc_ci[key]
            los.append(max(0.0, pts[-1] - lo))
            his.append(max(0.0, hi - pts[-1]))
        xs = x + (j - 1) * width
        ax.bar(xs, pts, width * 0.92, color=col, label=label, alpha=0.9)
        ax.errorbar(xs, pts, yerr=[los, his], fmt="none", ecolor=INK,
                    capsize=2.5, linewidth=1.0)

    ax.set_xticks(x)
    ax.set_xticklabels(["pump", "news_legit", "subtle"])
    ax.set_ylabel("ROC-AUC")
    ax.set_ylim(0.60, 1.10)
    ax.axhline(0.5, color=LINE, linestyle="--", linewidth=0.8)
    ax.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7.2, loc="upper center", ncol=3,
              bbox_to_anchor=(0.5, -0.10))
    ax.set_title("Ayrım gücü, %95 bootstrap güven aralıklarıyla", fontsize=9, loc="left")
    save(fig, "04-auc-ga")

    (OUT / "auc-ci.json").write_text(json.dumps({
        k: {"auc": v.auc, "auc_pooled": v.auc_pooled,
            "ci": {kk: list(vv) for kk, vv in v.auc_ci.items()}}
        for k, v in all_data.items()
    }, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- 5 selale yakalari
CASE_TICKER = "OZATD.IS"
# Vaka gunu SABITLENIR. Sabitlenmezse "son islem gunu" alinir ve her veri
# guncellemesinde sunum/makale baska bir gunu anlatmaya baslar. Dahasi
# sig_volume gibi sinyaller TUM seri uzerinden ikinci kez z-skorlandigi icin
# yeni gunler geldikce gecmis bir gunun skoru da hafifce kayar; sabit gun
# sayesinde belgeler tek bir tutarli vaka uzerinde durur.
CASE_DATE = "2026-11-27"


def fig_waterfall_case() -> None:
    from mars.config import load_settings
    from mars.pipeline import analyze

    s = load_settings()
    r = analyze(CASE_TICKER, settings=s)
    frame = r.fusion.frame
    ts = pd.Timestamp(CASE_DATE)
    if ts not in frame.index:
        raise SystemExit(
            f"Vaka gunu veride yok: {CASE_DATE} "
            f"({frame.index[0].date()}–{frame.index[-1].date()})")
    score = float(frame.loc[ts, "suspicion"])
    date = ts.date()

    # Selale VAKA GUNUNE ait olmali. `r.waterfall()` parametresiz cagrilirsa
    # son islem gununu verir; belgeler ise sabit bir gunu anlatir. Ikisi
    # ayristiginda sunumda bir gunun puani, baska gunun skoru yaziliyordu.
    from mars.explain import contributions_row

    # SOZLESME: case.json "ilk bes katki" tutar. Sunum tablosu waterfall[0..4]
    # indeksler, makale ise "ilk bes terim arasina girdi" derken [-1] kullanir.
    # Tum sinyalleri yazmak bu iki kullanimi da bozar.
    contrib = contributions_row(frame.loc[ts]).head(5)
    wf = [
        {"signal": row.signal, "key": row.key, "points": round(float(row.points), 2)}
        for row in contrib.itertuples()
        if np.isfinite(float(row.points))
    ]

    # a_j ve w_j de veriye baglanir. Sunumda bunlar elle yazilmisti: a_j
    # degerleri bir gunden, puanlar baska gunden alinmis ve slayt kendi
    # icinde celisiyordu (a=0.963 "cok gunluk desen" icin 1.000 yaziyordu).
    weights = s.weights.as_dict() if hasattr(s.weights, "as_dict") else s.weights
    # Sinyal adi -> agirlik anahtari eslemesi fuzyonda tanimli; burada kopyası
    # tutulmaz, aksi halde "volume" anahtari agirliklarda bulunamaz (agirlik
    # anahtari "volume_z") ve JSON'a NaN yazilir.
    from mars.fusion.weighted import _SIGNAL_TO_WEIGHT

    srow = r.signal_frame.loc[ts]
    detail = []
    for item in wf:
        col = "sig_" + item["key"]
        a = float(srow[col]) if col in srow.index else float("nan")
        wkey = _SIGNAL_TO_WEIGHT.get(col)
        w = float(weights[wkey]) if wkey in weights else float("nan")
        detail.append({**item,
                       "a": round(a, 3) if np.isfinite(a) else None,
                       "w": round(w, 3) if np.isfinite(w) else None})
    wf = detail

    labels = [w["signal"] for w in wf][::-1]
    vals = [w["points"] for w in wf][::-1]
    cols = [BLUE, TEAL, AMBER, GOLD, MUTED][: len(vals)][::-1]

    fig, ax = plt.subplots(figsize=(5.4, 2.9))
    ax.barh(labels, vals, color=cols, height=0.6)
    for i, v in enumerate(vals):
        ax.text(v + max(vals) * 0.015, i, f"{v:.2f}", va="center", fontsize=7.5)
    ax.set_xlabel("Skora katkı (puan)")
    ax.set_xlim(0, max(vals) * 1.18)
    ax.grid(axis="x", color=LINE, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    ax.set_title(f"Katkı şelalesi — {CASE_TICKER}, {date} (S = {score:.2f}/100)",
                 fontsize=9, loc="left")
    save(fig, "05-selale")
    (OUT / "case.json").write_text(json.dumps({
        "ticker": r.ticker, "date": str(date), "score": round(score, 2),
        "waterfall": [{"signal": w["signal"], "key": w["key"], "points": w["points"],
                       "a": w.get("a"), "w": w.get("w")} for w in wf],
    }, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- 6 kuyruk
def fig_evt_tail() -> None:
    from mars.anomaly.evt import fit_pot, tail_exceedance_probability

    rng = np.random.default_rng(42)
    x = np.abs(rng.standard_t(df=4, size=4000) * 0.01)
    fit = fit_pot(x, 0.90)

    fig, ax = plt.subplots(figsize=(4.6, 2.6))
    ax.hist(x, bins=90, color=LINE, density=True, label="ampirik |r|")
    # GPD kuyruk yogunlugu (analitik): f(y) = (1/sigma)(1+xi*y/sigma)^(-1/xi-1),
    # (1-q) ile olceklenir cunku yalnizca esigi asan (1-q) kadarlik kutle vardir.
    grid = np.linspace(fit.threshold, np.quantile(x, 0.9992), 240)
    yv = grid - fit.threshold
    if abs(fit.xi) < 1e-9:
        dens = (1 - 0.90) * np.exp(-yv / fit.sigma) / fit.sigma
    else:
        dens = (1 - 0.90) * (1 + fit.xi * yv / fit.sigma) ** (-1 / fit.xi - 1) / fit.sigma
    ax.plot(grid, dens, color=AMBER, linewidth=2.0, label="GPD kuyruk yoğunluğu")
    ax.axvline(fit.threshold, color=RED, linestyle="--", linewidth=1.0)
    ax.text(fit.threshold, ax.get_ylim()[1] * 0.86, f"  u = Q₀.₉₀ = {fit.threshold:.3f}",
            color=RED, fontsize=7.5)
    ax.set_xlabel("|günlük getiri|")
    ax.set_ylabel("yoğunluk")
    ax.set_xlim(0, np.quantile(x, 0.9992))
    ax.legend(frameon=False, fontsize=7)
    ax.set_title(f"EVT/GPD kuyruk uyumu (ξ = {fit.xi:.2f}, σ = {fit.sigma:.4f})",
                 fontsize=9, loc="left")
    save(fig, "06-evt-kuyruk")


# ---------------------------------------------------------------- 7 kalibrasyon
def fig_calibration() -> None:
    path = ROOT / "data" / "models" / "mars_weights.json"
    if not path.exists():
        print("  (kalibrasyon dosyasi yok, atlandi)")
        return
    payload = json.loads(path.read_text(encoding="utf-8"))
    w = payload["weights"]
    d = payload["default_weights"]
    keys = sorted(w, key=lambda k: -w[k])

    fig, ax = plt.subplots(figsize=(5.2, 2.8))
    x = np.arange(len(keys))
    ax.bar(x - 0.2, [d[k] for k in keys], 0.38, label="Varsayılan (uzman)", color=MUTED, alpha=0.75)
    ax.bar(x + 0.2, [w[k] for k in keys], 0.38, label="Kalibre edilmiş", color=BLUE)
    ax.set_xticks(x)
    ax.set_xticklabels([k.replace("_", "\n") for k in keys], fontsize=6.4, rotation=0)
    ax.set_ylabel("ağırlık")
    ax.legend(frameon=False, fontsize=7.5)
    ax.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    ax.set_title("Kısıtlı kalibrasyon vs uzman ağırlıkları (κ = 0.02)",
                 fontsize=9, loc="left")
    save(fig, "07-kalibrasyon")


# ---------------------------------------------------------------- 8 egitim egrisi
def fig_signal_contrast() -> None:
    """Enjeksiyon gunlerinde sinyallerin davranisi: hangi sinyal ayirt ediyor?"""
    from mars.config import load_settings
    from mars.ingestion import align_stock_market
    from mars.signals import SIGNAL_COLUMNS, compute_signals
    from mars.synthetic import SyntheticConfig, generate_market, generate_stock

    s = load_settings()
    acc: dict[str, list[tuple[float, float]]] = {}
    for seed in range(1, 7):
        for kind in ("pump", "subtle"):
            cfg = SyntheticConfig(n_days=400, seed=seed)
            stock = generate_stock(cfg, n_injections=8, injection_kind=kind)
            sf = compute_signals(align_stock_market(stock, generate_market(cfg)), s)
            df = sf.frame
            inj = [i for i in stock.attrs["injection_idx"] if i < len(df)]
            for c in SIGNAL_COLUMNS:
                v = df[c].to_numpy(dtype=float)
                fin = v[np.isfinite(v)]
                if len(fin) == 0:
                    continue
                inj_vals = v[inj]
                inj_vals = inj_vals[np.isfinite(inj_vals)]
                if len(inj_vals) == 0:
                    continue
                acc.setdefault(c, []).append((float(np.mean(inj_vals)), float(np.median(fin))))

    keys = sorted(acc, key=lambda c: -(np.mean([a for a, _ in acc[c]]) - np.mean([b for _, b in acc[c]])))
    inj_m = [np.mean([a for a, _ in acc[k]]) for k in keys]
    base_m = [np.mean([b for _, b in acc[k]]) for k in keys]

    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    x = np.arange(len(keys))
    ax.bar(x - 0.2, base_m, 0.38, label="normal gün (medyan)", color=LINE)
    ax.bar(x + 0.2, inj_m, 0.38, label="enjeksiyon günü (ort.)", color=BLUE)
    ax.set_xticks(x)
    ax.set_xticklabels([k.replace("sig_", "").replace("_", "\n") for k in keys],
                       fontsize=6.2, rotation=45, ha="right", rotation_mode="anchor")
    ax.set_ylabel("sinyal değeri [0,1]")
    ax.set_ylim(0, 1.18)
    ax.legend(frameon=False, fontsize=7.5, loc="upper right", ncol=2)
    ax.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    ax.set_title("Sinyallerin ayırt ediciliği: normal gün vs enjeksiyon günü",
                 fontsize=9, loc="left", pad=8)
    fig.subplots_adjust(bottom=0.28)
    save(fig, "08-sinyal-kontrast")


def main() -> int:
    print("Şekiller üretiliyor...")
    fig_architecture()
    fig_tahta_prior()
    fig_ablation()
    fig_auc_ci()
    fig_waterfall_case()
    fig_evt_tail()
    fig_calibration()
    fig_signal_contrast()
    print(f"Bitti: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
