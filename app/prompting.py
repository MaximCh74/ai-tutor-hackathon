"""Единый промпт для дообучения и инференса.

Один и тот же код строит вход модели в Kaggle-ноутбуке (SFT) и в сервисе (llama-server),
поэтому модель на инференсе видит ровно то, на чём училась.

Формат — чат-шаблон Qwen3.5 с выключенным мышлением, собранный вручную, чтобы
не зависеть от версии jinja-шаблона в llama.cpp и transformers.
"""

from __future__ import annotations

import json
import os
import re

from app.leak import is_same_answer

# Офлайн-справочник (app/cards.py): CARDS=1 — подставлять карточку темы в промпт.
# Обучение и инференс должны идти с одинаковым значением.
USE_CARDS = os.getenv("CARDS", "0") == "1"

# Формат ответа МОДЕЛИ (сервис наружу всегда отдаёт один и тот же JSON из трёх полей):
#   json  — по умолчанию: модель печатает JSON целиком (текущая обученная модель);
#   lines — «строка на поле»: диагноз, шаги и проверочный вопрос с новой строки, без ключей,
#           кавычек и скобок; JSON собирает код (на ~17 токенов меньше генерации на ответ).
# Обучение, n-gram кэш и сервис должны идти с одним значением ANSWER_FORMAT (как CARDS).
ANSWER_FORMATS = ("json", "lines")


def answer_format(value: str | None = None) -> str:
    """Формат из аргумента или переменной ANSWER_FORMAT; пусто — json, опечатка — ошибка."""
    fmt = (os.getenv("ANSWER_FORMAT", "") if value is None else value).strip().lower() or "json"
    if fmt not in ANSWER_FORMATS:
        raise ValueError(f"ANSWER_FORMAT={fmt!r}: допустимо {' или '.join(ANSWER_FORMATS)}")
    return fmt


ANSWER_FORMAT = answer_format()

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


def user_message(row: dict, use_cards: bool | None = None) -> str:
    lang = "kk" if row.get("language") == "kk" else "ru"
    right = student_is_right(row)
    subj = SUBJECT_NAMES[lang].get(row.get("subject", ""), row.get("subject", ""))
    msg = (f"Язык: {lang}\nПредмет: {subj}\n"
           f"Задача: {row['task']}\n"
           f"Верный ответ: {row['correct_answer']}\n"
           f"Ответ ученика: {row['student_answer']} ({VERDICT[lang][right]})")
    if USE_CARDS if use_cards is None else use_cards:
        from app.cards import card_line, find_card
        card, _ = find_card(row)
        if card:
            msg += "\n" + card_line(card, lang)
    return msg


def prompt_text(row: dict, use_cards: bool | None = None) -> str:
    """Полный текст промпта в формате чат-шаблона Qwen3.5 (без мышления).

    Системного промпта и few-shot нет: формат ответа модель берёт из дообучения,
    а короткий промпт — это быстрый префилл (скорость жюри меряет в ток/с).
    """
    return (f"<|im_start|>user\n{user_message(row, use_cards)}<|im_end|>\n"
            "<|im_start|>assistant\n<think>\n\n</think>\n\n")


def split_hints(ref_hints: str) -> list[str]:
    """Шаги эталона разделены « | »; одиночная «|» бывает внутри формул (|z|, |ΔH|)."""
    return [s.strip() for s in ref_hints.split(" | ") if s.strip()]


def reference_answer(row: dict) -> dict:
    return {"diagnosis": row["ref_diagnosis"].strip(),
            "hint_steps": split_hints(row["ref_hints"]),
            "check_question": row["ref_check"].strip()}


_BREAKS = re.compile(r"\s*[\r\n\u2028\u2029\u0085]+\s*")


def render_answer(ans: dict, fmt: str | None = None) -> str:
    """Ответ в том виде, в каком его печатает модель (без конца реплики).

    json  — как раньше, байт в байт: json.dumps(..., ensure_ascii=False).
    lines — диагноз, шаги, вопрос; каждое поле на своей строке. Разбор однозначен, только если
            в полях нет переводов строк (их заменяем пробелом), диагноз и вопрос непустые и
            шагов не меньше двух — иначе ошибка: такие данные чинят до обучения.
    """
    fmt = ANSWER_FORMAT if fmt is None else answer_format(fmt)
    if fmt == "json":
        return json.dumps(ans, ensure_ascii=False)
    diag = _BREAKS.sub(" ", str(ans["diagnosis"])).strip()
    hints = [h for h in (_BREAKS.sub(" ", str(x)).strip() for x in ans["hint_steps"]) if h]
    check = _BREAKS.sub(" ", str(ans["check_question"])).strip()
    if not diag or not check or len(hints) < 2:
        raise ValueError("формат lines: нужен непустой диагноз, непустой вопрос и минимум два шага")
    return "\n".join([diag, *hints, check])


def target_text(row: dict, fmt: str | None = None) -> str:
    """Цель для SFT: ответ эталона в формате ANSWER_FORMAT + конец реплики."""
    try:
        return render_answer(reference_answer(row), fmt) + "<|im_end|>"
    except ValueError as exc:
        raise ValueError(f"запись id={row.get('id')}: {exc}") from None
