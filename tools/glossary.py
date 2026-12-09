"""Глоссарий терминов ru→kk из termincom.kz (государственная терминологическая база).

  .venv/bin/python tools/glossary.py fetch   # запросы по ключевым словам карточек -> data/glossary/ru_kk.json
  .venv/bin/python tools/glossary.py check   # сверка казахских карточек с глоссарием

Берём только утверждённые термины («Бекітілген») по нашим отраслям; из нескольких вариантов —
точное совпадение русского термина, затем самый свежий год. Термины — факты из открытой базы,
тексты учебников не копируются.
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "glossary" / "ru_kk.json"
CARDS = ROOT / "data" / "cards" / "cards.json"
FIELDS = ("математ", "физик", "хими", "информат", "есептеу", "техника")
_ROW = re.compile(r'<tr class="[^"]*">\s*<td>\d+</td>\s*<td class="term-kz">(.*?)</td>\s*<td>(.*?)</td>'
                  r'\s*<td>(.*?)</td>\s*<td>(.*?)</td>', re.S)


def clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower().replace("ё", "е")).strip()


def search(term: str, session: requests.Session) -> list[dict]:
    url = "https://termincom.kz/search/?termin=" + urllib.parse.quote(term)
    r = session.get(url, timeout=30)
    r.raise_for_status()
    rows = []
    for kz, ru, field, year in _ROW.findall(r.text):
        approved = "Бекітілген" in kz
        kz = clean(re.sub(r'<span class="approved-term-badge">.*?</span>', "", kz, flags=re.S))
        kz = re.sub(r"\s*\((матем|физ|хим|информ)[^)]*\)\s*$", "", kz).strip()
        rows.append({"kk": kz, "ru": clean(ru), "field": clean(field), "year": clean(year),
                     "approved": approved})
    return rows


def best(term: str, rows: list[dict]) -> dict | None:
    t = norm(term)
    good = [r for r in rows if r["approved"] and norm(r["ru"]) == t
            and (not r["field"] or r["field"] == "-" or any(f in r["field"].lower() for f in FIELDS))]
    if not good:
        return None

    def year(r: dict) -> int:
        ys = re.findall(r"\d{4}", r["year"])
        return int(ys[-1]) if ys else 0

    good.sort(key=lambda r: (any(f in r["field"].lower() for f in FIELDS), year(r)), reverse=True)
    return good[0]


def cmd_fetch() -> None:
    cards = json.loads(CARDS.read_text(encoding="utf-8"))
    terms = sorted({k.strip() for c in cards for k in (c.get("keywords_ru") or [])
                    if 1 <= len(k.split()) <= 3})
    have = {g["query"]: g for g in json.loads(OUT.read_text(encoding="utf-8"))} if OUT.exists() else {}
    todo = [t for t in terms if t not in have]
    print(f"терминов {len(terms)}, уже есть {len(have)}, запросить {len(todo)}")
    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0 (glossary builder)"
    for i, t in enumerate(todo, 1):
        try:
            b = best(t, search(t, session))
        except Exception as exc:  # noqa: BLE001
            print("  ошибка", t, exc, file=sys.stderr)
            time.sleep(5)
            continue
        have[t] = {"query": t, **(b or {"kk": None})}
        if i % 25 == 0:
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_text(json.dumps(list(have.values()), ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  {i}/{len(todo)}", flush=True)
        time.sleep(0.8)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(sorted(have.values(), key=lambda g: g["query"]), ensure_ascii=False, indent=1),
                   encoding="utf-8")
    found = sum(1 for g in have.values() if g.get("kk"))
    print(f"найдено утверждённых: {found} из {len(have)}")


def cmd_check() -> None:
    """Термины глоссария, у которых в казахской карточке стоит не официальный вариант."""
    gl = {norm(g["query"]): g["kk"] for g in json.loads(OUT.read_text(encoding="utf-8")) if g.get("kk")}
    cards = json.loads(CARDS.read_text(encoding="utf-8"))
    bad = 0
    for c in cards:
        kk_text = norm(" ".join([c.get("rule_kk", ""), c.get("error_kk", ""), *(c.get("keywords_kk") or [])]))
        for k in c.get("keywords_ru") or []:
            kk = gl.get(norm(k))
            if not kk:
                continue
            stem = norm(kk).split()[0][:5]
            if stem not in kk_text:
                bad += 1
                print(f"{c['topic_ru'][:40]:40s} | {k} -> {kk} | в карточке: {', '.join(c.get('keywords_kk') or [])[:80]}")
    print("расхождений:", bad)


if __name__ == "__main__":
    {"fetch": cmd_fetch, "check": cmd_check}[sys.argv[1]]()
