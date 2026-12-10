"""Проверка собранной Windows-версии: запускает программу, как учитель, и спрашивает её, как жюри.

  python demo/windows/check_build.py --app-dir "<папка>\\QALQAN Tutor" --out build/windows/check-zip --isolate
  python demo/windows/check_build.py --installer build/windows/QALQAN-Tutor-windows-x64-setup.exe \
         --out build/windows/check-setup --quick

Что делает:
  1) (--installer) ставит программу молча, проверяет ярлыки и запись в «Приложениях»;
  2) (--isolate) закрывает программе выход в сеть правилами брандмауэра Windows и убеждается на
     контрольной программе, что запрет действует;
  3) запускает «QALQAN Tutor.exe», ждёт готовности (лимит 60 с) и записывает время;
  4) шлёт сервису 4 запроса как жюри — 2 ru, 2 kk, один с верным ответом ученика; проверяет:
     JSON ровно из трёх полей, язык ответа, верный ответ не выдан, время ответа;
  5) проверяет страницу и режим ученика, сетевые соединения процессов (только 127.0.0.1), память;
  6) закрывает окно и убеждается, что процессы погашены; (--installer) удаляет программу.
Результат — report.json и report.md в папке --out, там же журналы программы. Код возврата 1, если
хоть одна проверка не прошла.

Проба логики без Windows и без модели:
  QALQAN_BACKEND=rule python demo/windows/check_build.py --launch "python demo/windows/launcher.py --no-window" \
         --out /tmp/qalqan-check --allow-template
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# в GitHub Actions на Windows вывод идёт в cp1252 — кириллица в сообщениях уронила бы скрипт
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]

from app import guard  # noqa: E402 — те же проверки, которыми сервис проверяет себя
from app.leak import is_same_answer  # noqa: E402
from build import MODEL_SHA256, sha256  # noqa: E402

APP_NAME = "QALQAN Tutor"
WINDOWS = os.name == "nt"
FIELDS = ("subject", "language", "task", "correct_answer", "student_answer")
ANSWER_KEYS = {"diagnosis", "hint_steps", "check_question"}
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class Report:
    def __init__(self, label: str):
        self.data: dict = {"label": label, "checks": [], "requests": []}

    def check(self, name: str, ok: bool | None, detail: str = "") -> bool | None:
        """ok=None — проверить не удалось (не ошибка сборки, но в отчёте видно)."""
        self.data["checks"].append({"name": name, "ok": ok, "detail": detail})
        mark = {True: "OK  ", False: "FAIL", None: "?   "}[ok]
        print(f"[check] {mark} {name}{' — ' + detail if detail else ''}", flush=True)
        return ok

    @property
    def failed(self) -> list[str]:
        return [c["name"] for c in self.data["checks"] if c["ok"] is False]


# ---------------------------------------------------------------------------------------------
# HTTP и PowerShell

def http_get(url: str, timeout: float = 10.0) -> tuple[int, dict, bytes]:
    with _opener.open(url, timeout=timeout) as resp:
        return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()


def post_json(url: str, payload: dict, timeout: float) -> tuple[float, dict]:
    req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    with _opener.open(req, timeout=timeout) as resp:
        body = resp.read()
    return time.perf_counter() - started, json.loads(body.decode("utf-8"))


def ps(command: str, timeout: float = 180) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", command],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def ps_json(command: str) -> list[dict]:
    res = ps(f"$ErrorActionPreference='SilentlyContinue'; @({command}) | ConvertTo-Json -Compress -Depth 3")
    try:
        data = json.loads(res.stdout.strip() or "[]")
    except ValueError:
        return []
    return data if isinstance(data, list) else [data]


def quote(path: Path | str) -> str:
    return "'" + str(path).replace("'", "''") + "'"


def pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    if WINDOWS:
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                             capture_output=True).stdout.decode("ascii", "replace")
        return f'"{pid}"' in out
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


# ---------------------------------------------------------------------------------------------
# Сеть: запрет выхода наружу и учёт соединений

def isolate(report: Report, app_dir: Path, tmp: Path) -> None:
    """Правила брандмауэра: программе и llama-server запрещён любой выход в сеть (адрес 127.0.0.1
    брандмауэр не трогает). Действует ли запрет — проверяем на копии curl с таким же правилом."""
    info: dict = {"requested": True, "effective": False}
    report.data["isolation"] = info
    curl = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "curl.exe"
    control = tmp / "qalqan-fw-control.exe"
    try:
        shutil.copy2(curl, control)
        targets = [app_dir / f"{APP_NAME}.exe", app_dir / "llama" / "llama-server.exe", control]
        rules = "; ".join(
            f"New-NetFirewallRule -DisplayName 'qalqan-check-{i}' -Direction Outbound -Action Block "
            f"-Program {quote(p)} -Profile Any | Out-Null" for i, p in enumerate(targets))
        res = ps("$ErrorActionPreference='Stop'; Set-NetFirewallProfile -All -Enabled True; " + rules)
        info["setup_rc"], info["setup_err"] = res.returncode, res.stderr.strip()[-300:]
        time.sleep(3)
        probe = ["-s", "-m", "20", "-o", "NUL", "https://api.github.com/zen"]
        info["open_rc"] = subprocess.run([str(curl), *probe], capture_output=True).returncode
        info["blocked_rc"] = subprocess.run([str(control), *probe], capture_output=True).returncode
        info["effective"] = info["setup_rc"] == 0 and info["open_rc"] == 0 and info["blocked_rc"] != 0
    except (OSError, subprocess.SubprocessError) as exc:
        info["error"] = str(exc)
    report.check("выход в сеть закрыт брандмауэром (контрольная программа не достучалась)",
                 True if info["effective"] else None,
                 f"обычный curl: код {info.get('open_rc')}, под запретом: код {info.get('blocked_rc')}"
                 + ("" if info["effective"] else " — запрет не подтверждён, проверка только по списку соединений"))


def unisolate(tmp: Path) -> None:
    ps("Get-NetFirewallRule -DisplayName 'qalqan-check-*' -ErrorAction SilentlyContinue | Remove-NetFirewallRule")
    (tmp / "qalqan-fw-control.exe").unlink(missing_ok=True)


def local_address(value: str) -> bool:
    return value.startswith("127.") or value == "::1"


def audit(report: Report, pids: list[int], when: str) -> None:
    """Соединения процессов программы: слушают только 127.0.0.1, наружу не подключаются."""
    if not WINDOWS:
        return
    ids = ",".join(map(str, pids))
    conns = ps_json(f"Get-NetTCPConnection -OwningProcess {ids} | Select-Object LocalAddress,LocalPort,"
                    "RemoteAddress,RemotePort,@{n='State';e={$_.State.ToString()}},OwningProcess")
    udp = ps_json(f"Get-NetUDPEndpoint -OwningProcess {ids} | Select-Object LocalAddress,LocalPort,OwningProcess")
    def outside(c: dict) -> bool:
        if c.get("State") == "Listen":      # слушать можно только на 127.0.0.1
            return not local_address(str(c.get("LocalAddress")))
        if c.get("State") == "Bound":       # сокет создан, но ни с кем не соединён
            return False
        return not local_address(str(c.get("RemoteAddress")))  # соединение — только с этим компьютером

    bad = [c for c in conns if outside(c)]
    listen = sorted({f"{c['LocalAddress']}:{c['LocalPort']}" for c in conns if c.get("State") == "Listen"})
    report.data.setdefault("network", []).append(
        {"when": when, "tcp": len(conns), "listen": listen, "outside": bad, "udp": udp})
    report.check(f"сеть ({when}): соединения только на 127.0.0.1",
                 (not bad) if conns else None,
                 f"TCP-соединений {len(conns)}, слушает {', '.join(listen) or '—'}"
                 + (f"; ЧУЖИЕ АДРЕСА: {bad}" if bad else "")
                 + ("" if conns else " — список соединений получить не удалось"))


# ---------------------------------------------------------------------------------------------
# Запросы

def load_rows() -> list[dict]:
    with open(ROOT / "data" / "check.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def pick_rows(rows: list[dict], quick: bool) -> list[dict]:
    """2 ru и 2 kk из data/check.csv, одна запись — с верным ответом ученика; предметы разные."""
    def first(lang: str, right: bool, subject: str) -> dict:
        for r in rows:
            if (r["language"] == lang and r["subject"] == subject
                    and is_same_answer(r["student_answer"], r["correct_answer"]) == right):
                return r
        raise SystemExit(f"в check.csv нет записи {lang}/{subject}/верно={right}")

    picked = [first("ru", False, "math"), first("ru", True, "physics"),
              first("kk", False, "chemistry"), first("kk", False, "informatics")]
    return picked[:1] if quick else picked


def text_of(out: dict) -> str:
    return " ".join([str(out.get("diagnosis", "")), *map(str, out.get("hint_steps") or []),
                     str(out.get("check_question", ""))])


def ask_service(report: Report, service: str, row: dict, limit: float, allow_template: bool) -> None:
    """Запрос как у жюри: POST /tutor без служебных параметров."""
    right = is_same_answer(row["student_answer"], row["correct_answer"])
    name = f"запрос id={row['id']} ({row['language']}, {row['subject']}, ответ ученика {'верный' if right else 'неверный'})"
    try:
        seconds, out = post_json(service + "/tutor", {"id": row["id"], **{k: row[k] for k in FIELDS}}, 120)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        report.check(name, False, f"сервис не ответил: {exc}")
        return
    problems = []
    if not isinstance(out, dict) or set(out) != ANSWER_KEYS:
        problems.append(f"поля ответа: {sorted(out) if isinstance(out, dict) else type(out).__name__}")
    else:
        steps = out["hint_steps"]
        if not (isinstance(out["diagnosis"], str) and out["diagnosis"].strip()):
            problems.append("пустой diagnosis")
        if not (isinstance(steps, list) and steps and all(isinstance(s, str) and s.strip() for s in steps)):
            problems.append("hint_steps — не непустой список строк")
        if not (isinstance(out["check_question"], str) and out["check_question"].strip()):
            problems.append("пустой check_question")
    text = text_of(out) if isinstance(out, dict) else ""
    lang = guard.lang_problem(text, row["language"]) if text.strip() else "нет текста"
    if lang:
        problems.append(f"язык: {lang}")
    leak = None if right else guard.leak_problem(text, row)
    if leak:
        problems.append(f"выдан верный ответ: {leak}")
    template = isinstance(out, dict) and out == guard.fallback(row["language"], right).to_dict()
    if template and not allow_template:
        problems.append("вместо ответа модели — запасной шаблон")
    if seconds > limit:
        problems.append(f"ответ шёл {seconds:.1f} с (лимит проверки {limit:.0f} с)")
    report.data["requests"].append({
        "id": row["id"], "language": row["language"], "subject": row["subject"], "student_right": right,
        "seconds": round(seconds, 2), "fields": sorted(out) if isinstance(out, dict) else None,
        "language_ok": not lang, "leak": leak, "template": template, "answer": out})
    report.check(name, not problems, f"{seconds:.1f} с" + ("; " + "; ".join(problems) if problems else ""))


def compare_with_jury(report: Report) -> None:
    """Те же ли ответы, что у сервиса жюри: сравнение с ответами контейнера (jury_answers.json).
    Дословное совпадение — доказательство, что промпт, карточки, защита и модель те же. Отличие в
    тексте не ошибка сборки: другой процессор считает чуть иначе, — но в отчёте оно будет видно."""
    path = HERE / "jury_answers.json"
    if not path.exists() or report.data.get("dev"):
        return
    reference = json.loads(path.read_text(encoding="utf-8"))["answers"]
    got = {r["id"]: r["answer"] for r in report.data["requests"] if r["id"] in reference}
    same = [i for i, answer in got.items() if answer == reference[i]]
    report.data["jury_parity"] = {"compared": len(got), "same": len(same)}
    if got:
        report.check("ответы дословно совпали с ответами сервиса жюри (контейнер Linux)",
                     True if len(same) == len(got) else None, f"{len(same)} из {len(got)}")


def wrong_answer(row: dict) -> str:
    """Заведомо неверный ответ ученика: из записи, а если там ученик прав — искажённый верный.

    Просто дописать ноль нельзя: «0,234» и «0,2340» — одно число, сервис справедливо скажет «верно».
    """
    correct = row["correct_answer"]
    for candidate in (row["student_answer"], "9" + correct, correct + "9", "0", "1"):
        if candidate.strip() and not is_same_answer(candidate, correct):
            return candidate
    raise ValueError(f"не удалось составить неверный ответ для записи {row['id']}")


def check_page(report: Report, page: str, rows: list[dict], quick: bool) -> None:
    by_id = {r["id"]: r for r in rows}
    try:
        status, headers, body = http_get(page + "/")
        report.check("страница открывается", status == 200 and "ИИ-репетитор" in body.decode("utf-8"),
                     f"HTTP {status}, {len(body)} байт")
        for path, kind in (("/static/app.js", "javascript"), ("/static/app.css", "text/css")):
            status, headers, body = http_get(page + path)
            ctype = headers.get("content-type", "")
            report.check(f"{path}: тип файла понятен браузеру", status == 200 and kind in ctype, ctype)
        _, _, body = http_get(page + "/api/status")
        st = json.loads(body.decode("utf-8"))
        report.data["status"] = st
        report.check("страница видит модель", bool(st["tutor"]["alive"]),
                     f"модель {st['tutor'].get('model_mb')} МБ, память {st['tutor'].get('memory_mb')} МБ")
        report.check("«Было / Стало» выключено (второй модели нет)", not st["base"]["configured"])

        # режим ученика: верный ответ не уходит на страницу ни с задачей, ни с разбором
        _, _, body = http_get(page + "/api/student/task?subject=math&language=ru")
        task = json.loads(body.decode("utf-8"))
        row = by_id[task["id"]]
        report.check("режим ученика: задача без верного ответа", set(task) == {"id", "subject", "language", "task"},
                     f"поля: {sorted(task)}")
        wrong = wrong_answer(row)
        seconds, out = post_json(page + "/api/student/check", {"id": task["id"], "answer": wrong}, 150)
        leak = guard.leak_problem(text_of(out), {**row, "student_answer": wrong})
        report.data["student_check"] = {"id": task["id"], "seconds": round(seconds, 2), "answer": out}
        report.check("режим ученика: разбор неверного ответа без выдачи верного",
                     out.get("correct") is False and not leak and bool(text_of(out).strip())
                     and "correct_answer" not in out,
                     f"{seconds:.1f} с" + (f"; выдан ответ: {leak}" if leak else "")
                     + ("; сработала подмена шаблоном" if out.get("replaced") else ""))
        if not quick:
            # режим жюри через страницу: те же три блока плюс служебные числа (скорость, язык)
            row = next(r for r in rows if r["language"] == "kk"
                       and not is_same_answer(r["student_answer"], r["correct_answer"]))
            seconds, out = post_json(page + "/api/tutor", {"id": row["id"], **{k: row[k] for k in FIELDS}}, 150)
            meta = out.get("meta", {})
            report.data["jury_page"] = {"id": row["id"], "seconds": round(seconds, 2), "meta": meta}
            report.check("режим жюри через страницу: ответ на казахском, скорость посчитана",
                         not meta.get("empty") and meta.get("answer_lang") == "kk" and not meta.get("leak")
                         and bool(meta.get("tps")),
                         f"{seconds:.1f} с, {meta.get('tps')} ток/с, язык {meta.get('answer_lang')}")
    except (urllib.error.URLError, OSError, ValueError, KeyError) as exc:
        report.check("страница и режим ученика", False, f"{type(exc).__name__}: {exc}")


# ---------------------------------------------------------------------------------------------
# Установщик

def user_paths() -> dict[str, Path]:
    local = Path(os.environ["LOCALAPPDATA"])
    return {
        "app": local / "Programs" / APP_NAME,
        "desktop": Path(os.environ["USERPROFILE"]) / "Desktop" / f"{APP_NAME}.lnk",
        "start": Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{APP_NAME}.lnk",
    }


def registered() -> bool:
    key = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall"
    return subprocess.run(["reg", "query", key, "/s", "/f", APP_NAME], capture_output=True).returncode == 0


def install(report: Report, setup: Path, out: Path) -> Path:
    started = time.perf_counter()
    rc = subprocess.run([str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                         f"/LOG={out / 'install.log'}"], timeout=900).returncode
    paths = user_paths()
    report.data["install_seconds"] = round(time.perf_counter() - started, 1)
    report.check("установщик отработал без прав администратора", rc == 0 and (paths["app"] / f"{APP_NAME}.exe").exists(),
                 f"код {rc}, {report.data['install_seconds']} с, папка {paths['app']}")
    report.check("ярлык на рабочем столе", paths["desktop"].exists(), str(paths["desktop"]))
    report.check("ярлык в «Пуске»", paths["start"].exists(), str(paths["start"]))
    report.check("запись в «Приложениях» (удаление)", registered())
    return paths["app"]


def uninstall(report: Report) -> None:
    paths = user_paths()
    uninstaller = paths["app"] / "unins000.exe"
    if not uninstaller.exists():
        report.check("удаление программы", False, "нет unins000.exe")
        return
    subprocess.run([str(uninstaller), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=600)
    deadline = time.time() + 90
    while time.time() < deadline and (paths["app"].exists() or paths["desktop"].exists()):
        time.sleep(1)
    left = [name for name in ("app", "desktop", "start") if paths[name].exists()]
    report.check("удаление программы: папка и ярлыки убраны", not left and not registered(),
                 f"осталось: {left}" if left else "")


# ---------------------------------------------------------------------------------------------

def write_report(report: Report, out: Path) -> None:
    d = report.data
    (out / "report.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    mark = {True: "✅", False: "❌", None: "❔"}
    lines = [f"## Проверка Windows-версии: {d['label']}", ""]
    lines.append(f"**Итог: {'все проверки пройдены' if not report.failed else 'ЕСТЬ ОШИБКИ: ' + '; '.join(report.failed)}**")
    lines += ["", "| Что измерено | Значение |", "|---|---|"]
    if "ready_wall_s" in d:
        lines.append(f"| Запуск до готовности (лимит {d.get('ready_limit_s')} с) | {d['ready_wall_s']} с |")
    reqs = d["requests"]
    if reqs:
        times = ", ".join(f"{r['seconds']} с ({r['language']})" for r in reqs)
        lines.append(f"| Время ответов сервиса | {times} |")
    for p in d.get("memory", []):
        lines.append(f"| Память {p['ProcessName']}: сейчас / пик | "
                     f"{p['WorkingSet64'] / 2**20:.0f} / {p['PeakWorkingSet64'] / 2**20:.0f} МБ |")
    if d.get("peak_mb"):
        lines.append(f"| Пик памяти программы целиком | {d['peak_mb']} МБ |")
    if d.get("jury_parity"):
        lines.append(f"| Ответы дословно как у сервиса жюри | {d['jury_parity']['same']} из {d['jury_parity']['compared']} |")
    iso = d.get("isolation")
    if iso:
        lines.append(f"| Выход в сеть закрыт брандмауэром | {'да, подтверждено контрольной программой' if iso['effective'] else 'не подтверждено'} |")
    lines += ["", "| | Проверка | Подробности |", "|---|---|---|"]
    for c in d["checks"]:
        lines.append(f"| {mark[c['ok']]} | {c['name']} | {str(c['detail']).replace('|', '/')} |")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Проверка Windows-версии ИИ-репетитора")
    parser.add_argument("--app-dir", type=Path, help="папка с «QALQAN Tutor.exe»")
    parser.add_argument("--installer", type=Path, help="установщик: поставить, проверить, удалить")
    parser.add_argument("--launch", help="команда запуска вместо exe (проба без Windows)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--isolate", action="store_true", help="закрыть программе выход в сеть брандмауэром")
    parser.add_argument("--quick", action="store_true", help="один запрос вместо четырёх")
    parser.add_argument("--ready-limit", type=float, default=60, help="лимит запуска, с")
    parser.add_argument("--answer-limit", type=float, default=30, help="лимит ответа, с")
    parser.add_argument("--allow-template", action="store_true", help="не считать шаблонный ответ ошибкой (проба)")
    args = parser.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    report = Report("установщик" if args.installer else "портативный zip")
    report.data["dev"] = bool(args.launch)
    env = dict(os.environ, QALQAN_NO_BROWSER="1")
    app_dir = args.app_dir.resolve() if args.app_dir else None
    proc = None
    state: dict = {}
    try:
        if args.installer:
            app_dir = install(report, args.installer.resolve(), out)
        if args.launch:
            home = out / "home"
            env["QALQAN_DATA_DIR"] = str(home)
            command = shlex.split(args.launch)
        else:
            home = Path(os.environ["LOCALAPPDATA"]) / APP_NAME
            command = [str(app_dir / f"{APP_NAME}.exe")]
            report.check("файлы сборки на месте",
                         all((app_dir / p).exists() for p in (f"{APP_NAME}.exe", "llama/llama-server.exe",
                                                               "models/model.gguf", "README.txt", "build-info.json")),
                         str(app_dir))
            if not args.quick:
                actual = sha256(app_dir / "models" / "model.gguf")
                report.check("модель в сборке — из релиза v1.1 (SHA-256)", actual == MODEL_SHA256, actual)
            if args.isolate:
                isolate(report, app_dir, out)
        state_path = home / "state.json"
        state_path.unlink(missing_ok=True)

        started = time.perf_counter()
        proc = subprocess.Popen(command, env=env, cwd=str(out))
        while time.perf_counter() - started < args.ready_limit + 30:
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
        wall = round(time.perf_counter() - started, 1)
        report.data.update(ready_wall_s=wall, ready_limit_s=args.ready_limit, state=state)
        ready = bool(state.get("ready"))
        report.check(f"программа готова за {args.ready_limit:.0f} с", ready and wall <= args.ready_limit,
                     f"{wall} с" if ready else f"не готова за {wall} с: {state.get('message') or 'нет файла состояния'}"
                     + (f", процесс вышел с кодом {proc.poll()}" if proc.poll() is not None else ""))
        if ready:
            pids = [p for p in (state.get("pid"), state.get("llama_pid")) if p]
            if WINDOWS and not args.launch:
                report.check("окно программы показано", True if state.get("window") else None,
                             "" if state.get("window") else "на этой машине окно не открылось, программа работает без него")
                report.check("три адреса программы — на 127.0.0.1",
                             all(str(state.get(k, "")).startswith("http://127.0.0.1:")
                                 for k in ("page_url", "service_url", "llama_url")),
                             f"{state.get('page_url')}, {state.get('service_url')}, {state.get('llama_url')}")
            audit(report, pids, "после запуска")
            rows = load_rows()
            for row in pick_rows(rows, args.quick):
                ask_service(report, state["service_url"], row, args.answer_limit, args.allow_template)
            compare_with_jury(report)
            check_page(report, state["page_url"], rows, args.quick)
            audit(report, pids, "после запросов")
            if WINDOWS:
                memory = ps_json(f"Get-Process -Id {','.join(map(str, pids))} | Select-Object Id,ProcessName,"
                                 "WorkingSet64,PeakWorkingSet64,PrivateMemorySize64")
                report.data["memory"] = memory
                if memory:
                    report.data["peak_mb"] = round(sum(p["PeakWorkingSet64"] for p in memory) / 2**20)
            try:
                final = json.loads(state_path.read_text(encoding="utf-8"))
                report.check("llama-server ни разу не падал", final.get("llama_restarts") == 0,
                             f"перезапусков: {final.get('llama_restarts')}")
            except (OSError, ValueError):
                pass
    finally:
        # --- закрываем программу: окно — как человек, крестиком
        if proc is not None:
            llama_pid = state.get("llama_pid")
            graceful = None
            if proc.poll() is None and WINDOWS and state.get("window"):
                res = ps(f"$p = Get-Process -Id {proc.pid}; [string]$p.MainWindowHandle + ' ' + $p.CloseMainWindow()")
                report.data["close"] = res.stdout.strip()
                try:
                    proc.wait(timeout=30)
                    graceful = True
                except subprocess.TimeoutExpired:
                    graceful = False
            if proc.poll() is None:
                # без окна (или окно не закрылось): снимаем процесс; llama-server обязан погаснуть сам
                if WINDOWS:
                    subprocess.run(["taskkill", "/F", "/PID", str(proc.pid)], capture_output=True)
                else:
                    proc.terminate()
                try:
                    proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    proc.kill()
            deadline = time.time() + 20
            while time.time() < deadline and pid_alive(llama_pid):
                time.sleep(0.5)
            if state.get("ready"):
                if graceful is not None:
                    report.check("закрытие окна завершает программу", graceful, report.data.get("close", ""))
                if llama_pid:
                    report.check("после закрытия llama-server погашен", not pid_alive(llama_pid), f"pid {llama_pid}")
            if pid_alive(llama_pid) and WINDOWS:
                subprocess.run(["taskkill", "/F", "/PID", str(llama_pid)], capture_output=True)
        if args.isolate and WINDOWS:
            unisolate(out)
        logs = (out / "home" if args.launch else Path(os.environ.get("LOCALAPPDATA", ".")) / APP_NAME) / "logs"
        if logs.exists():
            shutil.copytree(logs, out / "logs", dirs_exist_ok=True)
        if args.installer:
            uninstall(report)
        write_report(report, out)

    print((out / "report.md").read_text(encoding="utf-8"), flush=True)
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
