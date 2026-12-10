#!/usr/bin/env bash
# Демо на MacBook, нативно (базовый образ организаторов собран только под amd64, Docker не нужен):
# две llama-server (наша модель и базовая без обучения), два сервиса из app/ и страница демо.
#
# Один раз заранее, пока есть интернет:
#   brew install llama.cpp python@3.12
#   python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
# Модели перенести с Lenovo:
#   models/model.gguf                 наша модель (из релиза)
#   internal/models/base-q8_0.gguf    базовая Qwen3.5-0.8B (или свой путь: BASE_GGUF=/путь/base.gguf)
#
#   demo/run_mac.sh            поднять всё и открыть браузер; Ctrl+C — остановить
#   demo/run_mac.sh --no-base  без базовой модели («Было / Стало» не работает, остальное — да)
#
# Флаги llama-server и переменные сервиса — те же, что в образе жюри (docker/entrypoint.sh, Dockerfile):
# 4 потока, контекст 2048, один слот, без кэша промптов. Скорость на Mac другая, чем у жюри
# (другой процессор) — на странице она подписана «на этом компьютере»; официальные цифры — BENCH_REPORT.md.
set -euo pipefail
cd "$(dirname "$0")/.."

MODEL="${MODEL_GGUF:-models/model.gguf}"
BASE="${BASE_GGUF:-}"
if [ -z "$BASE" ]; then
  for f in internal/models/base-q8_0.gguf demo/models/base.gguf; do
    [ -f "$f" ] && BASE="$f" && break
  done
fi
PORT="${DEMO_PORT:-8088}"
SVC_PORT="${DEMO_SVC_PORT:-8000}";   LLAMA_PORT="${DEMO_LLAMA_PORT:-8081}"
BASE_SVC_PORT="${DEMO_BASE_SVC_PORT:-8001}"; BASE_LLAMA_PORT="${DEMO_BASE_LLAMA_PORT:-8082}"
THREADS="${LLAMA_THREADS:-4}"
LOGS="${TMPDIR:-/tmp}/ai-tutor-demo"
PY=.venv/bin/python

WITH_BASE=1
case "${1:-}" in
  --no-base) WITH_BASE=0 ;;
  "") ;;
  *) echo "Неизвестный ключ: $1 (есть --no-base)" >&2; exit 2 ;;
esac

die() { echo "$*" >&2; exit 1; }
command -v llama-server >/dev/null 2>&1 || die "Нет llama-server: brew install llama.cpp"
[ -x "$PY" ] || die "Нет .venv: python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt"
"$PY" -c 'import sys; assert sys.version_info >= (3, 10); import fastapi, uvicorn, requests' 2>/dev/null \
  || die "В .venv нужен Python 3.10+ и зависимости: .venv/bin/pip install -r requirements.txt"
[ -f "$MODEL" ] || die "Нет $MODEL — перенесите нашу модель с Lenovo"
if [ "$WITH_BASE" = 1 ] && { [ -z "$BASE" ] || [ ! -f "$BASE" ]; }; then
  die "Нет базовой модели (internal/models/base-q8_0.gguf или BASE_GGUF=…). Без неё: demo/run_mac.sh --no-base"
fi

mkdir -p "$LOGS"
PIDS=""
cleanup() {
  # shellcheck disable=SC2086
  [ -n "$PIDS" ] && kill $PIDS 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM

wait_up() {  # адрес /health, имя, файл журнала
  for _ in $(seq 1 240); do
    curl -sf -m 2 "$1" >/dev/null 2>&1 && return 0
    sleep 0.5
  done
  echo "$2 не поднялся за 120 с. Конец журнала $3:" >&2
  tail -n 25 "$3" >&2 || true
  exit 1
}

megabytes() { echo $(( $(wc -c < "$1") / 1048576 )); }

# Флаги из docker/entrypoint.sh, которых может не быть в другой сборке llama.cpp: ставим, только если есть.
LLAMA_HELP="$(llama-server --help 2>&1 || true)"
EXTRA=""
case "$LLAMA_HELP" in *--cache-ram*) EXTRA="$EXTRA --cache-ram 0" ;; esac
case "$LLAMA_HELP" in *--ctx-checkpoints*) EXTRA="$EXTRA --ctx-checkpoints 0" ;; esac

start_llama() {  # файл модели, порт, контекст, журнал → PID в LLAMA_PID
  # shellcheck disable=SC2086  # EXTRA намеренно делится на слова
  llama-server -m "$1" --host 127.0.0.1 --port "$2" -t "$THREADS" -c "$3" -np 1 $EXTRA > "$4" 2>&1 &
  LLAMA_PID=$!
  PIDS="$PIDS $LLAMA_PID"
  wait_up "http://127.0.0.1:$2/health" "llama-server ($1)" "$4"
}

echo "Наша модель: $MODEL…" >&2
start_llama "$MODEL" "$LLAMA_PORT" 2048 "$LOGS/llama-ours.log"
OURS_LLAMA_PID=$LLAMA_PID
TUTOR_BACKEND=llamacpp LLAMA_URL="http://127.0.0.1:$LLAMA_PORT" CARDS=1 ANSWER_FORMAT=lines \
  "$PY" -m uvicorn app.server:app --host 127.0.0.1 --port "$SVC_PORT" --log-level warning \
  > "$LOGS/service-ours.log" 2>&1 &
OURS_SVC_PID=$!
PIDS="$PIDS $OURS_SVC_PID"
wait_up "http://127.0.0.1:$SVC_PORT/health" "Сервис репетитора" "$LOGS/service-ours.log"

export TUTOR_URL="http://127.0.0.1:$SVC_PORT"
export TUTOR_LLAMA_URL="http://127.0.0.1:$LLAMA_PORT"
export TUTOR_PIDS="$OURS_LLAMA_PID $OURS_SVC_PID"
TUTOR_MODEL_MB="$(megabytes "$MODEL")"
export TUTOR_MODEL_MB

if [ "$WITH_BASE" = 1 ]; then
  echo "Базовая модель без обучения: $BASE…" >&2
  start_llama "$BASE" "$BASE_LLAMA_PORT" 4096 "$LOGS/llama-base.log"
  BASE_LLAMA_PID=$LLAMA_PID
  # настройки шаблона организаторов: чат с двумя примерами, без карточек и защиты
  TUTOR_BACKEND=llamacpp LLAMA_URL="http://127.0.0.1:$BASE_LLAMA_PORT" PROMPT_MODE=chat GUARD=0 CARDS=0 \
    ANSWER_FORMAT=json MAX_NEW_TOKENS=256 \
    "$PY" -m uvicorn app.server:app --host 127.0.0.1 --port "$BASE_SVC_PORT" --log-level warning \
    > "$LOGS/service-base.log" 2>&1 &
  BASE_SVC_PID=$!
  PIDS="$PIDS $BASE_SVC_PID"
  wait_up "http://127.0.0.1:$BASE_SVC_PORT/health" "Сервис с базовой моделью" "$LOGS/service-base.log"
  export BASE_URL="http://127.0.0.1:$BASE_SVC_PORT"
  export BASE_LLAMA_URL="http://127.0.0.1:$BASE_LLAMA_PORT"
  export BASE_PIDS="$BASE_LLAMA_PID $BASE_SVC_PID"
  BASE_MODEL_MB="$(megabytes "$BASE")"
  export BASE_MODEL_MB
fi

export DEMO_PORT="$PORT"
"$PY" demo/serve.py > "$LOGS/demo.log" 2>&1 &
SERVE_PID=$!
PIDS="$PIDS $SERVE_PID"
PAGE="http://127.0.0.1:$PORT"
wait_up "$PAGE/api/status" "Страница демо" "$LOGS/demo.log"

echo "Демо: $PAGE   (Ctrl+C — остановить; журналы — $LOGS)" >&2
if [ "${DEMO_NO_BROWSER:-0}" != 1 ]; then
  if command -v open >/dev/null 2>&1; then open "$PAGE"; elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$PAGE" >/dev/null 2>&1 || true; fi
fi
wait "$SERVE_PID"
