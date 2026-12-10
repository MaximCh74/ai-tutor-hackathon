"""Поведение Tutor на записях с верным и неверным ответом ученика (без модели: бэкенд-заглушка)."""

import json

import pytest

from app import guard
from app.tutor import LlamaCppBackend, Tutor, hit_limit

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
    return Tutor(backend="rule", fmt="json")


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
    t = Tutor(backend="rule", fmt="json")
    t.backend = Stub(REPEATS)
    ans, _ = t.answer(row("7/12"))
    assert ans.to_dict() == REPEATS


# ---- формат «строка на поле» (ANSWER_FORMAT=lines)
def as_lines(d: dict) -> str:
    return "\n".join([d["diagnosis"], *d["hint_steps"], d["check_question"]])


class Raw:
    """Отдаёт готовые тексты по очереди; пара (текст, True) — ответ оборван лимитом токенов."""

    def __init__(self, *outputs):
        self.outputs, self.calls, self.last_truncated = list(outputs), 0, False

    def generate(self, row: dict, temperature: float = 0.0, seed: int = 0) -> str:
        out = self.outputs[min(self.calls, len(self.outputs) - 1)]
        self.calls += 1
        text, self.last_truncated = out if isinstance(out, tuple) else (out, False)
        return text


@pytest.fixture
def lines_tutor(monkeypatch):
    monkeypatch.setenv("GUARD", "1")
    return Tutor(backend="rule", fmt="lines")


def test_format_flag_from_env(monkeypatch):
    monkeypatch.delenv("ANSWER_FORMAT", raising=False)
    assert Tutor(backend="rule").fmt == "json"
    monkeypatch.setenv("ANSWER_FORMAT", "lines")
    assert Tutor(backend="rule").fmt == "lines"


def test_lines_answer_gives_the_same_result_as_json(lines_tutor, tutor):
    lines_tutor.backend = Raw(as_lines(CLEAN))
    tutor.backend = Stub(CLEAN)
    a, raw = lines_tutor.answer(row("2/7"))
    b, _ = tutor.answer(row("2/7"))
    assert a.to_dict() == b.to_dict() == CLEAN
    assert raw == as_lines(CLEAN) and lines_tutor.backend.calls == 1
    assert lines_tutor.last_info["problems"] == []


def test_lines_mode_still_reads_json_from_an_old_model(lines_tutor):
    lines_tutor.backend = Stub(CLEAN)
    ans, _ = lines_tutor.answer(row("2/7"))
    assert ans.to_dict() == CLEAN and lines_tutor.backend.calls == 1


def test_json_mode_does_not_accept_lines(tutor):
    tutor.backend = Raw(as_lines(CLEAN))
    ans, _ = tutor.answer(row("2/7"))
    assert tutor.backend.calls == 2 and tutor.last_info["fallback"] is True   # как раньше: не JSON → шаблон
    assert tutor.last_info["problems"] == ["json"]


def test_lines_wrong_line_count_retries_then_falls_back(lines_tutor):
    lines_tutor.backend = Raw("Диагноз.\nОдин шаг\nВопрос?", as_lines(CLEAN))
    ans, _ = lines_tutor.answer(row("2/7"))
    assert lines_tutor.backend.calls == 2 and ans.to_dict() == CLEAN
    assert lines_tutor.last_info["problems"] == ["json"] and lines_tutor.last_info["fallback"] is False

    lines_tutor.backend = Raw("Диагноз.\nОдин шаг\nВопрос?")
    ans, _ = lines_tutor.answer(row("2/7"))
    assert lines_tutor.last_info["fallback"] is True
    assert ans.to_dict() == guard.fallback("ru", False).to_dict()


def test_lines_truncated_answer_is_not_trusted(lines_tutor):
    cut = as_lines(CLEAN)[:-10]                        # выглядит как целый ответ из пяти строк
    lines_tutor.backend = Raw((cut, True), as_lines(CLEAN))
    ans, _ = lines_tutor.answer(row("2/7"))
    assert lines_tutor.backend.calls == 2 and ans.to_dict() == CLEAN
    assert lines_tutor.last_info["problems"] == ["json"]


def test_lines_leak_rule_is_the_same(lines_tutor):
    lines_tutor.backend = Raw(as_lines(REPEATS), as_lines(CLEAN))
    ans, _ = lines_tutor.answer(row("2/7"))               # ученик ошибся — утечка ловится
    assert lines_tutor.backend.calls == 2 and ans.to_dict() == CLEAN
    lines_tutor.backend = Raw(as_lines(REPEATS))
    ans, _ = lines_tutor.answer(row("7/12"))              # ученик прав — повтор значения проходит
    assert lines_tutor.backend.calls == 1 and ans.to_dict() == REPEATS


def test_rule_backend_speaks_the_configured_format(lines_tutor, tutor):
    raw_lines = lines_tutor.backend.generate(row("2/7"))
    assert not raw_lines.startswith("{") and raw_lines.count("\n") == 4
    assert tutor.backend.generate(row("2/7")).startswith("{")
    assert lines_tutor.answer(row("2/7"))[0].to_dict() == tutor.answer(row("2/7"))[0].to_dict()


def test_guard_off_lines(monkeypatch):
    monkeypatch.setenv("GUARD", "0")
    t = Tutor(backend="rule", fmt="lines")
    t.backend = Raw(as_lines(CLEAN))
    assert t.answer(row("2/7"))[0].to_dict() == CLEAN


def test_hit_limit_reads_llama_server_fields():
    assert hit_limit({"stop_type": "limit"}) is True
    assert hit_limit({"stop_type": "eos", "tokens_predicted": 10 ** 6}) is False
    assert hit_limit({"stop_type": "word"}) is False
    assert hit_limit({"stopped_limit": True}) is True
    assert hit_limit({"stopped_limit": False, "stopped_eos": True}) is False
    assert hit_limit({"tokens_predicted": 10 ** 6}) is True
    assert hit_limit({"tokens_predicted": 5}) is False


def test_llama_backend_marks_truncated_generation(monkeypatch):
    class Resp:
        def __init__(self, body):
            self.body = body

        def raise_for_status(self):
            pass

        def json(self):
            return self.body

    backend = LlamaCppBackend("sft", [])
    sent = {}

    def post(path, payload):
        sent.update(path=path, payload=payload)
        return Resp({"content": "текст", "stop_type": "limit"})

    monkeypatch.setattr(backend, "_post", post)
    assert backend.generate(row("2/7")) == "текст" and backend.last_truncated is True
    assert sent["path"] == "/completion" and sent["payload"]["stop"] == ["<|im_end|>"]
    monkeypatch.setattr(backend, "_post", lambda path, payload: Resp({"content": "текст", "stop_type": "eos"}))
    assert backend.generate(row("2/7")) == "текст" and backend.last_truncated is False


def test_foreign_script_retries_then_falls_back(lines_tutor):
    bad = dict(CLEAN, diagnosis=CLEAN["diagnosis"] + " خطأ")
    lines_tutor.backend = Raw(as_lines(bad), as_lines(CLEAN))            # перегенерация чистая — берём её
    ans, _ = lines_tutor.answer(row("2/7"))
    assert lines_tutor.backend.calls == 2 and ans.to_dict() == CLEAN
    assert lines_tutor.last_info["retry"] is True and lines_tutor.last_info["fallback"] is False
    assert lines_tutor.last_info["problems"][0].startswith("письменность")

    lines_tutor.backend = Raw(as_lines(bad))                             # и повтор с чужими буквами — шаблон
    ans, _ = lines_tutor.answer(row("2/7"))
    assert lines_tutor.last_info["fallback"] is True
    assert ans.to_dict() == guard.fallback("ru", False).to_dict()
