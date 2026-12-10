# Тема: раскрытие неопределённости 0/0 по правилу Лопиталя. Генератор написан deepseek-v4-pro по названию темы.
import random
from decimal import Decimal, localcontext, ROUND_HALF_UP


def _format_decimal(num: int, den: int) -> str:
    with localcontext() as ctx:
        ctx.prec = 30
        value = Decimal(num) / Decimal(den)
        rounded = value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return str(rounded).replace('.', ',')


def _make_sin(rng: random.Random) -> dict:
    a = rng.randint(2, 10)
    b = rng.randint(1, 10)
    correct = _format_decimal(a, b)
    student = _format_decimal(1, b)
    task_ru = (
        "Вычислите предел, используя правило Лопиталя: "
        "lim_{x→0} sin(%d·x)/(%d·x). Ответ округлите до сотых." % (a, b)
    )
    task_kk = (
        "Лопиталь ережесін қолданып, шекті есептеңіз: "
        "lim_{x→0} sin(%d·x)/(%d·x). Жауапты жүздікке дейін дөңгелектеңіз." % (a, b)
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }


def _make_exp(rng: random.Random) -> dict:
    a = rng.randint(1, 10)
    b = rng.randint(1, 10)
    correct = _format_decimal(2 * a, b)
    student = _format_decimal(0, 1)
    task_ru = (
        "Вычислите предел, используя правило Лопиталя: "
        "lim_{x→0} (e^{%d·x} − e^{−%d·x})/sin(%d·x). Ответ округлите до сотых." % (a, a, b)
    )
    task_kk = (
        "Лопиталь ережесін қолданып, шекті есептеңіз: "
        "lim_{x→0} (e^{%d·x} − e^{−%d·x})/sin(%d·x). Жауапты жүздікке дейін дөңгелектеңіз." % (a, a, b)
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }


def variants():
    return [
        {
            "error_type": "forgot_chain_rule_sin",
            "error_ru": "Ученик забыл цепное правило при дифференцировании синуса сложного аргумента и не умножил на коэффициент внутренней функции.",
            "make": _make_sin,
        },
        {
            "error_type": "sign_error_exp_derivative",
            "error_ru": "Ученик потерял знак минус при дифференцировании экспоненты с отрицательным показателем, поэтому производная числителя получилась неверной.",
            "make": _make_exp,
        },
    ]
