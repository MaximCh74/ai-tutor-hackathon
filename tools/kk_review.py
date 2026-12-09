"""Вычитка казахских диагнозов командой: выгрузка шаблонов из открытого train.csv.

  .venv/bin/python tools/kk_review.py export   # -> data/kk_review/вычитка_казахский.txt и templates.json

Эталонные диагнозы организаторов повторяются: у одной темы и одного типа ошибки формулировка одна,
меняются только подставленные значения (числа, химический элемент, формула). Шаблон — это
(тема, тип ошибки, верен ли ответ ученика); меняющиеся места заменены на {A}, {B}, {C}.
Команда пишет свой вариант в строке «СТАЛО:». Тексты пишут люди; скрипт ничего не переписывает
и train.csv не меняет.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "kk_review"
TXT = OUT / "вычитка_казахский.txt"
TAIL = ".,;:!?»)"
LETTERS = "ABCDEFGH"
SUBJECTS = {"math": "математика", "physics": "физика", "chemistry": "химия", "informatics": "информатика"}

HEADER = """ВЫЧИТКА КАЗАХСКИХ ДИАГНОЗОВ
Здесь все разные формулировки диагнозов на казахском из открытого train.csv.
Шаблонов: {n}. Казахских записей, в которые они входят: {recs}.

Как заполнять
1. В строке «СТАЛО:» напишите свой вариант — проще и живее. Пустая строка = оставить как есть.
2. Научные термины, формулы и обозначения не меняем.
3. {{A}}, {{B}}, {{C}} — места, куда в каждой записи подставится своё значение (число, элемент, формула).
   Сохраните их все, как написаны. Окончания к ним не приписывайте: значения разные.
4. Обращение «сен». Одно–два предложения.
5. Верный ответ задачи числом не называем.
6. Строки «===», «ТЕМА», «RU», «БЫЛО», «ПРИМЕР» не меняйте: по ним вариант подставляется в записи.

«RU» — как тот же диагноз звучит в русских записях, для сверки смысла.
«ПРИМЕР» — как шаблон выглядит с подставленными значениями.
"""


def skeleton(texts: list[str]) -> tuple[str, dict[str, list[str]]] | None:
    """Общий шаблон набора фраз: слова, одинаковые у всех, остаются; разные становятся {A}, {B}…
    Возвращает (шаблон, {фраза: значения}) или None, если фразы различаются числом слов."""
    toks = [t.split() for t in texts]
    if len({len(t) for t in toks}) != 1:
        return None
    out, slots = [], {t: [] for t in texts}
    for pos in range(len(toks[0])):
        col = [t[pos] for t in toks]
        if len(set(col)) == 1:
            out.append(col[0])
            continue
        tail = ""
        while all(c and c[-1] in TAIL for c in col) and len({c[-1] for c in col}) == 1:
            tail = col[0][-1] + tail
            col = [c[:-1] for c in col]
        out.append("{" + LETTERS[len(slots[texts[0]])] + "}" + tail)
        for text, value in zip(texts, col):
            slots[text].append(value)
    return " ".join(out), slots


def fill(template: str, values: list[str]) -> str:
    for letter, value in zip(LETTERS, values):
        template = template.replace("{" + letter + "}", value)
    return template


def cmd_export() -> None:
    with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    groups: dict[tuple, dict[str, Counter]] = defaultdict(lambda: {"ru": Counter(), "kk": Counter()})
    subject = {}
    for r in rows:
        key = (r["topic"], r["error_type"], r["is_correct"])
        groups[key][r["language"]][r["ref_diagnosis"].strip()] += 1
        subject[r["topic"]] = r["subject"]

    templates = []
    for key in sorted(groups, key=lambda k: (subject[k[0]], k[0], k[2] == "true", k[1])):
        g = groups[key]
        kk_texts = sorted(g["kk"])
        sk = skeleton(kk_texts)
        parts = [(sk[0], kk_texts, sk[1])] if sk else [(t, [t], {t: []}) for t in kk_texts]
        ru_sk = skeleton(sorted(g["ru"]))
        ru = ru_sk[0] if ru_sk else g["ru"].most_common(1)[0][0]
        for tpl, texts, slots in parts:
            templates.append({
                "id": f"{len(templates) + 1:03d}", "subject": subject[key[0]], "topic": key[0],
                "error_type": key[1], "student_right": key[2] == "true",
                "records": sum(g["kk"][t] for t in texts), "before": tpl, "ru": ru,
                "example": g["kk"].most_common(1)[0][0] if "{A}" in tpl else "",
                "slots": slots,
            })

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "templates.json").write_text(json.dumps(templates, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [HEADER.format(n=len(templates), recs=sum(t["records"] for t in templates))]
    for t in templates:
        who = "ученик прав" if t["student_right"] else "ученик ошибся"
        lines += [f"=== {t['id']} ===",
                  f"ТЕМА: {SUBJECTS.get(t['subject'], t['subject'])} · {t['topic']} · {who} · "
                  f"записей: {t['records']}",
                  f"RU: {t['ru']}", f"БЫЛО: {t['before']}"]
        if t["example"]:
            lines.append(f"ПРИМЕР: {t['example']}")
        lines += ["СТАЛО: ", ""]
    TXT.write_text("\n".join(lines), encoding="utf-8-sig")  # с BOM: Блокнот Windows не ломает буквы

    for t in templates:  # шаблон с подставленными значениями обязан дать исходную фразу буква в букву
        for text, values in t["slots"].items():
            assert fill(t["before"], values) == text, (t["id"], text)
    kk_unique = {r["ref_diagnosis"].strip() for r in rows if r["language"] == "kk"}
    covered = {text for t in templates for text in t["slots"]}
    print(f"шаблонов {len(templates)} (с подстановками {sum(1 for t in templates if t['example'])}), "
          f"казахских записей {sum(t['records'] for t in templates)}, "
          f"разных формулировок {len(kk_unique)}, покрыто {len(kk_unique & covered)}")
    print("файл:", TXT)


if __name__ == "__main__":
    {"export": cmd_export}[sys.argv[1] if len(sys.argv) > 1 else "export"]()
