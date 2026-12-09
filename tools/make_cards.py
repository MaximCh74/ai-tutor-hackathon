"""Офлайн-справочник: карточки «тема → правило/формула → типичная ошибка» (ru + kk).

Автор карточек — открытая модель DeepSeek через API (не Claude: карточки попадают в промпты
обучения). Ключ — ~/.config/ai-tutor/deepseek_key (в репозиторий не кладётся).

  .venv/bin/python tools/make_cards.py topics   # список тем -> data/cards/topics.json
  .venv/bin/python tools/make_cards.py cards    # карточки   -> data/cards/cards.json
  .venv/bin/python tools/make_cards.py shorten  # сжать правило и ошибку до ~60 токенов (полные — в *_long)

Честность проверки: карточки пишутся только по названию темы. Для 40 тем обучения модели
дополнительно сообщается метка типа ошибки из открытого train.csv (error_type); для 5 отложенных
тем и всех новых тем — только название, без записей и меток.
В карточках нет ответов конкретных задач — только правила.
"""

from __future__ import annotations

import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "cards"
KEY = (Path.home() / ".config" / "ai-tutor" / "deepseek_key").read_text().strip()
MODEL = "deepseek-v4-pro"
VALID_TOPICS = {
    "КПД цикла Карно", "формула Байеса", "законы Фарадея", "маска подсети",
    "интегрирование по частям",
}
SUBJECTS = {"math": "математика", "physics": "физика", "chemistry": "химия", "informatics": "информатика"}


def ask(system: str, user: str, temperature: float = 0.3) -> dict:
    for attempt in range(4):
        try:
            r = requests.post("https://api.deepseek.com/chat/completions", timeout=180, headers={
                "Authorization": f"Bearer {KEY}"}, json={
                "model": MODEL, "temperature": temperature,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
            r.raise_for_status()
            return json.loads(r.json()["choices"][0]["message"]["content"])
        except Exception as exc:  # noqa: BLE001
            print(f"  повтор {attempt + 1}: {exc}", file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("DeepSeek не ответил")


def train_topics() -> dict[str, dict]:
    out: dict[str, dict] = {}
    with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t = out.setdefault(r["topic"], {"topic_ru": r["topic"], "subject": r["subject"],
                                            "level": r["level"], "error_types": set()})
            if r["error_type"]:
                t["error_types"].add(r["error_type"])
    return out


def cmd_topics() -> None:
    known = train_topics()
    OUT.mkdir(parents=True, exist_ok=True)
    result = []
    for subj, name in SUBJECTS.items():
        have = [t for t, v in known.items() if v["subject"] == subj]
        data = ask(
            "Ты методист по школьной и вузовской программе. Отвечай только JSON.",
            f"Предмет: {name}. Уровень: 11 класс (программа ЕНТ Казахстана) и первый курс вуза "
            f"(оглавления учебников OpenStax: Calculus, University Physics, Chemistry 2e; для информатики — "
            f"программа ЕНТ по информатике и вводный курс программирования и алгоритмов).\n"
            f"Уже есть темы: {json.dumps(have, ensure_ascii=False)}.\n"
            f"Составь 26 ДРУГИХ тем этого предмета, по которым бывают расчётные задачи с одним "
            f"вычисляемым ответом (число, дробь, интервал или короткая строка). Темы конкретные, "
            f"узкие, как в списке выше, не повторяют его. Формат: "
            f'{{"topics": [{{"topic_ru": "...", "level": "старшая школа" или "вуз"}}]}}')
        for t in data["topics"]:
            if t["topic_ru"] not in known:
                result.append({"topic_ru": t["topic_ru"], "subject": subj, "level": t.get("level", ""),
                               "source": "new"})
        print(subj, len(data["topics"]))
    for t, v in known.items():
        result.append({"topic_ru": t, "subject": v["subject"], "level": v["level"],
                       "source": "holdout" if t in VALID_TOPICS else "train",
                       "error_types": sorted(v["error_types"]) if t not in VALID_TOPICS else []})
    (OUT / "topics.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("тем всего:", len(result))


CARD_SYSTEM = (
    "Ты опытный учитель и методист, свободно пишешь по-русски и по-казахски с официальной "
    "казахской школьной терминологией. Пишешь краткие справочные карточки для ИИ-репетитора. "
    "Отвечай только JSON.")


def card_prompt(t: dict) -> str:
    hint = ""
    if t.get("error_types"):
        hint = (f"\nВ открытых данных типичная ошибка по этой теме помечена так: "
                f"{', '.join(t['error_types'])} (английская метка). Опиши именно её.")
    return (
        f"Тема: «{t['topic_ru']}». Предмет: {SUBJECTS[t['subject']]}. Уровень: {t.get('level', '')}.{hint}\n"
        "Напиши карточку:\n"
        "- topic_kk — название темы по-казахски;\n"
        "- keywords_ru / keywords_kk — 6–10 слов и коротких сочетаний, которые встречаются в условиях "
        "задач этой темы (в начальной форме);\n"
        "- rule_ru / rule_kk — ключевое правило или формула темы, одно-два предложения, не длиннее "
        "35 слов, с формулой в текстовом виде;\n"
        "- error_ru / error_kk — самая типичная ошибка ученика по теме, одно предложение до 25 слов.\n"
        "Никаких конкретных чисел-ответов. Казахский — грамотный, со школьными терминами, без русских "
        "слов, кроме общепринятых (формула, энергия и т. п.).\n"
        'Формат: {"topic_kk": "", "keywords_ru": [], "keywords_kk": [], "rule_ru": "", "rule_kk": "", '
        '"error_ru": "", "error_kk": ""}')


def cmd_cards() -> None:
    topics = json.loads((OUT / "topics.json").read_text(encoding="utf-8"))
    path = OUT / "cards.json"
    done = {c["topic_ru"]: c for c in json.loads(path.read_text(encoding="utf-8"))} if path.exists() else {}
    todo = [t for t in topics if t["topic_ru"] not in done]
    print(f"карточек есть {len(done)}, писать {len(todo)}")

    def one(t: dict) -> dict:
        c = ask(CARD_SYSTEM, card_prompt(t), temperature=0.2)
        return {"topic_ru": t["topic_ru"], "subject": t["subject"], "level": t.get("level", ""),
                "source": t["source"], **{k: c.get(k) for k in (
                    "topic_kk", "keywords_ru", "keywords_kk", "rule_ru", "rule_kk", "error_ru", "error_kk")}}

    with ThreadPoolExecutor(6) as ex:
        for i, c in enumerate(ex.map(one, todo), 1):
            done[c["topic_ru"]] = c
            if i % 10 == 0:
                path.write_text(json.dumps(list(done.values()), ensure_ascii=False, indent=1), encoding="utf-8")
                print(f"  {i}/{len(todo)}")
    cards = sorted(done.values(), key=lambda c: (c["subject"], c["source"], c["topic_ru"]))
    path.write_text(json.dumps(cards, ensure_ascii=False, indent=1), encoding="utf-8")
    print("карточек:", len(cards))


SHORT_SYSTEM = (
    "Ты редактор справочника для ИИ-репетитора. Сжимаешь текст, сохраняя формулу и официальные "
    "школьные термины. Казахский — грамотный, без русских слов. Отвечай только JSON.")


def cmd_shorten() -> None:
    path = OUT / "cards.json"
    cards = json.loads(path.read_text(encoding="utf-8"))
    todo = [c for c in cards if "rule_ru_long" not in c]
    print(f"сжать {len(todo)} из {len(cards)}")

    def one(c: dict) -> dict:
        src = {k: c[k] for k in ("rule_ru", "rule_kk", "error_ru", "error_kk")}
        r = ask(SHORT_SYSTEM,
                f"Тема: «{c['topic_ru']}» / «{c.get('topic_kk', '')}».\n"
                f"Исходная карточка: {json.dumps(src, ensure_ascii=False)}\n"
                "Сожми: rule — только ключевая формула или правило, не длиннее 14 слов (формула "
                "считается за одно слово); error — типичная ошибка, не длиннее 10 слов. Тот же смысл "
                "в обоих языках, никаких чисел-ответов.\n"
                'Формат: {"rule_ru": "", "rule_kk": "", "error_ru": "", "error_kk": ""}', temperature=0.1)
        out = dict(c)
        for k in ("rule_ru", "rule_kk", "error_ru", "error_kk"):
            if r.get(k):
                out[f"{k}_long"] = c[k]
                out[k] = r[k].strip()
        return out

    by = {c["topic_ru"]: c for c in cards}
    with ThreadPoolExecutor(6) as ex:
        for i, c in enumerate(ex.map(one, todo), 1):
            by[c["topic_ru"]] = c
            if i % 20 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    path.write_text(json.dumps([by[c["topic_ru"]] for c in cards], ensure_ascii=False, indent=1), encoding="utf-8")
    print("готово")


if __name__ == "__main__":
    {"topics": cmd_topics, "cards": cmd_cards, "shorten": cmd_shorten}[sys.argv[1]]()
