# Тема: Закон Кулона. Генератор написан deepseek-v4-pro по названию темы.
import math
import random
from decimal import Decimal, ROUND_HALF_UP


def _fmt(x, digits=2):
    if digits == 0:
        return str(int(x + 0.5)) if x >= 0 else str(int(x - 0.5))
    quant = Decimal('0.' + '0' * digits) if digits > 0 else Decimal('1')
    d = Decimal(str(x)).quantize(quant, rounding=ROUND_HALF_UP)
    s = str(d)
    return s.replace('.', ',')


def _make_variant1(rng: random.Random) -> dict:
    while True:
        q1 = rng.randint(10, 30)
        q2 = rng.randint(10, 30)
        r = rng.randint(2, 30)

        correct_val = 0.09 * q1 * q2 / (r * r)
        r_m = r / 100.0
        student_val = 9e9 * (q1 * 1e-9) * (q2 * 1e-9) / r_m * 1e3

        correct = _fmt(correct_val, 2)
        wrong = _fmt(student_val, 2)
        if correct != wrong:
            break

    task_ru = (
        f"Два точечных заряда q₁ = {q1} нКл и q₂ = {q2} нКл находятся на расстоянии "
        f"r = {r} см друг от друга. Найдите модуль силы их кулоновского взаимодействия. "
        f"Ответ выразите в мН и округлите до сотых."
    )
    task_kk = (
        f"Екі нүктелік заряд q₁ = {q1} нКл және q₂ = {q2} нКл бір-бірінен r = {r} см "
        f"қашықтықта орналасқан. Олардың кулондық әсерлесу күшінің модулін табыңыз. "
        f"Жауапты мН-мен беріп, жүздікке дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": wrong,
    }


def _make_variant2(rng: random.Random) -> dict:
    while True:
        q1 = rng.randint(2, 10)
        q2 = rng.randint(2, 10)
        r_initial = rng.randint(5, 30)

        F_exact = 90000 * q1 * q2 / (r_initial * r_initial)
        F = round(F_exact, 2)

        correct_val = math.sqrt(90000 * q1 * q2 / F)
        student_val = 90000 * q1 * q2 / F

        correct = _fmt(correct_val, 0)
        wrong = _fmt(student_val, 0)
        if correct != wrong:
            break

    F_str = _fmt(F, 2)

    task_ru = (
        f"Два точечных заряда q₁ = {q1} мкКл и q₂ = {q2} мкКл взаимодействуют "
        f"с силой F = {F_str} мН. Найдите расстояние между ними. "
        f"Ответ выразите в см и округлите до целых."
    )
    task_kk = (
        f"Екі нүктелік заряд q₁ = {q1} мкКл және q₂ = {q2} мкКл бір-бірімен "
        f"F = {F_str} мН күшпен әсерлеседі. Олардың арақашықтығын табыңыз; "
        f"жауапты см-мен беріп, бүтінге дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": wrong,
    }


def variants() -> list[dict]:
    return [
        {
            "error_type": "forgot_to_square_distance",
            "error_ru": "Ученик забыл возвести расстояние в квадрат в знаменателе закона Кулона.",
            "make": _make_variant1,
        },
        {
            "error_type": "forgot_square_root",
            "error_ru": "Ученик забыл извлечь квадратный корень при вычислении расстояния.",
            "make": _make_variant2,
        },
    ]
