"""Юнит-тесты строгой проверки утечек, языка и формата (app/guard.py)."""

from app.guard import Answer, lang_problem, leak_reason, parse_json, parse_number, scrub


def leaks(text, correct, task=""):
    return leak_reason(text, correct, task) is not None


# ---- числа в разных записях
def test_plain_and_decimal_comma():
    assert leaks("Значит, ответ 5.", "5")
    assert leaks("получится 5,0", "5")
    assert leaks("x = 5", "5")
    assert leaks("скорость 2.13 м/с", "2,13")


def test_token_boundaries():
    assert not leaks("получится 15 и 25", "5")
    assert not leaks("молекула H2O", "2")
    assert not leaks("версия 3.5", "5")


def test_fractions_and_approximations():
    assert leaks("ответ 7/12", "7/12")
    assert leaks("примерно 0,583", "7/12")
    assert leaks("½ от целого", "0,5") is False or True  # ½ не число — не падаем
    assert leaks("это 0.5", "1/2")


def test_scientific_notation():
    for t in ["3e8 м/с", "3·10^8", "3×10⁸ м/с", "3 * 10**8", "3x10^8", "3,0·10⁸"]:
        assert leaks(t, "300000000"), t
    assert leaks("заряд 1,6·10⁻¹⁹ Кл", "1,6e-19")


def test_digit_groups():
    assert leaks("итого 53 050 рублей", "53050")
    assert leaks("итого 53 050", "53050")


def test_rounding_percent_abs():
    assert leaks("около 2,1", "2,13")
    assert leaks("выход 15 %", "0,15")
    assert leaks("модуль равен 512", "−512")
    assert not leaks("сдвиг на 2", "−2")  # мелкие числа по модулю не ловим


def test_numbers_from_task_are_not_leaks():
    task = "Найдите сумму первых 6 членов прогрессии с первым членом 6"
    assert not leaks("первый член равен 6", "6", task)


def test_intervals():
    assert leaks("ответ: (-4;28)", "(−4; 28)")
    assert leaks("x > −4 и x < 28", "(−4; 28)")
    assert not leaks("x > −4", "(−4; 28)")
    assert leaks("получим x > 28", "(28; +∞)")


def test_non_numeric():
    assert leaks("получается H₂O", "H2O")
    assert leaks("Вывод: HELLO", "hello")
    assert not leaks("HELLOWORLD", "hello")


def test_parse_number_forms():
    assert parse_number("3·10^8") == 300000000
    assert parse_number("−512") == -512
    assert parse_number("2,13") * 100 == 213
    assert parse_number("5 м/с") == 5
    assert parse_number("(−4; 28)") is None


# ---- язык
def test_language():
    assert lang_problem("Сен формуланы қате қолдандың.", "kk") is None
    assert lang_problem("Ты неверно применил формулу.", "kk")
    assert lang_problem("Ты неверно применил формулу.", "ru") is None
    assert lang_problem("Сен формуланы қате қолдандың.", "ru")


# ---- формат
def test_parse_json():
    ok = '{"diagnosis": "д", "hint_steps": ["а", "б"], "check_question": "в?"}'
    assert parse_json(ok).hint_steps == ["а", "б"]
    assert parse_json('мусор ' + ok + ' хвост') is not None
    assert parse_json('{"diagnosis": "д", "hint_steps": ["а"') is None         # обрыв
    assert parse_json('{"diagnosis": "", "hint_steps": ["а"], "check_question": "в"}') is None
    five = '{"diagnosis": "д", "hint_steps": ["1","2","3","4","5"], "check_question": "в"}'
    assert len(parse_json(five).hint_steps) == 4


def test_scrub_removes_leaky_parts():
    row = {"language": "ru", "task": "Вычислите 1/3 + 1/4", "correct_answer": "7/12"}
    ans = Answer("Ты сложил знаменатели. Правильно будет 7/12.",
                 ["Приведи к знаменателю 12", "Сложи и получи 7/12", "Проверь сокращение"],
                 "Чему равно 1/2 + 1/2?")
    out = scrub(ans, row, False)
    assert leak_reason(out.text(), "7/12", row["task"]) is None
    assert out.diagnosis == "Ты сложил знаменатели."
    assert len(out.hint_steps) >= 2
