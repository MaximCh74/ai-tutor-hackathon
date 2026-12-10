# Тема: решение показательного уравнения методом приведения к одному основанию. Генератор написан deepseek-v4-pro по названию темы.
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction


def _fmt_linear(a, b):
    if a == 0:
        return str(b)
    if a == 1:
        term = "x"
    elif a == -1:
        term = "-x"
    else:
        term = f"{a}x"
    if b > 0:
        return f"{term}+{b}"
    if b < 0:
        return f"{term}-{-b}"
    return term


def _fmt_decimal(frac):
    value = Decimal(frac.numerator) / Decimal(frac.denominator)
    rounded = value.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    return str(rounded).replace('.', ',')


def _make_variant1(rng):
    while True:
        a = rng.randint(2, 5)
        A = rng.randint(1, 5)
        B = rng.randint(-5, 5)
        C = rng.randint(1, 5)
        D = rng.randint(-5, 5)
        if A == C:
            continue
        correct = Fraction(-(D + B), A + C)
        student = Fraction(D - B, A - C)
        if _fmt_decimal(correct) == _fmt_decimal(student):
            continue
        break

    left = "\\left(\\frac{1}{" + str(a) + "}\\right)^{" + _fmt_linear(A, B) + "}"
    right = str(a) + "^{" + _fmt_linear(C, D) + "}"
    task_ru = "Решите уравнение \\(" + left + " = " + right + "\\). Ответ округлите до десятых."
    task_kk = "Теңдеуді бір негізге келтіру әдісімен шешіңіз: \\(" + left + " = " + right + "\\). Жауапты ондық үлестерге дейін дөңгелектеңіз."

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt_decimal(correct),
        "student_answer": _fmt_decimal(student),
    }


def _make_variant2(rng):
    while True:
        base = rng.randint(2, 5)
        k = rng.choice([2, 3])
        m = rng.choice([2, 3])
        if k == m:
            continue
        A = rng.randint(1, 5)
        B = rng.randint(-5, 5)
        C = rng.randint(1, 5)
        D = rng.randint(-5, 5)
        if A == C:
            continue
        denom_correct = k * A - m * C
        if denom_correct == 0:
            continue
        correct = Fraction(m * D - k * B, denom_correct)
        student = Fraction((m - k) + D - B, A - C)
        if _fmt_decimal(correct) == _fmt_decimal(student):
            continue
        break

    left_base = base ** k
    right_base = base ** m
    left = str(left_base) + "^{" + _fmt_linear(A, B) + "}"
    right = str(right_base) + "^{" + _fmt_linear(C, D) + "}"
    task_ru = "Решите уравнение \\(" + left + " = " + right + "\\), приведя степени к основанию \\(" + str(base) + "\\). Ответ округлите до десятых."
    task_kk = "Теңдеуді \\(" + str(base) + "\\) негізіне келтіру арқылы шешіңіз: \\(" + left + " = " + right + "\\). Жауапты ондық үлестерге дейін дөңгелектеңіз."

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt_decimal(correct),
        "student_answer": _fmt_decimal(student),
    }


def variants():
    return [
        {
            "error_type": "forgot_negative_exponent",
            "error_ru": "Забыл поставить минус перед показателем степени при переходе от дроби (1/a) к степени a^{-1}.",
            "make": _make_variant1,
        },
        {
            "error_type": "added_base_exponent_instead_of_multiplying",
            "error_ru": "При приведении степеней к одному основанию сложил показатель основания с показателем степени вместо умножения.",
            "make": _make_variant2,
        },
    ]
