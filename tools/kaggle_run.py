"""Запуск Kaggle-ноутбука из терминала: подставляет коммит и параметры, пушит на GPU T4.

  .venv-kaggle/bin/python tools/kaggle_run.py --slug ai-tutor-sft-v1 HOLDOUT=1 QUANTS=Q6_K,Q4_K_M
  .venv-kaggle/bin/kaggle kernels status smartgreen/ai-tutor-sft-v1
  .venv-kaggle/bin/kaggle kernels output smartgreen/ai-tutor-sft-v1 -p internal/kaggle/v1

Токен — в ~/.kaggle/access_token (в репозиторий не кладётся).
Коммит берётся из origin/main: сначала push, потом запуск.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "kaggle" / "ai-tutor-sft.ipynb"
USER = "smartgreen"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title")
    ap.add_argument("--public", action="store_true")
    ap.add_argument("params", nargs="*", help="KEY=VALUE для os.environ в ноутбуке")
    args = ap.parse_args()

    commit = subprocess.run(["git", "rev-parse", "origin/main"], cwd=ROOT, capture_output=True,
                            text=True, check=True).stdout.strip()
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        src = cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])
        src = re.sub(r"COMMIT = '[^']*'", f"COMMIT = '{commit}'", src)
        for kv in args.params:
            k, v = kv.split("=", 1)
            src, n = re.subn(rf"'{k}': '[^']*'", f"'{k}': '{v}'", src)
            if n == 0 and "os.environ.update" in src:
                src = src.replace("os.environ.update({", f"os.environ.update({{\n    '{k}': '{v}',", 1)
        cell["source"] = src

    title = args.title or args.slug
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "notebook.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
        (tmp / "kernel-metadata.json").write_text(json.dumps({
            "id": f"{USER}/{args.slug}", "title": title, "code_file": "notebook.ipynb",
            "language": "python", "kernel_type": "notebook", "is_private": not args.public,
            "enable_gpu": True, "enable_internet": True,
            "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": [],
        }, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"коммит {commit[:7]}, параметры {args.params}")
        kaggle = Path(sys.executable).parent / "kaggle"
        subprocess.run([str(kaggle), "kernels", "push", "-p", str(tmp), "--accelerator", "NvidiaTeslaT4"],
                       check=True)


if __name__ == "__main__":
    main()
