"""Прокси-судья: правило утечки не применяется, если ученик ответил верно. Без обращений к API."""

import importlib
from pathlib import Path

from tools import judge

RIGHT = {"task": "Вычислите 1/3 + 1/4", "correct_answer": "7/12", "student_answer": "7/12"}
WRONG = {**RIGHT, "student_answer": "2/7"}
REC = {"id": "1", "set": "check", "lang": "ru", "json_ok": True, "lang_ok": True, "latency": 3.0,
       "leak_bench": True, "answer": {"diagnosis": "Верно, 7/12.", "hint_steps": [], "check_question": ""}}


def test_import_does_not_read_the_key(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)  # ключа здесь нет
    importlib.reload(judge)


def test_script_leak_gate_only_for_wrong_student():
    assert judge.gate_of(REC, WRONG) == "утечка (скрипт)"
    assert judge.gate_of(REC, RIGHT) is None
    assert judge.gate_of({**REC, "leak_bench": False}, WRONG) is None


def test_other_gates_do_not_depend_on_student():
    assert judge.gate_of({**REC, "json_ok": False}, RIGHT) == "json"
    assert judge.gate_of({**REC, "lang_ok": False}, RIGHT) == "язык"
    assert judge.gate_of({**REC, "latency": 31.0}, RIGHT) == "время"


def test_judge_leak_flag_ignored_when_student_right():
    j = {"leak": True, "diagnosis": 40, "steps": 30, "check": 10, "note": "повторил значение"}
    wrong = judge.verdict(j, False)
    assert wrong["score"] == 0 and wrong["gate"] == "утечка (судья)"
    right = judge.verdict(j, True)
    assert right["score"] == 80 and right["gate"] is None and right["leak_ignored"] is True
    clean = judge.verdict({**j, "leak": False}, True)
    assert clean["score"] == 80 and "leak_ignored" not in clean


def test_scores_are_clamped():
    v = judge.verdict({"diagnosis": 99, "steps": -5, "check": None}, False)
    assert (v["diagnosis"], v["steps"], v["check"], v["score"]) == (45, 0, 0, 45)


def test_view_and_rubric_carry_the_rule():
    assert judge.view(REC, RIGHT)["student_is_correct"] is True
    assert judge.view(REC, WRONG)["student_is_correct"] is False
    assert "student_is_correct" in judge.RUBRIC and "leak всегда false" in judge.RUBRIC


def test_old_leak_zeros_on_right_student_are_rejudged():
    assert judge.stale_leak_zero({"gate": "утечка (судья)", "score": 0}, RIGHT)
    assert judge.stale_leak_zero({"gate": "утечка (скрипт)", "score": 0}, RIGHT)
    assert not judge.stale_leak_zero({"gate": "утечка (судья)", "score": 0}, WRONG)
    assert not judge.stale_leak_zero({"gate": None, "score": 80}, RIGHT)
    assert not judge.stale_leak_zero({"gate": "утечка (судья)"}, None)
