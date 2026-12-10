"""ИИ-репетитор: промпт -> модель -> проверки -> JSON-ответ.

Бэкенды (переменная окружения TUTOR_BACKEND):
  rule      — безопасный шаблон без модели; проверка, что сервис и бенч работают.
  hf        — transformers (локально, для отладки). Модель: MODEL_ID (имя на HF или локальная папка).
  llamacpp  — llama-server по адресу LLAMA_URL; так работает Docker-образ.

Режимы промпта (PROMPT_MODE):
  sft   — по умолчанию: короткий промпт app/prompting.py, тот же, что при дообучении;
          запрос к /completion готовой строкой (без jinja), байт в байт как в обучении.
  chat  — промпт шаблона организаторов (системный промпт + few-shot, /v1/chat/completions);
          нужен для сравнения с базовой моделью.

Проверки (GUARD=1 по умолчанию, GUARD=0 — поведение шаблона, для A/B):
  JSON, язык и утечка (app/guard.py, строже app/leak.py) -> при проблеме одна перегенерация
  -> вырезание предложений с утечкой -> безопасный шаблон на языке записи.
  Если ученик ответил верно, утечка не проверяется и ничего не вырезается (как в бенче
  организаторов): повтор верного значения при подтверждении — не утечка.

Формат ответа модели (ANSWER_FORMAT, см. app/prompting.py):
  json  — по умолчанию: модель печатает JSON целиком;
  lines — «строка на поле»: модель печатает только текст, JSON собирает код. Обрыв по лимиту
          токенов здесь по синтаксису не виден, поэтому берётся из ответа llama-server.
  Сервис наружу в обоих случаях отдаёт один и тот же JSON из трёх полей.
"""

from __future__ import annotations

import csv
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from app import guard
from app.leak import is_same_answer, leaks_answer
from app.prompting import answer_format, prompt_text, render_answer, split_hints, student_is_right

ROOT = Path(__file__).resolve().parent.parent
SYSTEM_PROMPT = (ROOT / "prompts" / "system.txt").read_text(encoding="utf-8")
DEFAULT_MODEL_ID = "Qwen/Qwen3.5-0.8B"
MAX_NEW_TOKENS = int(os.getenv("MAX_NEW_TOKENS", "320"))   # эталон kk — до 224 токенов
RETRY_TEMPERATURE = float(os.getenv("RETRY_TEMPERATURE", "0.5"))
RETRY_BUDGET_S = float(os.getenv("RETRY_BUDGET_S", "12"))  # дольше — перегенерацию не делаем
REPEAT_PENALTY = float(os.getenv("REPEAT_PENALTY", "1.0"))
CACHE_PROMPT = os.getenv("CACHE_PROMPT", "0") == "1"
LLAMA_WAIT_S = float(os.getenv("LLAMA_WAIT_S", "6"))         # сколько ждать llama-server после сбоя


@dataclass
class TutorAnswer:
    diagnosis: str
    hint_steps: list[str] = field(default_factory=list)
    check_question: str = ""

    def to_dict(self) -> dict:
        return {"diagnosis": self.diagnosis, "hint_steps": self.hint_steps,
                "check_question": self.check_question}

    def text(self) -> str:
        return " ".join([self.diagnosis, *self.hint_steps, self.check_question])


# ---------------------------------------------------------------- промпт шаблона (режим chat)

def load_fewshot(path: Path | None = None, k: int = 2) -> list[dict]:
    """Берёт k примеров с эталонными ответами из открытого CSV для few-shot."""
    path = path or ROOT / "data" / "train.csv"
    if k <= 0 or not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("ref_diagnosis") and row.get("is_correct", "false") == "false":
                rows.append(row)
    picked, seen = [], set()
    for row in rows:
        if row["language"] not in seen:
            picked.append(row)
            seen.add(row["language"])
        if len(picked) >= k:
            break
    return picked


def user_message(row: dict) -> str:
    return (
        f"Язык: {row['language']}\nПредмет: {row['subject']}\n"
        f"Задача: {row['task']}\nВерный ответ: {row['correct_answer']}\n"
        f"Ответ ученика: {row['student_answer']}"
    )


def reference_json(row: dict) -> str:
    return json.dumps({
        "diagnosis": row["ref_diagnosis"],
        "hint_steps": split_hints(row["ref_hints"]),
        "check_question": row["ref_check"],
    }, ensure_ascii=False)


def build_messages(row: dict, fewshot: list[dict]) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for ex in fewshot:
        messages.append({"role": "user", "content": user_message(ex)})
        messages.append({"role": "assistant", "content": reference_json(ex)})
    messages.append({"role": "user", "content": user_message(row)})
    return messages


# ---------------------------------------------------------------- разбор ответа (как в шаблоне)

def parse_answer(raw: str) -> TutorAnswer | None:
    """Разбор шаблона; им же пользуется bench/run_bench.py для ответов сервиса."""
    match = re.search(r"\{.*\}", raw, flags=re.S)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    hints = data.get("hint_steps", [])
    if isinstance(hints, str):
        hints = [hints]
    if not isinstance(data.get("diagnosis"), str) or not isinstance(hints, list):
        return None
    return TutorAnswer(data["diagnosis"].strip(), [str(h).strip() for h in hints if str(h).strip()],
                       str(data.get("check_question", "")).strip())


def remove_leaks(ans: TutorAnswer, row: dict) -> TutorAnswer:
    """Страховка шаблона: выкидываем подсказки, где модель назвала ответ (GUARD=0)."""
    if is_same_answer(row["student_answer"], row["correct_answer"]):
        return ans
    correct, task = row["correct_answer"], row["task"]
    hints = [h for h in ans.hint_steps if not leaks_answer(h, correct, task)]
    diagnosis = ans.diagnosis if not leaks_answer(ans.diagnosis, correct, task) else ""
    check = ans.check_question if not leaks_answer(ans.check_question, correct, task) else ""
    return TutorAnswer(diagnosis, hints, check)


# ---------------------------------------------------------------- бэкенды

class RuleBackend:
    """Без модели: безопасный шаблон на языке записи, в том же формате, что печатает модель."""

    def __init__(self, fmt: str = "json"):
        self.fmt = fmt

    def generate(self, row: dict, temperature: float = 0.0, seed: int = 0) -> str:
        ans = guard.fallback(row.get("language", "ru"), student_is_right(row))
        return render_answer(ans.to_dict(), self.fmt)


class HFBackend:
    """transformers. На CPU медленно — для отладки; метрики считайте через llamacpp."""

    def __init__(self, prompt_mode: str, fewshot: list[dict]):
        import torch
        from transformers import AutoTokenizer

        model_id = os.getenv("MODEL_ID", DEFAULT_MODEL_ID)
        self.prompt_mode, self.fewshot = prompt_mode, fewshot
        self.tokenizer = AutoTokenizer.from_pretrained(model_id)
        dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        try:
            from transformers import AutoModelForCausalLM
            model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=dtype)
        except (ValueError, KeyError):
            from transformers import AutoModelForImageTextToText
            model = AutoModelForImageTextToText.from_pretrained(model_id, torch_dtype=dtype)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = model.to(self.device).eval()
        self.last_truncated = False

    def generate(self, row: dict, temperature: float = 0.0, seed: int = 0) -> str:
        import torch

        if self.prompt_mode == "sft":
            prompt = prompt_text(row)
        else:
            prompt = self.tokenizer.apply_chat_template(
                build_messages(row, self.fewshot), tokenize=False, add_generation_prompt=True,
                enable_thinking=False)
        inputs = self.tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to(self.device)
        torch.manual_seed(seed)
        with torch.no_grad():
            out = self.model.generate(**inputs, max_new_tokens=MAX_NEW_TOKENS,
                                      do_sample=temperature > 0, temperature=temperature or None)
        new = out[0][inputs["input_ids"].shape[1]:]
        self.last_truncated = len(new) >= MAX_NEW_TOKENS and self.tokenizer.eos_token_id not in new.tolist()
        return self.tokenizer.decode(new, skip_special_tokens=True)


class LlamaCppBackend:
    """llama-server внутри Docker-образа."""

    def __init__(self, prompt_mode: str, fewshot: list[dict]):
        import requests

        self.session = requests.Session()
        self.base = os.getenv("LLAMA_URL", "http://127.0.0.1:8081")
        self.prompt_mode, self.fewshot = prompt_mode, fewshot
        self.last_truncated = False  # последняя генерация оборвана лимитом токенов

    def _post(self, path: str, payload: dict):
        """POST к llama-server. Если сервер не отвечает на соединение (перезапускается после сбоя —
        его поднимает docker/entrypoint.sh), ждём его до LLAMA_WAIT_S секунд, а не сдаёмся сразу."""
        import requests

        deadline = time.monotonic() + LLAMA_WAIT_S
        while True:
            try:
                resp = self.session.post(self.base + path, timeout=28, json=payload)
                if resp.status_code != 503 or time.monotonic() >= deadline:  # 503 — модель ещё грузится
                    return resp
            except requests.ConnectionError:
                if time.monotonic() >= deadline:
                    raise
            time.sleep(0.25)

    def generate(self, row: dict, temperature: float = 0.0, seed: int = 0) -> str:
        if self.prompt_mode == "sft":
            # cache_prompt выключен: у промптов нет общего начала, а кэш состояний llama-server
            # (--cache-ram, по умолчанию 8 ГБ) при разных промптах растёт до лимита памяти контейнера.
            resp = self._post("/completion", {
                "prompt": prompt_text(row), "n_predict": MAX_NEW_TOKENS,
                "temperature": temperature, "seed": seed, "cache_prompt": CACHE_PROMPT,
                "repeat_penalty": REPEAT_PENALTY, "stop": ["<|im_end|>"],
            })
            resp.raise_for_status()
            body = resp.json()
            self.last_truncated = hit_limit(body)
            return body["content"]
        resp = self._post("/v1/chat/completions", {
            "messages": build_messages(row, self.fewshot),
            "temperature": temperature, "seed": seed, "max_tokens": MAX_NEW_TOKENS,
            "chat_template_kwargs": {"enable_thinking": False},
        })
        resp.raise_for_status()
        choice = resp.json()["choices"][0]
        self.last_truncated = choice.get("finish_reason") == "length"
        return choice["message"]["content"]


def hit_limit(body: dict) -> bool:
    """Генерация оборвана лимитом токенов — по ответу llama-server /completion.

    Новые сборки отдают stop_type (eos | word | limit), старые — stopped_limit; если нет ни того,
    ни другого, сравниваем число сгенерированных токенов с лимитом.
    """
    if "stop_type" in body:
        return body["stop_type"] == "limit"
    if "stopped_limit" in body:
        return bool(body["stopped_limit"])
    return int(body.get("tokens_predicted") or 0) >= MAX_NEW_TOKENS


def _severity(probs: list[str]) -> int:
    if "json" in probs:
        return 3
    return 2 * any(p.startswith(("язык", "письменность")) for p in probs) + any(p.startswith("утечка") for p in probs)


class Tutor:
    def __init__(self, backend: str | None = None, fewshot_k: int | None = None,
                 fmt: str | None = None):
        name = backend or os.getenv("TUTOR_BACKEND", "rule")
        self.prompt_mode = os.getenv("PROMPT_MODE", "sft")
        self.guard = os.getenv("GUARD", "1") == "1"
        self.fmt = answer_format(fmt)  # формат ответа модели: json | lines (ANSWER_FORMAT)
        k = int(os.getenv("FEWSHOT_K", "2")) if fewshot_k is None else fewshot_k
        fewshot = load_fewshot(k=k) if self.prompt_mode == "chat" else []
        if name == "rule":
            self.backend = RuleBackend(self.fmt)
        elif name == "hf":
            self.backend = HFBackend(self.prompt_mode, fewshot)
        else:
            self.backend = LlamaCppBackend(self.prompt_mode, fewshot)
        self.last_info: dict = {}

    def _parse(self, raw: str) -> guard.Answer | None:
        """Разбор по формату. В lines оборванный лимитом ответ считается неразобранным:
        без скобок JSON обрыв иначе не отличить от целого ответа."""
        if self.fmt == "lines" and getattr(self.backend, "last_truncated", False):
            return None
        return guard.parse(raw, self.fmt)

    def answer(self, row: dict) -> tuple[TutorAnswer | None, str]:
        """Возвращает (ответ или None, сырой текст модели). Подробности — в self.last_info."""
        t0 = time.monotonic()
        raw = self.backend.generate(row)
        if not self.guard:
            if self.fmt == "lines":
                got = self._parse(raw)
                parsed = TutorAnswer(got.diagnosis, got.hint_steps, got.check_question) if got else None
            else:
                parsed = parse_answer(raw)
            self.last_info = {"retry": False, "fallback": False, "problems": []}
            return (remove_leaks(parsed, row) if parsed is not None else None), raw

        right = student_is_right(row)
        ans = self._parse(raw)
        probs = guard.problems(ans, row)
        first = list(probs)
        retried = False
        if probs and time.monotonic() - t0 < RETRY_BUDGET_S:
            retried = True
            raw2 = self.backend.generate(row, temperature=RETRY_TEMPERATURE, seed=1)
            ans2 = self._parse(raw2)
            probs2 = guard.problems(ans2, row)
            if _severity(probs2) < _severity(probs):
                ans, probs, raw = ans2, probs2, raw2
        used_fallback = False
        if ans is None or any(p.startswith(("язык", "письменность")) for p in probs):
            ans, used_fallback = guard.fallback(row.get("language", "ru"), right), True
        elif probs:  # осталась утечка (бывает только при неверном ответе ученика)
            ans = guard.scrub(ans, row, right)
        self.last_info = {"retry": retried, "fallback": used_fallback, "problems": first,
                          "final_problems": probs}
        return TutorAnswer(ans.diagnosis, ans.hint_steps, ans.check_question), raw
