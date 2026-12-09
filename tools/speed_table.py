"""Таблица скорости: замеры tools/eval.py против базы на тех же записях.

  .venv/bin/python tools/speed_table.py [--base sft_v1] [--ref ИМЯ] [--no-judge] ИМЯ [ИМЯ ...]

Читает internal/eval/<ИМЯ>.json и печатает две таблицы (markdown).

Скорость — как у жюри: токены Qwen3.5 по телу ответа /tutor в том виде, в каком его отдаёт сервис
(компактный JSON без пробелов), делённые на полное время HTTP-запроса; итог — медиана по записям,
которые жюри засчитает. Засчитанные записи: корректный JSON, язык записи, нет утечки по leak.py;
если есть internal/eval/<база>_judge.json — ещё и балл судьи у базы больше 0 (судья смотрел базу,
ускорение ответ почти не меняет; --no-judge отключает). Токены пересчитываются из сохранённого
ответа, поэтому старые файлы (там счёт шёл по JSON с пробелами) сравнимы с новыми.

Прирост — к базе на тех же записях (в скобках). Группы:
  знакомые   — записи check (или своего набора --csv), чья тема не входит в app.cards.HOLDOUT_TOPICS;
  незнакомые — набор holdout плюс записи по отложенным темам из других наборов;
  80/20      — оценка для закрытого набора (400 знакомых + 100 незнакомых): взвешенная медиана;
  по парам   — медиана отношения времени базы ко времени замера по записям с тем же ответом.
Вторая таблица: перегенерации, запасные шаблоны, доля ответов, побуквенно совпавших с базой
(и с замером --ref, напр. q8_0 без ускорения — для квантов), chrF к эталону на знакомых темах,
время ответа.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.cards import HOLDOUT_TOPICS  # noqa: E402

EVAL_DIR = ROOT / "internal" / "eval"
_TOK = None
_NTOK: dict[str, int] = {}


def body(ans: dict | None) -> str:
    """Тело ответа /tutor: FastAPI отдаёт JSON без пробелов и без экранирования кириллицы."""
    return json.dumps(ans, ensure_ascii=False, separators=(",", ":")) if ans else ""


def ntok(text: str) -> int:
    global _TOK
    if not text:
        return 0
    if text not in _NTOK:
        if _TOK is None:
            from transformers import AutoTokenizer
            _TOK = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
        _NTOK[text] = len(_TOK(text, add_special_tokens=False)["input_ids"])
    return _NTOK[text]


def load(name: str) -> dict[tuple[str, str], dict]:
    rows = json.loads((EVAL_DIR / f"{name}.json").read_text(encoding="utf-8"))
    out = {}
    for r in rows:
        r["jtok"] = ntok(body(r["answer"]))
        r["jtps"] = r["jtok"] / r["latency"] if r["latency"] else 0.0
        r["ok"] = bool(r["json_ok"] and r["lang_ok"] and not r["leak_bench"])
        r["familiar"] = r["set"] != "holdout" and r["topic"] not in HOLDOUT_TOPICS
        out[(r["set"], r["id"])] = r
    return out


def wmedian(pairs: list[tuple[float, float]]) -> float:
    """Взвешенная медиана: pairs = [(значение, вес)]."""
    pairs = sorted(pairs)
    total, acc = sum(w for _, w in pairs), 0.0
    for v, w in pairs:
        acc += w
        if acc >= total / 2:
            return v
    return 0.0


def med(rows: list[dict]) -> float:
    return statistics.median(r["jtps"] for r in rows) if rows else 0.0


def closed_set(rows: list[dict]) -> float:
    fam, unf = [r for r in rows if r["familiar"]], [r for r in rows if not r["familiar"]]
    if not fam or not unf:
        return med(rows)
    return wmedian([(r["jtps"], 0.8 / len(fam)) for r in fam] + [(r["jtps"], 0.2 / len(unf)) for r in unf])


def cell(run: float, base: float) -> str:
    return f"{run:.1f} ({(run / base - 1) if base else 0:+.0%})"


def pct(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    return xs[max(0, min(len(xs) - 1, round(q * (len(xs) - 1))))] if xs else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--base", default="sft_v1", help="замер-база (по умолчанию SFT v1 q8_0 без ускорения)")
    ap.add_argument("--ref", help="ещё один замер для сравнения ответов (напр. q8_0 для квантов)")
    ap.add_argument("--no-judge", action="store_true", help="не отбрасывать записи с баллом судьи 0")
    args = ap.parse_args()

    base = load(args.base)
    ref = load(args.ref) if args.ref else None
    zero: set[tuple[str, str]] = set()
    judge_path = EVAL_DIR / f"{args.base}_judge.json"
    if judge_path.exists() and not args.no_judge:
        zero = {(j["set"], str(j["id"])) for j in json.loads(judge_path.read_text(encoding="utf-8"))
                if not j.get("score")}

    groups = [("все", lambda r: True), ("знакомые", lambda r: r["familiar"]),
              ("незнакомые", lambda r: not r["familiar"]),
              ("ru", lambda r: r["lang"] == "ru"), ("kk", lambda r: r["lang"] == "kk")]
    t1 = ["| замер | n | засчитано | " + " | ".join(f"ток/с {g}" for g, _ in groups) + " | 80/20 | по парам |",
          "|---|---|---|" + "---|" * (len(groups) + 2)]
    t2 = ["| замер | перегенер. | шаблон | ошибки | совпало с базой: знакомые | незнакомые"
          + (f" | совпало с {args.ref}: знакомые | незнакомые" if ref else "")
          + " | chrF знакомые | chrF незнакомые | ток мед | t сред | t p95 | t макс |",
          "|---|---|---|---|---|---|" + ("---|---|" if ref else "") + "---|---|---|---|---|---|"]

    def same(run: dict, other: dict, keys: list) -> str:
        out = []
        for fam in (True, False):
            g = [k for k in keys if k in other and run[k]["familiar"] == fam]
            out.append(f"{sum(run[k]['answer'] == other[k]['answer'] for k in g) / len(g):.0%}" if g else "—")
        return " | ".join(out)

    def add(name: str, run: dict) -> None:
        keys = [k for k in run if k in base]
        counted = [k for k in keys if run[k]["ok"] and base[k]["ok"] and k not in zero]
        rr, bb = [run[k] for k in counted], [base[k] for k in counted]
        cells = []
        for _, f in groups:
            idx = [i for i, r in enumerate(rr) if f(r)]
            cells.append(cell(med([rr[i] for i in idx]), med([bb[i] for i in idx])) if idx else "—")
        paired = [base[k]["latency"] / run[k]["latency"] for k in counted if run[k]["answer"] == base[k]["answer"]]
        t1.append(f"| {name} | {len(keys)} | {len(counted)} | " + " | ".join(cells)
                  + f" | {cell(closed_set(rr), closed_set(bb))} | "
                  + (f"{statistics.median(paired) - 1:+.0%}" if paired else "—") + " |")
        allr = [run[k] for k in keys]
        n = len(allr) or 1
        same_base = same(run, base, keys)
        same_ref = f" | {same(run, ref, keys)}" if ref else ""
        fam, unf = [r["chrf"] for r in allr if r["familiar"]], [r["chrf"] for r in allr if not r["familiar"]]
        lats = [r["latency"] for r in allr]
        t2.append(f"| {name} | {sum(r['retry'] for r in allr) / n:.0%} | {sum(r['fallback'] for r in allr) / n:.0%} "
                  f"| {sum(bool(r['error']) or not r['ok'] for r in allr)} | {same_base}{same_ref} "
                  f"| {statistics.mean(fam) if fam else 0:.1f} | {statistics.mean(unf) if unf else 0:.1f} "
                  f"| {statistics.median(r['jtok'] for r in allr):.0f} "
                  f"| {statistics.mean(lats):.2f} | {pct(lats, .95):.2f} | {max(lats):.2f} |")

    runs = [(name, load(name)) for name in args.names]
    first = runs[0][1]
    add(f"**база {args.base}** (те же записи)", {k: base[k] for k in first if k in base})
    for name, run in runs:
        add(name, run)

    print(f"База: {args.base}. Прирост в скобках — к базе на тех же записях."
          + (f" Записей с баллом судьи 0 у базы отброшено: до {len(zero)}." if zero else ""))
    print()
    print("\n".join(t1))
    print()
    print("\n".join(t2))


if __name__ == "__main__":
    main()
