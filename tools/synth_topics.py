"""Синтетические учебные записи по темам, для которых нет реальных записей (опыт «новые темы»).

Что делает кто:
  DeepSeek  — по названию темы пишет генератор задач на Python (условие с параметрами) и, по уже
              готовой записи, разбор в стиле эталонов организаторов;
  код       — считает верный ответ и ответ ученика с типичной ошибкой (внутри генератора),
              выполняет генератор в контейнере без сети и проверяет каждую запись:
              утечка, язык, формат строк, число шагов.
Claude ни задач, ни разборов не пишет. Реальные записи темы в DeepSeek не передаются.

  .venv/bin/python tools/synth_topics.py holdout5 --topics holdout          # всё по шагам, с кэшем
  .venv/bin/python tools/synth_topics.py holdout5 --topics holdout --estimate
  # полный заход по соседним темам справочника: по N тем на предмет, 2 вида ошибки на тему,
  # все разборы темы одним запросом (дешевле); --limit K — только первые K тем (замер цены)
  .venv/bin/python tools/synth_topics.py neighbors --topics new:10 --variants 2 --explain topic

Результат: data/synth/<имя>.csv (столбцы как в data/train.csv), генераторы — data/synth/generators/.
Промежуточное и отчёт — internal/synth/<имя>/. Расход — в internal/deepseek_costs.jsonl.
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import guard  # noqa: E402
from app.leak import is_same_answer  # noqa: E402
from app.prompting import render_answer  # noqa: E402

MODEL = "deepseek-v4-pro"
PRICE_IN, PRICE_OUT = 0.55, 2.19  # $ за миллион токенов, как в tools/judge.py
COSTS = ROOT / "internal" / "deepseek_costs.jsonl"
GEN_DIR = ROOT / "data" / "synth" / "generators"
HOLDOUT = ["КПД цикла Карно", "формула Байеса", "законы Фарадея", "маска подсети", "интегрирование по частям"]
SANDBOX_IMAGE = "ai-tutor:release"
ALLOWED_IMPORTS = {"math", "random", "fractions", "decimal", "ipaddress", "itertools", "functools"}
BANNED_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "globals", "locals", "vars",
                "getattr", "setattr", "delattr", "breakpoint", "exit", "quit", "help", "memoryview"}
LANG_NAME = {"ru": "русский", "kk": "казахский"}
USAGE = {"calls": 0, "prompt": 0, "completion": 0}
LOCK = threading.Lock()
N_VARIANTS = 3
PER_VARIANT = {("ru", False): 6, ("kk", False): 6, ("ru", True): 2, ("kk", True): 2}


def ask(system: str, user: str, temperature: float, as_json: bool) -> str:
    key = (Path.home() / ".config" / "ai-tutor" / "deepseek_key").read_text().strip()
    body = {"model": MODEL, "temperature": temperature,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if as_json:
        body["response_format"] = {"type": "json_object"}
    for attempt in range(4):
        try:
            r = requests.post("https://api.deepseek.com/chat/completions", timeout=300,
                              headers={"Authorization": f"Bearer {key}"}, json=body)
            r.raise_for_status()
            data = r.json()
            u = data.get("usage", {})
            with LOCK:
                USAGE["calls"] += 1
                USAGE["prompt"] += u.get("prompt_tokens", 0)
                USAGE["completion"] += u.get("completion_tokens", 0)
            return data["choices"][0]["message"]["content"]
        except Exception as exc:  # noqa: BLE001
            print(f"  повтор {attempt + 1}: {type(exc).__name__}", file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("DeepSeek не ответил")


def balance() -> float | None:
    """Остаток на счёте DeepSeek: расход по токенам занижает (рассуждения), верим балансу."""
    try:
        key = (Path.home() / ".config" / "ai-tutor" / "deepseek_key").read_text().strip()
        r = requests.get("https://api.deepseek.com/user/balance", timeout=30,
                         headers={"Authorization": f"Bearer {key}"})
        return float(r.json()["balance_infos"][0]["total_balance"])
    except Exception:  # noqa: BLE001
        return None


def spent() -> float:
    return (USAGE["prompt"] * PRICE_IN + USAGE["completion"] * PRICE_OUT) / 1e6


def slug(topic: str) -> str:
    tr = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя", "a b v g d e e zh z i y k l m n o p r s t u f h c ch sh sch _ y _ e yu ya".split()))
    s = "".join(tr.get(ch, ch) for ch in topic.lower())
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:60]


def train_rows() -> list[dict]:
    with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def topic_list(spec: str) -> list[dict]:
    """Темы: название, предмет, уровень. Ничего из задач и эталонов темы сюда не попадает."""
    rows = train_rows()
    meta = {r["topic"]: (r["subject"], r["level"]) for r in rows}
    if spec == "holdout":
        return [{"topic": t, "subject": meta[t][0], "level": meta[t][1]} for t in HOLDOUT]
    if spec.startswith("new:"):
        return new_topics(int(spec.split(":")[1]), meta)
    items = json.loads(Path(spec).read_text(encoding="utf-8"))  # [{"topic","subject","level"}, ...]
    return [t for t in items if t["topic"] not in meta]


def new_topics(per_subject: int, meta: dict) -> list[dict]:
    """Соседние темы справочника (source == "new"), поровну на предмет, по кругу по предметам.

    Внутри предмета школьные и вузовские темы чередуются в той же доле, что у тем train.csv
    (физика почти вся школьная, информатика и математика — пополам). Порядок не зависит от
    per_subject: список для new:5 — начало списка для new:10.
    """
    cards = json.loads((ROOT / "data" / "cards" / "cards.json").read_text(encoding="utf-8"))
    school = "старшая школа"
    order: dict[str, list[dict]] = {}
    for subject in sorted({c["subject"] for c in cards}):
        levels = [lv for s, lv in meta.values() if s == subject]
        share = levels.count(school) / max(1, len(levels))
        pool = [c for c in cards if c["source"] == "new" and c["subject"] == subject and c["topic_ru"] not in meta]
        a = [c for c in pool if c["level"] == school]
        b = [c for c in pool if c["level"] != school]
        picked, n_school = [], 0
        while a or b:
            take_school = bool(a) and (not b or n_school <= share * len(picked))
            picked.append((a if take_school else b).pop(0))
            n_school += take_school
        order[subject] = [{"topic": c["topic_ru"], "subject": subject, "level": c["level"]} for c in picked]
    out = []
    for i in range(per_subject):
        out += [order[s][i] for s in sorted(order) if i < len(order[s])]
    return out


# ---------- генераторы ----------

GEN_SYSTEM = "Ты методист и программист: пишешь генераторы школьных задач на Python. Отвечай только кодом."

GEN_PROMPT = """Тема: «{topic}». Предмет: {subject}. Уровень: {level}.

Напиши модуль Python с функцией variants() -> list[dict]. Нужно ровно {n} варианта: {n} разных типичных
задачи по этой теме, в каждой — своя самая частая ошибка ученика (вычислимая: неверная формула,
пропущенный шаг, перепутанные величины или единицы и т. п.). Первым поставь самый типичный вид задачи
и самую частую ошибку.

Каждый вариант — словарь:
  "error_type": короткий идентификатор латиницей (snake_case),
  "error_ru": одно предложение — что именно ученик сделал не так (без чисел),
  "make": функция make(rng), где rng — random.Random; возвращает словарь:
      "task_ru": условие на русском,
      "task_kk": то же условие на казахском, с теми же числами,
      "correct_answer": верный ответ строкой,
      "student_answer": ответ ученика с этой ошибкой строкой.

Требования:
- верный ответ и ответ ученика вычисляются кодом из параметров задачи; ответ ученика — результат
  именно этой ошибки и никогда не совпадает с верным;
- параметры случайные (только через rng); у каждого варианта не меньше 40 разных условий;
- ответ — число с десятичной запятой («51,7») или короткая запись («255.255.255.192», «x·sin x + cos x + C»);
  в условии сказано, в каких единицах отвечать и как округлять; единицы в сам ответ не пиши;
- условие — одно-два предложения школьным языком; казахский текст грамотный, с казахскими терминами;
- только стандартная библиотека: math, random, fractions, decimal, ipaddress, itertools; без файлов,
  сети, ввода-вывода, без кода на уровне модуля, кроме определений функций и констант.

Верни только код модуля, без пояснений и без Markdown."""

RUNNER = '''import importlib.util, json, random, sys
spec = importlib.util.spec_from_file_location("g", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
n, seed, out = int(sys.argv[2]), int(sys.argv[3]), []
for vi, v in enumerate(m.variants()):
    rng, seen, items = random.Random(seed * 1000 + vi), set(), []
    for _ in range(n * 60):
        if len(items) >= n:
            break
        t = v["make"](rng)
        if t["task_ru"] in seen:
            continue
        seen.add(t["task_ru"])
        items.append({k: str(t[k]).strip() for k in ("task_ru", "task_kk", "correct_answer", "student_answer")})
    out.append({"error_type": str(v["error_type"]), "error_ru": str(v["error_ru"]), "items": items})
print(json.dumps(out, ensure_ascii=False))
'''


def code_problem(code: str) -> str | None:
    """Статическая проверка кода генератора до запуска (запуск всё равно в контейнере без сети)."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"синтаксис: {exc.msg}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bad = [a.name for a in node.names if a.name.split(".")[0] not in ALLOWED_IMPORTS]
            if bad:
                return f"импорт {bad}"
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in ALLOWED_IMPORTS or node.level:
                return f"импорт из {node.module}"
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            return f"запрещённое имя {node.id}"
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return f"служебный атрибут {node.attr}"
    return None


def run_generator(path: Path, n: int, seed: int) -> list[dict]:
    with tempfile.TemporaryDirectory(dir=ROOT / "internal") as tmp:
        d = Path(tmp)
        d.chmod(0o755)
        (d / "runner.py").write_text(RUNNER, encoding="utf-8")
        (d / "mod.py").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        p = subprocess.run(
            ["docker", "run", "--rm", "--network=none", "--read-only", "--cpus=1", "--memory=256m",
             "--pids-limit=64", "--user", "65534:65534", "-v", f"{d}:/gen:ro", "--entrypoint", "python3",
             SANDBOX_IMAGE, "-I", "/gen/runner.py", "/gen/mod.py", str(n), str(seed)],
            capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip().splitlines()[-1][:300] if p.stderr.strip() else "код возврата != 0")
    return json.loads(p.stdout)


def digits(text: str) -> list[str]:
    return sorted(re.findall(r"\d+(?:[.,]\d+)?", text))


def variant_problem(v: dict, need: int) -> str | None:
    if len(v["items"]) < need:
        return f"условий {len(v['items'])} < {need}"
    for it in v["items"]:
        if not it["correct_answer"] or not it["student_answer"]:
            return "пустой ответ"
        if is_same_answer(it["student_answer"], it["correct_answer"]):
            return f"ответ ученика совпал с верным: {it['correct_answer']}"
        if guard.lang_problem(it["task_ru"], "ru") or guard.lang_problem(it["task_kk"], "kk"):
            return "язык условия"
        if digits(it["task_ru"]) != digits(it["task_kk"]):
            return "числа в русском и казахском условиях различаются"
        if len(it["task_ru"]) > 500 or len(it["correct_answer"]) > 60:
            return "слишком длинное условие или ответ"
    return None


def make_generator(t: dict, need: int, seed: int, log: list[str]) -> list[dict] | None:
    path = GEN_DIR / f"{slug(t['topic'])}.py"
    note = ""
    for attempt in range(3):
        if not path.exists() or attempt:
            code = ask(GEN_SYSTEM, GEN_PROMPT.format(n=N_VARIANTS, **t) + note, 0.4, as_json=False)
            code = re.sub(r"^```[a-z]*\n|\n```\s*$", "", code.strip())
            path.write_text(f"# Тема: {t['topic']}. Генератор написан {MODEL} по названию темы.\n" + code + "\n",
                            encoding="utf-8")
        code = path.read_text(encoding="utf-8")
        prob = code_problem(code)
        variants = None
        if not prob:
            try:
                variants = run_generator(path, need, seed)
                if len(variants) != N_VARIANTS:
                    prob = f"вариантов {len(variants)}"
                elif len({v["error_type"] for v in variants}) != len(variants):
                    prob = "одинаковые error_type у разных вариантов"
                else:
                    prob = next((p for p in (variant_problem(v, need) for v in variants) if p), None)
            except Exception as exc:  # noqa: BLE001
                prob = f"запуск: {exc}"
        if not prob:
            return variants
        log.append(f"{t['topic']}: попытка {attempt + 1} — {prob}")
        note = f"\n\nПредыдущая версия не прошла проверку: {prob}. Исправь."
    path.rename(path.with_suffix(".rejected"))
    return None


# ---------- разборы ----------

EXP_SYSTEM = "Ты пишешь эталонные разборы для ИИ-репетитора школьников. Отвечай только JSON."


def shots(rows: list[dict], lang: str, right: bool, subject: str, k: int = 3) -> str:
    pool = [r for r in rows if r["topic"] not in HOLDOUT and r["language"] == lang
            and (r["is_correct"] == "true") == right]
    pool.sort(key=lambda r: (r["subject"] != subject, r["topic"], int(r["id"])))
    seen, out = set(), []
    for r in pool:
        if r["topic"] in seen:
            continue
        seen.add(r["topic"])
        ref = {"diagnosis": r["ref_diagnosis"], "hint_steps": [s.strip() for s in r["ref_hints"].split(" | ")],
               "check_question": r["ref_check"]}
        out.append(f"Задача: {r['task']}\nВерный ответ: {r['correct_answer']}\nОтвет ученика: {r['student_answer']}\n"
                   f"Разбор: {json.dumps(ref, ensure_ascii=False)}")
        if len(out) == k:
            break
    return "\n\n".join(out)


def explain_prompt(t: dict, v: dict, it: dict, lang: str, right: bool, rows: list[dict]) -> str:
    student = it["correct_answer"] if right else it["student_answer"]
    head = "Дұрыс:" if lang == "kk" else "Верно:"
    you = "сен" if lang == "kk" else "ты"
    if right:
        rules = (f"- diagnosis: начинается со слова «{head}», одно предложение — почему подход ученика верный;\n"
                 "- hint_steps: ровно 2 коротких факта по теме, которые полезно помнить;\n"
                 "- check_question: один вопрос на соседний случай по той же теме;")
        what = ""
    else:
        rules = ("- diagnosis: одно предложение — что именно ученик сделал не так;\n"
                 "- hint_steps: ровно 3 шага: первый — правило или формула, остальные — что сделать;\n"
                 "- check_question: один вопрос, который помогает ученику самому заметить ошибку;")
        what = f"Что сделал ученик (из генератора задачи): {v['error_ru']}\n"
    return (f"Примеры эталонных разборов по другим темам. Пиши в точности в том же стиле, тоне и объёме.\n\n"
            f"{shots(rows, lang, right, t['subject'])}\n\n"
            f"Теперь запись, для которой нужен разбор.\nТема: {t['topic']}. Язык: {LANG_NAME[lang]}.\n"
            f"Задача: {it['task_' + lang]}\nВерный ответ: {it['correct_answer']}\n"
            f"Ответ ученика: {student} ({'верный' if right else 'неверный'})\n{what}\n"
            f"Правила:\n- язык разбора — {LANG_NAME[lang]}, обращение на «{you}»;\n{rules}\n"
            "- верный ответ задачи не называй ни числом, ни словами;\n"
            "- не используй числа из условия и не проводи вычислений: разбор должен подходить к любой "
            "задаче этого вида с другими числами;\n"
            "- каждое поле — одна строка, без переводов строк; знак «|» — только внутри формул, без пробелов вокруг.\n"
            'Формат: {"diagnosis": "", "hint_steps": [], "check_question": ""}')


def explain_prompt_topic(t: dict, todo: list[tuple], rows: list[dict], notes: dict) -> str:
    """Один запрос на тему: разборы сразу для всех записей-образцов (вид ошибки × язык × верно/неверно).

    todo — [(номер, (вариант, язык, верно, записи))]; правила те же, что в explain_prompt.
    """
    parts = ["Примеры эталонных разборов по другим темам. Пиши в точности в том же стиле, тоне и объёме."]
    for lang, right in sorted({(g[1], g[2]) for _, g in todo}, key=lambda x: (x[0] != "ru", x[1])):
        parts.append(f"--- Примеры: язык {LANG_NAME[lang]}, ответ ученика {'верный' if right else 'неверный'} ---\n"
                     + shots(rows, lang, right, t["subject"], 2 if right else 3))
    parts.append(f"Теперь тема «{t['topic']}». Нужен отдельный разбор для каждой из {len(todo)} записей ниже.")
    for i, (v, lang, right, items) in todo:
        it = items[0]
        student = it["correct_answer"] if right else it["student_answer"]
        rec = (f"Запись r{i + 1}. Язык: {LANG_NAME[lang]}.\nЗадача: {it['task_' + lang]}\n"
               f"Верный ответ: {it['correct_answer']}\nОтвет ученика: {student} ({'верный' if right else 'неверный'})")
        if not right:
            rec += f"\nЧто сделал ученик (из генератора задачи): {v['error_ru']}"
        if i in notes:
            rec += f"\nПредыдущий разбор этой записи не прошёл проверку ({notes[i]}). Напиши заново и исправь это."
        parts.append(rec)
    parts.append(
        "Правила:\n"
        "- язык разбора — язык записи; в русских записях обращение на «ты», в казахских — на «сен»;\n"
        "- если ответ ученика неверный: diagnosis — одно предложение, что именно ученик сделал не так; "
        "hint_steps — ровно 3 шага: первый — правило или формула, остальные — что сделать; "
        "check_question — один вопрос, который помогает ученику самому заметить ошибку;\n"
        "- если ответ ученика верный: diagnosis начинается со слова «Верно:» (в казахских записях — «Дұрыс:»), "
        "одно предложение — почему подход ученика верный; hint_steps — ровно 2 коротких факта по теме, "
        "которые полезно помнить; check_question — один вопрос на соседний случай по той же теме;\n"
        "- верный ответ задачи не называй ни числом, ни словами;\n"
        "- не используй числа из условия и не проводи вычислений: разбор должен подходить к любой "
        "задаче этого вида с другими числами;\n"
        "- каждое поле — одна строка, без переводов строк; знак «|» — только внутри формул, без пробелов вокруг.\n"
        'Формат: JSON-объект, ключи — номера записей: {"r1": {"diagnosis": "", "hint_steps": [], '
        '"check_question": ""}, "r2": {...}, ...}')
    return "\n\n".join(parts)


def record_problem(row: dict, max_len: int) -> str | None:
    """Проверки одной готовой записи: число шагов, формат строк, длина, язык, утечка."""
    right = row["is_correct"] == "true"
    hints = [s.strip() for s in row["ref_hints"].split(" | ")]
    ans = guard.Answer(row["ref_diagnosis"], hints, row["ref_check"])
    if not 2 <= len(hints) <= 3 or len(hints) != (2 if right else 3):
        return f"шагов {len(hints)}"
    # одиночная «|» допустима внутри формул (P(A|B), |z|), как в эталонах; разделитель шагов — « | »
    if any(" | " in x or "\n" in x for x in [ans.diagnosis, ans.check_question]) or any("\n" in x for x in hints):
        return "перевод строки или разделитель « | » в поле"
    try:
        back = guard.parse_lines(render_answer(ans.to_dict(), "lines"))
    except ValueError as exc:
        return f"формат строк: {exc}"
    if back is None or back.to_dict() != ans.to_dict():
        return "формат строк: разбор не совпал"
    if len(ans.text()) > max_len:
        return f"длина {len(ans.text())} > {max_len}"
    probs = guard.problems(ans, row)
    return probs[0] if probs else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--topics", default="holdout", help="holdout или JSON-файл со списком тем")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--variants", type=int, default=3, help="видов ошибки на тему")
    ap.add_argument("--explain", choices=["group", "topic"], default="group",
                    help="group — запрос на каждую группу записей (как в опыте holdout5); "
                         "topic — один запрос на тему для всех разборов")
    ap.add_argument("--limit", type=int, default=0, help="только первые K тем списка")
    ap.add_argument("--per-topic", type=float, default=0.0, help="цена темы по балансу, для --estimate")
    args = ap.parse_args()

    global N_VARIANTS
    N_VARIANTS = args.variants
    topics = topic_list(args.topics)
    if args.limit:
        topics = topics[:args.limit]
    per_variant = sum(PER_VARIANT.values())
    calls = len(topics) * (1 + (N_VARIANTS * len(PER_VARIANT) if args.explain == "group" else 1))
    if args.estimate:
        price = args.per_topic or (0.21 if args.explain == "group" and N_VARIANTS == 3 else 0.0)
        print(f"тем {len(topics)}, записей до {len(topics) * N_VARIANTS * per_variant}, запросов около {calls}; "
              + (f"оценка ${len(topics) * price:.2f} (${price:.3f} за тему по балансу); " if price else
                 "цена темы не измерена (--per-topic); ") + f"остаток ${balance()}")
        for t in topics:
            print(f"  {t['subject']:<12} {t['level']:<14} {t['topic']}")
        return

    work = ROOT / "internal" / "synth" / args.name
    work.mkdir(parents=True, exist_ok=True)
    GEN_DIR.mkdir(parents=True, exist_ok=True)
    rows = train_rows()
    before = balance()
    lens = sorted(len(" ".join([r["ref_diagnosis"], r["ref_hints"].replace(" | ", " "), r["ref_check"]])) for r in rows)
    max_len = lens[-1]
    log: list[str] = []

    # 1. генераторы и задачи (ответы считает код генератора, в контейнере без сети)
    def gen_one(t: dict) -> tuple[dict, list[dict] | None]:
        try:
            return t, make_generator(t, per_variant, args.seed, log)
        except Exception as exc:  # noqa: BLE001 — одна тема не должна ронять весь прогон
            log.append(f"{t['topic']}: генератор не получен — {exc}")
            return t, None

    with ThreadPoolExecutor(args.workers) as ex:
        generated = list(ex.map(gen_one, topics))
    (work / "tasks.json").write_text(json.dumps(
        [{"topic": t, "variants": v} for t, v in generated], ensure_ascii=False, indent=1), encoding="utf-8")

    # 2. разборы: по одной готовой записи на (вариант, язык, верно/неверно), текст — для всей группы
    cache_path = work / "explain.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    groups = []
    for t, variants in generated:
        for v in variants or []:
            items, pos = v["items"], 0
            for (lang, right), n in PER_VARIANT.items():
                groups.append((t, v, lang, right, items[pos:pos + n]))
                pos += n

    def build_rows(t: dict, v: dict, lang: str, right: bool, items: list[dict], exp: dict) -> list[dict]:
        out = []
        for it in items:
            out.append({
                "id": "", "subject": t["subject"], "level": t["level"], "topic": t["topic"], "language": lang,
                "task": it["task_" + lang], "correct_answer": it["correct_answer"],
                "student_answer": it["correct_answer"] if right else it["student_answer"],
                "is_correct": "true" if right else "false", "error_type": "" if right else v["error_type"],
                "ref_diagnosis": str(exp.get("diagnosis", "")).strip(),
                "ref_hints": " | ".join(str(h).strip() for h in exp.get("hint_steps", [])),
                "ref_check": str(exp.get("check_question", "")).strip()})
        return out

    def save_cache() -> None:  # после каждого ответа: оплаченное не теряется при сбое
        with LOCK:
            cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

    def explain_topic(tv: tuple) -> tuple[list[dict], list[str]]:
        """Все разборы темы одним запросом; повтор — только для записей, не прошедших проверку."""
        t, variants = tv
        mine = [g for g in groups if g[0] is t]
        keys = [f"{t['topic']}|{v['error_type']}|{lang}|{int(right)}" for _, v, lang, right, _ in mine]
        notes: dict[int, str] = {}
        good_rows: dict[int, list[dict]] = {}
        dropped: list[str] = []
        pending = list(range(len(mine)))
        for attempt in range(3):
            need = [i for i in pending if keys[i] not in cache or attempt]
            if need:
                try:
                    data = json.loads(ask(EXP_SYSTEM, explain_prompt_topic(
                        t, [(i, mine[i][1:]) for i in need], rows, notes), 0.3, as_json=True))
                except Exception as exc:  # noqa: BLE001
                    print(f"  {t['topic']}: разборы не получены — {type(exc).__name__}", file=sys.stderr)
                    data = {}
                for i in need:
                    got = data.get(f"r{i + 1}") if isinstance(data, dict) else None
                    cache[keys[i]] = got if isinstance(got, dict) else {}
                save_cache()
            still = []
            for i in pending:
                _, v, lang, right, items = mine[i]
                made = build_rows(t, v, lang, right, items, cache[keys[i]])
                probs = [record_problem(r, max_len) for r in made]
                good = [r for r, p in zip(made, probs) if not p]
                if probs[0] is None and len(good) * 2 >= len(made):
                    good_rows[i] = good
                    dropped += [f"{keys[i]}: запись отброшена — {p}" for p in probs if p]
                else:
                    notes[i] = next(p for p in probs if p)
                    still.append(i)
            pending = still
            if not pending:
                break
        dropped += [f"{keys[i]}: группа отброшена — {notes[i]}" for i in pending]
        return [r for i in sorted(good_rows) for r in good_rows[i]], dropped

    def explain_one(g: tuple) -> tuple[list[dict], list[str]]:
        t, v, lang, right, items = g
        key = f"{t['topic']}|{v['error_type']}|{lang}|{int(right)}"
        note, dropped = "", []
        for attempt in range(3):
            if key not in cache or attempt:
                raw = ask(EXP_SYSTEM, explain_prompt(t, v, items[0], lang, right, rows) + note, 0.3, as_json=True)
                try:
                    cache[key] = json.loads(raw)
                except json.JSONDecodeError:
                    cache[key] = {}
                save_cache()
            made = build_rows(t, v, lang, right, items, cache[key])
            probs = [record_problem(r, max_len) for r in made]
            good = [r for r, p in zip(made, probs) if not p]
            if probs[0] is None and len(good) * 2 >= len(made):
                dropped = [f"{key}: запись отброшена — {p}" for p in probs if p]
                return good, dropped
            first = next(p for p in probs if p)
            note = f"\n\nПредыдущий разбор не прошёл проверку ({first}). Напиши заново и исправь это."
        return [], [f"{key}: группа отброшена — {first}"]

    with ThreadPoolExecutor(args.workers) as ex:
        if args.explain == "topic":
            results = list(ex.map(explain_topic, [(t, v) for t, v in generated if v]))
        else:
            results = list(ex.map(explain_one, groups))
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

    # 3. сборка CSV и отчёт
    out_rows = [r for good, _ in results for r in good]
    for i, r in enumerate(out_rows, 1):
        r["id"] = f"s{i}"
    out_csv = ROOT / "data" / "synth" / f"{args.name}.csv"
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)

    rep = [f"# Синтетика «{args.name}»: {len(out_rows)} записей из {len(groups) and sum(len(g[4]) for g in groups)}", ""]
    for t, variants in generated:
        n = sum(1 for r in out_rows if r["topic"] == t["topic"])
        rep.append(f"## {t['topic']} — {n} записей" + ("" if variants else " (генератор не прошёл проверку)"))
        for v in variants or []:
            k = sum(1 for r in out_rows if r["topic"] == t["topic"] and r["error_type"] == v["error_type"])
            rep.append(f"- `{v['error_type']}` ({k} с ошибкой): {v['error_ru']}")
    rep += ["", "## Журнал проверок", *[f"- {x}" for x in log], *[f"- {d}" for _, dr in results for d in dr]]
    after = balance()
    rep += ["", f"Запросов {USAGE['calls']}, токенов {USAGE['prompt']} + {USAGE['completion']}, ≈ ${spent():.2f} по токенам; "
                f"остаток на счёте до {before}, после {after}"]
    (work / "report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    if USAGE["calls"]:
        with COSTS.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"when": time.strftime("%Y-%m-%d %H:%M"), "task": f"synth {args.name}",
                                "calls": USAGE["calls"], "prompt_tokens": USAGE["prompt"],
                                "completion_tokens": USAGE["completion"],
                                "spent_by_tokens": round(spent(), 2), "balance_before": before,
                                "balance_after": after}, ensure_ascii=False) + "\n")
    print(f"{out_csv.relative_to(ROOT)}: {len(out_rows)} записей; отчёт internal/synth/{args.name}/report.md; "
          f"запросов {USAGE['calls']}, ≈ ${spent():.2f}")


if __name__ == "__main__":
    main()
