"""Сборка Windows-версии ИИ-репетитора: папка «QALQAN Tutor», портативный zip и установщик.

Собирается на Windows в GitHub Actions (.github/workflows/windows-demo.yml):
  python demo/windows/build.py --fetch --out build/windows      # папка программы + zip
  python demo/windows/build.py --installer --out build/windows  # установщик из готовой папки

Проба на Linux — без модели и llama-server, только программа:
  python demo/windows/build.py --no-payload --out /tmp/qalqan-build

Что попадает в сборку:
  QALQAN Tutor.exe + _internal/  — лаунчер, сервис (app/) и демо-страница, замороженные PyInstaller;
  llama/                         — официальная сборка llama.cpp для Windows x64 (CPU);
  models/model.gguf              — модель из релиза v1.1 (SHA-256 сверяется);
  README.txt, build-info.json.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import string
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

# в GitHub Actions на Windows вывод идёт в cp1252 — кириллица в сообщениях уронила бы скрипт
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP_NAME = "QALQAN Tutor"
ZIP_NAME = "QALQAN-Tutor-windows-x64.zip"
SETUP_NAME = "QALQAN-Tutor-windows-x64-setup"

# llama.cpp — та же версия, что в базовом образе хакатона (base/Dockerfile, LLAMA_TAG)
LLAMA_TAG = "b13075"
LLAMA_ZIP = f"llama-{LLAMA_TAG}-bin-win-cpu-x64.zip"
LLAMA_URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_TAG}/{LLAMA_ZIP}"
LLAMA_SHA256 = "f4f91398056d28d5259419f683599221972bb3ca5dc062109cccb3e6b003d93b"
LLAMA_LICENSE_URL = f"https://raw.githubusercontent.com/ggml-org/llama.cpp/{LLAMA_TAG}/LICENSE"

# модель — ассет релиза v1.1 (то, что проверяет жюри)
MODEL_RELEASE = "v1.1"
MODEL_URL = f"https://github.com/MaximCh74/ai-tutor-hackathon/releases/download/{MODEL_RELEASE}/model.gguf"
MODEL_SHA256 = "d350964222c65ab66530e7a85838e995ad4fdd97dd1af624c11a33df09feb26f"

# библиотеки Visual C++, которые нужны llama-server.exe; кладём рядом, чтобы на школьном
# компьютере не понадобилось ставить «Microsoft Visual C++ Redistributable»
MSVC_DLLS = ("msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll", "msvcp140_atomic_wait.dll",
             "msvcp140_codecvt_ids.dll", "vcruntime140.dll", "vcruntime140_1.dll", "vcomp140.dll",
             "concrt140.dll")


def say(text: str) -> None:
    print(f"[build] {text}", flush=True)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(url: str, dest: Path, expected: str | None = None) -> Path:
    """Скачивает файл (если его ещё нет) и сверяет SHA-256."""
    if not dest.exists():
        say(f"скачиваю {url}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        with urllib.request.urlopen(url, timeout=120) as resp, tmp.open("wb") as out:  # noqa: S310
            shutil.copyfileobj(resp, out, 1 << 20)
        tmp.replace(dest)
    if expected is not None:
        actual = sha256(dest)
        if actual != expected:
            raise SystemExit(f"{dest.name}: SHA-256 {actual}, ожидался {expected}")
        say(f"{dest.name}: SHA-256 совпал ({expected[:12]}…), {dest.stat().st_size / 2**20:.0f} МБ")
    return dest


# ---------------------------------------------------------------------------------------------
# Сверка с образом жюри

def load_launcher():
    spec = importlib.util.spec_from_file_location("qalqan_launcher", HERE / "launcher.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def check_version() -> None:
    """Сборка по тегу обязана называть себя этим тегом: подпись версии стоит в README, в свойствах exe
    и в списке «Приложения». Иначе пре-релиз v2 выходит с надписью «v1» внутри (так и было 10.12.2026)."""
    tag, version = os.environ.get("GITHUB_REF_NAME", ""), load_launcher().VERSION
    if os.environ.get("GITHUB_REF_TYPE") == "tag" and tag != version:
        raise SystemExit(f"Сборка по тегу {tag}, а в launcher.py VERSION = {version!r}: поправьте VERSION и переставьте тег")


def check_parity() -> None:
    """Windows-версия обязана отвечать как сервис жюри: те же настройки сервиса и флаги llama-server.
    Если Dockerfile, docker/entrypoint.sh или app/ изменились, а launcher.py — нет, сборка падает."""
    launcher = load_launcher()
    problems: list[str] = []

    lines, block = (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines(), []
    for i, line in enumerate(lines):
        if line.startswith("ENV "):
            block.append(line[4:])
            while lines[i].rstrip().endswith("\\"):
                i += 1
                block.append(lines[i])
    docker_env = dict(re.findall(r"([A-Z][A-Z0-9_]*)=(\S+)", " ".join(block).replace("\\", " ")))
    for key, value in launcher.JURY_ENV.items():
        if docker_env.get(key) != value:
            problems.append(f"Dockerfile: {key}={docker_env.get(key)!r}, в launcher.py {value!r}")
    extra = set(docker_env) - set(launcher.JURY_ENV) - {"MODEL_PATH", "LLAMA_URL", "LLAMA_THREADS"}
    if extra:
        problems.append(f"в Dockerfile есть переменные, которых нет в launcher.py: {sorted(extra)}")

    entry = (ROOT / "docker" / "entrypoint.sh").read_text(encoding="utf-8")
    flags = dict(zip(launcher.LLAMA_ARGS[::2], launcher.LLAMA_ARGS[1::2]))
    for flag, var in (("-t", "LLAMA_THREADS"), ("-c", "LLAMA_CTX"), ("-np", "LLAMA_PARALLEL"),
                      ("--cache-ram", "LLAMA_CACHE_RAM"), ("--ctx-checkpoints", "LLAMA_CTX_CHECKPOINTS")):
        m = re.search(re.escape(flag) + r' "\$\{' + var + r':-(\w+)\}"', entry)
        default = docker_env.get(var) or (m.group(1) if m else None)
        if default != flags.get(flag):
            problems.append(f"entrypoint.sh: {flag} {default!r}, в launcher.py {flags.get(flag)!r}")
    if len(flags) != 5:
        problems.append(f"в launcher.py лишние или недостающие флаги llama-server: {sorted(flags)}")

    used: set[str] = set()
    for path in sorted((ROOT / "app").glob("*.py")):
        used |= set(re.findall(r'(?:getenv\(|environ(?:\.get)?[\[(])\s*f?"([A-Z][A-Z0-9_]*)"',
                               path.read_text(encoding="utf-8")))
    known = set(launcher.JURY_ENV) | set(launcher.SERVICE_KNOBS) | {"LLAMA_URL"}
    if used - known:
        problems.append(f"в app/ появились настройки, не учтённые в launcher.py: {sorted(used - known)}")

    base = (ROOT / "base" / "Dockerfile").read_text(encoding="utf-8")
    m = re.search(r"^ARG LLAMA_TAG=(\S+)", base, flags=re.M)
    if not m or m.group(1) != LLAMA_TAG:
        problems.append(f"base/Dockerfile: LLAMA_TAG={m.group(1) if m else None}, в build.py {LLAMA_TAG}")

    if problems:
        raise SystemExit("Windows-версия разошлась с образом жюри:\n  - " + "\n  - ".join(problems))
    say("сверка с образом жюри: настройки сервиса, флаги llama-server и версия llama.cpp совпадают")


# ---------------------------------------------------------------------------------------------
# Программа (PyInstaller)

SPEC = """# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

a = Analysis(
    [{script!r}],
    pathex=[{stage!r}],
    datas={datas!r},
    hiddenimports=["app.server", "demo.serve", *collect_submodules("uvicorn")],
    excludes=["torch", "transformers", "numpy", "peft", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [("X utf8", None, "OPTION")],
    exclude_binaries=True, name={name!r}, console=False, upx=False,
    icon={icon!r}, version={version!r},
)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name={name!r})
"""

VERSION_INFO = """VSVersionInfo(
  ffi=FixedFileInfo(filevers=(1, 0, 0, 0), prodvers=(1, 0, 0, 0), mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('041904B0', [
      StringStruct('CompanyName', 'Cyber QALQAN Systems'),
      StringStruct('FileDescription', 'QALQAN Tutor'),
      StringStruct('FileVersion', '1.0.0.0'),
      StringStruct('InternalName', 'QALQAN Tutor'),
      StringStruct('OriginalFilename', 'QALQAN Tutor.exe'),
      StringStruct('ProductName', 'QALQAN Tutor'),
      StringStruct('ProductVersion', '1.0 (@LABEL@)')])]),
    VarFileInfo([VarStruct('Translation', [1049, 1200])])
  ]
)
"""


def freeze(work: Path, dist: Path) -> Path:
    """Замораживает лаунчер вместе с сервисом и страницей. Возвращает папку программы."""
    stage = work / "stage"
    shutil.rmtree(stage, ignore_errors=True)
    (stage / "demo").mkdir(parents=True)
    shutil.copytree(ROOT / "app", stage / "app", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(ROOT / "demo" / "serve.py", stage / "demo" / "serve.py")
    (stage / "demo" / "__init__.py").write_text("", encoding="utf-8")
    shutil.copy2(HERE / "launcher.py", stage / "qalqan_tutor.py")
    (work / "version_info.txt").write_text(VERSION_INFO.replace("@LABEL@", load_launcher().VERSION),
                                           encoding="utf-8")

    # данные кладутся так же, как лежат в образе жюри относительно app/: код ищет их от своего файла
    datas = [
        (str(ROOT / "prompts"), "prompts"),
        (str(ROOT / "data" / "train.csv"), "data"),
        (str(ROOT / "data" / "cards"), "data/cards"),
        (str(ROOT / "data" / "check.csv"), "data"),
        (str(ROOT / "demo" / "index.html"), "demo"),
        (str(ROOT / "demo" / "static"), "demo/static"),
        (str(HERE / "icon.ico"), "."),
    ]
    windows = os.name == "nt"
    spec = work / "qalqan_tutor.spec"
    spec.write_text(SPEC.format(
        script=str(stage / "qalqan_tutor.py"), stage=str(stage), datas=datas, name=APP_NAME,
        icon=str(HERE / "icon.ico") if windows else None,
        version=str(work / "version_info.txt") if windows else None), encoding="utf-8")
    say("PyInstaller…")
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
                    "--distpath", str(dist), "--workpath", str(work / "pyinstaller"), str(spec)], check=True)
    app_dir = dist / APP_NAME
    exe = app_dir / (APP_NAME + (".exe" if windows else ""))
    if not exe.exists():
        raise SystemExit(f"PyInstaller не создал {exe}")
    return app_dir


# ---------------------------------------------------------------------------------------------
# llama-server, модель, README

def add_llama(app_dir: Path, llama_zip: Path, license_file: Path | None, work: Path) -> list[str]:
    unpacked = work / "llama"
    shutil.rmtree(unpacked, ignore_errors=True)
    with zipfile.ZipFile(llama_zip) as z:
        z.extractall(unpacked)
    found = list(unpacked.rglob("llama-server.exe"))
    if len(found) != 1:
        raise SystemExit(f"в {llama_zip.name} найдено llama-server.exe: {len(found)}")
    src, dest = found[0].parent, app_dir / "llama"
    dest.mkdir(exist_ok=True)
    names = ["llama-server.exe", *sorted(p.name for p in src.glob("*.dll"))]
    for name in names:
        shutil.copy2(src / name, dest / name)
    system32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    added = []
    for name in MSVC_DLLS:
        if not (dest / name).exists() and (system32 / name).exists():
            shutil.copy2(system32 / name, dest / name)
            added.append(name)
    if license_file is not None:
        shutil.copy2(license_file, dest / "LICENSE-llama.cpp.txt")
    say(f"llama/: {len(names)} файлов из {llama_zip.name}; библиотеки Visual C++ из системы: {added or 'нет'}")
    return names + added


def write_readme(app_dir: Path) -> None:
    measured = json.loads((HERE / "measured.json").read_text(encoding="utf-8"))
    peak = measured.get("peak_mb")
    peak_line = (f"На проверке программа занимала около {peak / 1024:.1f} ГБ памяти.".replace(".", ",", 1) if peak
                 else "Сколько памяти занимает программа — измеряется при проверке сборки.")
    text = string.Template((HERE / "README_build.txt").read_text(encoding="utf-8")).substitute(
        peak_line=peak_line, llama_tag=LLAMA_TAG, model_release=MODEL_RELEASE, model_sha=MODEL_SHA256,
        version=load_launcher().VERSION)
    # Блокнот старых Windows 10 читает UTF-8 только с меткой в начале файла
    (app_dir / "README.txt").write_bytes(text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8-sig"))


def build_info(app_dir: Path, llama_files: list[str]) -> None:
    def version(name: str) -> str:
        try:
            from importlib.metadata import version as get

            return get(name)
        except Exception:  # noqa: BLE001
            return "?"

    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    info = {
        "name": APP_NAME, "version": load_launcher().VERSION, "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "commit": commit, "llama_cpp": LLAMA_TAG, "llama_zip": LLAMA_ZIP, "llama_zip_sha256": LLAMA_SHA256,
        "llama_files": llama_files, "model_release": MODEL_RELEASE, "model_sha256": MODEL_SHA256,
        "python": platform.python_version(),
        "packages": {n: version(n) for n in ("fastapi", "uvicorn", "pydantic", "requests", "starlette", "pyinstaller")},
        "llama_args": list(load_launcher().LLAMA_ARGS), "service_env": load_launcher().JURY_ENV,
    }
    (app_dir / "build-info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")


def make_zip(app_dir: Path, out: Path) -> Path:
    path = out / ZIP_NAME
    path.unlink(missing_ok=True)
    say("упаковываю zip…")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for file in sorted(app_dir.rglob("*")):
            if file.is_file():
                z.write(file, Path(APP_NAME) / file.relative_to(app_dir))
    return path


def folder_mb(path: Path) -> float:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 2**20


# ---------------------------------------------------------------------------------------------
# Установщик (Inno Setup)

def make_installer(app_dir: Path, out: Path) -> Path:
    iscc = shutil.which("iscc") or shutil.which("ISCC.exe")
    if not iscc:
        for root in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
            candidate = Path(root or "") / "Inno Setup 6" / "ISCC.exe"
            if root and candidate.exists():
                iscc = str(candidate)
                break
    if not iscc:
        raise SystemExit("Inno Setup не найден (ISCC.exe)")
    say(f"Inno Setup: {iscc}")
    subprocess.run([iscc, "/Qp", f"/DSourceDir={app_dir}", f"/DOutputDir={out}", f"/DOutputName={SETUP_NAME}",
                    f"/DIconFile={HERE / 'icon.ico'}", f"/DAppLabel={load_launcher().VERSION}",
                    str(HERE / "installer.iss")], check=True)
    path = out / f"{SETUP_NAME}.exe"
    if not path.exists():
        raise SystemExit(f"Inno Setup не создал {path}")
    return path


# ---------------------------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Сборка Windows-версии ИИ-репетитора")
    parser.add_argument("--out", type=Path, required=True, help="папка для результатов")
    parser.add_argument("--fetch", action="store_true", help="скачать llama.cpp и модель (со сверкой SHA-256)")
    parser.add_argument("--llama-zip", type=Path, help="готовый архив llama.cpp для Windows")
    parser.add_argument("--model", type=Path, help="готовый файл модели")
    parser.add_argument("--no-payload", action="store_true", help="только программа: без llama и модели")
    parser.add_argument("--installer", action="store_true", help="собрать установщик из готовой папки")
    args = parser.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work, dist = out / "work", out / "dist"
    sizes: dict[str, float] = {}

    if args.installer:
        setup = make_installer(dist / APP_NAME, out)
        sizes["setup_mb"] = round(setup.stat().st_size / 2**20, 1)
        say(f"установщик: {setup.name}, {sizes['setup_mb']} МБ, SHA-256 {sha256(setup)}")
    else:
        check_version()
        check_parity()
        app_dir = freeze(work, dist)
        llama_files: list[str] = []
        if not args.no_payload:
            cache = out / "downloads"
            llama_zip = args.llama_zip or (fetch(LLAMA_URL, cache / LLAMA_ZIP) if args.fetch else None)
            model = args.model or (fetch(MODEL_URL, cache / "model.gguf") if args.fetch else None)
            if llama_zip is None or model is None:
                raise SystemExit("нужны --fetch либо --llama-zip и --model (или --no-payload для пробы)")
            fetch(LLAMA_URL, llama_zip, LLAMA_SHA256)   # файл уже есть — только сверка
            fetch(MODEL_URL, model, MODEL_SHA256)
            license_file = fetch(LLAMA_LICENSE_URL, cache / "LICENSE-llama.cpp.txt") if args.fetch else None
            llama_files = add_llama(app_dir, llama_zip, license_file, work)
            (app_dir / "models").mkdir(exist_ok=True)
            shutil.copy2(model, app_dir / "models" / "model.gguf")
        write_readme(app_dir)
        build_info(app_dir, llama_files)
        sizes["folder_mb"] = round(folder_mb(app_dir), 1)
        say(f"папка программы: {app_dir}, {sizes['folder_mb']} МБ")
        if not args.no_payload:
            archive = make_zip(app_dir, out)
            sizes["zip_mb"] = round(archive.stat().st_size / 2**20, 1)
            say(f"zip: {archive.name}, {sizes['zip_mb']} МБ, SHA-256 {sha256(archive)}")

    record = out / "sizes.json"
    known = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
    record.write_text(json.dumps({**known, **sizes}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
