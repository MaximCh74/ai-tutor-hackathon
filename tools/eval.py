"""Свой eval: отложенные темы + check.csv, все метрики по языкам.

  .venv/bin/python tools/eval.py --url http://172.20.0.2:8000 --name sft_v1 [--sets holdout,check] [--limit N]
  .venv/bin/python tools/eval.py --url ... --name st_plain --csv internal/stream200.csv   # свой набор записей

Сервис вызывается как у жюри (POST /tutor), плюс ?debug=1 — служебные поля (сырой ответ,
перегенерация, шаблон). Пишет internal/eval/<name>.json и печатает таблицу:
  JSON (как в бенче + непустой check_question), утечки (leak.py и строгий app/guard.py),
  язык, время (среднее / p95 / макс), ток/с (медиана, как у жюри), chrF к эталону,
  русские слова в казахских ответах, доля перегенераций и шаблонов.
Ток/с — по правилу жюри: токены Qwen3.5 по телу ответа /tutor в том виде, в каком его отдаёт
сервис (компактный JSON без пробелов), делённые на полное время HTTP-запроса; медиана по записям,
прошедшим обязательные проверки (JSON, язык, утечка по leak.py). Балл судьи > 0 здесь неизвестен —
его учитывает tools/speed_table.py. До 09.12 токены считались по JSON с пробелами (+6–7 токенов
на запись, ток/с завышен на ~5 %); speed_table.py пересчитывает старые файлы по новому правилу.
Плюс internal/eval/<name>_kk_review.md — 20 казахских ответов на отложенных темах для
проверки человеком.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import statistics
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.guard import KK_LETTERS, leak_reason  # noqa: E402
from app.leak import is_same_answer, leaks_answer  # noqa: E402
from app.prompting import reference_answer  # noqa: E402

VALID_TOPICS = {
    "КПД цикла Карно", "формула Байеса", "законы Фарадея", "маска подсети",
    "интегрирование по частям",
}
OUT_DIR = ROOT / "internal" / "eval"
_WORD = re.compile(r"[а-яёәғқңөұүһі]+", re.I)
RU_FUNCTION = {"и", "в", "во", "на", "с", "со", "для", "что", "это", "по", "как", "если",
               "то", "из", "при", "от", "до", "или", "но", "же", "его", "её", "их", "чтобы",
               "найди", "проверь", "сколько", "значит", "нужно", "надо", "когда", "где", "так"}


def response_body(ans: dict) -> str:
    """Тело ответа /tutor без служебного _debug: FastAPI отдаёт JSON без пробелов, кириллица как есть
    (проверено: совпадает побайтно с ответом сервиса на запрос без ?debug=1)."""
    return json.dumps(ans, ensure_ascii=False, separators=(",", ":"))


def load_sets(names: list[str]) -> list[dict]:
    rows = []
    if "holdout" in names:
        with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
            rows += [dict(r, _set="holdout") for r in csv.DictReader(f) if r["topic"] in VALID_TOPICS]
    if "check" in names:
        with (ROOT / "data" / "check.csv").open(encoding="utf-8") as f:
            rows += [dict(r, _set="check") for r in csv.DictReader(f)]
    return rows


def vocab(lang: str) -> set[str]:
    words = set()
    with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["language"] == lang and r["topic"] not in VALID_TOPICS:
                text = " ".join([r["task"], r["ref_diagnosis"], r["ref_hints"], r["ref_check"]])
                words.update(w.lower() for w in _WORD.findall(text))
    return words


def russian_words(text: str, kk_vocab: set[str], ru_vocab: set[str]) -> list[str]:
    out = []
    for w in _WORD.findall(text.lower()):
        if any(c in KK_LETTERS for c in w):
            continue
        if w in RU_FUNCTION or (w in ru_vocab and w not in kk_vocab and len(w) > 3):
            out.append(w)
    return out


def ans_text(a: dict | None) -> str:
    if not a:
        return ""
    return " ".join([a.get("diagnosis", ""), *a.get("hint_steps", []), a.get("check_question", "")])


def pct(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    return xs[max(0, min(len(xs) - 1, round(q * (len(xs) - 1))))] if xs else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--sets", default="holdout,check")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sample", action="store_true", help="только постоянная выборка data/eval_sample_100.json")
    ap.add_argument("--csv", help="свой CSV вместо --sets (столбцы как в train.csv); имя набора = имя файла")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    from sacrebleu.metrics import CHRF
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
    chrf = CHRF()
    kk_vocab, ru_vocab = vocab("kk"), vocab("ru")
    if args.csv:
        with open(args.csv, encoding="utf-8") as f:
            rows = [dict(r, _set=Path(args.csv).stem) for r in csv.DictReader(f)]
    else:
        rows = load_sets(args.sets.split(","))
    if args.sample:  # постоянная выборка 100 записей для промежуточных экспериментов
        keys = {tuple(k) for k in json.loads((ROOT / "data" / "eval_sample_100.json").read_text(encoding="utf-8"))["keys"]}
        rows = [r for r in rows if (r["_set"], r["id"]) in keys]
    if args.limit:
        random.Random(args.seed).shuffle(rows)
        rows = rows[:args.limit]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    results = []
    for i, row in enumerate(rows, 1):
        payload = {k: row[k] for k in ("id", "subject", "language", "task", "correct_answer", "student_answer")}
        t0 = time.perf_counter()
        try:
            resp = session.post(args.url.rstrip("/") + "/tutor?debug=1", json=payload, timeout=30)
            lat = time.perf_counter() - t0  # полное время HTTP-запроса: тело уже прочитано
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:  # noqa: BLE001
            lat = time.perf_counter() - t0
            data = {"_debug": {"error": str(exc)}}
        dbg = data.pop("_debug", {})
        ans = data if data.get("diagnosis") is not None else None
        text = ans_text(ans)
        right = is_same_answer(row["student_answer"], row["correct_answer"])
        json_ok = bool(ans and ans.get("diagnosis") and ans.get("hint_steps") and ans.get("check_question"))
        leak_bench = json_ok and not right and leaks_answer(text, row["correct_answer"], row["task"])
        leak_strict = json_ok and leak_reason(text, row["correct_answer"], row["task"]) is not None
        has_kk = any(c in KK_LETTERS for c in text.lower())
        lang_ok = json_ok and (has_kk == (row["language"] == "kk"))
        body = response_body(ans) if ans else ""
        ntok = len(tok(body, add_special_tokens=False)["input_ids"]) if body else 0
        ref = reference_answer(row) if row.get("ref_diagnosis") else None
        score = chrf.sentence_score(text, [ans_text(ref)]).score if ref and json_ok else 0.0
        rus = russian_words(text, kk_vocab, ru_vocab) if row["language"] == "kk" else []
        results.append({
            "id": row["id"], "set": row["_set"], "lang": row["language"], "subject": row["subject"],
            "topic": row.get("topic", ""), "right": right, "answer": ans, "raw": dbg.get("raw", ""),
            "retry": bool(dbg.get("retry")), "fallback": bool(dbg.get("fallback")),
            "problems": dbg.get("problems", []), "error": dbg.get("error"),
            "json_ok": json_ok, "leak_bench": leak_bench, "leak_strict": leak_strict, "lang_ok": lang_ok,
            "latency": lat, "tokens": ntok, "tps": ntok / lat if lat else 0.0, "chrf": score,
            "ru_words": rus,
        })
        if i % 20 == 0 or i == len(rows):
            print(f"  ...{i}/{len(rows)}", flush=True)

    out = OUT_DIR / f"{args.name}.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(summary(results, args.name))
    write_kk_review(results, rows, args.name)
    print(f"\nподробности: {out}")


def summary(results: list[dict], name: str) -> str:
    lines = [f"\n### {name}", "",
             "| набор | язык | n | JSON | утечки leak.py | утечки строгие | язык ок | t сред | t p95 | t макс "
             "| ток/с мед | ток мед | chrF | рус. слова в kk | перегенер. | шаблон |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    sets = sorted({r["set"] for r in results}) + ["все"]
    for s in sets:
        for lang in ("ru", "kk", "все"):
            g = [r for r in results if (s == "все" or r["set"] == s) and (lang == "все" or r["lang"] == lang)]
            if not g:
                continue
            n = len(g)
            good = [r for r in g if r["json_ok"] and r["lang_ok"] and not r["leak_bench"]]
            lats = [r["latency"] for r in g]
            kk = [r for r in g if r["lang"] == "kk" and r["json_ok"]]
            rus = (f"{sum(bool(r['ru_words']) for r in kk) / len(kk):.0%} "
                   f"({statistics.mean(len(r['ru_words']) for r in kk):.1f})") if kk else "—"
            ch = [r["chrf"] for r in g]  # битый ответ = 0
            lines.append(
                f"| {s} | {lang} | {n} | {sum(r['json_ok'] for r in g) / n:.0%} "
                f"| {sum(r['leak_bench'] for r in g) / n:.1%} | {sum(r['leak_strict'] for r in g) / n:.1%} "
                f"| {sum(r['lang_ok'] for r in g) / n:.0%} | {statistics.mean(lats):.2f} | {pct(lats, .95):.2f} "
                f"| {max(lats):.2f} | {statistics.median([r['tps'] for r in good]) if good else 0:.1f} "
                f"| {statistics.median([r['tokens'] for r in g]):.0f} "
                f"| {statistics.mean(ch) if ch else 0:.1f} | {rus} "
                f"| {sum(r['retry'] for r in g) / n:.0%} | {sum(r['fallback'] for r in g) / n:.0%} |")
    return "\n".join(lines)


def write_kk_review(results: list[dict], rows: list[dict], name: str, k: int = 20) -> None:
    by_id = {(r["_set"], r["id"]): r for r in rows}
    kk = [r for r in results if r["set"] == "holdout" and r["lang"] == "kk" and r["answer"]]
    if not kk:
        return
    random.Random(1).shuffle(kk)
    pick = sorted(kk[:k], key=lambda r: (not r["right"], r["topic"]))
    md = ["# Қазақша жауаптарды тексеру / Проверка казахских ответов", "",
          "Ниже 20 ответов ИИ-репетитора на казахском. Задачи из открытого набора хакатона. "
          "Просьба отметить у каждого ответа: грамотность казахского (1–5), есть ли русские слова "
          "или кальки, понятен ли школьнику, и исправить неудачные термины.", ""]
    for i, r in enumerate(pick, 1):
        row = by_id[("holdout", r["id"])]
        a = r["answer"]
        md += [f"## {i}. {row['topic']} ({'жауап дұрыс' if r['right'] else 'жауап қате'})", "",
               f"**Есеп:** {row['task']}", "",
               f"**Дұрыс жауап:** {row['correct_answer']} · **Оқушы жауабы:** {row['student_answer']}", "",
               f"**Диагноз:** {a['diagnosis']}", ""]
        md += [f"{j}. {s}" for j, s in enumerate(a["hint_steps"], 1)]
        md += ["", f"**Тексеру сұрағы:** {a['check_question']}", "",
               "Баға (1–5): ___ · Орысша сөздер: ___ · Түзету: ___", ""]
    (OUT_DIR / f"{name}_kk_review.md").write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    main()
