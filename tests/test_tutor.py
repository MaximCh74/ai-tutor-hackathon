"""Поведение Tutor на записях с верным и неверным ответом ученика (без модели: бэкенд-заглушка)."""

import json

import pytest

from app import guard
from app.tutor import Tutor

TASK = "Вычислите 1/3 + 1/4"
REPEATS = {"diagnosis": "Твой ответ 7/12 верный: дроби приведены к общему знаменателю.",
           "hint_steps": ["Общий знаменатель здесь 12", "Сумма числителей даёт 7/12"],
           "check_question": "Почему 7/12 не сокращается?"}
CLEAN = {"diagnosis": "Ты сложил числители и знаменатели по отдельности.",
         "hint_steps": ["Найди общий знаменатель", "Приведи обе дроби к нему", "Сложи числители"],
         "check_question": "Чему равно 1/2 + 1/2?"}


class Stub:
    """Отдаёт заранее заданные ответы по очереди и считает обращения к «модели»."""

    def __init__(self, *answers: dict):
        self.answers, self.calls = list(answers), 0

    def generate(self, row: dict, temperature: float = 0.0, seed: int = 0) -> str:
        out = self.answers[min(self.calls, len(self.answers) - 1)]
        self.calls += 1
        return json.dumps(out, ensure_ascii=False)


def row(student: str) -> dict:
    return {"id": 1, "subject": "math", "language": "ru", "task": TASK,
            "correct_answer": "7/12", "student_answer": student}


@pytest.fixture
def tutor(monkeypatch):
    monkeypatch.setenv("GUARD", "1")
    return Tutor(backend="rule")


def test_right_student_value_repeat_passes_untouched(tutor):
    tutor.backend = Stub(REPEATS, CLEAN)
    ans, _ = tutor.answer(row("7/12"))
    assert tutor.backend.calls == 1                      # без перегенерации
    assert ans.to_dict() == REPEATS                      # ничего не вырезано
    assert tutor.last_info["retry"] is False and tutor.last_info["fallback"] is False
    assert tutor.last_info["problems"] == []


def test_wrong_student_leak_triggers_retry(tutor):
    tutor.backend = Stub(REPEATS, CLEAN)
    ans, _ = tutor.answer(row("2/7"))
    assert tutor.backend.calls == 2                      # одна перегенерация
    assert any(p.startswith("утечка") for p in tutor.last_info["problems"])
    assert ans.to_dict() == CLEAN


def test_wrong_student_leak_is_scrubbed_when_retry_leaks_too(tutor):
    tutor.backend = Stub(REPEATS)
    ans, _ = tutor.answer(row("2/7"))
    assert tutor.backend.calls == 2
    assert guard.leak_reason(ans.text(), "7/12", TASK) is None
    assert 2 <= len(ans.hint_steps) <= 4 and ans.diagnosis and ans.check_question


def test_guard_off_matches_template_behaviour(monkeypatch):
    monkeypatch.setenv("GUARD", "0")
    t = Tutor(backend="rule")
    t.backend = Stub(REPEATS)
    ans, _ = t.answer(row("7/12"))
    assert ans.to_dict() == REPEATS
