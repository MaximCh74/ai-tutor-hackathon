# Тема: Уравнение теплового баланса. Генератор написан deepseek-v4-pro по названию темы.
import math

def _round_half_up(x):
    return math.floor(x + 0.5)

def _make_mixing_water(rng):
    while True:
        m1 = rng.randint(100, 1000)
        m2 = rng.randint(100, 1000)
        t1 = rng.randint(40, 90)
        t2 = rng.randint(10, 35)

        if m1 == m2:
            continue

        correct = (m1 * t1 + m2 * t2) / (m1 + m2)
        student = (t1 + t2) / 2

        correct_rounded = _round_half_up(correct)
        student_rounded = _round_half_up(student)

        if correct_rounded != student_rounded:
            break

    task_ru = (
        f"В калориметре смешали {m1} г горячей воды при температуре {t1} °C "
        f"и {m2} г холодной воды при температуре {t2} °C. "
        "Потерями теплоты пренебречь. Какой будет температура смеси? "
        "Ответ округлите до целых."
    )
    task_kk = (
        f"Калориметрде температурасы {t1} °C болатын {m1} г ыстық су мен "
        f"температурасы {t2} °C болатын {m2} г суық су араластырылды. "
        "Жылу шығынын ескермеңіз. Қоспаның температурасы қандай болады? "
        "Жауабын бүтін санға дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct_rounded),
        "student_answer": str(student_rounded),
    }

def _make_ice_melting(rng):
    LAMBDA = 334000.0
    C = 4200.0

    while True:
        m_w = rng.randint(200, 1000)
        m_i = rng.randint(50, 300)
        t_w = rng.randint(30, 90)

        m_w_kg = m_w / 1000.0
        m_i_kg = m_i / 1000.0

        numerator = C * m_w_kg * t_w - LAMBDA * m_i_kg
        if numerator <= 0:
            continue

        correct = numerator / (C * (m_w_kg + m_i_kg))
        student = t_w - (LAMBDA * m_i_kg) / (C * m_w_kg)

        if student < 0:
            continue

        correct_rounded = _round_half_up(correct)
        student_rounded = _round_half_up(student)

        if correct_rounded != student_rounded:
            break

    task_ru = (
        f"В калориметр, содержащий {m_w} г воды при температуре {t_w} °C, "
        f"опускают {m_i} г льда при 0 °C. "
        "Потерями теплоты и теплоёмкостью калориметра пренебречь; "
        "удельная теплота плавления льда λ = 334 кДж/кг, "
        "удельная теплоёмкость воды c = 4200 Дж/(кг·°C). "
        "Определите установившуюся температуру. Ответ округлите до целых."
    )
    task_kk = (
        f"Калориметрде температурасы {t_w} °C болатын {m_w} г су бар. "
        f"Оған 0 °C температурадағы {m_i} г мұз салынды. "
        "Жылу шығыны мен калориметрдің жылу сыйымдылығын ескермеңіз; "
        "мұздың меншікті балқу жылуы λ = 334 кДж/кг, "
        "судың меншікті жылу сыйымдылығы c = 4200 Дж/(кг·°C). "
        "Орныққан температураны анықтаңыз. "
        "Жауабын бүтін санға дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct_rounded),
        "student_answer": str(student_rounded),
    }

def variants():
    return [
        {
            "error_type": "average_temperature_ignoring_masses",
            "error_ru": "Ученик вычислил среднее арифметическое температур, не учтя массы воды.",
            "make": _make_mixing_water,
        },
        {
            "error_type": "melted_water_heating_omitted",
            "error_ru": "Ученик не учёл нагрев растаявшего льда до установившейся температуры.",
            "make": _make_ice_melting,
        },
    ]
