#!/usr/bin/env bash
# Запускает llama-server с моделью и HTTP-сервис репетитора на порту 8000.
#
# Флаги llama-server задаются переменными окружения — для замеров скорости без пересборки:
#   LLAMA_THREADS (4), LLAMA_CTX (2048), LLAMA_PARALLEL (1), LLAMA_CACHE_RAM (0),
#   LLAMA_CTX_CHECKPOINTS (0), LLAMA_EXTRA_ARGS (пусто),
#   напр. LLAMA_EXTRA_ARGS="-fa on -ub 256 --spec-type draft-mtp --spec-draft-n-max 2".
set -euo pipefail

if [ ! -f "${MODEL_PATH}" ]; then
  if [ -n "${BASE_MODEL_PATH:-}" ] && [ -f "${BASE_MODEL_PATH}" ]; then
    echo "Нет ${MODEL_PATH} — запускаю базовую модель без дообучения (${BASE_MODEL_PATH})" >&2
    MODEL_PATH="${BASE_MODEL_PATH}"
  else
    echo "Нет модели ${MODEL_PATH}: положите GGUF-файл в models/model.gguf (см. README)" >&2
    exit 1
  fi
fi

LLAMA_BIN="${LLAMA_BIN:-/app/llama-server}"
command -v "${LLAMA_BIN}" >/dev/null 2>&1 || LLAMA_BIN="$(command -v llama-server)"

# --cache-ram 0: кэш состояний прошлых промптов (по умолчанию до 8192 МБ) при разных промптах
# растёт с каждым запросом и упирается в лимит памяти контейнера — llama-server убивает OOM.
# Цикл перезапуска — страховка: если сервер всё же упадёт, он поднимется за пару секунд,
# а сервис на это время отвечает безопасным шаблоном.
# shellcheck disable=SC2086  # LLAMA_EXTRA_ARGS намеренно делится на слова
(
  while true; do
    "${LLAMA_BIN}" -m "${MODEL_PATH}" --host 127.0.0.1 --port 8081 \
      -t "${LLAMA_THREADS:-4}" -c "${LLAMA_CTX:-2048}" -np "${LLAMA_PARALLEL:-1}" \
      --cache-ram "${LLAMA_CACHE_RAM:-0}" --ctx-checkpoints "${LLAMA_CTX_CHECKPOINTS:-0}" \
      --log-disable ${LLAMA_EXTRA_ARGS:-} || true
    echo "llama-server завершился, перезапуск" >&2
    sleep 0.3
  done
) &

# ждём, пока модель загрузится (лимит по ТЗ — 60 секунд)
for _ in $(seq 1 120); do
  curl -sf http://127.0.0.1:8081/health >/dev/null && break
  sleep 0.5
done

exec python3 -m uvicorn app.server:app --host 0.0.0.0 --port 8000
