#!/usr/bin/env bash
# Запускает llama-server с моделью и HTTP-сервис репетитора на порту 8000.
#
# Флаги llama-server задаются переменными окружения — для замеров скорости без пересборки:
#   LLAMA_THREADS (4), LLAMA_CTX (2048), LLAMA_PARALLEL (1), LLAMA_CACHE_RAM (0),
#   LLAMA_CTX_CHECKPOINTS (0), LLAMA_EXTRA_ARGS (пусто),
#   напр. LLAMA_EXTRA_ARGS="-fa on -ub 256 --spec-type draft-mtp --spec-draft-n-max 2";
#   LLAMA_LOG (0) — 1: журнал llama-server в stderr (время промпта и генерации, приём черновиков);
#   SPEC_NGRAM (0) — 1: ускорение черновиками из n-gram кэша (data/ngram, см. ниже).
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
LOG_ARGS="--log-disable"
[ "${LLAMA_LOG:-0}" = "1" ] && LOG_ARGS=""

# SPEC_NGRAM=1 — черновики из n-gram кэша (спекулятивное декодирование без второй модели):
# сервер угадывает продолжение по эталонным объяснениям из train (data/ngram, собирает
# tools/ngram_cache.py) и по своим прошлым ответам, модель проверяет до 8 токенов за один проход.
# Текст ответа от этого не меняется на знакомых темах; на незнакомых отличается у ~8 % записей
# в поздних токенах (пакетная проверка считает чуть иначе, чем по одному токену).
#  * draft-mtp в списке нужен не ради своих черновиков (--spec-draft-p-min 1.0 их почти выключает):
#    с ним сервер откатывает отвергнутый черновик дёшево. Без него у Qwen3.5 (рекуррентные слои)
#    каждый промах — восстановление контрольной точки и пересчёт токенов, и выходит медленнее базы.
#  * -lcd: сервер перезаписывает этот файл при выходе, а корень контейнера только для чтения —
#    поэтому рабочая копия лежит в /tmp и при каждом перезапуске берётся заново из образа.
NGRAM_DIR="${NGRAM_DIR:-/srv/tutor/data/ngram}"
SPEC_ARGS=""
if [ "${SPEC_NGRAM:-0}" = "1" ]; then
  if [ -f "${NGRAM_DIR}/ngram-dynamic.bin" ] && [ -f "${NGRAM_DIR}/ngram-static.bin" ]; then
    SPEC_ARGS="--spec-type ngram-cache,draft-mtp --spec-draft-n-max 8 --spec-draft-p-min 1.0"
    SPEC_ARGS="${SPEC_ARGS} -lcs ${NGRAM_DIR}/ngram-static.bin -lcd /tmp/ngram-dynamic.bin"
  else
    echo "SPEC_NGRAM=1, но нет файлов ${NGRAM_DIR}/ngram-*.bin — запускаю без ускорения" >&2
  fi
fi

# shellcheck disable=SC2086  # LLAMA_EXTRA_ARGS и SPEC_ARGS намеренно делятся на слова
(
  while true; do
    if [ -n "${SPEC_ARGS}" ] && ! cp "${NGRAM_DIR}/ngram-dynamic.bin" /tmp/ngram-dynamic.bin; then
      echo "не удалось скопировать n-gram кэш в /tmp — запускаю без ускорения" >&2
      SPEC_ARGS=""
    fi
    started=${SECONDS}
    "${LLAMA_BIN}" -m "${MODEL_PATH}" --host 127.0.0.1 --port 8081 \
      -t "${LLAMA_THREADS:-4}" -c "${LLAMA_CTX:-2048}" -np "${LLAMA_PARALLEL:-1}" \
      --cache-ram "${LLAMA_CACHE_RAM:-0}" --ctx-checkpoints "${LLAMA_CTX_CHECKPOINTS:-0}" \
      ${LOG_ARGS} ${SPEC_ARGS} ${LLAMA_EXTRA_ARGS:-} || true
    # страховка: если сервер с ускорением не прожил и 20 секунд (например, в модели нет головы MTP),
    # дальше запускаем без ускорения — лучше медленнее, чем ответы шаблоном
    if [ -n "${SPEC_ARGS}" ] && [ $((SECONDS - started)) -lt 20 ]; then
      echo "llama-server с SPEC_NGRAM=1 не прожил 20 секунд — дальше без ускорения" >&2
      SPEC_ARGS=""
    fi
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
