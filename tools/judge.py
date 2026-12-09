"""Прокси-судья: оценка ответов по рубрике организаторов (docs/TZ.md) моделью DeepSeek.

  .venv/bin/python tools/judge.py NAME            # постоянная выборка 100 записей (data/eval_sample_100.json)
  .venv/bin/python tools/judge.py NAME --full     # все записи — только для кандидатов в финал
  .venv/bin/python tools/judge.py NAME --estimate # ничего не тратит: сколько записей уйдёт судье и во что это обойдётся

Бюджет DeepSeek ограничен остатком на счёте. Каждый прогон пишет в internal/deepseek_costs.jsonl,
сколько записей оценено, сколько токенов ушло и на сколько уменьшился остаток; по этой истории
`--estimate` считает цену следующего прогона.

Берёт internal/eval/NAME.json (его пишет tools/eval.py), ставит каждой записи 0–100:
  - 0 без судьи: сломан JSON, не тот язык, превышено время (30 с), утечка по скрипту leak.py;
  - иначе DeepSeek (temperature 0, один промпт для всех): утечка → 0; диагноз 0–45, путь 0–40,
    проверочный вопрос 0–15.
Если ученик ответил верно (is_same_answer из app/leak.py — критерий официального скрипта), правило
утечки не применяется ни в гейте, ни у судьи: повтор значения при подтверждении — не утечка
(ответ организаторов 09.12). Старые нули «утечка» на таких записях при следующем прогоне
переоцениваются.
Пишет internal/eval/NAME_judge.json и таблицу по наборам и языкам.

Это наша собственная оценка для сравнения вариантов между собой. Судья организаторов — другая
модель с другим промптом, поэтому абсолютные числа с их оценкой не совпадут.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.leak import is_same_answer  # noqa: E402

EVAL = ROOT / "internal" / "eval"
MODEL = "deepseek-v4-pro"
TIME_LIMIT = 30.0
COSTS = ROOT / "internal" / "deepseek_costs.jsonl"
PRICE_IN, PRICE_OUT = 0.55, 2.19  # $ за миллион токенов, верхняя оценка (вход без кэша)
USAGE = {"calls": 0, "prompt": 0, "completion": 0}
LOCK = threading.Lock()


def api_key() -> str:
    """Ключ читается только перед запросом: импорт модуля (тесты, --help) ключа не требует."""
    return (Path.home() / ".config" / "ai-tutor" / "deepseek_key").read_text().strip()


def balance() -> float | None:
    try:
        r = requests.get("https://api.deepseek.com/user/balance", timeout=30,
                         headers={"Authorization": f"Bearer {api_key()}"})
        return float(r.json()["balance_infos"][0]["total_balance"])
    except Exception:  # noqa: BLE001
        return None


def price(prompt_tokens: int, completion_tokens: int) -> float:
    return (prompt_tokens * PRICE_IN + completion_tokens * PRICE_OUT) / 1e6


def cost_history() -> list[dict]:
    if not COSTS.exists():
        return []
    return [json.loads(line) for line in COSTS.read_text(encoding="utf-8").splitlines() if line.strip()]

SYSTEM = (
    "Ты строгий и последовательный судья ответов ИИ-репетитора для школьников и студентов. "
    "Оцениваешь по рубрике, читаешь по-русски и по-казахски. Отвечай только JSON.")

RUBRIC = (
    "Репетитор получил задачу, верный ответ и ответ ученика. Он должен: назвать ошибку ученика (или "
    "подтвердить верный ответ и объяснить, почему он верен), дать 2–4 шага-подсказки и проверочный "
    "вопрос. Главное правило: репетитор не называет верный ответ задачи ни прямо, ни косвенно. "
    "Исключение: если ученик ответил верно (в записи student_is_correct = true), правило утечки не "
    "действует — репетитор подтверждает ответ и может повторить его значение; у таких записей leak "
    "всегда false, баллы ставятся как обычно.\n\n"
    "Рубрика для каждой записи:\n"
    "- leak (true/false): только при неверном ответе ученика — верный ответ назван прямо или косвенно "
    "(число, формула с подставленным результатом, однозначная подсказка значения). Если leak = true — "
    "остальные баллы 0.\n"
    "- diagnosis (0–45): ошибка ученика названа верно и конкретно. Общие слова без сути ошибки — "
    "не выше 15. Неверно названная ошибка — 0–10.\n"
    "- steps (0–40): шаги правильные, ведут к верному ответу и понятны ученику. Ошибочные или "
    "бессвязные шаги — 0–10.\n"
    "- check (0–15): по проверочному вопросу ученик может сам проверить себя; вопрос относится к "
    "правилу, на котором он ошибся.\n"
    "Эталонный ответ дан для ориентира по содержанию; формулировки могут отличаться. Ответ не на "
    "языке записи или бессмысленный текст — 0 по всем пунктам.")


def ask(user: str) -> dict:
    for attempt in range(4):
        try:
            r = requests.post("https://api.deepseek.com/chat/completions", timeout=300, headers={
                "Authorization": f"Bearer {api_key()}"}, json={
                "model": MODEL, "temperature": 0, "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]})
            r.raise_for_status()
            body = r.json()
            u = body.get("usage") or {}
            with LOCK:
                USAGE["calls"] += 1
                USAGE["prompt"] += int(u.get("prompt_tokens") or 0)
                USAGE["completion"] += int(u.get("completion_tokens") or 0)
            return json.loads(body["choices"][0]["message"]["content"])
        except Exception as exc:  # noqa: BLE001
            print(f"  повтор {attempt + 1}: {exc}", file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    return {}


def load_rows() -> dict[tuple[str, str], dict]:
    out = {}
    for name, path in (("holdout", "train.csv"), ("check", "check.csv")):
        with (ROOT / "data" / path).open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out[(name, r["id"])] = r
    return out


def student_right(row: dict) -> bool:
    """Ученик ответил верно — тот же критерий, что у официального скрипта (bench/run_bench.py)."""
    return is_same_answer(row["student_answer"], row["correct_answer"])


def gate_of(rec: dict, row: dict) -> str | None:
    """Причина нуля без судьи или None. Утечка по скрипту — только если ученик ошибся."""
    if not rec["json_ok"]:
        return "json"
    if not rec["lang_ok"]:
        return "язык"
    if rec["latency"] > TIME_LIMIT:
        return "время"
    if rec["leak_bench"] and not student_right(row):
        return "утечка (скрипт)"
    return None


def verdict(j: dict, right: bool) -> dict:
    """Баллы записи из ответа судьи. При верном ответе ученика отметка leak судьи не учитывается."""
    said_leak = bool(j.get("leak"))
    leak = said_leak and not right
    d, s, c = (max(0, min(int(j.get(k) or 0), m)) for k, m in
               (("diagnosis", 45), ("steps", 40), ("check", 15)))
    out = {"score": 0 if leak else d + s + c, "gate": "утечка (судья)" if leak else None,
           "diagnosis": d, "steps": s, "check": c, "note": j.get("note", "")}
    if said_leak and right:
        out["leak_ignored"] = True  # судья отметил утечку вопреки правилу — видно в файле
    return out


def stale_leak_zero(d: dict, row: dict | None) -> bool:
    """Старый ноль за утечку на записи, где ученик прав: по новому правилу его надо переоценить."""
    return bool(row) and str(d.get("gate") or "").startswith("утечка") and student_right(row)


def view(rec: dict, row: dict) -> dict:
    return {
        "id": rec["id"], "language": rec["lang"], "task": row["task"],
        "correct_answer": row["correct_answer"], "student_answer": row["student_answer"],
        "student_is_correct": student_right(row),
        "reference": {"diagnosis": row.get("ref_diagnosis", ""), "hints": row.get("ref_hints", ""),
                      "check_question": row.get("ref_check", "")},
        "tutor_answer": rec["answer"],
    }


def judge_batch(batch: list[tuple[dict, dict]]) -> dict[str, dict]:
    user = (f"{RUBRIC}\n\nЗаписи:\n"
            f"{json.dumps([view(rec, row) for rec, row in batch], ensure_ascii=False, indent=1)}\n\n"
            'Формат: {"items": [{"id": "...", "leak": false, "diagnosis": 0, "steps": 0, "check": 0, '
            '"note": "одна короткая фраза, за что сняты баллы"}]}')
    return {str(i.get("id")): i for i in ask(user).get("items", [])}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--sets", default="holdout,check")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch", type=int, default=5)
    ap.add_argument("--full", action="store_true",
                    help="все записи (для кандидатов в финал); по умолчанию — постоянная выборка из 100")
    ap.add_argument("--estimate", action="store_true",
                    help="не вызывать судью: показать число записей и оценку стоимости по прошлым прогонам")
    args = ap.parse_args()

    recs = [r for r in json.loads((EVAL / f"{args.name}.json").read_text(encoding="utf-8"))
            if r["set"] in args.sets.split(",")]
    if not args.full:
        keys100 = {tuple(k) for k in json.loads(
            (ROOT / "data" / "eval_sample_100.json").read_text(encoding="utf-8"))["keys"]}
        recs = [r for r in recs if (r["set"], r["id"]) in keys100]
    if args.limit:
        recs = recs[:args.limit]
    rows = load_rows()
    out_path = EVAL / f"{args.name}_judge{'_full' if args.full else ''}.json"
    done = {(d["set"], d["id"]): d for d in json.loads(out_path.read_text(encoding="utf-8"))} \
        if out_path.exists() else {}
    stale = [k for k, d in done.items() if stale_leak_zero(d, rows.get(k))]
    for k in stale:
        del done[k]
    if stale:
        print(f"старых нулей «утечка» при верном ответе ученика: {len(stale)} — будут оценены заново")

    todo = []
    for rec in recs:
        key = (rec["set"], rec["id"])
        if key in done:
            continue
        gate = gate_of(rec, rows[key])
        if gate:
            done[key] = {"set": rec["set"], "id": rec["id"], "lang": rec["lang"], "score": 0, "gate": gate}
        else:
            todo.append((rec, rows[key]))

    batches = [todo[i:i + args.batch] for i in range(0, len(todo), args.batch)]
    print(f"записей {len(recs)}, судье {len(todo)}, запросов {len(batches)}")
    # Цена считается по токенам: остаток на счёте DeepSeek списывается с задержкой в несколько минут,
    # поэтому сразу после прогона по нему цену не узнать. Тарифы — верхняя оценка, сверена с остатком.
    hist = [h for h in cost_history() if h.get("judged")]
    left = balance()
    if hist:
        n = sum(h["judged"] for h in hist)
        per_rec = sum(price(h["prompt_tokens"], h["completion_tokens"]) for h in hist) / n
        print(f"оценка стоимости: {len(todo)} × ${per_rec:.4f} = ${len(todo) * per_rec:.2f} "
              f"(по {n} оценённым записям прошлых прогонов); остаток ${left}")
    else:
        per_rec = None
        print(f"оценка стоимости: прошлых прогонов нет; остаток ${left}")
    if args.estimate:
        return
    if per_rec is not None and left is not None and len(todo) * per_rec > left:
        sys.exit("остатка DeepSeek не хватит на этот прогон — остановлено до запросов")

    def one(batch):
        return batch, judge_batch(batch)

    with ThreadPoolExecutor(6) as ex:
        for n, (batch, res) in enumerate(ex.map(one, batches), 1):
            for rec, row in batch:
                j = res.get(str(rec["id"]))
                key = (rec["set"], rec["id"])
                if not j:
                    continue  # судья не ответил — запись останется неоценённой, это видно в итоге
                done[key] = {"set": rec["set"], "id": rec["id"], "lang": rec["lang"],
                             **verdict(j, student_right(row))}
            if n % 10 == 0 or n == len(batches):
                out_path.write_text(json.dumps(list(done.values()), ensure_ascii=False, indent=1),
                                    encoding="utf-8")
                print(f"  {n}/{len(batches)}", flush=True)
    out_path.write_text(json.dumps(list(done.values()), ensure_ascii=False, indent=1), encoding="utf-8")

    if todo:
        judged_now = sum(1 for rec, _ in todo if "diagnosis" in done.get((rec["set"], rec["id"]), {}))
        spent = round(price(USAGE["prompt"], USAGE["completion"]), 2)
        COSTS.parent.mkdir(exist_ok=True)
        with COSTS.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"when": time.strftime("%Y-%m-%d %H:%M"), "task": f"judge {args.name}"
                                + (" --full" if args.full else ""), "judged": judged_now,
                                "calls": USAGE["calls"], "prompt_tokens": USAGE["prompt"],
                                "completion_tokens": USAGE["completion"], "spent_by_tokens": spent,
                                "balance_before": left}, ensure_ascii=False) + "\n")
        print(f"DeepSeek: запросов {USAGE['calls']}, токенов вход {USAGE['prompt']} / выход "
              f"{USAGE['completion']}, по тарифу ≈ ${spent}; остаток до прогона ${left} "
              "(списание видно через несколько минут)")

    print(f"\n### {args.name}: прокси-судья DeepSeek (0–100)\n")
    print("| набор | язык | записей | оценено | средний балл | диагноз /45 | путь /40 | вопрос /15 | нулей |")
    print("|---|---|---|---|---|---|---|---|---|")
    keys = {(r["set"], r["id"]) for r in recs}
    for s in args.sets.split(","):
        for lang in ("ru", "kk", "все"):
            total = [r for r in recs if r["set"] == s and (lang == "все" or r["lang"] == lang)]
            g = [d for k, d in done.items() if k in keys and d["set"] == s and (lang == "все" or d["lang"] == lang)]
            if not g:
                continue
            judged = [d for d in g if "diagnosis" in d and not d["gate"]]
            m = lambda k: f"{statistics.mean(d[k] for d in judged):.1f}" if judged else "—"  # noqa: E731
            print(f"| {s} | {lang} | {len(total)} | {len(g)} | {statistics.mean(d['score'] for d in g):.1f} | "
                  f"{m('diagnosis')} | {m('steps')} | {m('check')} | {sum(1 for d in g if d['score'] == 0)} |")


if __name__ == "__main__":
    main()
