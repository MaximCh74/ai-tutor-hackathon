# Тема: Изменение энтропии химической реакции. Генератор написан deepseek-v4-pro по названию темы.
import random

def variants():
    return [
        {
            "error_type": "ignored_stoichiometric_coefficients",
            "error_ru": "Ученик не умножил стандартные энтропии веществ на стехиометрические коэффициенты.",
            "make": make_variant1
        },
        {
            "error_type": "celsius_not_converted",
            "error_ru": "Ученик подставил температуру в градусах Цельсия вместо кельвинов.",
            "make": make_variant2
        }
    ]

def make_variant1(rng):
    while True:
        a = rng.randint(1, 3)
        b = rng.randint(1, 3)
        c = rng.randint(1, 3)
        d = rng.randint(1, 3)
        if a == 1 and b == 1 and c == 1 and d == 1:
            continue
        S_A = round(rng.uniform(100, 250), 1)
        S_B = round(rng.uniform(100, 250), 1)
        S_C = round(rng.uniform(100, 250), 1)
        S_D = round(rng.uniform(100, 250), 1)
        delta_S_correct = (c * S_C + d * S_D) - (a * S_A + b * S_B)
        delta_S_wrong = (S_C + S_D) - (S_A + S_B)
        correct_str = f"{delta_S_correct:.1f}".replace('.', ',')
        wrong_str = f"{delta_S_wrong:.1f}".replace('.', ',')
        if correct_str != wrong_str:
            break

    task_ru = (f"Рассчитайте изменение энтропии реакции (ΔS°) при 298 K для реакции: "
               f"{a}A(г) + {b}B(г) -> {c}C(г) + {d}D(г). "
               f"Стандартные энтропии: S°(A) = {S_A:.1f} Дж/(моль·К), S°(B) = {S_B:.1f} Дж/(моль·К), "
               f"S°(C) = {S_C:.1f} Дж/(моль·К), S°(D) = {S_D:.1f} Дж/(моль·К). "
               f"Ответ дайте в Дж/(моль·К), округлите до десятых.")

    task_kk = (f"298 K температурада реакцияның энтропия өзгерісін (ΔS°) есептеңіз: "
               f"{a}A(г) + {b}B(г) -> {c}C(г) + {d}D(г). "
               f"Стандартты энтропиялар: S°(A) = {S_A:.1f} Дж/(моль·К), S°(B) = {S_B:.1f} Дж/(моль·К), "
               f"S°(C) = {S_C:.1f} Дж/(моль·К), S°(D) = {S_D:.1f} Дж/(моль·К). "
               f"Жауапты Дж/(моль·К) бірлігінде беріңіз, ондыққа дейін дөңгелектеңіз.")

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str
    }

def make_variant2(rng):
    while True:
        delta_H_kJ = round(rng.uniform(5, 50), 1)
        T_celsius = rng.randint(1, 200)
        T_kelvin = T_celsius + 273.15
        delta_H_J = delta_H_kJ * 1000
        correct_value = delta_H_J / T_kelvin
        wrong_value = delta_H_J / T_celsius
        correct_str = f"{correct_value:.1f}".replace('.', ',')
        wrong_str = f"{wrong_value:.1f}".replace('.', ',')
        if correct_str != wrong_str:
            break

    task_ru = (f"Рассчитайте изменение энтропии при фазовом переходе (плавлении или испарении) для вещества, "
               f"если теплота фазового перехода ΔH = {delta_H_kJ:.1f} кДж/моль, а температура перехода t = {T_celsius} °C. "
               f"Ответ дайте в Дж/(моль·К), округлите до десятых.")

    task_kk = (f"Заттың фазалық ауысу кезіндегі энтропия өзгерісін есептеңіз, егер фазалық ауысу жылуы ΔH = {delta_H_kJ:.1f} кДж/моль, "
               f"ал ауысу температурасы t = {T_celsius} °C болса. Жауапты Дж/(моль·К) бірлігінде беріңіз, ондыққа дейін дөңгелектеңіз.")

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str
    }
