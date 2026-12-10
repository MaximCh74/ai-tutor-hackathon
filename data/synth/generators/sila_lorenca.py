# Тема: Сила Лоренца. Генератор написан deepseek-v4-pro по названию темы.
import math
import random


def variants():
    return [
        {
            "error_type": "cos_instead_of_sin",
            "error_ru": "Ученик использовал косинус угла вместо синуса при вычислении силы Лоренца.",
            "make": make_variant1
        },
        {
            "error_type": "period_frequency_confusion",
            "error_ru": "Ученик перепутал период и частоту обращения, вычислив частоту вместо периода.",
            "make": make_variant2
        }
    ]


def make_variant1(rng):
    while True:
        q_mC = rng.randint(100, 1000)          # мкКл
        v = rng.randint(10000, 100000)         # м/с
        b_tenths = rng.randint(10, 20)         # 1.0 .. 2.0 Тл с шагом 0.1
        angle_deg = rng.randint(5, 85)
        if angle_deg == 45:
            continue

        B = b_tenths / 10.0
        q = q_mC * 1e-6
        theta = math.radians(angle_deg)

        correct = q * v * B * math.sin(theta)
        student = q * v * B * math.cos(theta)

        correct_str = f"{correct:.3f}".replace('.', ',')
        student_str = f"{student:.3f}".replace('.', ',')

        if correct_str != student_str:
            break

    B_str = f"{B:.1f}".replace('.', ',')

    task_ru = (
        f"Заряженная частица с зарядом {q_mC} мкКл движется со скоростью {v} м/с "
        f"в однородном магнитном поле с индукцией {B_str} Тл. Угол между вектором скорости "
        f"и вектором магнитной индукции равен {angle_deg}°. Найдите модуль силы Лоренца, "
        f"действующей на частицу. Ответ округлите до тысячных и запишите в ньютонах (без единиц измерения)."
    )

    task_kk = (
        f"Заряды {q_mC} мкКл бөлшек біртекті магнит өрісінде {v} м/с жылдамдықпен қозғалады, "
        f"магнит индукциясы {B_str} Тл. Жылдамдық векторы мен магнит индукциясы векторының "
        f"арасындағы бұрыш {angle_deg}°. Бөлшекке әсер ететін Лоренц күшінің модулін табыңыз. "
        f"Жауапты мыңдыққа дейін дөңгелектеп, ньютонмен жазыңыз (өлшем бірліксіз)."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }


def make_variant2(rng):
    m_mg = rng.randint(32, 79)      # мг
    q_mC = rng.randint(1, 10)       # мКл
    b_tenths = rng.randint(5, 20)   # 0.5 .. 2.0 Тл с шагом 0.1

    B = b_tenths / 10.0
    m = m_mg * 1e-6
    q = q_mC * 1e-3

    T = 2 * math.pi * m / (q * B)
    f = 1 / T  # ученик вычислил частоту

    correct_str = f"{T:.3f}".replace('.', ',')
    student_str = f"{f:.3f}".replace('.', ',')

    B_str = f"{B:.1f}".replace('.', ',')

    task_ru = (
        f"Заряженная частица массой {m_mg} мг и зарядом {q_mC} мКл влетает в однородное магнитное поле "
        f"с индукцией {B_str} Тл перпендикулярно линиям магнитной индукции. "
        f"Найдите период обращения частицы по окружности. Ответ округлите до тысячных "
        f"и запишите в секундах (без единиц измерения)."
    )

    task_kk = (
        f"Массасы {m_mg} мг, заряды {q_mC} мКл бөлшек біртекті магнит өрісіне магнит индукциясы "
        f"сызықтарына перпендикуляр бағытта ұшып кіреді, индукция {B_str} Тл. "
        f"Бөлшектің шеңбер бойымен айналу периодын табыңыз. Жауапты мыңдыққа дейін дөңгелектеп, "
        f"секундпен жазыңыз (өлшем бірліксіз)."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }
