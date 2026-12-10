# Тема: Осмотическое давление раствора. Генератор написан deepseek-v4-pro по названию темы.
import random

R = 8.314  # кПа·л/(моль·К)


def variants():
    def make1(rng):
        m = round(rng.uniform(1.0, 15.0), 1)
        V = rng.randint(100, 1000)
        t = round(rng.uniform(15.0, 45.0), 1)
        M = 342.0  # молярная масса сахарозы, г/моль
        V_L = V / 1000.0
        pi_correct = (m / M / V_L) * R * (t + 273.15)
        pi_wrong = (m / M / V_L) * R * t
        correct = f"{pi_correct:.1f}".replace('.', ',')
        student = f"{pi_wrong:.1f}".replace('.', ',')
        task_ru = (
            f"В {V} мл водного раствора содержится {m} г сахарозы (C12H22O11). "
            f"Температура раствора {t} °C. Вычислите осмотическое давление раствора (кПа), "
            f"округлив до десятых. R = 8.314 кПа·л/(моль·К)."
        )
        task_kk = (
            f"{V} мл сулы ерітіндіде {m} г сахароза (C12H22O11) бар. "
            f"Ерітінді температурасы {t} °C. Ерітіндінің осмостық қысымын есептеңіз (кПа), "
            f"ондыққа дейін дөңгелектеңіз. R = 8.314 кПа·л/(моль·К)."
        )
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct,
            "student_answer": student,
        }

    def make2(rng):
        C = round(rng.uniform(0.02, 0.30), 2)
        T = rng.randint(273, 323)  # K
        alpha = round(rng.uniform(0.55, 0.95), 2)
        nu = 3  # K2SO4 диссоциирует на 2 K+ и 1 SO4^2- -> 3 иона
        i_correct = 1 + alpha * (nu - 1)
        i_wrong = 1 + alpha
        pi_correct = i_correct * C * R * T
        pi_wrong = i_wrong * C * R * T
        correct = f"{pi_correct:.1f}".replace('.', ',')
        student = f"{pi_wrong:.1f}".replace('.', ',')
        task_ru = (
            f"Водный раствор K2SO4 (диссоциирует на 3 иона) с концентрацией {C} моль/л "
            f"находится при температуре {T} K. Степень диссоциации соли α = {alpha}. "
            f"Рассчитайте осмотическое давление раствора (кПа), округлив до десятых. "
            f"R = 8.314 кПа·л/(моль·К)."
        )
        task_kk = (
            f"Концентрациясы {C} моль/л болатын K2SO4 (3 ионға диссоциацияланады) сулы ерітіндісі "
            f"{T} K температурада тұр. Тұздың диссоциациялану дәрежесі α = {alpha}. "
            f"Ерітіндінің осмостық қысымын есептеңіз (кПа), ондыққа дейін дөңгелектеңіз. "
            f"R = 8.314 кПа·л/(моль·К)."
        )
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct,
            "student_answer": student,
        }

    variant1 = {
        "error_type": "temperature_in_celsius",
        "error_ru": "Ученик подставил температуру в градусах Цельсия вместо кельвинов, не прибавив 273,15.",
        "make": make1,
    }
    variant2 = {
        "error_type": "wrong_isotonic_coefficient_formula",
        "error_ru": "Ученик неверно вычислил изотонический коэффициент: использовал i = 1 + α вместо i = 1 + α(ν − 1).",
        "make": make2,
    }
    return [variant1, variant2]
