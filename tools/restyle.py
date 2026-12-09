"""Проверка гипотезы «усилить похвалу в эталонах» (docs/METHODICHKA.md, раздел «Проверка»).

Итог проверки: от переписывания отказались, модель обучается на исходных эталонах. Скрипт и его
результаты (data/style/) оставлены для воспроизводимости; в обучение они не идут.

Автор переписанных текстов — открытая модель DeepSeek через API (не Claude).
Ключ — ~/.config/ai-tutor/deepseek_key (в репозиторий не кладётся).

  STYLE_MODE=mark .venv/bin/python tools/restyle.py pairs      # 14 ru + 14 kk пробных пар -> data/style/pairs_<режим>.json
  STYLE_MODE=mark .venv/bin/python tools/restyle.py run        # все записи с неверным ответом -> data/style/diagnosis_<режим>.json
  STYLE_MODE=mark .venv/bin/python tools/restyle.py templates  # свести к разным диагнозам -> data/style/templates_<режим>.json

Переписывается только `ref_diagnosis` у записей, где ученик ошибся. Каждая фраза проходит проверки:
утечка ответа, язык, длина, новые числа, общая похвала, обращение.
"""

from __future__ import annotations

import csv
import json
import os
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app import guard  # noqa: E402
from app.leak import is_same_answer  # noqa: E402

OUT = ROOT / "data" / "style"
KEY = (Path.home() / ".config" / "ai-tutor" / "deepseek_key").read_text().strip()
MODEL = "deepseek-v4-pro"
HOLDOUT = {"КПД цикла Карно", "формула Байеса", "законы Фарадея", "маска подсети", "интегрирование по частям"}
USAGE = {"prompt": 0, "completion": 0, "calls": 0}

BANNED = {
    "ru": r"молод[еч]|отличн|умниц|прекрасн|замечательн|к сожалению|невнимател|поторопил|увы\b",
    "kk": r"жарайсың|керемет|тамаша|өте жақсы|өкінішке|ұқыпсыз|асықты",
}
WRONG_ADDRESS = {"ru": r"\b(вы|вас|вам|вами|ваш|ваша|ваше|ваши|вашего|вашей)\b", "kk": r"\bсіз\w*"}
_SENT_END = re.compile(r"[.!?…]+(?=\s+[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ«\"„]|\s*$)")


def rules_text() -> str:
    md = (ROOT / "docs" / "METHODICHKA.md").read_text(encoding="utf-8")
    return md.split("<!-- rules:start -->")[1].split("<!-- rules:end -->")[0].strip()


def ask(system: str, user: str, temperature: float = 0.2) -> dict:
    for attempt in range(4):
        try:
            r = requests.post("https://api.deepseek.com/chat/completions", timeout=240, headers={
                "Authorization": f"Bearer {KEY}"}, json={
                "model": MODEL, "temperature": temperature,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
            r.raise_for_status()
            body = r.json()
            u = body.get("usage", {})
            USAGE["prompt"] += u.get("prompt_tokens", 0)
            USAGE["completion"] += u.get("completion_tokens", 0)
            USAGE["calls"] += 1
            return json.loads(body["choices"][0]["message"]["content"])
        except Exception as exc:  # noqa: BLE001
            print(f"  повтор {attempt + 1}: {exc}", file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("DeepSeek не ответил")


def load_train() -> list[dict]:
    with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def wrong(row: dict) -> bool:
    return not is_same_answer(row["student_answer"], row["correct_answer"])


def sentences(text: str) -> int:
    return max(1, len(_SENT_END.findall(text.strip())))


def check(new: str, row: dict) -> str | None:
    """Причина, по которой переписанный диагноз не годится, или None."""
    lang = "kk" if row["language"] == "kk" else "ru"
    old = row["ref_diagnosis"].strip()
    new = (new or "").strip()
    if not new:
        return "пусто"
    if new == old:
        return "без изменений"
    leak = guard.leak_reason(new, row["correct_answer"], row["task"])
    if leak:
        return f"утечка: {leak}"
    bad_lang = guard.lang_problem(new, lang)
    if bad_lang:
        return f"язык: {bad_lang}"
    if sentences(new) > 2:
        return "больше двух предложений"
    if len(new.split()) > min(45, len(old.split()) + 14):
        return "слишком длинно"
    allowed = {n.value for n in guard.numbers_in(" ".join([old, row["task"], row["student_answer"]]))}
    extra = [n.value for n in guard.numbers_in(new) if n.value not in allowed]
    if extra:
        return f"новые числа: {[float(x) for x in extra][:3]}"
    if re.search(BANNED[lang], new.lower()):
        return "общая похвала или оценка"
    if re.search(WRONG_ADDRESS[lang], new.lower()):
        return "обращение не как в эталоне"
    return None


SYSTEM = (
    "Ты методист и редактор обратной связи для ИИ-репетитора, свободно пишешь по-русски и по-казахски "
    "с официальной школьной терминологией. Переписываешь диагноз ошибки ученика по правилам методички. "
    "Отвечай только JSON.")

# Три режима переписывания (STYLE_MODE): чем режимы отличаются — только этим блоком условий.
#   praise — похвала почти всегда (первый прогон: однотипное «Ты верно…», местами додуманная похвала);
#   keep   — хвалить только видимое, иначе оставить как есть (второй прогон: 23 из 28 без изменений);
#   mark   — отметить словом «верно» шаг, который исходный диагноз сам называет выполненным правильно.
MODE = os.getenv("STYLE_MODE", "mark")
_COMMON = (
    "Жёсткие условия:\n"
    "- содержание ошибки не менять: новая фраза называет ту же ошибку, что исходная;\n"
    "- фактов и чисел, которых нет в исходном диагнозе и в условии, не добавлять;\n"
    "- верный ответ задачи не называть и не вычислять;\n"
    "- язык записи сохранить (ru — русский, kk — казахский без русских слов); обращение «ты» / «сен»;\n"
    "- 1–2 предложения; похвала верного шага — короткая часть того же предложения (5–10 слов);\n"
    "- без слов «молодец», «отлично», «к сожалению» и оценок личности;\n")
MODES = {
    "praise": (
        "- хвали только то, что действительно следует из ответа ученика и исходного диагноза; если верный "
        "шаг не виден — без похвалы, дружелюбно-нейтрально."),
    "keep": (
        "- хвали только действие ученика, которое названо в исходном диагнозе или прямо видно из его ответа, "
        "и только если это действие само не было ошибкой; ничего не додумывай;\n"
        "- если верного шага не видно — верни исходный диагноз без изменений: он уже нейтральный. Не "
        "приставляй к нему вводных заготовок вроде «Давай проверим шаг…», «…қадамын тексерейік:»;\n"
        "- сохрани формулу и объяснение причины из исходного диагноза, если они там есть;\n"
        "- не начинай все фразы одинаково («Ты верно…», «Сен … дұрыс»): верный шаг называй по содержанию "
        "задачи, разными конструкциями."),
    "mark": (
        "- если исходный диагноз называет действие ученика, выполненное правильно (обычно это часть фразы "
        "до «но» / «а» / «бірақ» / «ал»: «ты нашёл…, но не…»), отметь это в той же фразе словами «верно», "
        "«правильно», «дұрыс» и поставь этот шаг в начало; остальной текст оставь как есть;\n"
        "- если названное действие и есть ошибка («ты сложил, а нужно вычесть») — верни исходный диагноз "
        "без изменений; вводных заготовок вроде «Давай проверим шаг…» не приставляй;\n"
        "- формулу и объяснение причины из исходного диагноза сохрани; ничего не додумывай."),
}
HARD = _COMMON + MODES[MODE]


def record_view(r: dict) -> dict:
    return {"id": r["id"], "language": r["language"], "task": r["task"],
            "student_answer": r["student_answer"], "diagnosis": r["ref_diagnosis"].strip()}


def build_prompt(batch: list[dict], pairs: list[dict]) -> str:
    ex = ""
    if pairs:
        ex = "Примеры «было → стало»:\n" + "\n".join(
            f"[{p['language']}] было: {p['before']}\n     стало: {p.get('after_final') or p['after']}"
            for p in pairs) + "\n\n"
    return (f"Методичка:\n{rules_text()}\n\n{HARD}\n\n{ex}"
            f"Перепиши поле diagnosis каждой записи. Записи:\n"
            f"{json.dumps([record_view(r) for r in batch], ensure_ascii=False, indent=1)}\n\n"
            'Формат: {"items": [{"id": "...", "diagnosis": "..."}]}')


def rewrite(batch: list[dict], pairs: list[dict]) -> dict[str, str]:
    data = ask(SYSTEM, build_prompt(batch, pairs))
    return {str(i.get("id")): (i.get("diagnosis") or "").strip() for i in data.get("items", [])}


def cmd_pairs() -> None:
    random.seed(7)
    rows = [r for r in load_train() if wrong(r) and r["topic"] not in HOLDOUT]
    picked: list[dict] = []
    for lang in ("ru", "kk"):
        pool = [r for r in rows if r["language"] == lang]
        random.shuffle(pool)
        seen: set[str] = set()
        for subj in ("math", "physics", "chemistry", "informatics") * 4:
            r = next((x for x in pool if x["subject"] == subj and x["topic"] not in seen), None)
            if r and len([p for p in picked if p["language"] == lang]) < 14:
                picked.append(r)
                seen.add(r["topic"])
    out = []
    for lang in ("ru", "kk"):
        batch = [r for r in picked if r["language"] == lang]
        new = rewrite(batch, [])
        for r in batch:
            after = new.get(r["id"], "")
            out.append({"id": r["id"], "language": lang, "subject": r["subject"], "topic": r["topic"],
                        "task": r["task"], "student_answer": r["student_answer"],
                        "before": r["ref_diagnosis"].strip(), "after": after,
                        "check": check(after, r), "after_final": ""})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"pairs_{MODE}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("пар:", len(out), "| оставлено как есть:", sum(1 for p in out if p["check"] == "без изменений"),
          "| не прошли проверки:", sum(1 for p in out if p["check"] not in (None, "без изменений")),
          "| токены:", USAGE)


def cmd_run() -> None:
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    pairs_all = json.loads((OUT / f"pairs_{MODE}.json").read_text(encoding="utf-8"))
    # примеры для промпта: прошедшие проверки и «оставлено как есть» (пример, когда хвалить нечего)
    # Казахские пары с изменённым текстом идут в промпт только после утверждения командой (after_final):
    # черновик DeepSeek с неудачным оборотом иначе размножится на все записи.
    pairs = {lang: [p for p in pairs_all if p["language"] == lang and (
                 p["check"] == "без изменений" or (p["check"] is None and (lang == "ru" or p.get("after_final"))))]
             for lang in ("ru", "kk")}
    pair_ids = {p["id"] for p in pairs_all}
    path = OUT / f"diagnosis_{MODE}.json"
    done: dict[str, dict] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    rows = [r for r in load_train() if wrong(r) and r["id"] not in done]
    if limit:
        rows = rows[:limit]
    by_lang = {lang: [r for r in rows if r["language"] == lang] for lang in ("ru", "kk")}
    batches = [(lang, rs[i:i + 8]) for lang, rs in by_lang.items() for i in range(0, len(rs), 8)]
    print(f"записей {len(rows)}, запросов {len(batches)}, примеров в промпте: ru {len(pairs['ru'])}, kk {len(pairs['kk'])}")

    def one(item: tuple[str, list[dict]]) -> list[tuple[dict, str]]:
        lang, batch = item
        shots = [p for p in pairs[lang] if p["id"] not in {r["id"] for r in batch}]
        try:
            new = rewrite(batch, shots)
        except Exception as exc:  # noqa: BLE001
            print("  пакет не обработан:", exc, file=sys.stderr)
            return []
        return [(r, new.get(r["id"], "")) for r in batch]

    with ThreadPoolExecutor(10) as ex:
        for i, res in enumerate(ex.map(one, batches), 1):
            for r, new in res:
                reason = check(new, r)
                done[r["id"]] = {"diagnosis": new, "ok": reason is None, "reason": reason,
                                 "example": r["id"] in pair_ids}
            if i % 10 == 0 or i == len(batches):
                path.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
                print(f"  {i}/{len(batches)}", flush=True)
    ok = sum(1 for v in done.values() if v["ok"])
    print(f"переписано {len(done)}, прошли проверки {ok} ({ok / max(len(done), 1):.0%}) | токены: {USAGE}")
    reasons: dict[str, int] = {}
    for v in done.values():
        if not v["ok"]:
            k = (v["reason"] or "").split(":")[0]
            reasons[k] = reasons.get(k, 0) + 1
    print("причины отказа:", reasons)


def cmd_sample() -> None:
    random.seed(11)
    done = json.loads((OUT / f"diagnosis_{MODE}.json").read_text(encoding="utf-8"))
    rows = {r["id"]: r for r in load_train()}
    lines = ["# Переписанные диагнозы на вычитку: 30 ru + 30 kk", "",
             "Автор текста «стало» — DeepSeek по методичке `docs/METHODICHKA.md`. Отметьте строки, где "
             "похвала выдумана, ошибка названа иначе или казахский звучит неестественно.", ""]
    for lang, title in (("ru", "Русский"), ("kk", "Қазақша")):
        ids = [i for i, v in done.items() if v["ok"] and rows[i]["language"] == lang]
        random.shuffle(ids)
        lines += [f"## {title}", ""]
        for n, i in enumerate(sorted(ids[:30], key=lambda x: rows[x]["subject"]), 1):
            r = rows[i]
            lines += [f"**{n}. {r['topic']}** (id {i})", "", f"- Задача: {r['task']}",
                      f"- Ответ ученика: {r['student_answer']}", f"- Было: {r['ref_diagnosis'].strip()}",
                      f"- Стало: {done[i]['diagnosis']}", "- Замечание: ", ""]
    out = ROOT / "internal" / "style_sample.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print("файл:", out)


def cmd_templates() -> None:
    """Эталоны повторяют шаблоны: один и тот же диагноз стоит в десятках записей. Сводим переписанное
    к уровню шаблона — один исходный текст → один вариант — и отдаём команде на решение весь список,
    а не выборку. В обучение идёт только то, что команда отметила «ок» или переписала сама."""
    from collections import Counter, defaultdict

    done = json.loads((OUT / f"diagnosis_{MODE}.json").read_text(encoding="utf-8"))
    rows = {r["id"]: r for r in load_train()}
    groups: dict[tuple[str, str], dict] = defaultdict(lambda: {"n": 0, "variants": Counter(), "topic": ""})
    for i, v in done.items():
        r = rows[i]
        g = groups[(r["language"], r["ref_diagnosis"].strip())]
        g["n"] += 1
        g["topic"] = r["topic"]
        if v["ok"]:
            g["variants"][v["diagnosis"]] += 1
    path = OUT / f"templates_{MODE}.json"
    old_dec = {(t["language"], t["before"]): t.get("decision", "") for t in
               json.loads(path.read_text(encoding="utf-8"))} if path.exists() else {}
    out = []
    for (lang, before), g in groups.items():
        if not g["variants"]:
            continue
        after, n_after = g["variants"].most_common(1)[0]
        n_changed = sum(g["variants"].values())
        out.append({"language": lang, "topic": g["topic"], "before": before, "after": after,
                    "records": g["n"], "changed": n_changed, "this_variant": n_after,
                    "other_variants": [v for v, _ in g["variants"].most_common()[1:]],
                    "majority": n_changed * 2 > g["n"],
                    "decision": old_dec.get((lang, before), "")})
    out.sort(key=lambda t: (t["language"] != "ru", not t["majority"], t["topic"]))
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = ["# Педагогический стиль, режим Б: все переписанные диагнозы — на решение команды", "",
             "Эталоны повторяются: один и тот же диагноз стоит в 10–40 записях. Поэтому здесь не выборка, а "
             f"**все {len(out)} разных диагнозов**, которые DeepSeek изменил хотя бы в одной записи "
             "(остальные диагнозы он оставил как есть).", "",
             "Текст «стало» писал DeepSeek по методичке; Claude его не писал и не правил.", "",
             "Что нужно: в строке «Решение» написать **ок**, **нет** или свой вариант фразы. "
             "В обучение попадёт только «ок» и свои варианты; «нет» и пустые строки — остаётся эталон.", "",
             "Пометка «спорно»: DeepSeek изменил этот диагноз меньше чем в половине записей, то есть сам "
             "чаще считал, что хвалить здесь нечего.", ""]
    for lang, title in (("ru", "Русский"), ("kk", "Қазақша")):
        items = [t for t in out if t["language"] == lang]
        lines += [f"## {title} — {len(items)}", ""]
        for n, t in enumerate(items, 1):
            mark = "" if t["majority"] else " — **спорно**"
            lines += [f"**{n}. {t['topic']}**{mark} (изменено в {t['changed']} из {t['records']} записей)", "",
                      f"- Было: {t['before']}", f"- Стало: {t['after']}"]
            lines += [f"- Другой вариант DeepSeek: {v}" for v in t["other_variants"][:2]]
            lines += [f"- Решение: {t['decision']}", ""]
    text = "\n".join(lines)
    (ROOT / "internal").mkdir(exist_ok=True)
    (ROOT / "internal" / f"style_templates_{MODE}.md").write_text(text, encoding="utf-8")
    print(f"шаблонов с изменениями {len(out)}: ru {sum(t['language'] == 'ru' for t in out)}, "
          f"kk {sum(t['language'] == 'kk' for t in out)}; большинством {sum(t['majority'] for t in out)}, "
          f"спорных {sum(not t['majority'] for t in out)}")
    print("файлы:", path, "и", ROOT / "internal" / f"style_templates_{MODE}.md")


if __name__ == "__main__":
    {"pairs": cmd_pairs, "run": cmd_run, "sample": cmd_sample, "templates": cmd_templates}[sys.argv[1]]()
