"""Статический n-gram кэш для спекулятивного декодирования llama-server (--spec-type ngram-cache -lcs).

  .venv/bin/python tools/ngram_cache.py [models/ngram-static.bin]

Считает по эталонным ответам открытого train.csv, какой токен следует за каждой парой токенов
(LLAMA_NGRAM_STATIC = 2 в llama.cpp b13075), и пишет файл в формате common_ngram_cache_save:
  [4 × int32 токены n-граммы, пустые = -1][int32 число вариантов][(int32 токен, int32 счётчик) × N].
Это не вторая модель и не данные с ответами: частоты токенов в формулировках эталонов.
HOLDOUT=1 — без 5 отложенных тем (для честного замера на них).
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
from app.prompting import target_text  # noqa: E402

NGRAM = 2  # LLAMA_NGRAM_STATIC
NULL = -1  # LLAMA_TOKEN_NULL


def main() -> None:
    from transformers import AutoTokenizer

    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "models" / "ngram-static.bin"
    holdout = os.getenv("HOLDOUT", "0") == "1"
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
    with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if not (holdout and r["topic"] in HOLDOUT_TOPICS)]

    cache: dict[tuple[int, ...], Counter] = defaultdict(Counter)
    for r in rows:
        ids = tok(target_text(r), add_special_tokens=False)["input_ids"]
        for i in range(NGRAM, len(ids)):
            cache[tuple(ids[i - NGRAM:i])][ids[i]] += 1

    with out.open("wb") as f:
        for gram, counts in cache.items():
            f.write(struct.pack("<4i", *gram, *([NULL] * (4 - NGRAM))))
            f.write(struct.pack("<i", len(counts)))
            for token, n in counts.items():
                f.write(struct.pack("<ii", token, n))
    single = sum(1 for c in cache.values() if len(c) == 1)
    print(f"записей {len(rows)}, биграмм {len(cache)} (однозначных {single / len(cache):.0%}), "
          f"файл {out} {out.stat().st_size / 1024:.0f} КБ")


if __name__ == "__main__":
    main()
