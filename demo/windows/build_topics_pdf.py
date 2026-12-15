#!/usr/bin/env python3
"""Собрать PDF «Темы ИИ-репетитора» из data/cards/topics.json для презентации.

  python build_topics_pdf.py --topics <путь к topics.json> --out topics.pdf [--txt topics.txt]

Верстает HTML и печатает его в PDF через headless Chrome (кириллица + казахские буквы встраиваются).
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SUBJ = [
    ("math", "Математика"),
    ("physics", "Физика"),
    ("chemistry", "Химия"),
    ("informatics", "Информатика"),
]
LEVELS = [("старшая школа", "Старшая школа"), ("вуз", "Вуз")]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topics", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--txt", type=Path)
    args = ap.parse_args()

    topics = json.loads(args.topics.read_text(encoding="utf-8"))
    total = len(topics)

    def cap(s: str) -> str:
        return s[:1].upper() + s[1:] if s else s

    # ---- PDF ----
    sections = []
    for key, name in SUBJ:
        items = [t for t in topics if t.get("subject") == key]
        sec = [f'<section class="subj"><h2>{html.escape(name)} '
               f'<span class="cnt">{len(items)}</span></h2>']
        for lvl_key, lvl_name in LEVELS:
            li = [cap(t["topic_ru"]) for t in items if t.get("level") == lvl_key]
            if not li:
                continue
            sec.append(f'<h3>{html.escape(lvl_name)} <span class="cnt2">{len(li)}</span></h3>')
            lis = "".join(f"<li>{html.escape(x)}</li>" for x in li)
            sec.append(f'<ul class="cols">{lis}</ul>')
        sec.append("</section>")
        sections.append("".join(sec))

    doc = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 13mm 14mm 14mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: 'DejaVu Sans', sans-serif; color: #1a1f29; font-size: 10pt; line-height: 1.45; margin: 0; }}
.head {{ border-bottom: 3px solid #1763d6; padding-bottom: 10px; margin-bottom: 14px; }}
.head h1 {{ color: #1763d6; font-size: 19pt; margin: 0 0 4px; }}
.head .sub {{ color: #55607a; font-size: 10pt; }}
.summary {{ background: #f3f6fb; border: 1px solid #dde4f0; border-radius: 8px; padding: 12px 16px;
            margin-bottom: 16px; }}
.summary .nums {{ margin-bottom: 7px; }}
.badge {{ display: inline-block; background: #e8f0fd; color: #1763d6; border-radius: 20px;
          padding: 3px 12px; font-size: 10pt; font-weight: bold; margin: 2px 5px 2px 0; white-space: nowrap; }}
.summary p {{ margin: 0; font-size: 9.7pt; color: #44506a; }}
.subj {{ break-inside: avoid-page; margin-bottom: 14px; }}
h2 {{ font-size: 13.5pt; color: #fff; background: #1763d6; border-radius: 6px;
      padding: 6px 12px; margin: 0 0 8px; break-after: avoid; }}
h2 .cnt {{ float: right; font-weight: normal; opacity: .9; }}
h3 {{ font-size: 11pt; color: #122a52; margin: 9px 0 4px; break-after: avoid;
      border-bottom: 1px solid #dde4f0; padding-bottom: 2px; }}
h3 .cnt2 {{ color: #8792a8; font-weight: normal; font-size: 9.5pt; }}
ul.cols {{ column-count: 2; column-gap: 22px; margin: 0 0 2px; padding-left: 18px; font-size: 9.6pt; }}
ul.cols li {{ margin-bottom: 2.5px; break-inside: avoid; }}
.foot {{ margin-top: 12px; color: #55607a; font-size: 9pt; border-top: 1px solid #dde4f0; padding-top: 8px; }}
</style></head><body>

<div class="head"><h1>Темы ИИ-репетитора</h1>
<div class="sub">Полный перечень тем, по которым репетитор ставит задачи и разбирает ошибки.</div></div>

<div class="summary">
<div class="nums">
<span class="badge">{total} тем</span>
<span class="badge">4 предмета</span>
<span class="badge">старшая школа и вуз</span>
<span class="badge">русский и казахский</span>
</div>
<p>Репетитор не привязан к одному классу: от школьной программы до вузовских курсов,
на двух языках. Каждую тему он умеет ставить задачей, проверять ответ и разбирать ошибку —
без интернета, на обычном компьютере.</p>
</div>

{''.join(sections)}

<div class="foot">Cyber QALQAN Systems · демонстрационная версия · хакатон «AI for Education»</div>
</body></html>"""

    chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")
    if not chrome:
        print("Chrome не найден", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "topics.html"
        src.write_text(doc, encoding="utf-8")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={args.out}", src.as_uri()],
                       check=True, capture_output=True)
    print(f"готово: {args.out} ({args.out.stat().st_size // 1024} КБ)")

    # ---- TXT ----
    if args.txt:
        lines = ["Темы ИИ-репетитора",
                 "",
                 f"{total} тем · 4 предмета · старшая школа и вуз · русский и казахский.",
                 "Полный перечень тем, по которым репетитор ставит задачи и разбирает ошибки.",
                 ""]
        for key, name in SUBJ:
            items = [t for t in topics if t.get("subject") == key]
            lines.append("")
            lines.append(f"=== {name.upper()} ({len(items)}) ===")
            for lvl_key, lvl_name in LEVELS:
                li = [cap(t["topic_ru"]) for t in items if t.get("level") == lvl_key]
                if not li:
                    continue
                lines.append(f"-- {lvl_name} ({len(li)}):")
                lines.extend(f"   • {x}" for x in li)
        lines += ["", "Cyber QALQAN Systems · демонстрационная версия · хакатон «AI for Education»", ""]
        args.txt.write_text("\n".join(lines), encoding="utf-8")
        print(f"готово: {args.txt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
