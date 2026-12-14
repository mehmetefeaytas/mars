#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""BERT kurulum kontrolu + RSS basliklari uzerinde lexicon / BERT / hibrit karsilastirmasi.

Sisteme hicbir sey yazmaz; sadece RSS'i okur ve bir CSV uretir.

Kullanim (PowerShell, proje kokunde):
    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\bert_kalibrasyon.py [--n 20]

Cikti: bert_kalibrasyon.csv (proje kokunde). Excel'de acip "elle_etiket" sutununu
pozitif / negatif / notr diye doldurun; esikler (BERT_MIN_CONF, BERT_STRONG_CONF)
buna gore ayarlanir. Ilk calistirmada model (~440 MB) Hugging Face'ten iner.
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mars.config import load_settings  # noqa: E402
from mars.news import sentiment as S  # noqa: E402
from mars.news.rss import fetch_all_feeds  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20, help="kac baslik (varsayilan 20)")
    ap.add_argument("--out", default=str(ROOT / "bert_kalibrasyon.csv"))
    ap.add_argument("--model", default=None, help="farkli bir HF modeli denemek icin")
    args = ap.parse_args()

    settings = load_settings()
    model = args.model or settings.sentiment_model

    # 0) Paketler yuklenebiliyor mu? (Windows Uygulama Denetimi bazi DLL'leri engelleyebilir)
    import importlib
    bad = []
    for mod in ("regex", "safetensors", "tokenizers", "torch", "transformers"):
        try:
            m = importlib.import_module(mod)
            print(f"  {mod:13s} OK  {getattr(m, '__version__', '')}")
        except Exception as e:  # noqa: BLE001
            print(f"  {mod:13s} HATA: {type(e).__name__}: {e}")
            bad.append(mod)
    if bad:
        print("Yuklenemeyen paketler:", ", ".join(bad))
        return 1

    # 1) Kurulum ve etiket eslemesi kontrolu
    t0 = time.perf_counter()
    pipe = S._try_load_bert(model)
    if pipe is None:
        print("BERT yuklenemedi. Asil hata:")
        import traceback
        try:
            from transformers import pipeline
            pipeline("sentiment-analysis", model=model)
        except Exception:  # noqa: BLE001
            traceback.print_exc(file=sys.stdout)
        return 1
    print(f"Model yuklendi: {model} ({time.perf_counter() - t0:.1f} sn)")
    print("Etiketler:", getattr(pipe.model.config, "id2label", "?"))
    for txt in ("Şirket rekor kâr açıkladı, hisseler yükseldi.",
                "Şirket iflas başvurusunda bulundu, hisseler çöktü."):
        r = S._bert_sentiment(txt, model)
        print(f"  {r.label:8s} {r.confidence:.2f}  <- {txt}")

    # 2) RSS basliklari
    items, errors = fetch_all_feeds(settings)
    for e in errors:
        print("RSS hatasi:", e)
    items = items[: args.n]
    if not items:
        print("RSS'ten baslik gelmedi.")
        return 1

    rows = []
    t1 = time.perf_counter()
    for it in items:
        lex, hits = S._lexicon_core(it.text)
        bert = S._bert_sentiment(it.text, model)
        hyb = S.hybrid_for_text(it.text, bert)
        rows.append({
            "kaynak": it.source,
            "baslik": it.headline,
            "lexicon": f"{lex.label} ({lex.polarity:+.2f})",
            "lexicon_kelime": hits,
            "bert": f"{bert.label} ({bert.confidence:.2f})",
            "hibrit": f"{hyb.label} ({hyb.polarity:+.2f})",
            "hibrit_kural": hyb.backend.removeprefix("hybrid:"),
            "elle_etiket": "",
        })
    dt = time.perf_counter() - t1

    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)

    print(f"\n{len(rows)} baslik: {dt:.1f} sn (baslik basina {1000 * dt / len(rows):.0f} ms)")
    for r in rows:
        print(f"[{r['hibrit_kural']:13s}] lex={r['lexicon']:16s} bert={r['bert']:15s} "
              f"-> {r['hibrit']:16s} | {r['baslik'][:70]}")
    print(f"\nCSV: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
