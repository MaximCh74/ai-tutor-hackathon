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


def minimize_others() -> None:
    """Свернуть все чужие видимые окна (на машине сборки всплывают системные окна и первый запуск Edge),
    кроме окна мастера установки, — чтобы они не попадали в кадр."""
    run_ps(r"""
$code = @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public class W {
  public delegate bool Enum(IntPtr h, IntPtr p);
  [DllImport("user32.dll")] public static extern bool EnumWindows(Enum e, IntPtr p);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
}
'@
Add-Type $code
$cb = [W+Enum]{ param($h, $p)
  if ([W]::IsWindowVisible($h)) {
    $t = New-Object Text.StringBuilder 256; [void][W]::GetWindowText($h, $t, 256); $title = $t.ToString()
    $c = New-Object Text.StringBuilder 256; [void][W]::GetClassName($h, $c, 256); $cls = $c.ToString()
    if ($title -and $cls -ne 'TWizardForm' -and $title -notlike '*QALQAN*' -and $title -notlike '*Установка*') {
      [void][W]::ShowWindow($h, 6)
    }
  }
  return $true
}
[void][W]::EnumWindows($cb, [IntPtr]::Zero)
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

def wizard_window(desk, timeout: float = 90):
    """Окно мастера Inno Setup (TWizardForm) ищем глобально: установщик — отдельный 32-битный процесс."""
    from pywinauto.timings import TimeoutError as PWTimeout

    deadline = time.time() + timeout
    while time.time() < deadline:
        win = desk.window(class_name="TWizardForm")
        if win.exists() and win.is_visible():
            return win
        time.sleep(0.5)
    raise PWTimeout("окно мастера установки не появилось")


# Тексты кнопок русского перевода Inno Setup содержат амперсанд-подчёркивание: «&Далее >», «&Установить»,
# «&Завершить». pywinauto сверяет шаблон через re.match, поэтому обрамляем .*, иначе ведущий «&» не совпадёт.
NEXT = r".*(Далее|Next).*"
INSTALL = r".*(Установить|Install).*"
FINISH = r".*(Завершить|Finish).*"


def button(window, pattern: str):
    return window.child_window(title_re=pattern, class_name="TNewButton")


def click(window, pattern: str, timeout: float = 90) -> None:
    btn = button(window, pattern)
    btn.wait("visible enabled ready", timeout=timeout)
    btn.click()  # BM_CLICK — без мыши, надёжнее на фоновой машине


def main() -> int:
    parser = argparse.ArgumentParser(description="Снимки процесса установки ИИ-репетитора")
    parser.add_argument("--setup", type=Path, required=True, help="QALQAN-Tutor-windows-x64-setup.exe")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    from pywinauto import Desktop

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    setup = args.setup.resolve()
    shots: list[dict] = []
    info = {"setup": setup.name, "driven_by": "pywinauto", "lang": "russian", "shots": shots}

    def shot_window(win, name: str, caption: str) -> None:
        """Снимок самого окна мастера: чужие окна рабочего стола в кадр не попадают."""
        minimize_others()
        time.sleep(1.2)
        try:
            win.set_focus()
        except Exception:  # noqa: BLE001 — окно и так на переднем плане
            pass
        time.sleep(0.4)
        path = out / f"{name}.png"
        try:
            win.capture_as_image().save(str(path))
        except Exception as exc:  # noqa: BLE001 — запасной вариант: весь экран
            note(f"{name}: снимок окна не вышел ({exc}), снимаю экран")
            if not grab(path):
                return
        shots.append({"name": name, "file": path.name, "caption": caption})
        note(f"{name}: {caption}")

    prepare_desktop()
    desk = Desktop(backend="win32")
    # /LANG=russian: мастер на русском без диалога выбора языка (на англоязычной машине иначе он был бы английским)
    note(f"запускаю установщик: {setup} /LANG=russian")
    proc = subprocess.Popen([str(setup), "/LANG=russian"])

    try:
        wizard = wizard_window(desk)

        # 1. Первый экран мастера (выбор папки установки)
        shot_window(wizard, "1-папка", "Начало установки: папка предложена, нажать «Далее»")
        click(wizard, NEXT)

        # Возможные промежуточные страницы — идём, пока не дойдём до «Установить»
        for _ in range(4):
            if button(wizard, INSTALL).exists():
                break
            try:
                click(wizard, NEXT, timeout=8)
                time.sleep(0.6)
            except Exception:  # noqa: BLE001
                break

        # 2. Всё готово к установке
        shot_window(wizard, "2-готово", "Всё готово к установке — нажать «Установить»")
        click(wizard, INSTALL)

        # 3. Идёт установка (снимаем прогресс, пока не появилась кнопка «Завершить»)
        time.sleep(3.0)
        if not button(wizard, FINISH).exists():
            shot_window(wizard, "3-установка", "Идёт установка файлов")

        # 4. Завершение — снимаем страницу с галкой «Запустить», потом галку снимаем, чтобы не запускать
        button(wizard, FINISH).wait("visible enabled ready", timeout=180)
        shot_window(wizard, "4-завершение", "Установка завершена")
        for chk in wizard.children(class_name="TNewCheckBox"):
            try:
                if chk.get_check_state():
                    chk.click()
            except Exception:  # noqa: BLE001
                pass
        click(wizard, FINISH)
        time.sleep(2.0)

        # 5. Рабочий стол с появившимся ярлыком (здесь нужен весь экран).
        # Edge на свежей машине сам открывает окно «первого запуска» — закрываем его, чтобы не мешало.
        subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], capture_output=True)
        time.sleep(1.0)
        desktop_icons(True)
        minimize_others()
        run_ps("(New-Object -ComObject Shell.Application).MinimizeAll()")
        time.sleep(1.5)
        path = out / "5-ярлык.png"
        if grab(path):
            shots.append({"name": "5-ярлык", "file": path.name,
                          "caption": "Ярлык «QALQAN Tutor» на рабочем столе"})
            note("5-ярлык: рабочий стол с ярлыком")
    finally:
        for name in (setup.with_suffix(".tmp").name, setup.name, "QALQAN Tutor.exe", "llama-server.exe"):
            subprocess.run(["taskkill", "/F", "/IM", name], capture_output=True)
        try:
            proc.kill()
        except Exception:  # noqa: BLE001
            pass
        (out / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")

    return 0 if len(shots) >= 4 else 1


if __name__ == "__main__":
    sys.exit(main())
