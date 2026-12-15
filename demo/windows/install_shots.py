#!/usr/bin/env python3
"""Снимки экрана самого процесса установки — для PDF-инструкции учителю.

Запускает настоящий установщик `QALQAN-Tutor-windows-x64-setup.exe` на Windows-машине GitHub Actions,
проходит мастер Inno Setup по шагам (мышью и клавиатурой управляет pywinauto, а не человек) и снимает
весь экран на каждом шаге: выбор языка → приветствие → готовность → установка → завершение, плюс
рабочий стол с появившимся ярлыком. Это не проверка сборки, а картинки для инструкции.

  python demo/windows/install_shots.py --setup "...\\QALQAN-Tutor-windows-x64-setup.exe" --out build/shots

Только Windows. Тексты кнопок — русского перевода Inno Setup (в мастере выбираем русский язык).
"""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

USER32 = (
    "Add-Type -Namespace Win -Name U -MemberDefinition '"
    '[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindow(string cls, string name); '
    '[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindowEx(IntPtr parent, '
    'IntPtr after, string cls, string name); '
    "[DllImport(\"user32.dll\")] public static extern bool ShowWindow(IntPtr h, int cmd);'\n"
)


def note(text: str) -> None:
    print(f"[install-shots] {text}", flush=True)


def run_ps(script: str, timeout: float = 120) -> subprocess.CompletedProcess:
    encoded = base64.b64encode(("$ProgressPreference = 'SilentlyContinue'\n" + script).encode("utf-16-le"))
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-EncodedCommand", encoded.decode("ascii")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def prepare_desktop() -> None:
    """Экран 1920×1080, если машина даёт; чужие окна свернуть, значки рабочего стола спрятать."""
    run_ps("Set-DisplayResolution -Width 1920 -Height 1080 -Force")
    time.sleep(2.0)
    run_ps("(New-Object -ComObject Shell.Application).MinimizeAll()")
    time.sleep(1.0)
    desktop_icons(False)


def desktop_icons(show: bool) -> None:
    run_ps(USER32 + f"""
$none = [NullString]::Value
$zero = [IntPtr]::Zero
$view = [Win.U]::FindWindowEx([Win.U]::FindWindow("Progman", $none), $zero, "SHELLDLL_DefView", $none)
$w = $zero
while ($view -eq $zero) {{
  $w = [Win.U]::FindWindowEx($zero, $w, "WorkerW", $none)
  if ($w -eq $zero) {{ break }}
  $view = [Win.U]::FindWindowEx($w, $zero, "SHELLDLL_DefView", $none)
}}
if ($view -ne $zero) {{
  [void][Win.U]::ShowWindow([Win.U]::FindWindowEx($view, $zero, "SysListView32", $none), {5 if show else 0})
}}
""")


def grab(path: Path) -> bool:
    res = run_ps(f"""
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$bmp.Save('{path}', [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
""")
    if not path.exists():
        note(f"снимок не получился: {(res.stderr or res.stdout).strip()[:200]}")
    return path.exists()


# ---------------------------------------------------------------------------------------------
# Мастер установки

def click(window, *titles, timeout: float = 60) -> str:
    """Нажать кнопку мастера по её русскому тексту (несколько вариантов на выбор)."""
    from pywinauto.timings import TimeoutError as PWTimeout

    deadline = time.time() + timeout
    while time.time() < deadline:
        for title in titles:
            btn = window.child_window(title=title, class_name="TNewButton")
            try:
                if btn.exists() and btn.is_enabled() and btn.is_visible():
                    btn.click()
                    return title
            except Exception:  # noqa: BLE001 — кнопка могла исчезнуть между проверкой и нажатием
                pass
        time.sleep(0.4)
    raise PWTimeout(f"кнопка {titles} не нажалась за {timeout} с")


def main() -> int:
    parser = argparse.ArgumentParser(description="Снимки процесса установки ИИ-репетитора")
    parser.add_argument("--setup", type=Path, required=True, help="QALQAN-Tutor-windows-x64-setup.exe")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    from pywinauto import Application
    from pywinauto.timings import TimeoutError as PWTimeout

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    setup = args.setup.resolve()
    shots: list[dict] = []
    info = {"setup": setup.name, "driven_by": "pywinauto", "shots": shots}

    def shot(name: str, caption: str) -> None:
        time.sleep(1.0)
        path = out / f"{name}.png"
        if grab(path):
            shots.append({"name": name, "file": path.name, "caption": caption})
            note(f"{name}: {caption}")

    prepare_desktop()
    note(f"запускаю установщик: {setup}")
    app = Application(backend="win32").start(f'"{setup}"', timeout=30)

    try:
        # 1. Выбор языка установки — в списке выбираем русский
        lang = app.window(title_re="Select Setup Language|Выбор языка.*")
        lang.wait("visible ready", timeout=40)
        try:
            lang.child_window(class_name="TNewComboBox").select("Русский")
        except Exception as exc:  # noqa: BLE001 — язык уже русский или список другой
            note(f"язык выбран по умолчанию: {exc}")
        shot("1-язык", "Выбор языка установки — выбран русский")
        click(lang, "OK", "ОК")

        wizard = app.window(class_name="TWizardForm")
        wizard.wait("visible ready", timeout=40)

        # 2. Приветствие
        shot("2-приветствие", "Окно мастера установки: приветствие")
        click(wizard, "&Далее >", "Далее >", "&Next >", "Next >")

        # Возможные промежуточные страницы (папка установки и т. п.) — проходим, пока не дойдём до «Установить»
        for _ in range(4):
            if wizard.child_window(title_re="&?Установить", class_name="TNewButton").exists():
                break
            try:
                click(wizard, "&Далее >", "Далее >", "&Next >", "Next >", timeout=8)
                time.sleep(0.6)
            except PWTimeout:
                break

        # 3. Всё готово к установке
        shot("3-готово", "Всё готово к установке — нажать «Установить»")
        click(wizard, "&Установить", "Установить", "&Install", "Install")

        # 4. Идёт установка (снимаем прогресс, пока не появилась кнопка «Завершить»)
        time.sleep(3.0)
        if not wizard.child_window(title_re="Завершить|Finish", class_name="TNewButton").exists():
            shot("4-установка", "Идёт установка файлов")

        # 5. Завершение — снимаем страницу с галкой «Запустить», потом галку снимаем, чтобы не запускать
        finish = wizard.child_window(title_re="&?Завершить|&?Finish", class_name="TNewButton")
        finish.wait("visible enabled ready", timeout=180)
        shot("5-завершение", "Установка завершена")
        for chk in wizard.children(class_name="TNewCheckBox"):
            try:
                if chk.get_check_state():
                    chk.uncheck_by_click()
            except Exception:  # noqa: BLE001
                pass
        click(wizard, "&Завершить", "Завершить", "&Finish", "Finish")
        time.sleep(2.0)

        # 6. Рабочий стол с появившимся ярлыком
        desktop_icons(True)
        run_ps("(New-Object -ComObject Shell.Application).MinimizeAll()")
        time.sleep(1.5)
        shot("6-ярлык", "Ярлык «QALQAN Tutor» на рабочем столе")
    finally:
        try:
            if app.is_process_running():
                app.kill(soft=False)
        except Exception:  # noqa: BLE001
            pass
        (out / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")

    return 0 if len(shots) >= 4 else 1


if __name__ == "__main__":
    sys.exit(main())
