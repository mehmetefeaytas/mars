#!/usr/bin/env bash
# MARS — tek komutla çalıştırma.
#   ./start.sh          → arayüzü build eder (gerekirse) ve http://localhost:8010 açar
#   ./start.sh --dev    → Vite hot-reload (5173) + API (8010) birlikte
#   PORT=9000 ./start.sh → farklı port
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

PORT="${PORT:-8010}"
MODE="prod"
[ "${1:-}" = "--dev" ] && MODE="dev"

# 0) iCloud: tahliye edilmiş (dataless) dosyalar her okumada ~2.5 sn bekletir,
#    sklearn gibi paketler yüzlerce dosya okuduğu için açılış dakikalarca sürer.
#    Başlamadan önce yalnızca dataless dosyaları paralel okuyup yerelleştir.
localize_dataless() {
  local dir="$1"
  [ -d "$dir" ] || return 0
  local missing
  missing=$(find "$dir" -type f -exec stat -f "%Sf %N" {} \; 2>/dev/null | grep dataless | cut -d' ' -f2- || true)
  [ -z "$missing" ] && return 0
  local count
  count=$(printf '%s\n' "$missing" | wc -l | tr -d ' ')
  echo "[mars] $dir: $count dosya iCloud'dan yerelleştiriliyor (tek seferlik)..."
  printf '%s\n' "$missing" | tr '\n' '\0' | xargs -0 -P 32 -n 1 cat > /dev/null 2>&1 || true
}
for d in src data frontend/dist frontend/src .venv; do localize_dataless "$d"; done

# 1) Sanal ortam
if [ ! -x ".venv/bin/python" ]; then
  echo "[mars] .venv bulunamadı, oluşturuluyor..."
  python3 -m venv .venv
  .venv/bin/python -m pip install -q --upgrade pip
  .venv/bin/python -m pip install -q -r requirements.txt
fi

# 2) .env
[ -f ".env" ] || cp .env.example .env

# 3) Portu boşalt
if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "[mars] $PORT portu dolu, eski süreç kapatılıyor..."
  lsof -nP -iTCP:"$PORT" -sTCP:LISTEN -t | xargs kill -9 2>/dev/null || true
  sleep 1
fi

export PYTHONPATH="$ROOT/src"

# 4) Dev modu
if [ "$MODE" = "dev" ]; then
  if [ ! -d "frontend/node_modules" ]; then
    (cd frontend && npm install)
  fi
  .venv/bin/uvicorn mars.api:app --host 127.0.0.1 --port "$PORT" --reload &
  API_PID=$!
  trap 'kill $API_PID 2>/dev/null || true' EXIT
  echo "[mars] API → http://localhost:$PORT  |  Arayüz → http://localhost:5173"
  (cd frontend && npm run dev)
  exit 0
fi

# 5) Üretim modu: SPA build gerekliyse yap
if [ ! -f "frontend/dist/index.html" ] || [ -n "$(find frontend/src -newer frontend/dist/index.html -type f 2>/dev/null | head -1)" ]; then
  echo "[mars] Arayüz build ediliyor..."
  (cd frontend && { [ -d node_modules ] || npm install; } && npm run build)
fi

# 6) Sunucu
echo "[mars] Başlatılıyor → http://localhost:$PORT  (ilk açılışta 10-30 sn sürebilir)"
( sleep 4; command -v open >/dev/null && open "http://localhost:$PORT" ) &
.venv/bin/uvicorn mars.api:app --host 127.0.0.1 --port "$PORT" --log-level info &
SERVER_PID=$!
trap 'kill $SERVER_PID 2>/dev/null || true' EXIT INT TERM

# 7) Isinma: sepet taramasini arka planda bir kez hesapla; demo aninda hazir olsun.
#    (52 hissenin ilk hesabi ~1 dk sürer, sonrasi bellek onbelleginden ~anlık.)
if [ "${WARM:-1}" != "0" ]; then
  (
    for _ in $(seq 1 60); do
      curl -sf -m 2 "http://127.0.0.1:$PORT/api/health" >/dev/null && break
      sleep 1
    done
    echo "[mars] Sepet taraması arka planda ısıtılıyor..."
    curl -s -m 600 -X POST "http://127.0.0.1:$PORT/api/screener" \
      -H 'content-type: application/json' -d '{}' >/dev/null 2>&1
    echo "[mars] Isınma tamam — arayüz hazır."
  ) &
fi

wait $SERVER_PID
