"""N-gram кэши для спекулятивного декодирования llama-server (--spec-type ngram-cache).

  .venv/bin/python tools/ngram_cache.py static  [data/ngram/ngram-static.bin]    # для -lcs
  .venv/bin/python tools/ngram_cache.py dynamic [data/ngram/ngram-dynamic.bin]   # для -lcd

Сервер (llama.cpp b13075, common/ngram-cache.cpp) предлагает следующий токен по частотам n-грамм,
а модель проверяет предложенное одним пакетом: при температуре 0 ответ тот же, что без ускорения.
Источников частот три, сервер спрашивает их по очереди:
  1) кэш контекста — сам копит 1–4-граммы из промптов и ответов текущего запуска, файл не нужен;
  2) динамический кэш (-lcd) — те же 1–4-граммы, загруженные из файла: «прогретый» старт;
  3) статический кэш (-lcs) — только биграммы (LLAMA_NGRAM_STATIC = 2).
Оба файла считаются по эталонным ответам открытого train.csv: какой токен следует за n-граммой.
Это не вторая модель и не ответы на задачи: частоты токенов в формулировках эталонов.
Формат записи (common_ngram_cache_save):
  [4 × int32 токены n-граммы, пустые = -1][int32 число вариантов][(int32 токен, int32 счётчик) × N].
HOLDOUT=1 — без 5 отложенных тем (для честного замера на них).
EXCLUDE_CSV=файл.csv — без записей этого файла (по id): замер скорости на записях train без подсказки.

В образ идут файлы по всем эталонам train (data/ngram/), включаются переменной SPEC_NGRAM=1
(docker/entrypoint.sh). Файлы воспроизводимы: порядок записей не зависит от запуска.
"""

from __future__ import annotations

import csv
import os
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.cards import HOLDOUT_TOPICS  # noqa: E402
from app.prompting import prompt_text, target_text  # noqa: E402

NGRAM_STATIC = 2  # LLAMA_NGRAM_STATIC
NGRAM_MAX = 4     # LLAMA_NGRAM_MAX
NULL = -1         # LLAMA_TOKEN_NULL


def main() -> None:
    from transformers import AutoTokenizer

    kind = sys.argv[1] if len(sys.argv) > 1 else "static"
    if kind not in ("static", "dynamic"):
        sys.exit("первый аргумент: static или dynamic")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data" / "ngram" / f"ngram-{kind}.bin"
    out.parent.mkdir(parents=True, exist_ok=True)
    holdout = os.getenv("HOLDOUT", "0") == "1"
    exclude: set[str] = set()
    if os.getenv("EXCLUDE_CSV"):
        with open(os.environ["EXCLUDE_CSV"], encoding="utf-8") as f:
            exclude = {r["id"] for r in csv.DictReader(f)}
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
    with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f)
                if not (holdout and r["topic"] in HOLDOUT_TOPICS) and r["id"] not in exclude]

    sizes = (NGRAM_STATIC,) if kind == "static" else tuple(range(1, NGRAM_MAX + 1))
    cache: dict[tuple[int, ...], Counter] = defaultdict(Counter)
    for r in rows:
        # как в обучении: промпт и цель токенизируются отдельно; хвост промпта нужен, чтобы
        # n-граммы на первых токенах ответа совпадали с тем, что сервер видит при генерации
        tail = tok(prompt_text(r, False), add_special_tokens=False)["input_ids"][-NGRAM_MAX:]
        ids = tail + tok(target_text(r), add_special_tokens=False)["input_ids"]
        for i in range(len(tail), len(ids)):
            for n in sizes:
                cache[tuple(ids[i - n:i])][ids[i]] += 1

    with out.open("wb") as f:
        for gram, counts in cache.items():
            f.write(struct.pack("<4i", *gram, *([NULL] * (NGRAM_MAX - len(gram)))))
            f.write(struct.pack("<i", len(counts)))
            for token, n in counts.items():
                f.write(struct.pack("<ii", token, n))
    single = sum(1 for c in cache.values() if len(c) == 1)
    print(f"{kind}: записей {len(rows)}, n-грамм {len(cache)} (однозначных {single / len(cache):.0%}), "
          f"файл {out} {out.stat().st_size / 1024:.0f} КБ")


if __name__ == "__main__":
    main()
