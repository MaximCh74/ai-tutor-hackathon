#!/usr/bin/env python3
"""Собрать PDF «как пользоваться ИИ-репетитором» из снимков работающей программы.

  python build_usage_pdf.py --app-shots <папка снимков> --out usage.pdf

Верстает HTML и печатает его в PDF через headless Chrome (кириллица + казахские буквы встраиваются).
"""
from __future__ import annotations

import argparse
import base64
import mimetypes
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def img_tag(folder: Path, name: str, cap: str = "") -> str:
    p = folder / name
    if not p.exists():
        return ""
    figcap = f'<figcaption>{cap}</figcaption>' if cap else ""
    return f'<figure><img src="{data_uri(p)}" alt="">{figcap}</figure>'


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--app-shots", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    app = args.app_shots.resolve()

    razbor = img_tag(app, "01_uchenik_razbor.png",
                     "Режим «Ученик»: неверный ответ — разбор с диагнозом, шагами и вопросом «Проверь себя». "
                     "Готовый ответ не показан.")
    verno = img_tag(app, "02_uchenik_verno.png",
                    "Верный ответ — «Верно!», короткое подтверждение и кнопка «Следующая задача».")
    bylo = img_tag(app, "05_bylo_stalo_kaz_celikom.png",
                   "Режим «Жюри», переключатель «Было / Стало»: слева базовая модель без обучения, "
                   "справа наша дообученная. Пример на казахском.")

    doc = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 14mm 15mm 15mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: 'DejaVu Sans', sans-serif; color: #1a1f29; font-size: 11pt; line-height: 1.5; margin: 0; }}
.head {{ border-bottom: 3px solid #1763d6; padding-bottom: 10px; margin-bottom: 16px; }}
.head h1 {{ color: #1763d6; font-size: 20pt; margin: 0 0 4px; }}
.head .sub {{ color: #55607a; font-size: 10.5pt; }}
h2 {{ font-size: 13.5pt; color: #122a52; margin: 18px 0 6px; border-left: 4px solid #1763d6;
      padding-left: 9px; break-after: avoid; }}
p {{ margin: 0 0 8px; }}
ol, ul {{ margin: 4px 0 8px; padding-left: 20px; }}
li {{ margin-bottom: 4px; }}
figure {{ margin: 8px 0 12px; break-inside: avoid; page-break-inside: avoid; }}
figure img {{ width: 100%; border: 1px solid #d3d8e4; border-radius: 6px; display: block; }}
figcaption {{ font-size: 9pt; color: #55607a; margin-top: 5px; }}
.lead {{ background: #f3f6fb; border: 1px solid #dde4f0; border-radius: 8px; padding: 12px 16px; margin-bottom: 4px; }}
.badge {{ display: inline-block; background: #e8f0fd; color: #1763d6; border-radius: 20px;
          padding: 2px 11px; font-size: 9.5pt; font-weight: bold; margin: 2px 4px 2px 0; white-space: nowrap; }}
.tip {{ background: #eef7ef; border: 1px solid #cfe7d2; border-radius: 8px; padding: 10px 14px; margin: 10px 0;
        break-inside: avoid; }}
.tip b {{ color: #1c7a33; }}
.foot {{ margin-top: 16px; color: #55607a; font-size: 9.5pt; border-top: 1px solid #dde4f0; padding-top: 8px; }}
.block {{ break-inside: avoid; }}
</style></head><body>

<div class="head"><h1>ИИ-репетитор — как пользоваться</h1>
<div class="sub">Офлайн-репетитор по математике, физике, химии и информатике. Русский и казахский.
Работает на обычном компьютере без интернета.</div></div>

<div class="lead">
<p><b>Что это.</b> Репетитор не решает задачу за ученика. Он находит ошибку, объясняет её
и подсказывает шаги, а готовый ответ не выдаёт — чтобы ученик дорешал сам. Вся «начинка» —
один файл модели на 459 МБ; интернет и вход в аккаунт не нужны.</p>
<p style="margin:0"><b>Запуск.</b> Откройте ярлык <b>«QALQAN Tutor»</b> на рабочем столе или в меню «Пуск».
Появится маленькое окно программы, а в браузере откроется страница репетитора. В правом верхнем
углу горит зелёный значок <b>«Офлайн»</b> — программа ничего не отправляет в сеть.</p>
</div>

<h2>Экран: три переключателя сверху</h2>
<p>Вся настройка — это верхняя полоса:</p>
<ul>
<li><b>Режим</b> — «Ученик» (для занятия) или «Жюри» (ручной ввод, для учителя и проверки).</li>
<li><b>Предмет</b> — Математика, Физика, Химия, Информатика.</li>
<li><b>Язык</b> — Рус или Қаз. Репетитор отвечает на выбранном языке.</li>
</ul>

<h2>Режим «Ученик» — для занятия</h2>
<ol>
<li>Выберите предмет и язык.</li>
<li>Нажмите <b>«Новая задача»</b> — появится случайная задача по этой теме.</li>
<li>Впишите ответ в поле <b>«Твой ответ…»</b> и нажмите стрелку (или Enter).</li>
</ol>
<p>Если ответ <b>неверный</b> — репетитор даёт разбор: <b>диагноз</b> (в чём ошибка),
<b>шаги</b> к решению и вопрос <b>«Проверь себя»</b>. Правильный ответ при этом не показывается.
Кнопка «Попробовать ещё раз» — ввести ответ заново.</p>
{razbor}
<p class="block">Если ответ <b>верный</b> — «Верно!», короткое подтверждение и кнопка
<b>«Следующая задача»</b>.</p>
{verno}

<h2>Режим «Жюри» — ручной ввод и сравнение</h2>
<p>Здесь можно ввести <b>свою</b> задачу: условие, верный ответ и ответ ученика
(или нажать «Случайный пример»). Кнопка <b>«Спросить репетитора»</b> выдаёт те же три блока —
диагноз, шаги, проверочный вопрос — и подписи: «Ответ не выдан», язык ответа, время, скорость и «Офлайн».</p>
<p>Переключатель <b>«Было / Стало»</b> показывает рядом два ответа: слева — базовая модель
без обучения, справа — наша дообученная. Так видно, что дало обучение.</p>
{bylo}

<div class="tip">
<p style="margin:0 0 4px"><b>Что покрывает репетитор:</b></p>
<span class="badge">149 тем</span>
<span class="badge">4 предмета</span>
<span class="badge">старшая школа и вуз</span>
<span class="badge">русский и казахский</span>
<p style="margin:6px 0 0; font-size:10pt; color:#44506a">Полный список тем — в файле
«Темы_репетитора_для_презентации.pdf».</p>
</div>

<h2>Хорошо знать</h2>
<ul>
<li><b>Всё офлайн.</b> Страница обращается только к самому компьютеру; значок «Офлайн» это подтверждает.
Интернет можно отключить — репетитор продолжит работать.</li>
<li><b>Ответ считает сам компьютер.</b> На слабой машине разбор занимает несколько секунд — это нормально.</li>
<li><b>Выключить</b> репетитор — просто закрыть маленькое окно программы.</li>
</ul>

<div class="foot">Cyber QALQAN Systems · демонстрационная версия · хакатон «AI for Education»</div>
</body></html>"""

    chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")
    if not chrome:
        print("Chrome не найден", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "usage.html"
        src.write_text(doc, encoding="utf-8")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={args.out}", src.as_uri()],
                       check=True, capture_output=True)
    print(f"готово: {args.out} ({args.out.stat().st_size // 1024} КБ)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
