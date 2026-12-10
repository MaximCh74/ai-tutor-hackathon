# Тема: Формула Томсона для колебательного контура. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

def variants():
    def make_1(rng):
        L_mH = rng.randint(1, 15)
        C_uF = rng.randint(1, 15)
        L = L_mH * 1e-3
        C = C_uF * 1e-6
        T_sec = 2 * math.pi * math.sqrt(L * C)
        T_us = T_sec * 1e6
        correct = int(T_us + 0.5)
        T_wrong_sec = 2 * math.pi * math.sqrt(L_mH * C_uF)
        T_wrong_us = T_wrong_sec * 1e6
        student = int(T_wrong_us + 0.5)
        while student == correct:
            L_mH = rng.randint(1, 15)
            C_uF = rng.randint(1, 15)
            L = L_mH * 1e-3
            C = C_uF * 1e-6
            T_sec = 2 * math.pi * math.sqrt(L * C)
            T_us = T_sec * 1e6
            correct = int(T_us + 0.5)
            T_wrong_sec = 2 * math.pi * math.sqrt(L_mH * C_uF)
            T_wrong_us = T_wrong_sec * 1e6
            student = int(T_wrong_us + 0.5)
        task_ru = f"В колебательном контуре индуктивность катушки L = {L_mH} мГн, ёмкость конденсатора C = {C_uF} мкФ. Найдите период собственных колебаний контура. Ответ дайте в микросекундах, округлив до целых."
        task_kk = f"Тербелмелі контурда катушканың индуктивтілігі L = {L_mH} мГн, конденсатордың сыйымдылығы C = {C_uF} мкФ. Контурдың меншікті тербеліс периодын табыңыз. Жауапты микросекундпен, бүтінге дейін дөңгелектеп беріңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(student)
        }

    def make_2(rng):
        T_us = rng.randint(500, 3000)
        C_uF = rng.randint(1, 10)
        T_sec = T_us * 1e-6
        C = C_uF * 1e-6
        L_henry = (T_sec ** 2) / (4 * math.pi**2 * C)
        L_mH = L_henry * 1000
        correct = int(L_mH + 0.5)
        L_wrong_henry = T_sec / (4 * math.pi**2 * C)
        L_wrong_mH = L_wrong_henry * 1000
        student = int(L_wrong_mH + 0.5)
        while student == correct:
            T_us = rng.randint(500, 3000)
            C_uF = rng.randint(1, 10)
            T_sec = T_us * 1e-6
            C = C_uF * 1e-6
            L_henry = (T_sec ** 2) / (4 * math.pi**2 * C)
            L_mH = L_henry * 1000
            correct = int(L_mH + 0.5)
            L_wrong_henry = T_sec / (4 * math.pi**2 * C)
            L_wrong_mH = L_wrong_henry * 1000
            student = int(L_wrong_mH + 0.5)
        task_ru = f"Период собственных колебаний контура T = {T_us} мкс, ёмкость конденсатора C = {C_uF} мкФ. Найдите индуктивность катушки L. Ответ дайте в миллигенри, округлив до целых."
        task_kk = f"Контурдың меншікті тербеліс периоды T = {T_us} мкс, конденсатордың сыйымдылығы C = {C_uF} мкФ. Катушканың индуктивтілігін L табыңыз. Жауапты миллигенримен, бүтінге дейін дөңгелектеп беріңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(student)
        }

    return [
        {
            "error_type": "missing_unit_conversion",
            "error_ru": "Ученик не перевёл индуктивность из мГн и ёмкость из мкФ в единицы СИ, подставив числовые значения без учёта десятичных множителей.",
            "make": make_1
        },
        {
            "error_type": "forgot_to_square_period",
            "error_ru": "Ученик при выражении индуктивности из формулы Томсона забыл возвести период в квадрат, получив L = T/(4π²C) вместо L = T²/(4π²C).",
            "make": make_2
        }
    ]
