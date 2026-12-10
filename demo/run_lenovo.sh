#!/usr/bin/env bash
# Демо на Lenovo (Linux + Docker) — запасной вариант к demo/run_mac.sh.
#
#   demo/run_lenovo.sh            поднять всё и открыть страницу; Ctrl+C — остановить
#   demo/run_lenovo.sh --no-base  без базовой модели («Было / Стало» не работает, остальное — да)
#   demo/run_lenovo.sh --stop     остановить контейнеры демо, если остались
#
# Наш сервис — контейнер, запущенный командой жюри (tools/run_jury.sh, без единой переменной):
# закрытая сеть, 4 ядра, 8 ГБ. Базовая модель для «Было / Стало» — второй контейнер из того же
# образа: модель /opt/models/base.gguf из базового образа организаторов и настройки их шаблона
# (чат с двумя примерами, без карточек и защиты). Образ жюри от этого не меняется: другие только
# переменные запуска второго контейнера.
set -euo pipefail
cd "$(dirname "$0")/.."

OURS_TAG="${DEMO_TAG:-ai-tutor:demo}"
BASE_TAG="${DEMO_BASE_TAG:-ai-tutor:demo-base}"
PORT="${DEMO_PORT:-8088}"

container() { echo "tutor-$(echo "$1" | tr -c 'a-zA-Z0-9\n' '-')"; }
stop_all() {
  tools/run_jury.sh --stop "$OURS_TAG"
  tools/run_jury.sh --stop "$BASE_TAG"
}

WITH_BASE=1
case "${1:-}" in
  --stop) stop_all; exit 0 ;;
  --no-base) WITH_BASE=0 ;;
  "") ;;
  *) echo "Неизвестный ключ: $1 (есть --no-base и --stop)" >&2; exit 2 ;;
esac

PY=.venv/bin/python
[ -x "$PY" ] || PY=python3
[ -f models/model.gguf ] || { echo "Нет models/model.gguf — положите модель из релиза (см. README)" >&2; exit 1; }

SERVE_PID=""
cleanup() {
  [ -n "$SERVE_PID" ] && kill "$SERVE_PID" 2>/dev/null || true
  stop_all
}
trap cleanup EXIT

echo "Наш сервис: запуск командой жюри…" >&2
TUTOR_URL="$(tools/run_jury.sh "$OURS_TAG")"
TUTOR_CONTAINER="$(container "$OURS_TAG")"
export TUTOR_URL TUTOR_CONTAINER

if [ "$WITH_BASE" = 1 ]; then
  echo "Базовая модель без обучения: запуск второго контейнера…" >&2
  BASE_URL="$(tools/run_jury.sh "$BASE_TAG" \
    -e MODEL_PATH=/opt/models/base.gguf -e PROMPT_MODE=chat -e GUARD=0 -e CARDS=0 \
    -e ANSWER_FORMAT=json -e MAX_NEW_TOKENS=256 -e LLAMA_CTX=4096)"
  BASE_CONTAINER="$(container "$BASE_TAG")"
  BASE_BYTES="$(docker exec "$BASE_CONTAINER" stat -c %s /opt/models/base.gguf 2>/dev/null || echo 0)"
  BASE_MODEL_MB=$(( BASE_BYTES / 1048576 ))
  export BASE_URL BASE_CONTAINER BASE_MODEL_MB
fi

export DEMO_PORT="$PORT"
"$PY" demo/serve.py &
SERVE_PID=$!

PAGE="http://127.0.0.1:$PORT"
for _ in $(seq 1 40); do
  curl -sf -m 2 "$PAGE/api/status" >/dev/null 2>&1 && break
  kill -0 "$SERVE_PID" 2>/dev/null || { echo "Сервер демо не запустился" >&2; exit 1; }
  sleep 0.25
done
echo "Демо: $PAGE   (Ctrl+C — остановить)" >&2
if [ "${DEMO_NO_BROWSER:-0}" != 1 ] && command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$PAGE" >/dev/null 2>&1 || true
fi
wait "$SERVE_PID"
