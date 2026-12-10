# Тема: решение дифференциального уравнения с разделяющимися переменными. Генератор написан deepseek-v4-pro по названию темы.
import math
import decimal

_Y0S1 = list(range(2, 11))
_Y0S2 = list(range(1, 11))
_K_VALUES = [1, 2, 3]
_T1_VALUES = [0.5, 1, 1.5, 2, 2.5, 3]
_A_VALUES = [1, 2, 3]
_T2_VALUES = [0.5, 1, 1.5, 2]


def _fmt_num(x):
    if float(x).is_integer():
        return str(int(x))
    return f"{x:g}".replace(".", ",")


def _fmt2(value):
    d = decimal.Decimal(str(value))
    rounded = d.quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)
    return str(rounded).replace(".", ",")


def _make_variant1(rng):
    while True:
        k = rng.choice(_K_VALUES)
        y0 = rng.choice(_Y0S1)
        T = rng.choice(_T1_VALUES)
        correct = y0 * math.exp(k * T)
        wrong = math.exp(k * T)
        correct_s = _fmt2(correct)
        wrong_s = _fmt2(wrong)
        if correct_s != wrong_s:
            break

    k_str = _fmt_num(k)
    y0_str = str(y0)
    T_str = _fmt_num(T)
    task_ru = (
        f"Решите задачу Коши: y′ = {k_str}·y, y(0) = {y0_str}. "
        f"Найдите y({T_str}). Ответ округлите до сотых."
    )
    task_kk = (
        f"Коши есебін шешіңіз: y′ = {k_str}·y, y(0) = {y0_str}. "
        f"y({T_str}) мәнін табыңыз. Жауапты жүздікке дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_s,
        "student_answer": wrong_s,
    }


def _make_variant2(rng):
    while True:
        a = rng.choice(_A_VALUES)
        y0 = rng.choice(_Y0S2)
        T = rng.choice(_T2_VALUES)
        correct = y0 * math.exp(a * T * T / 2)
        wrong = y0 * math.exp(a * T * T)
        correct_s = _fmt2(correct)
        wrong_s = _fmt2(wrong)
        if correct_s != wrong_s:
            break

    a_str = _fmt_num(a)
    y0_str = str(y0)
    T_str = _fmt_num(T)
    task_ru = (
        f"Решите задачу Коши: y′ = {a_str}·x·y, y(0) = {y0_str}. "
        f"Найдите y({T_str}). Ответ округлите до сотых."
    )
    task_kk = (
        f"Коши есебін шешіңіз: y′ = {a_str}·x·y, y(0) = {y0_str}. "
        f"y({T_str}) мәнін табыңыз. Жауапты жүздікке дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_s,
        "student_answer": wrong_s,
    }


def variants():
    return [
        {
            "error_type": "forgot_initial_condition",
            "error_ru": "Ученик забыл учесть начальное условие и не умножил экспоненциальное решение на начальное значение.",
            "make": _make_variant1,
        },
        {
            "error_type": "forgot_half_factor_in_exponent",
            "error_ru": "Ученик при интегрировании x dx забыл множитель одна вторая и получил вдвое больший показатель экспоненты.",
            "make": _make_variant2,
        },
    ]
