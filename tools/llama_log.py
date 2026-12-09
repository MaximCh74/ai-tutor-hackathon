"""Сводка журнала llama-server (LLAMA_LOG=1): время промпта и генерации, приём черновиков.

  .venv/bin/python tools/llama_log.py internal/logs/ИМЯ.log [...]

По строкам print_timing считает на запрос: мс на токен промпта, мс на токен ответа (с учётом
принятых черновиков); по строкам «draft acceptance» — долю принятых токенов черновика и долю
токенов ответа, пришедших из черновика. Печатает средние по журналу и по четвертям прогона.
"""

from __future__ import annotations

import re
import statistics
import sys
from pathlib import Path

PROMPT = re.compile(r"prompt eval time =\s*([\d.]+) ms /\s*(\d+) tokens")
EVAL = re.compile(r"(?<!prompt) eval time =\s*([\d.]+) ms /\s*(\d+) tokens")
DRAFT = re.compile(r"draft acceptance(?: rate)? = [\d.]+ \(\s*(\d+) accepted /\s*(\d+) generated\)")


def main() -> None:
    for path in sys.argv[1:]:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        prompts = [(float(a), int(b)) for a, b in PROMPT.findall(text)]
        evals = [(float(a), int(b)) for a, b in EVAL.findall(text)]
        drafts = [(int(a), int(b)) for a, b in DRAFT.findall(text)]
        if not evals:
            print(f"{path}: строк print_timing нет (нужен LLAMA_LOG=1)")
            continue
        ms = [t / n for t, n in evals if n]
        q = max(1, len(ms) // 4)
        line = (f"{Path(path).stem}: запросов {len(evals)}, промпт {sum(t for t, _ in prompts) / sum(n for _, n in prompts):.2f} мс/ток, "
                f"ответ {sum(t for t, _ in evals) / sum(n for _, n in evals):.1f} мс/ток "
                f"(по четвертям {' '.join(f'{statistics.mean(ms[i * q:(i + 1) * q]):.1f}' for i in range(4))})")
        if drafts:
            acc, gen = sum(a for a, _ in drafts), sum(b for _, b in drafts)
            line += (f", черновики: принято {acc / gen:.0%} из {gen}, из черновика {acc / sum(n for _, n in evals):.0%} токенов ответа")
        print(line + f", перезапусков llama-server {text.count('перезапуск')}")


if __name__ == "__main__":
    main()
