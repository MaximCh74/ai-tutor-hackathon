#!/usr/bin/env python3
"""Собрать PDF-инструкцию по установке ИИ-репетитора на Windows из снимков экрана.

  python build_pdf.py --shots <папка скринов установки> --app-shots <папка снимков программы> --out guide.pdf

Верстает HTML и печатает его в PDF через headless Chrome (кириллица + казахские буквы, шрифты встраиваются).
"""
from __future__ import annotations

import argparse
import base64
import html
import mimetypes
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", type=Path, required=True, help="скрины установки (1-язык.png …)")
    ap.add_argument("--app-shots", type=Path, required=True, help="снимки работающей программы")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--setup-name", default="QALQAN-Tutor-windows-x64-setup.exe")
    ap.add_argument("--setup-size", default="482 МБ")
    args = ap.parse_args()

    shots, app = args.shots.resolve(), args.app_shots.resolve()

    def pick(folder: Path, *names: str) -> Path | None:
        for n in names:
            p = folder / n
            if p.exists():
                return p
        return None

    # (картинка, заголовок шага, текст). Картинки, которых нет, пропускаются.
    steps: list[tuple[Path | None, str, str]] = [
        (None, "Запустите установщик",
         f"Скачайте файл <b>{html.escape(args.setup_name)}</b> ({html.escape(args.setup_size)}) на компьютер "
         "и запустите его двойным щелчком."),
        ("smartscreen", "Если появилось синее окно Windows",
         "Windows может показать синее окно <b>«Система Windows защитила ваш компьютер»</b>. Так Windows "
         "встречает любую программу без цифровой подписи — программа не опасна. Нажмите <b>«Подробнее»</b>, "
         "затем кнопку <b>«Выполнить в любом случае»</b>. В следующий раз это окно не появится."),
        (pick(shots, "1-папка.png", "1-приветствие.png"), "Начало установки",
         "Откроется мастер установки. Папка уже выбрана — просто нажмите <b>«Далее»</b>. Если установщик "
         "спросит язык, сначала выберите «Русский»."),
        (pick(shots, "2-готово.png"), "Всё готово к установке",
         "Нажмите <b>«Установить»</b>. Права администратора не нужны — программа ставится только для вас."),
        (pick(shots, "3-установка.png"), "Идёт установка",
         "Подождите около полуминуты, пока копируются файлы."),
        (pick(shots, "4-завершение.png"), "Готово",
         "Оставьте галочку <b>«Запустить QALQAN Tutor»</b> и нажмите <b>«Завершить»</b> — репетитор откроется сам."),
        (pick(shots, "5-ярлык.png"), "Ярлык на рабочем столе",
         "На рабочем столе и в меню <b>«Пуск»</b> появился ярлык <b>«QALQAN Tutor»</b>. В следующий раз "
         "запускайте репетитор с него."),
        (pick(app, "окна_рус.png", "windows-ru-math.png", "desktop-ru-math.png"), "Как это выглядит",
         "Появится маленькое окно программы, а в браузере откроется страница репетитора. Выберите предмет и "
         "язык, введите ответ — репетитор разберёт ошибку и подскажет шаги, но готовый ответ не покажет. "
         "Чтобы выключить репетитор, закройте окно программы."),
    ]

    blocks = []
    n = 0
    for img, title, text in steps:
        n += 1
        if img == "smartscreen":
            media = ('<div class="smartscreen"><div class="ss-title">🛡 Система Windows защитила ваш компьютер</div>'
                     '<div class="ss-body">Приложение: QALQAN-Tutor-windows-x64-setup.exe<br>'
                     'Издатель: неизвестный издатель</div>'
                     '<div class="ss-links">Подробнее&nbsp;→&nbsp;<b>Выполнить в любом случае</b></div></div>')
        elif isinstance(img, Path):
            media = f'<img src="{data_uri(img)}" alt="">'
        else:
            media = ""
        blocks.append(
            f'<section class="step"><div class="txt"><div class="num">{n}</div>'
            f'<h2>{html.escape(title)}</h2><p>{text}</p></div>'
            f'<div class="pic">{media}</div></section>')

    reqs = """
      <li>Windows 10 или 11, 64 бита.</li>
      <li>Процессор с поддержкой AVX2 (почти все процессоры с 2013 года), 4 ядра.</li>
      <li>4 ГБ оперативной памяти, около 600 МБ свободного места на диске.</li>
      <li>Интернет не нужен — всё работает на самом компьютере.</li>"""

    doc = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 14mm 15mm 16mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: 'DejaVu Sans', sans-serif; color: #1a1f29; font-size: 11pt; line-height: 1.5; margin: 0; }}
.head {{ border-bottom: 3px solid #1763d6; padding-bottom: 10px; margin-bottom: 18px; }}
.head h1 {{ color: #1763d6; font-size: 20pt; margin: 0 0 4px; }}
.head .sub {{ color: #55607a; font-size: 10.5pt; }}
.step {{ display: flex; gap: 16px; align-items: flex-start; margin: 0 0 16px;
         break-inside: avoid; page-break-inside: avoid; }}
.step .txt {{ flex: 0 0 38%; }}
.step .pic {{ flex: 1; }}
.num {{ display: inline-flex; width: 26px; height: 26px; border-radius: 50%; background: #1763d6; color: #fff;
        align-items: center; justify-content: center; font-weight: bold; font-size: 12pt; margin-bottom: 6px; }}
.step h2 {{ font-size: 12.5pt; margin: 2px 0 6px; color: #122a52; }}
.step p {{ margin: 0; }}
.pic img {{ width: 100%; border: 1px solid #d3d8e4; border-radius: 6px; display: block; }}
.smartscreen {{ background: #0b4a8f; color: #fff; border-radius: 6px; padding: 18px 20px; }}
.smartscreen .ss-title {{ font-size: 13pt; font-weight: bold; margin-bottom: 10px; }}
.smartscreen .ss-body {{ font-size: 10pt; opacity: .9; margin-bottom: 14px; }}
.smartscreen .ss-links {{ font-size: 10.5pt; }}
.reqs {{ background: #f3f6fb; border: 1px solid #dde4f0; border-radius: 8px; padding: 12px 16px 12px 18px;
         margin-top: 6px; break-inside: avoid; }}
.reqs h3 {{ margin: 0 0 6px; color: #122a52; font-size: 12pt; }}
.reqs ul {{ margin: 0; padding-left: 18px; }}
.foot {{ margin-top: 14px; color: #55607a; font-size: 9.5pt; border-top: 1px solid #dde4f0; padding-top: 8px; }}
</style></head><body>
<div class="head"><h1>ИИ-репетитор для Windows — установка</h1>
<div class="sub">Как установить программу на школьный компьютер. Интернет не нужен.</div></div>
{''.join(blocks)}
<div class="reqs"><h3>Что нужно компьютеру</h3><ul>{reqs}</ul></div>
<div class="reqs"><h3>Как удалить</h3><ul>
<li>«Пуск» → «Параметры» → «Приложения» → найдите «QALQAN Tutor» → «Удалить».</li>
<li>Программа ставилась без прав администратора, удаляется так же, следов не оставляет.</li></ul></div>
<div class="foot">Cyber QALQAN Systems · демонстрационная версия · хакатон «AI for Education»</div>
</body></html>"""

    chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")
    if not chrome:
        print("Chrome не найден", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "guide.html"
        src.write_text(doc, encoding="utf-8")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={args.out}", src.as_uri()],
                       check=True, capture_output=True)
    print(f"готово: {args.out} ({args.out.stat().st_size // 1024} КБ)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
