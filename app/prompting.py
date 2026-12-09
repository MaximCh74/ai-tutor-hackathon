"""Единый промпт для дообучения и инференса.

Один и тот же код строит вход модели в Kaggle-ноутбуке (SFT) и в сервисе (llama-server),
поэтому модель на инференсе видит ровно то, на чём училась.

Формат — чат-шаблон Qwen3.5 с выключенным мышлением, собранный вручную, чтобы
не зависеть от версии jinja-шаблона в llama.cpp и transformers.
"""

from __future__ import annotations

import json
import os

from app.leak import is_same_answer

# Офлайн-справочник (app/cards.py): CARDS=1 — подставлять карточку темы в промпт.
# Обучение и инференс должны идти с одинаковым значением.
USE_CARDS = os.getenv("CARDS", "0") == "1"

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


# Педагогический стиль (docs/METHODICHKA.md): STYLE=<режим> — брать диагноз, переписанный
# tools/restyle.py и прошедший проверки (data/style/diagnosis_<режим>.json); иначе — эталон как есть.
STYLE = os.getenv("STYLE", "")
_STYLED: dict[str, str] | None = None


def styled_diagnosis(row: dict) -> str | None:
    global _STYLED
    if not STYLE:
        return None
    if _STYLED is None:
        from pathlib import Path
        path = Path(__file__).resolve().parent.parent / "data" / "style" / f"diagnosis_{STYLE}.json"
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        _STYLED = {k: v["diagnosis"] for k, v in data.items() if v.get("ok")}
    return _STYLED.get(str(row.get("id")))


def reference_answer(row: dict) -> dict:
    return {"diagnosis": styled_diagnosis(row) or row["ref_diagnosis"].strip(),
            "hint_steps": split_hints(row["ref_hints"]),
            "check_question": row["ref_check"].strip()}


def target_text(row: dict) -> str:
    """Цель для SFT: компактный JSON эталона + конец реплики."""
    return json.dumps(reference_answer(row), ensure_ascii=False) + "<|im_end|>"
