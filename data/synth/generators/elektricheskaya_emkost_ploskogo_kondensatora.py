# Тема: Электрическая ёмкость плоского конденсатора. Генератор написан deepseek-v4-pro по названию темы.
import random
from fractions import Fraction

EPS0 = 8.8541878128e-12


def _format_fraction_one_dec(frac: Fraction) -> str:
    if frac.denominator == 1:
        return f"{frac.numerator},0"
    return f"{frac.numerator // 2},5"


def _make_capacity(rng: random.Random) -> dict:
    S = rng.randint(80, 400)      # см²
    d = rng.randint(1, 10)        # мм
    eps = rng.randint(2, 6)

    correct_F = EPS0 * eps * (S * 1e-4) / (d * 1e-3)
    correct_pF = correct_F * 1e12
    student_F = EPS0 * eps * S / d
    student_pF = student_F * 1e12

    correct = str(round(correct_pF))
    student = str(round(student_pF))

    task_ru = (
        f"Плоский конденсатор имеет площадь пластин S = {S} см², "
        f"расстояние между пластинами d = {d} мм. "
        f"Между пластинами находится диэлектрик с диэлектрической "
        f"проницаемостью ε = {eps}. Найдите электрическую ёмкость "
        f"конденсатора в пФ, округлив до целых."
    )
    task_kk = (
        f"Жазық конденсатор пластиналарының ауданы S = {S} см², "
        f"пластиналар арасындағы қашықтық d = {d} мм. "
        f"Пластиналар арасында диэлектрлік өтімділігі ε = {eps} "
        f"диэлектрик бар. Конденсатордың электр сыйымдылығын пФ-пен "
        f"табыңыз және бүтінге дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }


def _make_energy(rng: random.Random) -> dict:
    C = rng.randint(2, 30)   # мкФ
    U = rng.randint(10, 60)  # В
    num = C * U * U

    correct_frac = Fraction(num, 2)
    student_frac = Fraction(num, 1)

    correct = _format_fraction_one_dec(correct_frac)
    student = _format_fraction_one_dec(student_frac)

    task_ru = (
        f"Конденсатор ёмкостью C = {C} мкФ заряжен до напряжения "
        f"U = {U} В. Найдите энергию электрического поля конденсатора "
        f"в мкДж, округлив до десятых."
    )
    task_kk = (
        f"Сыйымдылығы C = {C} мкФ конденсатор U = {U} В кернеуге "
        f"дейін зарядталған. Конденсатордың электр өрісінің энергиясын "
        f"мкДж-мен табыңыз және ондық бөлшекке дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }


def variants() -> list[dict]:
    return [
        {
            "error_type": "no_si_conversion",
            "error_ru": "подставил площадь в см² и расстояние в мм в формулу, не переведя их в СИ.",
            "make": _make_capacity,
        },
        {
            "error_type": "forgot_half_in_energy",
            "error_ru": "не разделил на 2 при вычислении энергии по формуле W = CU²/2.",
            "make": _make_energy,
        },
    ]
