# Тема: объём тела вращения вокруг оси абсцисс. Генератор написан deepseek-v4-pro по названию темы.
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fractions import Fraction

_PI = Decimal('3.14159265358979323846264338327950288419716939937510')


def _format_tenth(coef):
    with localcontext() as ctx:
        ctx.prec = 50
        value = (Decimal(coef.numerator) / Decimal(coef.denominator)) * _PI
        rounded = value.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    return str(rounded).replace('.', ',')


def _make_first(rng):
    b = rng.randint(2, 5)
    k = rng.randint(1, 4)
    c = rng.randint(1, 4)

    coef_correct = Fraction(k * k * b * b * b, 3) + Fraction(k * c * b * b, 1) + Fraction(c * c * b, 1)
    coef_error = Fraction(k * b * b, 2) + Fraction(c * b, 1)

    task_ru = (
        f"Найдите объем тела, полученного при вращении вокруг оси Ox криволинейной трапеции, "
        f"ограниченной линиями y = {k}x + {c}, y = 0, x = 0, x = {b}. "
        f"Ответ дайте в кубических единицах и округлите до десятых."
    )
    task_kk = (
        f"y = {k}x + {c}, y = 0, x = 0, x = {b} сызықтарымен шектелген қисықсызықты трапецияны "
        f"Ox осінен айналдырғанда пайда болған дененің көлемін табыңыз. "
        f"Жауапты текше бірліктермен беріңіз және ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _format_tenth(coef_correct),
        "student_answer": _format_tenth(coef_error),
    }


def _make_second(rng):
    R = rng.randint(2, 7)
    r = rng.randint(1, R - 1)
    h = rng.randint(1, 5)

    coef_correct = Fraction(h * (R * R - r * r), 1)
    coef_error = Fraction(h * (R - r) * (R - r), 1)

    task_ru = (
        f"Найдите объем тела, полученного при вращении вокруг оси Ox области, "
        f"ограниченной линиями y = {R}, y = {r}, x = 0, x = {h}. "
        f"Ответ дайте в кубических единицах и округлите до десятых."
    )
    task_kk = (
        f"y = {R}, y = {r}, x = 0, x = {h} сызықтарымен шектелген облысты "
        f"Ox осінен айналдырғанда пайда болған дененің көлемін табыңыз. "
        f"Жауапты текше бірліктермен беріңіз және ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _format_tenth(coef_correct),
        "student_answer": _format_tenth(coef_error),
    }


def variants():
    return [
        {
            "error_type": "forgot_to_square_function",
            "error_ru": "Ученик не возвёл подынтегральную функцию в квадрат в формуле объёма тела вращения.",
            "make": _make_first,
        },
        {
            "error_type": "square_of_difference_instead_of_difference_of_squares",
            "error_ru": "Ученик возвёл разность функций в квадрат вместо разности их квадратов в формуле объёма.",
            "make": _make_second,
        },
    ]
