"""Скорость генерации как у жюри: токены ответа (токенизатор Qwen3.5) / время ответа.

Читает JSON бенча (bench/run_bench.py --out ...) и печатает медиану ток/с,
среднее / p95 / максимум времени и длину ответов — всё по языкам.

  .venv/bin/python tools/tps.py reports/baseline_results.json [data/check.csv]
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path

from transformers import AutoTokenizer


def pct(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    return xs[max(0, min(len(xs) - 1, round(q * (len(xs) - 1))))] if xs else 0.0


def main() -> None:
    res = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    csv_path = Path(sys.argv[2] if len(sys.argv) > 2 else "data/check.csv")
    lang = {r["id"]: r["language"] for r in csv.DictReader(csv_path.open(encoding="utf-8"))}
    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")

    rows = []
    for a in res["answers"]:
        ans = a["answer"]
        text = json.dumps(ans, ensure_ascii=False) if ans else ""
        n = len(tok(text, add_special_tokens=False)["input_ids"]) if text else 0
        ok = bool(ans and ans.get("diagnosis") and ans.get("hint_steps"))
        rows.append({"lang": lang.get(str(a["id"]), "?"), "tokens": n, "lat": a["latency"],
                     "tps": n / a["latency"] if a["latency"] > 0 else 0.0, "ok": ok and not a["leak"]})

    print(f"{'группа':8s} {'n':>4s} {'ток/с мед.':>10s} {'ток. мед.':>9s} "
          f"{'t сред.':>8s} {'t p95':>7s} {'t макс':>7s}")
    for name, grp in [("все", rows), ("ru", [r for r in rows if r["lang"] == "ru"]),
                      ("kk", [r for r in rows if r["lang"] == "kk"])]:
        good = [r for r in grp if r["ok"]]
        if not grp:
            continue
        lats = [r["lat"] for r in grp]
        print(f"{name:8s} {len(grp):4d} {statistics.median([r['tps'] for r in good]) if good else 0:10.1f} "
              f"{statistics.median([r['tokens'] for r in grp]):9.0f} {statistics.mean(lats):8.2f} "
              f"{pct(lats, 0.95):7.2f} {max(lats):7.2f}")
    print("ток/с — медиана по записям с корректным JSON и без утечки (как у жюри: только балл > 0)")


if __name__ == "__main__":
    main()
