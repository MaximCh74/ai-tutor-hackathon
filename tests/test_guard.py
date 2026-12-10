"""Юнит-тесты строгой проверки утечек, языка и формата (app/guard.py)."""

from app.guard import (Answer, lang_problem, leak_problem, leak_reason, parse, parse_json, parse_lines,
                       parse_number, problems, script_problem, scrub, student_right)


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


def test_foreign_script():
    assert script_problem("Сен температураны кельвинге айналдырмадың: T = t(°C) + 273.") is None
    assert script_problem("η = 1 − T₂/T₁, Δφ = π/2, λ·ν = c, xⁿ, aₙ, µ = 0,1; 25 ℃; 1 Å; ℏω") is None
    assert script_problem("Ты перепутал sin α и cos α — посмотри на рисунок №2.") is None
    assert "arabic" in script_problem("Сен формуланы қате қолдандың خطأ.")
    assert script_problem("Найди 质量 вещества.") and script_problem("שלום, проверь знак.")
    assert script_problem("Получится ٣ моль.")           # арабско-индийская цифра
    assert script_problem("Раздели на ２.")               # полноширинная цифра


def test_foreign_script_is_a_problem_of_the_answer():
    row = {"language": "ru", "task": "Найди x.", "correct_answer": "7", "student_answer": "9"}
    bad = Answer("Ты ошибся в знаке 错.", ["Перенеси слагаемое.", "Смени знак."], "Что меняется при переносе?")
    assert [p.split(":")[0] for p in problems(bad, row)] == ["письменность"]
    good = Answer("Ты ошибся в знаке.", ["Перенеси слагаемое.", "Смени знак."], "Что меняется при переносе?")
    assert problems(good, row) == []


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


# ---- ученик ответил верно: правило утечки не действует (как в bench/run_bench.py)
RIGHT_ROW = {"language": "ru", "task": "Вычислите 1/3 + 1/4", "correct_answer": "7/12",
             "student_answer": "7/12"}
WRONG_ROW = {**RIGHT_ROW, "student_answer": "2/7"}
REPEATS_VALUE = Answer("Твой ответ 7/12 верный: ты привёл дроби к общему знаменателю.",
                       ["Общий знаменатель здесь 12", "Сложи числители и получи 7/12"],
                       "Почему в ответе остаётся 7/12, а не сокращается?")


def test_student_right_uses_official_criterion():
    assert student_right(RIGHT_ROW)
    assert not student_right(WRONG_ROW)
    # как is_same_answer в app/leak.py: запятая/точка и единица измерения не мешают
    assert student_right({"correct_answer": "0,5", "student_answer": "0.5"})
    assert student_right({"correct_answer": "5", "student_answer": "5 м"})
    # запись, которую официальный скрипт числом не считает, — ученик «не прав», утечка проверяется
    assert not student_right({"correct_answer": "300000000", "student_answer": "3·10^8"})
    assert not student_right({"correct_answer": "5"})  # нет ответа ученика


def test_right_student_value_repeat_is_not_a_problem():
    assert leak_reason(REPEATS_VALUE.text(), "7/12", RIGHT_ROW["task"])  # сам текст значение называет
    assert leak_problem(REPEATS_VALUE.text(), RIGHT_ROW) is None
    assert problems(REPEATS_VALUE, RIGHT_ROW) == []


def test_wrong_student_value_repeat_is_still_a_leak():
    assert leak_problem(REPEATS_VALUE.text(), WRONG_ROW)
    assert any(p.startswith("утечка") for p in problems(REPEATS_VALUE, WRONG_ROW))


def test_right_student_other_checks_still_work():
    kk_text = Answer("Жауабың дұрыс: 7/12.", ["Ортақ бөлімді тап", "Алымдарды қос"], "Неге 12?")
    assert any(p.startswith("язык") for p in problems(kk_text, RIGHT_ROW))  # казахский в русской записи
    assert problems(None, RIGHT_ROW) == ["json"]


def test_scrub_keeps_everything_when_student_right():
    assert scrub(REPEATS_VALUE, RIGHT_ROW, True) is REPEATS_VALUE
    assert scrub(REPEATS_VALUE, RIGHT_ROW) is REPEATS_VALUE          # верность определяется по записи
    out = scrub(REPEATS_VALUE, WRONG_ROW)
    assert leak_reason(out.text(), "7/12", WRONG_ROW["task"]) is None


# ---- формат «строка на поле» (ANSWER_FORMAT=lines)
def test_parse_lines_by_position():
    for hints in (["а", "б"], ["а", "б", "в"], ["а", "б", "в", "г"]):
        got = parse_lines("\n".join(["Диагноз.", *hints, "Вопрос?"]))
        assert (got.diagnosis, got.hint_steps, got.check_question) == ("Диагноз.", hints, "Вопрос?")


def test_parse_lines_tolerates_blank_lines_spaces_and_crlf():
    got = parse_lines("\n  Диагноз.  \r\n\r\nШаг один\r\n Шаг два\n\nВопрос без знака \n\n")
    assert got.to_dict() == {"diagnosis": "Диагноз.", "hint_steps": ["Шаг один", "Шаг два"],
                             "check_question": "Вопрос без знака"}


def test_parse_lines_wrong_line_count():
    assert parse_lines("") is None
    assert parse_lines("Диагноз.\nШаг\nВопрос?") is None                      # три строки
    assert parse_lines("Диагноз.\nШаг\nШаг\nВопрос?") is None                 # два одинаковых шага
    many = parse_lines("\n".join(["Диагноз.", "1", "2", "3", "4", "5", "6", "Вопрос?"]))
    assert many.hint_steps == ["1", "2", "3", "4"] and many.check_question == "Вопрос?"


def test_parse_dispatches_by_format():
    lines = "Диагноз.\nШаг один\nШаг два\nВопрос?"
    js = '{"diagnosis": "Диагноз.", "hint_steps": ["Шаг один", "Шаг два"], "check_question": "Вопрос?"}'
    assert parse(js).to_dict() == parse(lines, "lines").to_dict()
    assert parse(js, "lines").to_dict() == parse(js).to_dict()   # старая модель под флагом lines
    assert parse(lines) is None and parse(lines, "json") is None    # под флагом json — только JSON
    assert parse('{"diagnosis": "обрыв', "lines") is None
