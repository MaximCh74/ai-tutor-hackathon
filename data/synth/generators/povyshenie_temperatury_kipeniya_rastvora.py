# Тема: Повышение температуры кипения раствора. Генератор написан deepseek-v4-pro по названию темы.
import random

def _format_temp(value):
    return f"{value:.1f}".replace('.', ',')

def make_non_electrolyte_task(rng):
    Kb = 0.512
    while True:
        M = rng.randint(50, 200)
        m_solute_g = rng.randint(20, 100)
        m_water_g = rng.randint(50, 150)
        n = m_solute_g / M
        m = n / (m_water_g / 1000)
        deltaT_correct = Kb * m
        if deltaT_correct >= 0.5:
            break
    T_correct = 100 + deltaT_correct
    deltaT_wrong = Kb * (n / m_water_g)  # ошибка: масса воды в граммах
    T_wrong = 100 + deltaT_wrong
    correct_answer = _format_temp(T_correct)
    student_answer = _format_temp(T_wrong)
    task_ru = (
        f"Вычислите температуру кипения раствора, полученного растворением "
        f"{m_solute_g} г неэлектролита с молярной массой {M} г/моль в {m_water_g} г воды. "
        f"Эбулиоскопическая константа воды 0,512 °C·кг/моль. Ответ округлите до десятых."
    )
    task_kk = (
        f"Массасы {m_solute_g} г, молярлық массасы {M} г/моль бейэлектролит "
        f"{m_water_g} г суда ерітілген. Алынған ерітіндінің қайнау температурасын есептеңіз. "
        f"Судың эбулиоскопиялық тұрақтысы 0,512 °C·кг/моль. Жауапты ондыққа дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer
    }

def make_electrolyte_task(rng):
    Kb = 0.512
    electrolytes = [
        ("NaCl", 58, 2),
        ("CaCl2", 111, 3),
        ("Na2SO4", 142, 3),
        ("MgCl2", 95, 3),
        ("K2SO4", 174, 3),
        ("FeCl3", 162, 4),
    ]
    while True:
        formula, M, i = rng.choice(electrolytes)
        m_solute_g = rng.randint(20, 100)
        m_water_g = rng.randint(50, 150)
        n = m_solute_g / M
        m = n / (m_water_g / 1000)
        deltaT_base = Kb * m
        if deltaT_base >= 0.5:
            break
    deltaT_correct = i * deltaT_base
    T_correct = 100 + deltaT_correct
    T_wrong = 100 + deltaT_base  # ошибка: не учтён i
    correct_answer = _format_temp(T_correct)
    student_answer = _format_temp(T_wrong)
    task_ru = (
        f"Вычислите температуру кипения раствора, полученного растворением "
        f"{m_solute_g} г {formula} (i={i}) в {m_water_g} г воды. "
        f"Эбулиоскопическая константа воды 0,512 °C·кг/моль. "
        f"Молярная масса {formula} = {M} г/моль. Ответ округлите до десятых."
    )
    task_kk = (
        f"Массасы {m_solute_g} г {formula} (i={i}) {m_water_g} г суда ерітілген. "
        f"Алынған ерітіндінің қайнау температурасын есептеңіз. "
        f"Судың эбулиоскопиялық тұрақтысы 0,512 °C·кг/моль. "
        f"{formula}-ның молярлық массасы {M} г/моль. Жауапты ондыққа дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer
    }

def variants():
    return [
        {
            "error_type": "forgot_kg_conversion",
            "error_ru": "Ученик использовал массу растворителя в граммах вместо килограммов при вычислении моляльности.",
            "make": make_non_electrolyte_task
        },
        {
            "error_type": "forgot_vant_hoff_factor",
            "error_ru": "Ученик не учёл изотонический коэффициент Вант-Гоффа и рассчитал раствор как неэлектролит.",
            "make": make_electrolyte_task
        }
    ]
