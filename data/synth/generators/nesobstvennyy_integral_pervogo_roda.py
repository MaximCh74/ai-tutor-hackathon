# Тема: несобственный интеграл первого рода. Генератор написан deepseek-v4-pro по названию темы.
import random
from decimal import Decimal, ROUND_HALF_UP


def _format_decimal(value: Decimal) -> str:
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return str(rounded).replace(".", ",")


def _make_p_integral(rng: random.Random) -> dict:
    p = rng.randint(2, 60)
    correct = Decimal(1) / Decimal(p - 1)
    student = Decimal(-1) / Decimal(p - 1)

    task_ru = (
        f"Вычислите несобственный интеграл первого рода: ∫₁^∞ 1/x^{p} dx. "
        "Ответ округлите до сотых и запишите десятичной дробью."
    )
    task_kk = (
        f"Бірінші текті меншіксіз интегралды есептеңіз: ∫₁^∞ 1/x^{p} dx. "
        "Жауапты жүздік үлеске дейін дөңгелектеп, ондық бөлшек түрінде жазыңыз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _format_decimal(correct),
        "student_answer": _format_decimal(student),
    }


def _make_exp_integral(rng: random.Random) -> dict:
    k = rng.randint(2, 60)
    correct = Decimal(1) / Decimal(k)
    student = Decimal(-1) / Decimal(k)

    task_ru = (
        f"Вычислите несобственный интеграл первого рода: ∫₀^∞ e^(-{k}x) dx. "
        "Ответ округлите до сотых и запишите десятичной дробью."
    )
    task_kk = (
        f"Бірінші текті меншіксіз интегралды есептеңіз: ∫₀^∞ e^(-{k}x) dx. "
        "Жауапты жүздік үлеске дейін дөңгелектеп, ондық бөлшек түрінде жазыңыз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _format_decimal(correct),
        "student_answer": _format_decimal(student),
    }


def variants() -> list[dict]:
    return [
        {
            "error_type": "sign_error_denominator",
            "error_ru": "Ученик упростил разность с отрицательным знаменателем, не изменив знак дроби.",
            "make": _make_p_integral,
        },
        {
            "error_type": "forgot_minus_in_antiderivative",
            "error_ru": "Ученик забыл знак «минус» при нахождении первообразной экспоненты с отрицательным показателем.",
            "make": _make_exp_integral,
        },
    ]
