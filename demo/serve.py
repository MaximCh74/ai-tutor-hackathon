"""Сервер демо-страницы ИИ-репетитора (режимы «Ученик» и «Жюри»).

Отдаёт страницу и проксирует запросы к сервисам на этом же компьютере:
  /api/tutor — наш сервис (дообученная модель), /api/base — сервис с базовой моделью без обучения.
Сервис для жюри при этом не меняется, CORS не нужен. Наружу не уходит ни один запрос:
стили, скрипт и шрифты лежат в demo/static, политика CSP запрещает браузеру чужие адреса,
а адреса сервисов принимаются только локальные.

Запуск: demo/run_mac.sh (MacBook) или demo/run_lenovo.sh (Docker). Вручную — demo/README.md.
Windows-версия (demo/windows) поднимает эту же страницу внутри своей программы.
"""

from __future__ import annotations

import csv
import ipaddress
import json
import mimetypes
import os
import random
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Из кода сервиса демо только читает: сравнение ответов и проверку «ответ не выдан» —
# те же функции, которыми сервис проверяет себя сам.
from app import guard  # noqa: E402
from app.leak import is_same_answer  # noqa: E402

DEMO_DIR = Path(__file__).resolve().parent
TASKS_CSV = Path(os.getenv("DEMO_TASKS_CSV", ROOT / "data" / "check.csv"))
TIMEOUT_S = float(os.getenv("DEMO_TIMEOUT_S", "90"))
PORT = int(os.getenv("DEMO_PORT", "8088"))

# Windows берёт типы файлов из реестра, и на части компьютеров .js записан там как text/plain —
# с заголовком nosniff браузер такой скрипт не выполнит. Задаём типы статики сами.
for _ext, _type in ((".js", "text/javascript"), (".css", "text/css"), (".svg", "image/svg+xml"),
                    (".woff", "font/woff"), (".html", "text/html")):
    mimetypes.add_type(_type, _ext)

SUBJECTS = ("math", "physics", "chemistry", "informatics")
LANGS = ("ru", "kk")
FIELDS = ("subject", "language", "task", "correct_answer", "student_answer")
MAX_ANSWER = 200
MAX_TASK = 2000


def _local(url: str, name: str) -> str:
    """Адрес сервиса должен быть на этом компьютере — иначе «Офлайн» на странице неправда."""
    url = url.strip().rstrip("/")
    if not url:
        return ""
    host = urllib.parse.urlsplit(url).hostname or ""
    if host != "localhost":
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            raise SystemExit(f"{name}={url}: нужен адрес этого компьютера (IP или localhost)") from None
        if not (ip.is_loopback or ip.is_private):
            raise SystemExit(f"{name}={url}: адрес не локальный — демо работает без интернета")
    return url


@dataclass
class Backend:
    """Сервис репетитора: наш («tutor») или с базовой моделью («base»)."""

    key: str
    url: str                 # адрес сервиса с POST /tutor
    llama_url: str = ""      # llama-server напрямую (нативный запуск) — считать токены
    container: str = ""      # имя контейнера (Docker) — память и токены
    pids: list[int] = field(default_factory=list)  # процессы (нативный запуск) — память
    model_mb: int | None = None

    @classmethod
    def from_env(cls, key: str, default_url: str = "", model_file: Path | None = None) -> "Backend":
        p = key.upper()
        mb = os.getenv(f"{p}_MODEL_MB", "")
        if not mb and model_file is not None and model_file.exists():
            mb = str(round(model_file.stat().st_size / 2**20))
        return cls(
            key=key,
            url=_local(os.getenv(f"{p}_URL", default_url), f"{p}_URL"),
            llama_url=_local(os.getenv(f"{p}_LLAMA_URL", ""), f"{p}_LLAMA_URL"),
            container=os.getenv(f"{p}_CONTAINER", "").strip(),
            pids=[int(x) for x in os.getenv(f"{p}_PIDS", "").replace(",", " ").split() if x.isdigit()],
            model_mb=int(mb) if mb.isdigit() else None,
        )


TUTOR = Backend.from_env("tutor", "http://127.0.0.1:8000", ROOT / "models" / "model.gguf")
BASE = Backend.from_env("base")

# без прокси из переменных окружения: запросы идут напрямую в локальный сервис
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_model_lock = threading.Lock()  # модели отвечают по очереди: время меряем без соседей по ядрам


def _load_tasks() -> dict[str, dict]:
    with open(TASKS_CSV, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["subject"] in SUBJECTS and r["language"] in LANGS]
    return {r["id"]: r for r in rows}


TASKS = _load_tasks()

# ---------------------------------------------------------------------------------------------
# Обращение к сервисам


def _post_json(url: str, payload: dict, timeout: float) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with _opener.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _clean(out: object) -> dict:
    out = out if isinstance(out, dict) else {}
    steps = out.get("hint_steps")
    steps = steps if isinstance(steps, list) else []
    return {
        "diagnosis": str(out.get("diagnosis") or "").strip(),
        "hint_steps": [str(s).strip() for s in steps if str(s).strip()],
        "check_question": str(out.get("check_question") or "").strip(),
    }


def _text(out: dict) -> str:
    return " ".join([out["diagnosis"], *out["hint_steps"], out["check_question"]])


def count_tokens(backend: Backend, text: str) -> int | None:
    """Число токенов текста по токенизатору самой модели (llama-server /tokenize)."""
    body = json.dumps({"content": text}, ensure_ascii=False)
    try:
        if backend.llama_url:
            return len(_post_json(backend.llama_url + "/tokenize", {"content": text}, 5)["tokens"])
        if backend.container:
            # llama-server слушает только внутри контейнера — спрашиваем его оттуда
            res = subprocess.run(
                ["docker", "exec", "-i", backend.container, "curl", "-s", "-m", "5",
                 "-H", "Content-Type: application/json", "--data-binary", "@-",
                 "http://127.0.0.1:8081/tokenize"],
                input=body.encode("utf-8"), capture_output=True, timeout=10, check=True)
            return len(json.loads(res.stdout.decode("utf-8"))["tokens"])
    except (urllib.error.URLError, OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None
    return None


def ask(backend: Backend, row: dict) -> dict:
    """Запрос к сервису как у жюри (POST /tutor) плюс служебные поля для бейджей."""
    if not backend.url:
        raise HTTPException(status_code=503, detail="not_configured")
    payload = {k: row[k] for k in FIELDS}
    if row.get("id"):
        payload["id"] = row["id"]
    with _model_lock:
        started = time.perf_counter()
        try:
            # ?debug=1 добавляет к ответу сырой текст модели; сам ответ тот же, что получает жюри
            data = _post_json(backend.url + "/tutor?debug=1", payload, TIMEOUT_S)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise HTTPException(status_code=503, detail="model_down") from exc
        seconds = time.perf_counter() - started
    debug = data.pop("_debug", {}) if isinstance(data, dict) else {}
    out = _clean(data)
    empty = not (out["diagnosis"] or out["hint_steps"] or out["check_question"])
    text = _text(out)
    meta = {
        "seconds": round(seconds, 2),
        "empty": empty,
        "student_right": guard.student_right(row),
        "leak": None if empty else guard.leak_problem(text, row),
        "lang_ok": (not empty) and guard.lang_problem(text, row["language"]) is None,
        "answer_lang": None if empty else ("kk" if guard.looks_kazakh(text) else "ru"),
        "tokens": None, "tps": None,
    }
    if not empty:
        # как в замере жюри: токены тела ответа сервиса / время ответа
        body = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
        tokens = count_tokens(backend, body)
        if tokens:
            meta["tokens"], meta["tps"] = tokens, round(tokens / seconds, 1)
    else:
        meta["raw"] = str(debug.get("raw") or "")[:900]
    return {**out, "meta": meta}


def alive(backend: Backend) -> bool:
    if not backend.url:
        return False
    try:
        with _opener.open(backend.url + "/health", timeout=1.5) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


_UNIT_MB = {"kib": 1 / 1024, "mib": 1.0, "gib": 1024.0, "kb": 1 / 1000, "mb": 1.0, "gb": 1000.0, "b": 1 / 2**20}
_mem: dict[str, int | None] = {}
_mem_at: dict[str, float] = {}
_mem_busy: set[str] = set()


def _rss_mb(pids: list[int]) -> int | None:
    """Память процессов в МБ: ps на Linux и macOS, WinAPI на Windows (там ps нет)."""
    if os.name != "nt":
        res = subprocess.run(["ps", "-o", "rss=", "-p", ",".join(map(str, pids))],
                             capture_output=True, timeout=5, check=True)
        kb = sum(int(x) for x in res.stdout.decode("utf-8").split() if x.isdigit())
        return round(kb / 1024) or None

    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):  # PROCESS_MEMORY_COUNTERS
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    *[(name, ctypes.c_size_t) for name in (
                        "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                        "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                        "PagefileUsage", "PeakPagefileUsage")]]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k32.K32GetProcessMemoryInfo.restype = wintypes.BOOL
    k32.K32GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    total = 0
    for pid in pids:
        handle = k32.OpenProcess(0x1000 | 0x0010, False, pid)  # QUERY_LIMITED_INFORMATION | VM_READ
        if not handle:
            continue
        try:
            counters = Counters()
            counters.cb = ctypes.sizeof(counters)
            if k32.K32GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                total += counters.WorkingSetSize
        finally:
            k32.CloseHandle(handle)
    return round(total / 2**20) or None


def _measure_memory(backend: Backend) -> None:
    value: int | None = None
    try:
        if backend.container:
            res = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}",
                                  backend.container], capture_output=True, timeout=10, check=True)
            m = re.match(r"\s*([\d.]+)\s*([A-Za-z]+)", res.stdout.decode("utf-8"))
            if m and m.group(2).lower() in _UNIT_MB:
                value = round(float(m.group(1)) * _UNIT_MB[m.group(2).lower()])
        elif backend.pids:
            value = _rss_mb(backend.pids)
    except (OSError, ValueError, subprocess.SubprocessError):
        value = None
    finally:
        _mem[backend.key] = value
        _mem_at[backend.key] = time.monotonic()
        _mem_busy.discard(backend.key)


def memory_mb(backend: Backend) -> int | None:
    """Память, занятая моделью и сервисом: контейнер целиком или сумма процессов.

    Отдаём последнее измерение сразу, а новое снимаем в фоне: docker stats думает пару секунд,
    страница ждать его не должна.
    """
    if not (backend.container or backend.pids):
        return None
    stale = time.monotonic() - _mem_at.get(backend.key, -1e9) > 10
    if stale and backend.key not in _mem_busy:
        _mem_busy.add(backend.key)
        threading.Thread(target=_measure_memory, args=(backend,), daemon=True).start()
    return _mem.get(backend.key)


# ---------------------------------------------------------------------------------------------
# HTTP

app = FastAPI(title="AI Tutor demo", docs_url=None, redoc_url=None, openapi_url=None)

_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


@app.middleware("http")
async def _headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = _CSP
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


class Record(BaseModel):
    id: str | None = Field(default=None, max_length=32)
    subject: str = Field(max_length=32)
    language: str = Field(max_length=8)
    task: str = Field(max_length=MAX_TASK)
    correct_answer: str = Field(max_length=MAX_ANSWER)
    student_answer: str = Field(max_length=MAX_ANSWER)

    def row(self) -> dict:
        row = {k: getattr(self, k).strip() for k in FIELDS}
        if row["subject"] not in SUBJECTS or row["language"] not in LANGS:
            raise HTTPException(status_code=400, detail="bad_filter")
        if not (row["task"] and row["correct_answer"] and row["student_answer"]):
            raise HTTPException(status_code=400, detail="empty_field")
        return {**row, "id": self.id}


class CheckRequest(BaseModel):
    id: str = Field(max_length=32)
    answer: str = Field(max_length=MAX_ANSWER)


@app.get("/")
def index():
    return FileResponse(DEMO_DIR / "index.html", media_type="text/html; charset=utf-8")


@app.get("/api/status")
def status():
    def info(b: Backend) -> dict:
        up = alive(b)
        return {"configured": bool(b.url), "alive": up, "model_mb": b.model_mb,
                "memory_mb": memory_mb(b) if up else None}
    return {"tutor": info(TUTOR), "base": info(BASE)}


# --- режим «Жюри»: все поля вручную, запрос уходит в сервис как есть

@app.get("/api/example")
def example(language: str = "ru", exclude: str = ""):
    """Случайная запись из data/check.csv на выбранном языке — чтобы на сцене ничего не печатать."""
    if language not in LANGS:
        raise HTTPException(status_code=400, detail="bad_filter")
    pool = [r for r in TASKS.values() if r["language"] == language]
    row = random.choice([r for r in pool if r["id"] != exclude] or pool)
    return {k: row[k] for k in ("id", *FIELDS)}


@app.post("/api/tutor")
def tutor(req: Record):
    return ask(TUTOR, req.row())


@app.post("/api/base")
def base(req: Record):
    return ask(BASE, req.row())


# --- режим «Ученик»: верный ответ на страницу не уходит

@app.get("/api/student/task")
def student_task(subject: str, language: str, exclude: str = ""):
    """Случайная задача по предмету и языку: только условие."""
    if subject not in SUBJECTS or language not in LANGS:
        raise HTTPException(status_code=400, detail="bad_filter")
    pool = [r for r in TASKS.values() if r["subject"] == subject and r["language"] == language]
    row = random.choice([r for r in pool if r["id"] != exclude] or pool)
    return {"id": row["id"], "subject": row["subject"], "language": row["language"], "task": row["task"]}


@app.post("/api/student/check")
def student_check(req: CheckRequest):
    task = TASKS.get(req.id)
    answer = req.answer.strip()
    if task is None:
        raise HTTPException(status_code=404, detail="no_task")
    if not answer:
        raise HTTPException(status_code=400, detail="empty_answer")
    row = {**task, "student_answer": answer}
    correct = is_same_answer(answer, task["correct_answer"])
    out = ask(TUTOR, row)
    meta = out.pop("meta")
    replaced = False
    if meta["empty"] or (not correct and meta["leak"]):
        # страховка поверх защиты сервиса: ученик не должен увидеть верный ответ или пустой разбор
        out, replaced = guard.fallback(task["language"], correct).to_dict(), True
    return {"correct": correct, **out, "seconds": meta["seconds"], "replaced": replaced}


app.mount("/static", StaticFiles(directory=DEMO_DIR / "static"), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
