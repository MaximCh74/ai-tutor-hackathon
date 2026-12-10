# Тема: решение иррационального уравнения с отбором корней по ОДЗ. Генератор написан deepseek-v4-pro по названию темы.
import random


def _format_linear(a, b):
    if a == 0:
        return str(b)
    if a == 1:
        x_part = "x"
    elif a == -1:
        x_part = "-x"
    else:
        x_part = f"{a}x"
    if b == 0:
        return x_part
    if b > 0:
        return f"{x_part} + {b}"
    return f"{x_part} - {abs(b)}"


def _make_variant1(rng):
    while True:
        d = rng.randint(-5, 5)
        r1 = rng.randint(-10, 10)
        r2 = rng.randint(-10, 10)
        if r1 == r2:
            continue
        if r1 + d < 0:
            continue
        if r2 + d >= 0:
            continue
        if r2 == 0:
            continue
        a = 2 * d + r1 + r2
        b = d * d - r1 * r2
        if a <= 0:
            continue
        break

    radicand = _format_linear(a, b)
    rhs = _format_linear(1, d)

    task_ru = (
        f"Решите уравнение √({radicand}) = {rhs}. "
        "Если уравнение имеет более одного корня, в ответ запишите их сумму. "
        "Ответ дайте целым числом."
    )
    task_kk = (
        f"Теңдеуді шешіңіз: √({radicand}) = {rhs}. "
        "Егер теңдеудің бірнеше түбірі болса, жауапқа олардың қосындысын жазыңыз. "
        "Жауапты бүтін сан ретінде беріңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(r1),
        "student_answer": str(r1 + r2),
    }


def _make_variant2(rng):
    while True:
        d = rng.randint(-6, 6)
        if d == 0:
            continue
        r1 = rng.randint(-10, 10)
        r2 = rng.randint(-10, 10)
        if r1 == r2:
            continue
        if r1 + d < 0 or r2 + d < 0:
            continue
        a = 2 * d + r1 + r2
        b = d * d - r1 * r2
        if a <= 0:
            continue
        if a * a - 4 * r1 * r2 <= 0:
            continue
        break

    radicand = _format_linear(a, b)
    rhs = _format_linear(1, d)

    task_ru = (
        f"Решите уравнение √({radicand}) = {rhs}. "
        "Если уравнение имеет более одного корня, в ответ запишите их сумму. "
        "Ответ дайте целым числом."
    )
    task_kk = (
        f"Теңдеуді шешіңіз: √({radicand}) = {rhs}. "
        "Егер теңдеудің бірнеше түбірі болса, жауапқа олардың қосындысын жазыңыз. "
        "Жауапты бүтін сан ретінде беріңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(r1 + r2),
        "student_answer": str(a),
    }


def variants():
    return [
        {
            "error_type": "extraneous_root_rhs_sign",
            "error_ru": "Ученик не проверил неотрицательность правой части и включил посторонний корень.",
            "make": _make_variant1,
        },
        {
            "error_type": "square_of_sum_missing_cross_term",
            "error_ru": "Ученик при возведении в квадрат применил формулу (a+b)^2 = a^2 + b^2, пропустив удвоенное произведение.",
            "make": _make_variant2,
        },
    ]
