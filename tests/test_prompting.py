"""Цель обучения и формат ответа модели (ANSWER_FORMAT): json по умолчанию, lines — «строка на поле»."""

import csv
import json
from pathlib import Path

import pytest

from app.guard import parse_lines
from app.prompting import answer_format, reference_answer, render_answer, target_text

DATA = Path(__file__).resolve().parent.parent / "data"
REF = {"diagnosis": "Ты сложил знаменатели.", "hint_steps": ["Найди общий знаменатель", "Сложи числители"],
       "check_question": "Чему равно 1/2 + 1/2?"}


def rows_with_refs() -> list[dict]:
    out = []
    for name in ("train.csv", "check.csv"):
        with (DATA / name).open(encoding="utf-8") as f:
            out += [r for r in csv.DictReader(f) if r.get("ref_diagnosis")]
    return out


def test_format_comes_from_env(monkeypatch):
    monkeypatch.delenv("ANSWER_FORMAT", raising=False)
    assert answer_format() == "json"
    monkeypatch.setenv("ANSWER_FORMAT", "")
    assert answer_format() == "json"
    monkeypatch.setenv("ANSWER_FORMAT", " LINES ")
    assert answer_format() == "lines"
    monkeypatch.setenv("ANSWER_FORMAT", "xml")
    with pytest.raises(ValueError):
        answer_format()


def test_json_target_is_byte_identical_to_the_trained_one():
    """Текущая модель обучена на этой цели — формат json меняться не должен."""
    rows = rows_with_refs()
    assert len(rows) >= 2000
    for row in rows:
        assert target_text(row, "json") == json.dumps(reference_answer(row), ensure_ascii=False) + "<|im_end|>"


def test_lines_target_round_trips_on_all_references():
    """Цель в формате lines разбирается обратно ровно в эталон — на всех открытых записях."""
    for row in rows_with_refs():
        ref = reference_answer(row)
        target = target_text(row, "lines")
        assert target.endswith("<|im_end|>")
        body = target[: -len("<|im_end|>")]
        assert body.count("\n") == len(ref["hint_steps"]) + 1
        assert parse_lines(body).to_dict() == ref, row["id"]


def test_lines_has_no_json_scaffolding():
    assert render_answer(REF, "lines") == ("Ты сложил знаменатели.\nНайди общий знаменатель\n"
                                           "Сложи числители\nЧему равно 1/2 + 1/2?")


def test_line_breaks_inside_fields_are_collapsed():
    ans = {"diagnosis": "Первая часть.\nВторая часть.", "hint_steps": ["Шаг\r\n один", "Шаг два", " "],
           "check_question": "Вопрос?\n"}
    text = render_answer(ans, "lines")
    assert text.split("\n") == ["Первая часть. Вторая часть.", "Шаг один", "Шаг два", "Вопрос?"]


@pytest.mark.parametrize("broken", [
    {**REF, "diagnosis": " "},
    {**REF, "check_question": ""},
    {**REF, "hint_steps": ["Один шаг"]},
])
def test_lines_rejects_rows_that_cannot_be_parsed_back(broken):
    with pytest.raises(ValueError):
        render_answer(broken, "lines")
    row = {"id": "x7", "ref_diagnosis": broken["diagnosis"], "ref_hints": " | ".join(broken["hint_steps"]),
           "ref_check": broken["check_question"]}
    with pytest.raises(ValueError, match="x7"):
        target_text(row, "lines")
    assert target_text(row, "json").endswith("<|im_end|>")  # формат json таких проверок не делает, как раньше
