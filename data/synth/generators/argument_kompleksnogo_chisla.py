# Тема: аргумент комплексного числа. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

def round_half_up_to(value: float, digits: int = 0) -> float:
    factor = 10 ** digits
    if value >= 0:
        return int(value * factor + 0.5) / factor
    else:
        return -int(-value * factor + 0.5) / factor

def make_variant1(rng):
    while True:
        a = rng.randint(1, 20)
        b = -rng.randint(1, 20)
        correct_rad = math.atan2(b, a)
        correct_deg = math.degrees(correct_rad)
        student_deg = math.degrees(math.atan(abs(b) / a))
        rounded_correct = round_half_up_to(correct_deg, 1)
        rounded_student = round_half_up_to(student_deg, 1)
        if rounded_correct != rounded_student:
            break
    task_ru = f"Найдите главное значение аргумента комплексного числа z = {a} - {abs(b)}i. Ответ дайте в градусах, округлив до десятых."
    task_kk = f"z = {a} - {abs(b)}i комплекс санының бас аргументін табыңыз. Жауапты градуспен беріп, ондық үлеске дейін дөңгелектеңіз."
    correct_answer = f"{rounded_correct:.1f}".replace('.', ',')
    student_answer = f"{rounded_student:.1f}".replace('.', ',')
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer
    }

def make_variant2(rng):
    while True:
        a = rng.randint(1, 20)
        b = rng.randint(1, 20)
        correct_rad = math.atan2(b, a)
        correct_rounded = round_half_up_to(correct_rad, 2)
        student_deg = math.degrees(correct_rad)
        student_rounded = round_half_up_to(student_deg, 2)
        if correct_rounded != student_rounded:
            break
    task_ru = f"Найдите аргумент комплексного числа z = {a} + {b}i. Ответ дайте в радианах, округлив до сотых."
    task_kk = f"z = {a} + {b}i комплекс санының аргументін табыңыз. Жауапты радианмен беріп, жүздік үлеске дейін дөңгелектеңіз."
    correct_answer = f"{correct_rounded:.2f}".replace('.', ',')
    student_answer = f"{student_rounded:.2f}".replace('.', ',')
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer
    }

def variants() -> list[dict]:
    return [
        {
            "error_type": "quadrant_ignored",
            "error_ru": "Ученик не учёл четверть комплексной плоскости и использовал арктангенс модуля отношения, получив положительный угол первой четверти.",
            "make": make_variant1
        },
        {
            "error_type": "wrong_angle_units",
            "error_ru": "Ученик перепутал единицы измерения угла и записал значение в градусах вместо радианов.",
            "make": make_variant2
        }
    ]
