"""Вычитка казахских диагнозов командой: выгрузка шаблонов из открытого train.csv.

  .venv/bin/python tools/kk_review.py export [N]      # -> data/kk_review/вычитка_казахский.txt (N самых частых
                                                      #    шаблонов, по умолчанию 20) и templates.json (все)
  .venv/bin/python tools/kk_review.py check [файл]    # проверить заполненный командой файл, ничего не меняя

Эталонные диагнозы организаторов повторяются: у одной темы и одного типа ошибки формулировка одна,
меняются только подставленные значения (числа, химический элемент, формула). Шаблон — это
(тема, тип ошибки, верен ли ответ ученика); меняющиеся места заменены на {A}, {B}, {C}.
Команда пишет свой вариант в строке «СТАЛО:». Тексты пишут люди; скрипт ничего не переписывает
и train.csv не меняет.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app import guard  # noqa: E402
OUT = ROOT / "data" / "kk_review"
TXT = OUT / "вычитка_казахский.txt"
TAIL = ".,;:!?»)"
LETTERS = "ABCDEFGH"
SUBJECTS = {"math": "математика", "physics": "физика", "chemistry": "химия", "informatics": "информатика"}

HEADER = """ВЫЧИТКА КАЗАХСКИХ ДИАГНОЗОВ
Здесь {n} самых частых формулировок диагнозов на казахском из открытого train.csv (всего их {total}).
Они стоят в {recs} из {all_recs} казахских записей — это {share} %.

Как заполнять
1. В строке «СТАЛО:» напишите свой вариант — проще и живее. Пустая строка = оставить как есть.
2. Научные термины, формулы и обозначения не меняем.
3. Обращение «сен». Одно–два предложения.
4. Верный ответ задачи числом не называем.
5. Если в тексте есть {{A}}, {{B}}, {{C}} — это места, куда в каждой записи подставится своё значение.
   Сохраните их как написаны, окончания к ним не приписывайте.
6. Строки «===», «ТЕМА», «RU», «БЫЛО», «ПРИМЕР» не меняйте: по ним вариант подставляется в записи.

«RU» — как тот же диагноз звучит в русских записях, для сверки смысла.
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
    top_n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    all_recs = sum(t["records"] for t in templates)
    top = sorted(templates, key=lambda t: (-t["records"], t["id"]))[:top_n]
    top_recs = sum(t["records"] for t in top)
    lines = [HEADER.format(n=len(top), total=len(templates), recs=top_recs, all_recs=all_recs,
                           share=f"{100 * top_recs / all_recs:.0f}")]
    for t in top:
        who = "ученик прав" if t["student_right"] else "ученик ошибся"
        lines += [f"=== {t['id']} ===",
                  f"ТЕМА: {SUBJECTS.get(t['subject'], t['subject'])} · {t['topic']} · {who} · "
                  f"записей: {t['records']} ({100 * t['records'] / all_recs:.1f} %)",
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
    print(f"в файле {len(top)} самых частых: {top_recs} из {all_recs} казахских записей "
          f"({100 * top_recs / all_recs:.0f} %), ученик ошибся — {sum(not t['student_right'] for t in top)}, "
          f"с подстановками — {sum(1 for t in top if t['example'])}")
    print("файл:", TXT)


def parse_review(path: Path) -> dict[str, dict]:
    """Блоки «=== 001 ===» из файла вычитки: {номер: {"before": …, "new": …}}. Пустое «СТАЛО» и «ок» —
    оставить как есть."""
    parts = re.split(r"^=== *(\d{3}) *=== *$", path.read_text(encoding="utf-8-sig"), flags=re.M)
    out = {}
    for num, body in zip(parts[1::2], parts[2::2]):
        was = re.search(r"^БЫЛО:(.*)$", body, flags=re.M)
        m = re.search(r"^СТАЛО:(.*)\Z", body, flags=re.M | re.S)
        new = " ".join(m.group(1).split()) if m else ""
        if new.lower().strip(" .!") in ("ок", "ok", "ок, как есть", "-", "—", "как есть"):
            new = ""
        out[num] = {"before": was.group(1).strip() if was else None, "new": new}
    return out


def _formula_tokens(text: str) -> set[str]:
    """Обозначения и формулы: слова с латиницей, цифрами или математическими знаками."""
    return {t.strip(TAIL + "«(") for t in text.split()
            if re.search(r"[A-Za-z0-9=/^√∫⌊⌈λα₀-₉⁰-⁹²³⁺⁻·]", t) and "{" not in t} - {""}


def review_problems(tpl: dict, new: str, rows: list[dict]) -> tuple[list[str], list[str]]:
    """(ошибки, замечания). С ошибкой вариант в записи не подставляется."""
    errors, notes = [], []
    need = set(re.findall(r"\{([A-H])\}", tpl["before"]))
    have = set(re.findall(r"\{([A-H])\}", new))
    if need != have:
        errors.append(f"подстановки: нужны {sorted(need) or 'никакие'}, в варианте {sorted(have) or 'нет'}")
    if re.search(r"[{}]", re.sub(r"\{[A-H]\}", "", new)):
        errors.append("лишние фигурные скобки")
    plain = re.sub(r"\{[A-H]\}", " ", new)
    if guard.lang_problem(plain, "kk"):
        errors.append(f"язык: {guard.lang_problem(plain, 'kk')}")
    old_nums = {n.value for n in guard.numbers_in(re.sub(r"\{[A-H]\}", " ", tpl["before"]))}
    extra = sorted({str(n.value) for n in guard.numbers_in(plain) if n.value not in old_nums})
    if extra:
        errors.append(f"новые числа: {', '.join(extra)}")
    lost = sorted(_formula_tokens(tpl["before"]) - _formula_tokens(new))
    if lost:
        notes.append(f"нет обозначений из эталона: {', '.join(lost)}")
    if len([x for x in re.split(r"(?<=[.!?])\s+", new) if x]) > 2:
        notes.append("больше двух предложений")
    if len(new.split()) > 1.6 * len(tpl["before"].split()) + 3:
        notes.append(f"длиннее эталона: {len(new.split())} слов против {len(tpl['before'].split())}")
    if re.search(r"\bсіз", new.lower()):
        notes.append("обращение на «сіз»")
    if not errors:
        leaks = old_leaks = 0
        for r in rows:
            values = tpl["slots"][r["ref_diagnosis"].strip()]
            if guard.leak_reason(fill(new, values), r["correct_answer"], r["task"]):
                leaks += 1
                old_leaks += bool(guard.leak_reason(r["ref_diagnosis"], r["correct_answer"], r["task"]))
        if leaks > old_leaks:
            errors.append(f"утечка верного ответа в {leaks} из {len(rows)} записей (в эталоне — в {old_leaks})")
        elif leaks:
            notes.append(f"число из ответа есть и в эталоне ({leaks} записей)")
    return errors, notes


def cmd_check() -> None:
    path = Path(sys.argv[2]) if len(sys.argv) > 2 else TXT
    templates = {t["id"]: t for t in json.loads((OUT / "templates.json").read_text(encoding="utf-8"))}
    with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
        kk_rows = [r for r in csv.DictReader(f) if r["language"] == "kk"]
    by_text = defaultdict(list)
    for r in kk_rows:
        by_text[r["ref_diagnosis"].strip()].append(r)

    review = parse_review(path)
    missing = sorted(set(templates) - set(review))
    good, bad, same, records = [], [], 0, 0
    for num, item in sorted(review.items()):
        tpl = templates.get(num)
        if tpl is None:
            bad.append((num, ["такого номера нет в выгрузке"], [], item["new"]))
            continue
        if not item["new"] or item["new"] == tpl["before"]:
            same += 1
            continue
        rows = [r for text in tpl["slots"] for r in by_text[text]]
        errors, notes = review_problems(tpl, item["new"], rows)
        if item["before"] != tpl["before"]:
            notes.append("строка «БЫЛО» изменена — сверено по номеру блока")
        (bad if errors else good).append((num, errors, notes, item["new"]))
        records += 0 if errors else len(rows)
    print(f"блоков в файле {len(review)}, без изменений {same}, новых вариантов {len(good) + len(bad)}: "
          f"прошли проверки {len(good)} (записей {records}), с ошибками {len(bad)}")
    if missing:
        print(f"шаблонов, которых нет в файле (остаются как есть): {len(missing)}")
    for title, items in (("НЕ ПРОШЛИ", bad), ("ПРОШЛИ, но с замечаниями", [g for g in good if g[2]])):
        if items:
            print(f"\n{title}:")
        for num, errors, notes, new in items:
            print(f"  {num} {templates[num]['topic'] if num in templates else ''}: "
                  f"{'; '.join(errors + notes)}\n      {new}")


if __name__ == "__main__":
    {"export": cmd_export, "check": cmd_check}[sys.argv[1] if len(sys.argv) > 1 else "export"]()
