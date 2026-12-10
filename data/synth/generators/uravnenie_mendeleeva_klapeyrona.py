# Тема: Уравнение Менделеева–Клапейрона. Генератор написан deepseek-v4-pro по названию темы.
import random

def _fmt(value, decimals):
    return f"{value:.{decimals}f}".replace('.', ',')

def _make_variant1(rng):
    P = rng.randint(100, 300)
    V = rng.randint(2, 50)
    tC = rng.randint(20, 90)
    M = rng.randint(2, 44)
    R = 8.31
    T_K = tC + 273
    correct = P * V * M / (R * T_K)
    wrong = P * V * M / (R * tC)
    correct_str = _fmt(correct, 1)
    wrong_str = _fmt(wrong, 1)
    task_ru = f"Какую массу (в граммах) занимает газ, если его давление {P} кПа, объем {V} л, температура {tC} °C, а молярная масса равна {M} г/моль? Ответ округлите до десятых."
    task_kk = f"Қысымы {P} кПа, көлемі {V} л, температурасы {tC} °C, ал молярлық массасы {M} г/моль болған газдың массасы (грамммен) қандай? Жауапты ондыққа дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str,
    }

def _make_variant2(rng):
    n = rng.randint(5, 50) / 10
    P_mmHg = rng.randint(600, 800)
    tC = rng.randint(20, 90)
    R = 0.0821
    T_K = tC + 273
    correct = n * R * T_K / (P_mmHg / 760)
    wrong = n * R * T_K / P_mmHg
    correct_str = _fmt(correct, 2)
    wrong_str = _fmt(wrong, 2)
    n_str = _fmt(n, 1)
    task_ru = f"Какой объем (в литрах) займет {n_str} моль газа при давлении {P_mmHg} мм рт. ст. и температуре {tC} °C? Ответ округлите до сотых."
    task_kk = f"{n_str} моль газ {P_mmHg} мм сын. бағ. қысымда және {tC} °C температурада қандай көлемді (литрмен) алады? Жауапты жүздікке дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str,
    }

def variants():
    return [
        {
            "error_type": "celsius_instead_of_kelvin",
            "error_ru": "Ученик подставил температуру в градусах Цельсия вместо кельвинов в уравнение Менделеева–Клапейрона.",
            "make": _make_variant1,
        },
        {
            "error_type": "pressure_mmHg_not_converted_to_atm",
            "error_ru": "Ученик использовал давление в мм рт. ст. напрямую с газовой постоянной 0,0821, не переведя его в атмосферы.",
            "make": _make_variant2,
        }
    ]
