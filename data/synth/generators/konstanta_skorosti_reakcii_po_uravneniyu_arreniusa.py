# Тема: Константа скорости реакции по уравнению Аррениуса. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

R = 8.314  # Дж/(моль·К)
KELVIN_OFFSET = 273.15

def variants():
    return [
        {
            "error_type": "forgot_kelvin_conversion_ea",
            "error_ru": "Ученик подставил температуру в градусах Цельсия вместо Кельвинов при расчёте энергии активации.",
            "make": make_variant1,
        },
        {
            "error_type": "unit_mismatch_ea_kj",
            "error_ru": "Ученик не перевёл энергию активации из кДж/моль в Дж/моль при расчёте константы скорости.",
            "make": make_variant2,
        },
    ]

def make_variant1(rng):
    while True:
        T1_C = rng.randint(20, 70)
        T2_C = T1_C + rng.randint(10, 40)
        k1 = 10 ** rng.uniform(-3, -1)  # от 0.001 до 0.1
        k2 = k1 * 10 ** rng.uniform(0.3, 1.0)  # k2 больше в 2-10 раз
        T1_K = T1_C + KELVIN_OFFSET
        T2_K = T2_C + KELVIN_OFFSET
        Ea_correct = R * math.log(k2/k1) / (1/T1_K - 1/T2_K) / 1000
        correct = f"{Ea_correct:.1f}".replace('.', ',')
        Ea_err = R * math.log(k2/k1) / (1/T1_C - 1/T2_C) / 1000
        student = f"{Ea_err:.1f}".replace('.', ',')
        if correct != student:
            break
    task_ru = f"Константа скорости реакции при {T1_C} °C равна {k1:.4g} с⁻¹, а при {T2_C} °C равна {k2:.4g} с⁻¹. Вычислите энергию активации (кДж/моль) реакции, округлив до десятых."
    task_kk = f"{T1_C} °C температурада реакцияның жылдамдық константасы {k1:.4g} с⁻¹, ал {T2_C} °C температурада {k2:.4g} с⁻¹. Реакцияның активтендіру энергиясын (кДж/моль) есептеп, ондық үлеске дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }

def make_variant2(rng):
    while True:
        T1_K = rng.randint(300, 500)
        T2_K = T1_K + rng.randint(50, 150)
        Ea_kJ = rng.uniform(50, 200)
        k1 = 10 ** rng.uniform(-3, -1)  # л/(моль·с)
        Ea_J = Ea_kJ * 1000
        k2_correct = k1 * math.exp( (Ea_J / R) * (1/T1_K - 1/T2_K) )
        correct = f"{k2_correct:.2f}".replace('.', ',')
        k2_err = k1 * math.exp( (Ea_kJ / R) * (1/T1_K - 1/T2_K) )
        student = f"{k2_err:.2f}".replace('.', ',')
        if correct != student:
            break
    task_ru = f"При температуре {T1_K} K константа скорости равна {k1:.4g} л/(моль·с). Энергия активации реакции {Ea_kJ:.1f} кДж/моль. Найдите константу скорости при температуре {T2_K} K, округлив до сотых."
    task_kk = f"{T1_K} K температурада жылдамдық константасы {k1:.4g} л/(моль·с). Реакцияның активтендіру энергиясы {Ea_kJ:.1f} кДж/моль. {T2_K} K температурадағы жылдамдық константасын табыңыз, жүздік үлеске дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }
