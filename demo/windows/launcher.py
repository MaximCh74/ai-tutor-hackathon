"""QALQAN Tutor — лаунчер Windows-версии ИИ-репетитора.

Один процесс делает то же, что контейнер жюри (docker/entrypoint.sh), плюс демо-страницу:
  1) запускает llama-server.exe с моделью — без окна консоли, 4 потока, те же флаги;
  2) поднимает на 127.0.0.1 сервис репетитора (app/server.py — код тот же, что в образе жюри)
     и демо-страницу (demo/serve.py);
  3) открывает страницу в браузере и показывает маленькое окно; закрытие окна гасит всё.

Наружу ничего не уходит: все адреса — 127.0.0.1, системный прокси для них отключён.
Сборка — demo/windows/build.py, проверка сборки — demo/windows/check_build.py.

Для разработки (без сборки и без модели):
  QALQAN_BACKEND=rule python demo/windows/launcher.py --no-window --no-browser
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

APP_NAME = "QALQAN Tutor"
VERSION = "windows-demo-v2"  # имя тега пре-релиза; build.py сверяет его с тегом сборки
FROZEN = bool(getattr(sys, "frozen", False))
WINDOWS = os.name == "nt"
STARTED = time.perf_counter()

# Папка программы: рядом с exe лежат llama/ и models/. При запуске из исходников — корень репозитория.
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parents[2]

# --- Конфигурация как у сервиса жюри. build.py сверяет её с Dockerfile и docker/entrypoint.sh
# --- и не соберёт программу, если они разошлись.
JURY_ENV = {"TUTOR_BACKEND": "llamacpp", "CARDS": "1", "ANSWER_FORMAT": "lines"}
LLAMA_ARGS = ("-t", "4", "-c", "2048", "-np", "1", "--cache-ram", "0", "--ctx-checkpoints", "0")
# Остальные настройки сервиса в образе жюри не заданы (работают значения по умолчанию из app/).
# Случайная переменная окружения на школьном компьютере не должна менять ответы — убираем их.
SERVICE_KNOBS = (
    "PROMPT_MODE", "GUARD", "MAX_NEW_TOKENS", "RETRY_TEMPERATURE", "RETRY_BUDGET_S", "REPEAT_PENALTY",
    "CACHE_PROMPT", "LLAMA_WAIT_S", "FEWSHOT_K", "MODEL_ID", "CARDS_PATH", "TRAIN_PATH",
    "CARD_HOLDOUT", "CARD_T_TASK", "CARD_T_CARD",
)
DEMO_KNOBS = ("TUTOR_CONTAINER", "BASE_CONTAINER", "BASE_LLAMA_URL", "BASE_PIDS", "BASE_MODEL_MB",
              "DEMO_TASKS_CSV", "DEMO_TIMEOUT_S", "DEMO_PORT")

MUTEX_NAME = "QALQANTutorRunning"   # то же имя в installer.iss (AppMutex)
LLAMA_START_LIMIT_S = 180           # медленный диск: модель читается с него целиком
log = logging.getLogger("launcher")
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # без системного прокси


# ---------------------------------------------------------------------------------------------
# Мелочи

def data_dir() -> Path:
    """Папка для журнала и файла состояния (папка программы может быть только для чтения)."""
    override = os.environ.get("QALQAN_DATA_DIR")
    if override:
        base = Path(override)
    elif WINDOWS:
        base = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / APP_NAME
    else:
        base = Path(tempfile.gettempdir()) / "qalqan-tutor"
    (base / "logs").mkdir(parents=True, exist_ok=True)
    return base


def setup_logging(logs: Path) -> None:
    path = logs / "launcher.log"
    try:
        if path.exists() and path.stat().st_size > 1_000_000:
            path.unlink()
    except OSError:
        pass
    stream = open(path, "a", encoding="utf-8", buffering=1)  # noqa: SIM115 — живёт до выхода
    # у программы без консоли stdout и stderr пустые: любая печать в них роняет библиотеки
    if FROZEN or sys.stdout is None:
        sys.stdout = stream
    if FROZEN or sys.stderr is None:
        sys.stderr = stream
    logging.basicConfig(stream=stream, level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def pick_port(preferred: int) -> int:
    """Привычный порт, а если он занят — любой свободный."""
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                continue
            return s.getsockname()[1]
    raise RuntimeError("нет свободного порта на 127.0.0.1")


def http_ok(url: str, timeout: float = 1.5) -> bool:
    try:
        with _opener.open(url, timeout=timeout) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def http_json(url: str, payload: dict | None = None, timeout: float = 5.0) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with _opener.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def already_running() -> bool:
    """Вторая копия не нужна: именованный мьютекс Windows живёт, пока жива первая."""
    if not WINDOWS:
        return False
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    ctypes.set_last_error(0)
    handle = k32.CreateMutexW(None, False, MUTEX_NAME)
    exists = ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS
    globals()["_mutex_handle"] = handle      # держим до выхода из программы
    return exists


class KillOnExitJob:
    """Задание Windows: дочерние процессы завершаются вместе с лаунчером, даже если его сняли
    через диспетчер задач. Без этого llama-server остался бы висеть в памяти."""

    def __init__(self) -> None:
        self.handle = None
        if not WINDOWS:
            return
        try:
            import ctypes
            from ctypes import wintypes

            class IoCounters(ctypes.Structure):
                _fields_ = [(name, ctypes.c_ulonglong) for name in (
                    "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                    "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

            class BasicLimits(ctypes.Structure):
                _fields_ = [
                    ("PerProcessUserTimeLimit", ctypes.c_longlong),
                    ("PerJobUserTimeLimit", ctypes.c_longlong),
                    ("LimitFlags", wintypes.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t),
                    ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD),
                ]

            class ExtendedLimits(ctypes.Structure):
                _fields_ = [
                    ("BasicLimitInformation", BasicLimits),
                    ("IoInfo", IoCounters),
                    ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t),
                ]

            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.CreateJobObjectW.restype = wintypes.HANDLE
            k32.CreateJobObjectW.argtypes = (wintypes.LPVOID, wintypes.LPCWSTR)
            k32.SetInformationJobObject.restype = wintypes.BOOL
            k32.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID,
                                                    wintypes.DWORD)
            k32.AssignProcessToJobObject.restype = wintypes.BOOL
            k32.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
            handle = k32.CreateJobObjectW(None, None)
            if not handle:
                raise OSError(ctypes.get_last_error(), "CreateJobObjectW")
            info = ExtendedLimits()
            info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not k32.SetInformationJobObject(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
                raise OSError(ctypes.get_last_error(), "SetInformationJobObject")
            self.handle, self._k32 = handle, k32
        except Exception:  # noqa: BLE001 — страховка необязательная, обычный выход гасит процесс и так
            log.exception("не удалось создать задание Windows — продолжаю без него")

    def assign(self, proc: subprocess.Popen) -> None:
        if self.handle is None:
            return
        try:
            if not self._k32.AssignProcessToJobObject(self.handle, int(proc._handle)):  # noqa: SLF001
                log.warning("AssignProcessToJobObject не сработал для pid=%s", proc.pid)
        except Exception:  # noqa: BLE001
            log.exception("AssignProcessToJobObject")


# ---------------------------------------------------------------------------------------------
# llama-server

class Llama:
    """llama-server как дочерний процесс: без окна, с перезапуском после сбоя (как цикл в entrypoint.sh)."""

    def __init__(self, exe: Path, model: str, cwd: Path, port: int, log_path: Path, job: KillOnExitJob):
        self.exe, self.model, self.cwd, self.port, self.job = exe, model, cwd, port, job
        self.url = f"http://127.0.0.1:{port}"
        self.log_file = open(log_path, "wb")  # noqa: SIM115 — журнал llama-server, живёт до выхода
        self.proc: subprocess.Popen | None = None
        self.stopping = threading.Event()
        self.failed = False
        self.restarts = 0
        self.on_restart = lambda: None

    def command(self) -> list[str]:
        return [str(self.exe), "-m", self.model, "--host", "127.0.0.1", "--port", str(self.port), *LLAMA_ARGS]

    def _spawn(self) -> None:
        # путь к модели — относительный, от папки программы: в нём только латиница, даже если сама
        # папка лежит в «C:\Users\Учитель\Загрузки» (llama-server читает аргументы в кодировке системы)
        flags = subprocess.CREATE_NO_WINDOW if WINDOWS else 0
        self.proc = subprocess.Popen(
            self.command(), cwd=str(self.cwd), stdin=subprocess.DEVNULL,
            stdout=self.log_file, stderr=subprocess.STDOUT, creationflags=flags)
        self.job.assign(self.proc)
        self._born = time.monotonic()
        log.info("llama-server запущен, pid=%s, порт %s", self.proc.pid, self.port)

    def start(self) -> None:
        self._spawn()
        threading.Thread(target=self._watch, name="llama-watch", daemon=True).start()

    def _watch(self) -> None:
        quick = 0
        while not self.stopping.is_set():
            code = self.proc.wait()
            if self.stopping.is_set():
                return
            lived = time.monotonic() - self._born
            quick = quick + 1 if lived < 5 else 0
            log.warning("llama-server завершился (код %s, прожил %.1f с)", code, lived)
            if quick >= 3:
                self.failed = True  # не запускается вовсе — крутить дальше бессмысленно
                return
            time.sleep(0.3)
            if self.stopping.is_set():
                return
            self.restarts += 1
            self._spawn()
            self.on_restart()

    def stop(self) -> None:
        self.stopping.set()
        proc = self.proc
        if proc is None or proc.poll() is not None:
            return
        try:
            proc.terminate()
            proc.wait(timeout=4)
        except (OSError, subprocess.TimeoutExpired):
            try:
                proc.kill()
                proc.wait(timeout=4)
            except (OSError, subprocess.TimeoutExpired):
                log.warning("llama-server не удалось завершить, pid=%s", proc.pid)


# ---------------------------------------------------------------------------------------------
# Репетитор целиком

class Tutor:
    def __init__(self, args: argparse.Namespace, home: Path):
        self.args, self.home = args, home
        self.state_path = home / "state.json"
        self.status, self.message = "starting", ""
        self.page_url = self.service_url = self.llama_url = ""
        self.window = False
        self.llama: Llama | None = None
        self.servers: list = []
        self.job = KillOnExitJob()
        self._lock = threading.Lock()
        self._down = False

    # --- запуск

    def start(self) -> None:
        threading.Thread(target=self._start_guarded, name="startup", daemon=True).start()

    def _start_guarded(self) -> None:
        try:
            self._start()
        except Exception as exc:  # noqa: BLE001 — любую ошибку запуска показываем человеку
            log.exception("запуск не удался")
            self._fail(str(exc) if isinstance(exc, StartError) else
                       "Не удалось запустить репетитор. Подробности — в журнале.")

    def _fail(self, message: str) -> None:
        self.status, self.message = "error", message
        self._write_state()

    def _start(self) -> None:
        rule = os.environ.get("QALQAN_BACKEND") == "rule"  # только для разработки: без модели
        model_mb = None
        if not rule:
            exe = Path(os.environ.get("QALQAN_LLAMA_BIN") or APP_DIR / "llama" / "llama-server.exe")
            model = os.environ.get("QALQAN_MODEL") or "models/model.gguf"
            model_file = Path(model) if Path(model).is_absolute() else APP_DIR / model
            if not exe.exists():
                raise StartError("Не найден файл llama\\llama-server.exe. "
                                 "Распакуйте архив целиком и запустите программу снова.")
            if not model_file.exists():
                raise StartError("Не найден файл модели models\\model.gguf. "
                                 "Распакуйте архив целиком и запустите программу снова.")
            model_mb = round(model_file.stat().st_size / 2**20)
            self.llama = Llama(exe, model, APP_DIR, pick_port(8081),
                               self.home / "logs" / "llama-server.log", self.job)
            self.llama_url = self.llama.url
            self.llama.start()
            self._wait_llama()
            self._warm_up()

        service_port, page_port = pick_port(8000), pick_port(8088)
        self.service_url = f"http://127.0.0.1:{service_port}"
        self.page_url = f"http://127.0.0.1:{page_port}"

        # окружение сервиса — как в образе жюри; для демо-страницы — где искать сервис и модель
        for name in (*SERVICE_KNOBS, *DEMO_KNOBS):
            os.environ.pop(name, None)
        os.environ.update(JURY_ENV)
        if rule:
            os.environ["TUTOR_BACKEND"] = "rule"
        os.environ["LLAMA_URL"] = self.llama_url or "http://127.0.0.1:8081"
        os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
        os.environ.update(TUTOR_URL=self.service_url, TUTOR_LLAMA_URL=self.llama_url, BASE_URL="",
                          TUTOR_MODEL_MB=str(model_mb or ""), TUTOR_PIDS="")
        if not FROZEN and str(APP_DIR) not in sys.path:
            sys.path.insert(0, str(APP_DIR))

        import uvicorn

        from app import server as service   # сервис репетитора — тот же код, что у жюри
        from demo import serve as page      # демо-страница

        self._page = page
        self._sync_pids()
        if self.llama is not None:
            self.llama.on_restart = self._sync_pids
        for app, port in ((service.app, service_port), (page.app, page_port)):
            config = uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None,
                                    log_level="warning", access_log=False)
            server = uvicorn.Server(config)
            threading.Thread(target=server.run, name=f"http-{port}", daemon=True).start()
            self.servers.append(server)

        deadline = time.monotonic() + 30
        while not (http_ok(self.service_url + "/health") and http_ok(self.page_url + "/api/status")):
            if time.monotonic() > deadline:
                raise StartError("Страница репетитора не запустилась. Подробности — в журнале.")
            time.sleep(0.1)

        self.ready_seconds = round(time.perf_counter() - STARTED, 1)
        self.status = "ready"
        self._write_state()
        log.info("готово за %.1f с: %s", self.ready_seconds, self.page_url)
        if not self.args.no_browser:
            self.open_browser()

    def _sync_pids(self) -> None:
        pids = [os.getpid()]
        if self.llama is not None and self.llama.proc is not None:
            pids.append(self.llama.proc.pid)
        self._page.TUTOR.pids = pids  # страница показывает память: лаунчер + llama-server
        if self.status == "ready":
            self._write_state()

    def _wait_llama(self) -> None:
        deadline = time.monotonic() + LLAMA_START_LIMIT_S
        while not http_ok(self.llama_url + "/health", timeout=1.0):
            if self.llama.failed:
                raise StartError(
                    "Модель не запустилась. Возможные причины: процессор без AVX2, мало свободной "
                    "памяти (нужно около 1,5 ГБ) или антивирус заблокировал llama-server.exe.")
            if time.monotonic() > deadline:
                raise StartError("Модель не успела загрузиться за три минуты. "
                                 "Закройте лишние программы и запустите репетитор снова.")
            time.sleep(0.25)
        log.info("модель загружена за %.1f с", time.perf_counter() - STARTED)

    def _warm_up(self) -> None:
        """Один токен вхолостую: модель целиком прочитана с диска до первого вопроса ученика.
        На ответы не влияет — сервис шлёт каждый запрос без кэша промпта и со своим зерном."""
        try:
            http_json(self.llama_url + "/completion",
                      {"prompt": "2 + 2 =", "n_predict": 1, "temperature": 0, "cache_prompt": False},
                      timeout=30)
        except (urllib.error.URLError, OSError, ValueError):
            log.warning("прогрев модели не прошёл — не страшно, первый ответ будет дольше")

    def _write_state(self) -> None:
        state = {
            "status": self.status, "ready": self.status == "ready", "message": self.message,
            "version": VERSION, "pid": os.getpid(),
            "llama_pid": self.llama.proc.pid if self.llama and self.llama.proc else None,
            "page_url": self.page_url, "service_url": self.service_url, "llama_url": self.llama_url,
            "ready_seconds": getattr(self, "ready_seconds", None),
            "llama_command": self.llama.command() if self.llama else None,
            "llama_restarts": self.llama.restarts if self.llama else 0,
            "window": self.window, "frozen": FROZEN,
        }
        with self._lock:
            tmp = self.state_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.state_path)

    def open_browser(self) -> None:
        try:
            webbrowser.open(self.page_url)
        except Exception:  # noqa: BLE001
            log.exception("не удалось открыть браузер")

    # --- остановка

    def shutdown(self) -> None:
        with self._lock:
            if self._down:
                return
            self._down = True
        log.info("выключаюсь")
        for server in self.servers:
            server.should_exit = True
        if self.llama is not None:
            self.llama.stop()
        try:
            self.state_path.unlink()
        except OSError:
            pass
        log.info("выключено")


class StartError(RuntimeError):
    """Ошибка запуска с текстом, который можно показать учителю."""


# ---------------------------------------------------------------------------------------------
# Окно

BG, INK, MUTED, ACCENT = "#f5f6f8", "#14171c", "#5d6570", "#0a6cf0"


def run_window(tutor: Tutor, logs: Path) -> bool:
    """Маленькое окно программы. Возвращает False, если окно показать не удалось."""
    try:
        import tkinter as tk

        root = tk.Tk()
    except Exception:  # noqa: BLE001 — нет рабочего стола или Tk: работаем без окна
        log.exception("окно показать не удалось — работаю без окна")
        return False

    root.title(APP_NAME)
    root.configure(bg=BG)
    root.resizable(False, False)
    icon = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "icon.ico"
    if WINDOWS and icon.exists():
        try:
            root.iconbitmap(str(icon))
        except Exception:  # noqa: BLE001
            pass
    font = "Segoe UI" if WINDOWS else "TkDefaultFont"
    frame = tk.Frame(root, bg=BG, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    tk.Frame(frame, width=422, height=1, bg=BG).pack()  # распорка: окно не уже 470
    tk.Label(frame, text="ИИ-репетитор", bg=BG, fg=INK, font=(font, 16, "bold"), anchor="w").pack(fill="x")
    text = tk.StringVar(value="Запускаю модель… Обычно это занимает до минуты.")
    tk.Label(frame, textvariable=text, bg=BG, fg=INK, font=(font, 11), anchor="w", justify="left",
             wraplength=420).pack(fill="x", pady=(10, 14))
    buttons = tk.Frame(frame, bg=BG)
    buttons.pack(fill="x")
    open_btn = tk.Button(buttons, text="Открыть в браузере", command=tutor.open_browser, state="disabled",
                         font=(font, 11), bg=ACCENT, fg="white", activebackground="#0858c4",
                         activeforeground="white", relief="flat", padx=14, pady=6, cursor="hand2")
    open_btn.pack(side="left")

    def close() -> None:
        text.set("Выключаю репетитор…")
        root.update_idletasks()
        tutor.shutdown()
        root.destroy()

    tk.Button(buttons, text="Выключить", command=close, font=(font, 11), relief="flat", bg="#e8eaef",
              fg=INK, activebackground="#d9dce3", padx=14, pady=6, cursor="hand2").pack(side="left", padx=(10, 0))
    tk.Label(frame, text="Интернет не нужен. Чтобы выключить репетитор, закройте это окно.",
             bg=BG, fg=MUTED, font=(font, 9), anchor="w", justify="left", wraplength=420
             ).pack(fill="x", pady=(16, 0))
    root.protocol("WM_DELETE_WINDOW", close)
    root.update_idletasks()
    width, height = root.winfo_reqwidth(), root.winfo_reqheight()
    # задаём только место: размер окно подбирает само. С жёсткой высотой нижняя строка обрезалась,
    # когда текст состояния становился двухстрочным («Репетитор работает. / Страница: …»)
    root.geometry(f"+{(root.winfo_screenwidth() - width) // 2}+{(root.winfo_screenheight() - height) // 3}")

    shown = {"status": ""}

    def tick() -> None:
        if tutor.status != shown["status"]:
            shown["status"] = tutor.status
            if tutor.status == "ready":
                text.set(f"Репетитор работает.\nСтраница: {tutor.page_url}")
                open_btn.config(state="normal")
            elif tutor.status == "error":
                text.set(f"{tutor.message}\n\nЖурнал: {logs}")
        root.after(300, tick)

    tutor.window = True
    tutor.start()
    tick()
    root.mainloop()
    tutor.shutdown()  # на случай, если окно закрыли в обход кнопки
    return True


def run_headless(tutor: Tutor) -> int:
    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, lambda *_: stop.set())
        except (ValueError, OSError):
            pass
    tutor.start()
    while not stop.wait(0.5):
        if tutor.status == "error":
            tutor.shutdown()
            return 1
    tutor.shutdown()
    return 0


# ---------------------------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} — ИИ-репетитор без интернета")
    parser.add_argument("--no-browser", action="store_true", help="не открывать браузер")
    parser.add_argument("--no-window", action="store_true", help="работать без окна (для проверок)")
    args = parser.parse_args()
    args.no_browser = args.no_browser or os.environ.get("QALQAN_NO_BROWSER") == "1"
    args.no_window = args.no_window or os.environ.get("QALQAN_NO_WINDOW") == "1"

    home = data_dir()
    setup_logging(home / "logs")
    log.info("%s %s, папка программы: %s", APP_NAME, VERSION, APP_DIR)

    if already_running():
        # программа уже работает — просто покажем её страницу
        try:
            state = json.loads((home / "state.json").read_text(encoding="utf-8"))
            if state.get("ready") and state.get("page_url") and not args.no_browser:
                webbrowser.open(state["page_url"])
        except (OSError, ValueError):
            pass
        log.info("уже запущена другая копия — выхожу")
        return 0

    tutor = Tutor(args, home)
    if not args.no_window and run_window(tutor, home / "logs"):
        return 0
    return run_headless(tutor)


if __name__ == "__main__":
    try:
        code = main()
    except Exception:  # noqa: BLE001 — у программы без консоли ошибку иначе никто не увидит
        log.exception("программа остановилась из-за ошибки")
        code = 1
    sys.exit(code)
