#!/usr/bin/env bash
# MARS — BERT duygu modelini kur (macOS / Linux).
#   ./bert_kur.sh          → torch + transformers kurar, modeli indirir, doğrular
#   ./bert_kur.sh --test   → yalnızca mevcut kurulumu sınar (indirme yapmaz)
#
# Kurulumdan sonra .env içinde MARS_SENTIMENT_BACKEND=hybrid (ya da auto) olmalı.
# BERT yoksa sistem lexicon ile çalışmaya devam eder (davranış bozulmaz).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

export PYTHONPATH="$ROOT/src"
PY=".venv/bin/python"
MODEL="${MARS_SENTIMENT_MODEL:-ff112/FinTurkBERT}"

# iCloud'dan tahliye edilmiş dosyalar okumayı ~2.5 sn geciktirir (bkz. start.sh).
if [ -d src ]; then
  find src -type f -exec stat -f "%Sf %N" {} \; 2>/dev/null \
    | grep dataless | cut -d' ' -f2- | tr '\n' '\0' \
    | xargs -0 -P 32 -n 1 cat > /dev/null 2>&1 || true
fi

[ -x "$PY" ] || { echo "[bert] .venv yok. Önce ./start.sh çalıştırın."; exit 1; }

if [ "${1:-}" != "--test" ]; then
  echo "[bert] torch + transformers kuruluyor..."
  if command -v uv >/dev/null; then
    uv pip install --python "$PY" torch transformers "regex<2026.12"
  else
    "$PY" -m ensurepip --upgrade >/dev/null 2>&1 || true
    "$PY" -m pip install -q torch transformers "regex<2026.12"
  fi
fi

echo "[bert] model: $MODEL (ilk çalıştırmada ~440 MB iner)"
"$PY" - "$MODEL" <<'PY'
import sys, time, warnings
warnings.filterwarnings("ignore")

model = sys.argv[1]
from mars.news.sentiment import analyze_sentiment  # noqa: PLC0415

# Isınma: modeli bir kez yükle (ilk çağrı ~4 sn, sonrası ~10 ms/başlık).
t0 = time.time()
r = analyze_sentiment("Şirket rekor kâr açıkladı, temettü dağıtacak",
                      backend="hybrid", model_name=model)
print(f"[bert] ilk çağrı {time.time() - t0:.1f}s -> {r.label} ({r.backend})")

if r.backend.startswith("lexicon"):
    print("[bert] HATA: model yüklenemedi, lexicon'a düşüldü.")
    sys.exit(1)

# Kısa doğrulama: yön doğru mu? (finans başlıklarında en sık hata 'rekor kâr' -> olumsuz)
cases = [
    ("Şirket rekor kâr açıkladı, temettü dağıtacak", "pozitif"),
    ("Şirket konkordato ilan etti, hisse sert düştü", "negatif"),
    ("BIST 100 günü yatay kapattı", "notr"),
]
bad = 0
t1 = time.time()
for text, beklenen in cases:
    out = analyze_sentiment(text, backend="hybrid", model_name=model)
    ok = "OK " if out.label == beklenen else "?? "
    bad += out.label != beklenen
    print(f"[bert] {ok} {out.label:8s} {out.polarity:+.2f}  {out.backend:24s} | {text[:48]}")
print(f"[bert] {len(cases)} başlık {time.time() - t1:.2f}s "
      f"({(time.time() - t1) / len(cases) * 1000:.0f} ms/başlık)")
if bad:
    print(f"[bert] UYARI: {bad} başlıkta beklenen yön tutmadı (model kalibrasyonuna bakın).")
PY

echo "[bert] Bitti. .env içinde MARS_SENTIMENT_BACKEND=hybrid olmalı; API'yi yeniden başlatın."
