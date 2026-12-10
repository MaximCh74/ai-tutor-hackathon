# Тема: решение тригонометрического неравенства на промежутке. Генератор написан deepseek-v4-pro по названию темы.
import math
import random
from decimal import Decimal, ROUND_HALF_UP

def _fmt(x):
    """Округление до сотых и замена точки на запятую."""
    return str(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)).replace('.', ',')

def _first_variant(rng):
    # параметры
    k = rng.randint(2, 10)
    a_variants = [
        (0.5, "1/2"),
        (math.sqrt(2)/2, "√2/2"),
        (math.sqrt(3)/2, "√3/2")
    ]
    a_val, a_display = rng.choice(a_variants)
    ineq = rng.choice([">", "≥"])

    alpha = math.asin(a_val)
    intervals = []
    # перебор всех возможных n, чтобы покрыть [0, 2π]
    for n in range(-20, 21):
        left = (alpha + 2 * math.pi * n) / k
        right = (math.pi - alpha + 2 * math.pi * n) / k
        if left < 2 * math.pi and right > 0:
            L = max(left, 0.0)
            R = min(right, 2 * math.pi)
            if L < R:
                intervals.append((L, R))
    intervals.sort(key=lambda t: t[0])
    if not intervals:
        raise RuntimeError("Пустой интервал")
    total_len = sum(R - L for L, R in intervals)
    first_len = intervals[0][1] - intervals[0][0]

    correct = _fmt(total_len)
    student = _fmt(first_len)

    task_ru = (
        f"Решите неравенство sin({k}x) {ineq} {a_display} на промежутке [0; 2π]. "
        "Найдите суммарную длину всех промежутков решений в радианах, округлив до сотых."
    )
    task_kk = (
        f"sin({k}x) {ineq} {a_display} теңсіздігін [0; 2π] аралығында шешіңіз. "
        "Шешімдер аралықтарының жалпы ұзындығын радианмен тауып, жүздік үлеске дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student
    }

def _second_variant(rng):
    func = rng.choice(["sin", "cos"])
    # 30 различных дробей
    fractions = [
        (1,4),(1,3),(2,5),(1,2),(3,5),(2,3),(3,4),(4,5),(5,6),(6,7),
        (1,5),(3,7),(2,7),(4,7),(5,7),(5,8),(7,8),(2,9),(4,9),(5,9),
        (7,10),(8,11),(9,13),(5,11),(6,11),(7,11),(8,13),(9,14),(10,17),(11,18)
    ]
    num, den = rng.choice(fractions)
    a_val = num / den
    a_display = f"{num}/{den}"

    if func == "sin":
        ineq = "≥"
        alpha = math.asin(a_val)
        task_ru = (
            f"Найдите наименьшее положительное решение неравенства sin x {ineq} {a_display} "
            "на промежутке [0°; 360°]. Ответ дайте в радианах, округлив до сотых."
        )
        task_kk = (
            f"sin x {ineq} {a_display} теңсіздігінің [0°; 360°] аралығындағы ең кіші оң шешімін табыңыз. "
            "Жауапты радианмен беріп, жүздік үлеске дейін дөңгелектеңіз."
        )
    else:  # cos
        ineq = "≤"
        alpha = math.acos(a_val)
        task_ru = (
            f"Найдите наименьшее положительное решение неравенства cos x {ineq} {a_display} "
            "на промежутке [0°; 360°]. Ответ дайте в радианах, округлив до сотых."
        )
        task_kk = (
            f"cos x {ineq} {a_display} теңсіздігінің [0°; 360°] аралығындағы ең кіші оң шешімін табыңыз. "
            "Жауапты радианмен беріп, жүздік үлеске дейін дөңгелектеңіз."
        )

    correct = _fmt(alpha)
    # ошибка: ученик записал значение в градусах, а не в радианах
    student = _fmt(math.degrees(alpha))
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student
    }

def variants():
    return [
        {
            "error_type": "miss_second_interval",
            "error_ru": "Ученик нашёл только первый интервал решений, не учтя периодичность тригонометрической функции на заданном промежутке.",
            "make": _first_variant
        },
        {
            "error_type": "wrong_units",
            "error_ru": "Ученик записал ответ в градусах, хотя требовались радианы.",
            "make": _second_variant
        }
    ]
