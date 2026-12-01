#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""Füzyon agirliklarini kisitli optimizasyonla kalibre eder.

Problem:
    min_w  || X w - y ||^2 / n + lambda * ||w||^2
    s.t.   sum_j w_j = 1,   w_j >= 0

`X` (n, 11) normalize sinyal matrisi, `y` (n,) sentetik etiket vektoru
(1 = enjeksiyon gunu, 0 = normal/meşru gun). SLSQP ile cozulur:
  * esitlik kisiti (sum=1) dogrusal oldugu icin SLSQP'nin KKT sistemi
    her iterasyonda cozulebilir kalir,
  * kutupsal kisitlar (w >= 0) aktif kumeyi degistirir; gradient tabanli
    bir yontem burada da calisir ama SLSQP dogrudan KKT'yi hedefler.

DURUSTLUK NOTU: Hedef `y` gercek piyasa etiketi DEGILDIR; sentetik
senaryolardan gelir. Bu yuzden kalibrasyon bir ONERIDIR — dosya silinirse
sistem varsayilan (uzman) agirliklarla calismaya devam eder.

Kullanim:
    PYTHONPATH=src .venv/bin/python scripts/calibrate_weights.py --seeds 20
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mars.config import load_settings  # noqa: E402
from mars.experiments import bootstrap_auc_ci  # noqa: E402
from mars.fusion.calibration import fit_weights  # noqa: E402
from mars.fusion.weighted import fuse  # noqa: E402
from mars.ingestion import align_stock_market  # noqa: E402
from mars.models.market_model import rolling_abnormal_returns  # noqa: E402
from mars.signals import SIGNAL_COLUMNS, compute_signals  # noqa: E402
from mars.synthetic import SyntheticConfig, generate_market, generate_stock  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402


def build_matrix(seeds: list[int], settings) -> tuple[np.ndarray, np.ndarray, list]:
    """Sentetik senaryolardan (X, y, frames) uretir."""
    X_parts: list[np.ndarray] = []
    y_parts: list[np.ndarray] = []
    frames = []
    for seed in seeds:
        for kind in ("pump", "subtle", "news_legit"):
            cfg = SyntheticConfig(n_days=400, seed=seed)
            stock = generate_stock(cfg, beta=1.0, n_injections=8, injection_kind=kind)
            market = generate_market(cfg)
            sf = compute_signals(align_stock_market(stock, market), settings)
            X = sf.frame[[c for c in SIGNAL_COLUMNS if c in sf.frame.columns]].to_numpy(dtype=float)
            y = np.zeros(len(sf.frame), dtype=int)
            inj = [int(i) for i in stock.attrs.get("injection_idx", []) if i < len(y)]
            y[inj] = 1
            X_parts.append(X)
            y_parts.append(y)
            frames.append((sf, kind, y))
    return np.vstack(X_parts), np.concatenate(y_parts), frames


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20, help="egitim seed sayisi")
    ap.add_argument("--holdout", type=int, default=5, help="dogrulama seed sayisi")
    ap.add_argument("--l2", type=float, default=1e-4)
    ap.add_argument("--shrink", type=float, default=0.02,
                    help="onsele dogru Tikhonov cekimi (0 = klasik kucuk kareler)")
    ap.add_argument("--activate", action="store_true",
                    help="dosyayi sistemin varsayilan agirligi yapar")
    args = ap.parse_args()

    settings = load_settings()
    train_seeds = list(range(1, args.seeds + 1))
    hold_seeds = list(range(100, 100 + args.holdout))

    print(f"[1/4] Egitim matrisi: {len(train_seeds)} seed x 3 senaryo...")
    X, y, _ = build_matrix(train_seeds, settings)
    print(f"      X = {X.shape}, pozitif oran = {y.mean():.3f}")

    print("[2/4] Kisitli optimizasyon (SLSQP, sum=1, w>=0)...")
    res = fit_weights(X, y, l2=args.l2, init=settings.weights, shrink=args.shrink)
    w = res.weights.normalized()
    print(f"      basarili={res.success}  loss={res.loss:.6f}")
    for k, v in sorted(w.items(), key=lambda kv: -kv[1]):
        print(f"        {k:20s} {v:.4f}")

    print("[3/4] Holdout karsilastirmasi (varsayilan vs kalibre)...")
    default_w = settings.weights.normalized()
    rows = []
    for seed in hold_seeds:
        for kind in ("pump", "subtle", "news_legit"):
            cfg = SyntheticConfig(n_days=400, seed=seed)
            stock = generate_stock(cfg, beta=1.0, n_injections=8, injection_kind=kind)
            market = generate_market(cfg)
            sf = compute_signals(align_stock_market(stock, market), settings)
            ar = rolling_abnormal_returns(
                sf.frame["log_ret"], sf.frame["market_log_ret"], window=settings.estimation_window
            )
            lab = np.zeros(len(sf.frame), dtype=int)
            inj = [int(i) for i in stock.attrs.get("injection_idx", []) if i < len(lab)]
            lab[inj] = 1
            f_def = fuse(sf.frame, abnormal_returns=ar, settings=settings, weights=default_w)
            f_cal = fuse(sf.frame, abnormal_returns=ar, settings=settings, weights=w)
            rows.append({
                "kind": kind,
                "auc_default": roc_auc_score(lab, f_def.frame["suspicion"].to_numpy()),
                "auc_calibrated": roc_auc_score(lab, f_cal.frame["suspicion"].to_numpy()),
                "score_default": float(f_def.frame["suspicion"].iloc[inj].mean()),
                "score_calibrated": float(f_cal.frame["suspicion"].iloc[inj].mean()),
            })

    out = {
        "source": "calibrated",
        "active": bool(args.activate),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "method": {
            "objective": "min_w ||Xw-y||^2/n + l2*||w||^2 + shrink*||w-w0||^2",
            "constraints": "sum_j w_j = 1, w_j >= 0",
            "solver": "SLSQP (scipy.optimize.minimize)",
            "l2": args.l2,
            "shrink": args.shrink,
            "train_seeds": train_seeds,
        },
        "loss": round(float(res.loss), 8),
        "success": bool(res.success),
        "weights": {k: round(float(v), 6) for k, v in w.items()},
        "default_weights": {k: round(float(v), 6) for k, v in default_w.items()},
        "holdout": {
            "kind_means": {
                kind: {
                    "auc_default": round(float(np.mean([r["auc_default"] for r in rows if r["kind"] == kind])), 4),
                    "auc_calibrated": round(float(np.mean([r["auc_calibrated"] for r in rows if r["kind"] == kind])), 4),
                }
                for kind in ("pump", "subtle", "news_legit")
            },
            "score_means": {
                kind: {
                    "default": round(float(np.mean([r["score_default"] for r in rows if r["kind"] == kind])), 2),
                    "calibrated": round(float(np.mean([r["score_calibrated"] for r in rows if r["kind"] == kind])), 2),
                }
                for kind in ("pump", "subtle", "news_legit")
            },
            "n_seeds": len(hold_seeds),
        },
    }

    outp = settings.data_dir / "models" / "mars_weights.json"
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"[4/4] Yazildi: {outp}")
    for kind, m in out["holdout"]["kind_means"].items():
        print(f"      {kind:11s} AUC varsayilan={m['auc_default']:.4f}  kalibre={m['auc_calibrated']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
