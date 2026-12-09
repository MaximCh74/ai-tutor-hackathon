"""Выдача /tutor: стандартный компактный JSON из трёх полей.

Жюри считает токены по телу ответа в том виде, в каком его вернул сервис, поэтому в теле не должно
быть отступов, экранирования \\uXXXX и лишних полей.
"""

import importlib
import json

import pytest
from fastapi.testclient import TestClient

FIELDS = ["diagnosis", "hint_steps", "check_question"]
RU = {"id": "r1", "subject": "math", "language": "ru", "task": "Вычислите 1/3 + 1/4",
      "correct_answer": "7/12", "student_answer": "2/7"}
KK = {"id": 2, "subject": "physics", "language": "kk", "task": "Жылдамдықты табыңыз: 10 м, 2 с",
      "correct_answer": "5", "student_answer": "5"}


@pytest.fixture(scope="module")
def server():
    mp = pytest.MonkeyPatch()
    mp.setenv("TUTOR_BACKEND", "rule")
    mp.setenv("GUARD", "1")
    mp.delenv("ANSWER_FORMAT", raising=False)  # по умолчанию модель печатает JSON
    import app.server as srv
    srv = importlib.reload(srv)  # сервис читает окружение при импорте
    yield srv
    mp.undo()


@pytest.fixture
def client(server):
    return TestClient(server.app)


def assert_compact(body: bytes) -> dict:
    text = body.decode("utf-8")
    data = json.loads(text)
    assert text == json.dumps(data, ensure_ascii=False, separators=(",", ":")), "тело не компактный JSON"
    assert "\n" not in text and "\\u" not in text
    return data


@pytest.mark.parametrize("req", [RU, KK])
def test_body_is_compact_json_with_three_fields(client, req):
    resp = client.post("/tutor", json=req)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")
    data = assert_compact(resp.content)
    assert list(data) == FIELDS
    assert isinstance(data["diagnosis"], str) and data["diagnosis"]
    assert isinstance(data["hint_steps"], list) and 2 <= len(data["hint_steps"]) <= 4
    assert isinstance(data["check_question"], str) and data["check_question"]


def test_cyrillic_and_kazakh_letters_are_not_escaped(client):
    ru = client.post("/tutor", json=RU).content.decode("utf-8")
    kk = client.post("/tutor", json=KK).content.decode("utf-8")
    assert "Ответ" in ru
    assert any(ch in kk for ch in "әғқңөұүһі")


def test_debug_field_only_on_request(client):
    assert "_debug" not in client.post("/tutor", json=RU).json()
    data = client.post("/tutor?debug=1", json=RU).json()
    assert list(data) == FIELDS + ["_debug"]


def test_model_output_is_reserialized(client, server, monkeypatch):
    """Модель может напечатать JSON с отступами, \\u-экранированием и лишним полем — сервис отдаёт
    те же три поля компактно."""

    class Pretty:
        def generate(self, row, temperature=0.0, seed=0):
            return json.dumps({"diagnosis": "Ты сложил знаменатели вместо общего знаменателя.",
                               "hint_steps": ["Найди общий знаменатель", "Приведи дроби к нему"],
                               "check_question": "Чему равно 1/2 + 1/2?", "note": "лишнее"},
                              ensure_ascii=True, indent=2)

    monkeypatch.setattr(server.tutor, "backend", Pretty())
    resp = client.post("/tutor", json=RU)
    data = assert_compact(resp.content)
    assert list(data) == FIELDS
    assert data["diagnosis"].startswith("Ты сложил")


def test_generation_error_still_returns_three_fields(client, server, monkeypatch):
    class Broken:
        def generate(self, row, temperature=0.0, seed=0):
            raise RuntimeError("модель недоступна")

    monkeypatch.setattr(server.tutor, "backend", Broken())
    data = assert_compact(client.post("/tutor", json=KK).content)
    assert list(data) == FIELDS and len(data["hint_steps"]) >= 2


def test_lines_format_serves_the_same_json(client, server, monkeypatch):
    """ANSWER_FORMAT=lines меняет только то, что печатает модель; тело ответа сервиса — то же."""
    from app.tutor import Tutor

    json_body = client.post("/tutor", json=KK).content
    monkeypatch.setattr(server, "tutor", Tutor(backend="rule", fmt="lines"))
    lines_body = client.post("/tutor", json=KK).content
    assert lines_body == json_body
    assert list(assert_compact(lines_body)) == FIELDS
    raw = client.post("/tutor?debug=1", json=KK).json()["_debug"]["raw"]
    assert not raw.startswith("{") and raw.count("\n") >= 3      # модель «печатала» строки
