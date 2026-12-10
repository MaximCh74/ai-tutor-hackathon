# Тема: частные производные первого порядка функции двух переменных. Генератор написан deepseek-v4-pro по названию темы.
import random


def _format_answer(value: float) -> str:
    """Округляет до десятых и возвращает строку с запятой."""
    rounded = round(value, 1)
    if abs(rounded) < 0.05:
        rounded = 0.0
    return f"{rounded:.1f}".replace('.', ',')


def _make_first_variant(rng: random.Random) -> dict:
    """Частная производная степенной функции, ошибка: забыт множитель степени."""
    while True:
        A = rng.randint(1, 5)
        B = rng.randint(1, 5)
        C = rng.randint(1, 5)
        n = rng.randint(2, 5)
        p = rng.randint(2, 5)
        m = rng.randint(2, 5)
        q = rng.randint(2, 5)
        x0 = rng.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5])
        y0 = rng.randint(-5, 5)

        correct = A * n * x0 ** (n - 1) * y0 ** m + B * p * x0 ** (p - 1)
        student = A * x0 ** (n - 1) * y0 ** m + B * x0 ** (p - 1)

        # Гарантируем, что ответы различаются до округления.
        if abs(correct - student) > 1e-10:
            break

    task_ru = (
        f"Найдите значение частной производной ∂z/∂x функции "
        f"z = {A}·x^{n}·y^{m} + {B}·x^{p} + {C}·y^{q} "
        f"в точке ({x0}, {y0}). Ответ округлите до десятых."
    )
    task_kk = (
        f"z = {A}·x^{n}·y^{m} + {B}·x^{p} + {C}·y^{q} функциясының "
        f"({x0}, {y0}) нүктесіндегі ∂z/∂x дербес туындысының мәнін табыңыз. "
        f"Жауапты ондыққа дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _format_answer(correct),
        "student_answer": _format_answer(student),
    }


def _make_second_variant(rng: random.Random) -> dict:
    """Производная ln(x^2+y^2), ошибка: y считается переменной."""
    x0 = rng.randint(-5, 5)
    y0 = rng.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5])  # y0 != 0

    denom = x0 ** 2 + y0 ** 2
    correct = 2 * x0 / denom
    student = (2 * x0 + 2 * y0) / denom

    task_ru = (
        f"Найдите значение частной производной ∂z/∂x функции "
        f"z = ln(x^2 + y^2) в точке ({x0}, {y0}). "
        f"Ответ округлите до десятых."
    )
    task_kk = (
        f"z = ln(x^2 + y^2) функциясының ({x0}, {y0}) нүктесіндегі "
        f"∂z/∂x дербес туындысының мәнін табыңыз. "
        f"Жауапты ондыққа дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _format_answer(correct),
        "student_answer": _format_answer(student),
    }


def variants() -> list[dict]:
    return [
        {
            "error_type": "forgot_power_factor",
            "error_ru": "При дифференцировании степенной функции забыл умножить на показатель степени.",
            "make": _make_first_variant,
        },
        {
            "error_type": "treat_y_as_variable",
            "error_ru": "При вычислении частной производной по x продифференцировал y как переменную, а не как константу.",
            "make": _make_second_variant,
        },
    ]
