#!/usr/bin/env python3
"""Снимки экрана Windows-версии для слайда: рабочий стол с окном программы и страницей репетитора.

Это не проверка, а картинка: шаг в GitHub Actions идёт после проверок и сборку не роняет.

Что делает:
  1. запускает «QALQAN Tutor.exe» из распакованной сборки и ждёт готовности;
  2. открывает страницу репетитора в Microsoft Edge (браузером управляет Playwright — кликает и печатает
     сценарий, а не человек; сама страница, сервис и модель — настоящие, из сборки);
  3. в режиме «Ученик» находит заданную задачу кнопкой «Новая задача», вводит неверный ответ ученика
     из data/check.csv и ждёт ответа модели;
  4. сохраняет снимки: page-* — страница, desktop-* — весь рабочий стол (окно программы рядом с браузером),
     windows-* — тот же рабочий стол без панели задач.
На время снимка сворачивает чужие окна и прячет значки рабочего стола; браузеру задаёт русский язык
и отключает предложение перевести страницу.

Windows (в Actions, после проверки zip):
  python demo/windows/screenshot.py --app-dir "…\\QALQAN Tutor" --out build/windows/screens

Проба сценария без Windows и без модели (ответы — шаблон, снимок только страницы):
  QALQAN_BACKEND=rule python demo/windows/screenshot.py --launch "python demo/windows/launcher.py --no-window" \\
      --channel chrome --headless --out /tmp/screens
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from check_build import APP_NAME, WINDOWS, load_rows, pid_alive, quote

IDS = "2,15"  # ru, математика и kk, информатика — обе записи есть в сверке с сервисом жюри (jury_answers.json)
TASKBAR = 48
USER32 = (
    "Add-Type -Namespace Win -Name U -MemberDefinition '"
    '[DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, '
    'int cx, int cy, uint flags); '
    '[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r); '
    '[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindow(string cls, string name); '
    '[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindowEx(IntPtr parent, '
    'IntPtr after, string cls, string name); '
    '[DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd); '
    '[DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y); '
    '[DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, '
    'UIntPtr extra); '
    "[StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }'\n"
)
# настройки чистого профиля браузера: русский и казахский — «свои» языки, перевод страниц не предлагать
BROWSER_PREFS = {
    "translate": {"enabled": False},
    "translate_blocked_languages": ["ru", "kk"],
    "intl": {"accept_languages": "ru-RU,ru,kk-KZ,kk,en-US,en", "selected_languages": "ru-RU,ru,kk-KZ,kk,en-US,en"},
}


def note(text: str) -> None:
    print(f"[screens] {text}", flush=True)


# ---------------------------------------------------------------------------------------------
# Рабочий стол Windows

def run_ps(script: str, timeout: float = 120) -> subprocess.CompletedProcess:
    """PowerShell-сценарий целиком, без возни с кавычками и переводами строк в командной строке."""
    encoded = base64.b64encode(("$ProgressPreference = 'SilentlyContinue'\n" + script).encode("utf-16-le"))
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-EncodedCommand", encoded.decode("ascii")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def two_ints(res: subprocess.CompletedProcess) -> tuple[int, int] | None:
    try:
        first, second = map(int, res.stdout.split()[-2:])
        return first, second
    except ValueError:
        return None


def screen_size() -> tuple[int, int]:
    res = run_ps("Add-Type -AssemblyName System.Windows.Forms\n"
                 "$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds\n"
                 "\"$($b.Width) $($b.Height)\"")
    return two_ints(res) or (1024, 768)


def prepare_desktop() -> tuple[int, int]:
    """Экран 1920×1080, если машина даёт; чужие окна (консоль агента сборки) — свернуть."""
    before = screen_size()
    run_ps("Set-DisplayResolution -Width 1920 -Height 1080 -Force")
    time.sleep(2.0)
    run_ps("(New-Object -ComObject Shell.Application).MinimizeAll()")
    time.sleep(1.0)
    after = screen_size()
    if after != (1920, 1080):
        note(f"разрешение экрана сменить не удалось: было {before}, осталось {after}")
    return after


def place_launcher(pid: int, x: int, y: int) -> tuple[int, int] | None:
    """Окно программы — в заданный угол и поверх остальных. Возвращает его размер."""
    res = run_ps(USER32 + f"""
$h = (Get-Process -Id {pid}).MainWindowHandle
if ($h -eq 0) {{ exit 1 }}
$r = New-Object Win.U+RECT
[void][Win.U]::GetWindowRect($h, [ref]$r)
[void][Win.U]::SetWindowPos($h, [IntPtr](-1), {x}, {y}, 0, 0, 0x0041)
"$($r.Right - $r.Left) $($r.Bottom - $r.Top)"
""")
    size = two_ints(res)
    if size is None:
        note(f"окно программы не найдено: {(res.stderr or res.stdout).strip()[:300]}")
    return size


def launcher_size(pid: int) -> tuple[int, int]:
    return place_launcher(pid, 0, 0) or (470, 190)


def desktop_icons(show: bool) -> None:
    """Значки рабочего стола (на машине сборки их десяток) — спрятать на время снимка и вернуть."""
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


def click_at(x: int, y: int) -> None:
    """Настоящий щелчок мышью: переводит ввод из адресной строки браузера на страницу."""
    run_ps(USER32 + f"""
[void][Win.U]::SetCursorPos({x}, {y})
Start-Sleep -Milliseconds 150
[Win.U]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero)
[Win.U]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
""")
    time.sleep(0.4)


def grab_desktop(path: Path, height: int | None = None) -> bool:
    """Снимок экрана: целиком или только верхняя часть высотой height (без панели задач)."""
    res = run_ps(f"""
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$h = {height or 0}
if ($h -le 0 -or $h -gt $b.Height) {{ $h = $b.Height }}
$bmp = New-Object System.Drawing.Bitmap $b.Width, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, (New-Object System.Drawing.Size $b.Width, $h))
$bmp.Save({quote(path)}, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
""")
    if not path.exists():
        note(f"снимок рабочего стола не получился: {(res.stderr or res.stdout).strip()[:300]}")
    return path.exists()


# ---------------------------------------------------------------------------------------------
# Страница

def same_start(shown: str, task: str) -> bool:
    """Задача на экране — та самая (сравниваем начало: формулы страница оформляет по-своему)."""
    squeeze = lambda s: "".join(s.split())  # noqa: E731
    return squeeze(task)[:12] in squeeze(shown)


def open_task(page, row: dict, tries: int = 150) -> int:
    """Выбрать язык и предмет, затем жать «Новая задача», пока не выпадет нужная. Возвращает число нажатий."""
    page.click(f'#langs [data-lang="{row["language"]}"]')
    page.click(f'#subjects [data-subject="{row["subject"]}"]')
    page.wait_for_load_state("networkidle")
    for attempt in range(1, tries + 1):
        with page.expect_response(lambda r: "/api/student/task" in r.url) as info:
            page.click("#new-task")
        if str(info.value.json().get("id")) != row["id"]:
            continue
        page.wait_for_timeout(300)
        if same_start(page.locator("#feed .row.tutor").first.inner_text(), row["task"]):
            return attempt
    raise RuntimeError(f"задача {row['id']} не выпала за {tries} нажатий")


def solve(page, row: dict, limit: float) -> dict:
    """Ввести неверный ответ ученика и дождаться ответа репетитора. Возвращает ответ страницы."""
    box = page.locator("#answer")
    box.click()
    box.press_sequentially(row["student_answer"], delay=70)
    with page.expect_response(lambda r: "/api/student/check" in r.url, timeout=limit * 1000) as info:
        page.keyboard.press("Enter")
    reply = info.value.json()
    page.locator("#feed .group .meta").wait_for(state="visible", timeout=15_000)
    page.mouse.move(8, 400)
    page.wait_for_timeout(900)  # анимация появления
    return reply


# ---------------------------------------------------------------------------------------------

def wait_ready(proc: subprocess.Popen, state_path: Path, limit: float) -> dict:
    started = time.perf_counter()
    state: dict = {}
    while time.perf_counter() - started < limit:
        if state_path.exists():
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                state = {}
            if state.get("status") in ("ready", "error"):
                break
        if proc.poll() is not None:
            break
        time.sleep(0.2)
    if not state.get("ready"):
        raise RuntimeError(f"программа не готова: {state.get('message') or 'нет файла состояния'}")
    return state


def stop(proc: subprocess.Popen, state: dict) -> None:
    if proc.poll() is None and WINDOWS and state.get("window"):
        run_ps(f"(Get-Process -Id {proc.pid}).CloseMainWindow()")
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            pass
    if proc.poll() is None:
        if WINDOWS:
            subprocess.run(["taskkill", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            proc.terminate()
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()
    llama_pid = state.get("llama_pid")
    deadline = time.time() + 20
    while time.time() < deadline and pid_alive(llama_pid):
        time.sleep(0.5)
    if pid_alive(llama_pid) and WINDOWS:
        subprocess.run(["taskkill", "/F", "/PID", str(llama_pid)], capture_output=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Снимки экрана Windows-версии ИИ-репетитора")
    parser.add_argument("--app-dir", type=Path, help="папка с «QALQAN Tutor.exe»")
    parser.add_argument("--launch", help="команда запуска вместо exe (проба без Windows)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ids", default=IDS, help="номера записей data/check.csv, по снимку на каждую")
    parser.add_argument("--channel", default="msedge", help="браузер для Playwright: msedge или chrome")
    parser.add_argument("--headless", action="store_true", help="без окна браузера (проба)")
    parser.add_argument("--answer-limit", type=float, default=90, help="сколько ждать ответа модели, с")
    args = parser.parse_args()

    from playwright.sync_api import sync_playwright

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows = {r["id"]: r for r in load_rows()}
    picked = [rows[i.strip()] for i in args.ids.split(",") if i.strip()]
    info: dict = {"shots": [], "browser": args.channel, "driven_by": "Playwright"}

    env = dict(os.environ, QALQAN_NO_BROWSER="1")
    if args.launch:
        home = out / "home"
        env["QALQAN_DATA_DIR"] = str(home)
        command = shlex.split(args.launch)
    else:
        home = Path(os.environ["LOCALAPPDATA"]) / APP_NAME
        command = [str(args.app_dir.resolve() / f"{APP_NAME}.exe")]
    desktop = WINDOWS and not args.headless
    screen = prepare_desktop() if desktop else (1440, 900)
    if desktop:
        desktop_icons(False)
    info["screen"] = list(screen)
    note(f"экран {screen[0]}×{screen[1]}")

    state_path = home / "state.json"
    state_path.unlink(missing_ok=True)
    proc = subprocess.Popen(command, env=env, cwd=str(out))
    state: dict = {}
    failed = 0
    try:
        state = wait_ready(proc, state_path, 120)
        info["ready_seconds"] = state.get("ready_seconds")
        note(f"программа готова, страница {state['page_url']}")

        # раскладка: браузер слева, окно программы справа; на узком экране окно программы — поверх, в углу
        width, height = screen
        lw, lh = launcher_size(proc.pid) if desktop and state.get("window") else (470, 190)
        if width >= 1600:
            bx, by, bw, bh = 40, 28, width - lw - 120, height - TASKBAR - 100
            lx, ly = bx + bw + 20, by + 90
        else:
            bx, by, bw, bh = 0, 0, width, height - TASKBAR
            lx, ly = width - lw - 28, height - TASKBAR - lh - 110
        if desktop and state.get("window"):
            place_launcher(proc.pid, lx, ly)

        with tempfile.TemporaryDirectory(prefix="qalqan-edge-") as profile, sync_playwright() as p:
            (Path(profile) / "Default").mkdir()
            (Path(profile) / "Default" / "Preferences").write_text(json.dumps(BROWSER_PREFS), encoding="utf-8")
            context = p.chromium.launch_persistent_context(
                profile, channel=args.channel, headless=args.headless,
                no_viewport=not args.headless, viewport={"width": 1340, "height": 900} if args.headless else None,
                locale="ru-RU", chromium_sandbox=True, ignore_default_args=["--enable-automation"],
                args=[f"--window-position={bx},{by}", f"--window-size={bw},{bh}", "--no-first-run",
                      "--no-default-browser-check", "--hide-crash-restore-bubble", "--lang=ru"])
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(state["page_url"])
            page.locator("#feed .row.tutor").first.wait_for(state="visible", timeout=30_000)
            if desktop:
                try:
                    cdp = context.new_cdp_session(page)
                    window = cdp.send("Browser.getWindowForTarget")
                    cdp.send("Browser.setWindowBounds", {"windowId": window["windowId"], "bounds": {
                        "left": bx, "top": by, "width": bw, "height": bh, "windowState": "normal"}})
                except Exception as exc:  # noqa: BLE001 — размер окна из аргументов запуска тоже годится
                    note(f"границы окна браузера через CDP не заданы: {exc}")
                click_at(bx + 70, by + min(600, bh - 120))  # пустое поле страницы слева от ленты
            info["page_title"] = page.title()

            for row in picked:
                shot = {"id": row["id"], "language": row["language"], "subject": row["subject"],
                        "task": row["task"], "student_answer": row["student_answer"]}
                try:
                    shot["new_task_clicks"] = open_task(page, row)
                    reply = solve(page, row, args.answer_limit)
                    shot["reply"] = reply
                    name = f"{row['language']}-{row['subject']}"
                    page.screenshot(path=str(out / f"page-{name}.png"))
                    shot["page"] = f"page-{name}.png"
                    if desktop:
                        if state.get("window"):
                            place_launcher(proc.pid, lx, ly)
                        time.sleep(0.5)
                        if grab_desktop(out / f"desktop-{name}.png"):
                            shot["desktop"] = f"desktop-{name}.png"
                        # то же без панели задач и подписи системы в углу — удобнее ставить на слайд
                        if grab_desktop(out / f"windows-{name}.png", by + bh + 16):
                            shot["windows"] = f"windows-{name}.png"
                    note(f"задача {row['id']} ({row['language']}): ответ за {reply.get('seconds')} с, снимки готовы")
                except Exception as exc:  # noqa: BLE001 — один неудачный снимок не отменяет остальные
                    failed += 1
                    shot["error"] = f"{type(exc).__name__}: {exc}"[:500]
                    note(f"задача {row['id']}: снимок не получился — {shot['error']}")
                    try:
                        page.screenshot(path=str(out / f"failed-{row['id']}.png"))
                        if desktop:
                            grab_desktop(out / f"failed-desktop-{row['id']}.png")
                    except Exception:  # noqa: BLE001
                        pass
                info["shots"].append(shot)
            context.close()
    finally:
        stop(proc, state)
        if desktop:
            desktop_icons(True)
        (out / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if failed or not info["shots"] else 0


if __name__ == "__main__":
    sys.exit(main())
