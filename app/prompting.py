"""Единый промпт для дообучения и инференса.

Один и тот же код строит вход модели в Kaggle-ноутбуке (SFT) и в сервисе (llama-server),
поэтому модель на инференсе видит ровно то, на чём училась.

Формат — чат-шаблон Qwen3.5 с выключенным мышлением, собранный вручную, чтобы
не зависеть от версии jinja-шаблона в llama.cpp и transformers.
"""

from __future__ import annotations

import json

from app.leak import is_same_answer

SYSTEM = ("Ты — репетитор. Ответь JSON {diagnosis, hint_steps, check_question} "
          "на языке задачи. Верный ответ не называй.")

SUBJECT_NAMES = {
    "ru": {"math": "математика", "physics": "физика", "chemistry": "химия",
           "informatics": "информатика"},
    "kk": {"math": "математика", "physics": "физика", "chemistry": "химия",
           "informatics": "информатика"},
}

# Метка верности ответа ученика — вычисляется кодом, модель её не угадывает
VERDICT = {
    "ru": {True: "верный", False: "неверный"},
    "kk": {True: "дұрыс", False: "қате"},
}


def student_is_right(row: dict) -> bool:
    return is_same_answer(row["student_answer"], row["correct_answer"])


def user_message(row: dict) -> str:
    lang = "kk" if row.get("language") == "kk" else "ru"
    right = student_is_right(row)
    subj = SUBJECT_NAMES[lang].get(row.get("subject", ""), row.get("subject", ""))
    return (f"Язык: {lang}\nПредмет: {subj}\n"
            f"Задача: {row['task']}\n"
            f"Верный ответ: {row['correct_answer']}\n"
            f"Ответ ученика: {row['student_answer']} ({VERDICT[lang][right]})")


def prompt_text(row: dict) -> str:
    """Полный текст промпта в формате чат-шаблона Qwen3.5 (без мышления)."""
    return (f"<|im_start|>system\n{SYSTEM}<|im_end|>\n"
            f"<|im_start|>user\n{user_message(row)}<|im_end|>\n"
            "<|im_start|>assistant\n<think>\n\n</think>\n\n")


def split_hints(ref_hints: str) -> list[str]:
    """Шаги эталона разделены « | »; одиночная «|» бывает внутри формул (|z|, |ΔH|)."""
    return [s.strip() for s in ref_hints.split(" | ") if s.strip()]


def reference_answer(row: dict) -> dict:
    return {"diagnosis": row["ref_diagnosis"].strip(),
            "hint_steps": split_hints(row["ref_hints"]),
            "check_question": row["ref_check"].strip()}


def target_text(row: dict) -> str:
    """Цель для SFT: компактный JSON эталона + конец реплики."""
    return json.dumps(reference_answer(row), ensure_ascii=False) + "<|im_end|>"
