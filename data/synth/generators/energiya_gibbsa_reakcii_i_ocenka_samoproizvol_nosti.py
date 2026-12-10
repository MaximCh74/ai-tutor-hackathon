# Тема: Энергия Гиббса реакции и оценка самопроизвольности. Генератор написан deepseek-v4-pro по названию темы.
from decimal import Decimal, ROUND_HALF_UP


def _fmt(value, digits=1):
    quant = Decimal('1') / (10 ** digits)
    rounded = value.quantize(quant, rounding=ROUND_HALF_UP)
    return str(rounded).replace('.', ',')


def _coef(n):
    return '' if n == 1 else str(n)


def _make_v1(rng):
    dH = rng.randint(-200, 200)
    dS = rng.randint(1, 200) * rng.choice([-1, 1])
    T = rng.randint(250, 500)

    correct_decimal = Decimal(dH) - Decimal(T) * Decimal(dS) / Decimal(1000)
    student_decimal = Decimal(dH) - Decimal(T) * Decimal(dS)

    correct = _fmt(correct_decimal, 1)
    student = _fmt(student_decimal, 1)

    task_ru = f"Для реакции даны: ΔH = {dH} кДж/моль, ΔS = {dS} Дж/(моль·К), температура T = {T} К. Рассчитайте энергию Гиббса ΔG в кДж/моль, округлите до десятых."
    task_kk = f"Реакция үшін берілгені: ΔH = {dH} кДж/моль, ΔS = {dS} Дж/(моль·К), температура T = {T} К. Гиббс энергиясын ΔG (кДж/моль) есептеңіз, оннан бірге дейін дөңгелектеңіз."

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }


def _make_v2(rng):
    while True:
        a = rng.randint(1, 3)
        b = rng.randint(1, 3)
        c = rng.randint(1, 3)
        Gfa = rng.randint(-300, 300)
        Gfb = rng.randint(-300, 300)
        Gfc = rng.randint(-300, 300)

        correct_decimal = Decimal(c * Gfc) - (Decimal(a * Gfa) + Decimal(b * Gfb))
        if correct_decimal != 0:
            break

    student_decimal = -correct_decimal

    correct = _fmt(correct_decimal, 1)
    student = _fmt(student_decimal, 1)

    eq = f"{_coef(a)}A + {_coef(b)}B → {_coef(c)}C"

    task_ru = f"Для реакции {eq} даны стандартные энергии Гиббса образования: ΔG°обр(A) = {Gfa} кДж/моль, ΔG°обр(B) = {Gfb} кДж/моль, ΔG°обр(C) = {Gfc} кДж/моль. Рассчитайте стандартную энергию Гиббса реакции в кДж, округлите до десятых."
    task_kk = f"{eq} реакциясы үшін стандартты Гиббс түзілу энергиялары берілген: ΔG°түз(A) = {Gfa} кДж/моль, ΔG°түз(B) = {Gfb} кДж/моль, ΔG°түз(C) = {Gfc} кДж/моль. Реакцияның стандартты Гиббс энергиясын кДж-мен есептеңіз, оннан бірге дейін дөңгелектеңіз."

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }


def variants() -> list[dict]:
    return [
        {
            "error_type": "entropy_units_not_converted",
            "error_ru": "Ученик не перевёл энтропию из джоулей в килоджоули и подставил её в формулу без перевода единиц.",
            "make": _make_v1,
        },
        {
            "error_type": "gibbs_sign_reversed",
            "error_ru": "Ученик перепутал знак и вычел энергии Гиббса образования продуктов из реагентов.",
            "make": _make_v2,
        },
    ]
