# Тема: Мольная доля компонента раствора. Генератор написан deepseek-v4-pro по названию темы.
import random

M_WATER = 18.015
SOLUTES = [
    ("NaCl", 58.44),
    ("KCl", 74.55),
    ("NaOH", 40.00),
    ("C6H12O6", 180.16),
    ("C2H5OH", 46.07),
    ("CH3OH", 32.04),
    ("H2SO4", 98.08),
    ("Na2CO3", 105.99),
    ("CuSO4", 159.61),
    ("NH4NO3", 80.04),
    ("KOH", 56.11),
    ("MgSO4", 120.37),
]

def _fmt(x, digits=1):
    return f"{x:.{digits}f}".replace(".", ",")

def _make_mass_fraction_variant(rng):
    while True:
        name, molar_mass = rng.choice(SOLUTES)
        m_solute = rng.randint(10, 120)
        m_water = rng.randint(200, 1000)
        n_solute = m_solute / molar_mass
        n_water = m_water / M_WATER
        correct = n_solute / (n_solute + n_water) * 100
        student = m_solute / (m_solute + m_water) * 100
        correct_str = _fmt(correct)
        student_str = _fmt(student)
        if correct_str != student_str and correct >= 1.0:
            break

    task_ru = (
        f"В {m_water} г воды растворили {m_solute} г {name}. "
        f"Вычислите мольную долю {name} в полученном растворе. "
        "Ответ дайте в процентах, округлите до десятых."
    )
    task_kk = (
        f"{m_water} г суда {m_solute} г {name} ерітілді. "
        f"Алынған ерітіндідегі {name} мольдік үлесін есептеңіз. "
        "Жауапты пайызбен беріп, ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }

def _make_denominator_variant(rng):
    while True:
        n_solute = rng.randint(5, 25)
        n_water = rng.randint(n_solute + 1, n_solute + 50)
        correct = n_solute / (n_solute + n_water) * 100
        student = n_solute / n_water * 100
        correct_str = _fmt(correct)
        student_str = _fmt(student)
        if correct_str != student_str:
            break

    task_ru = (
        f"В растворе находится {n_solute} моль растворённого вещества "
        f"и {n_water} моль воды. Вычислите мольную долю растворённого вещества. "
        "Ответ дайте в процентах, округлите до десятых."
    )
    task_kk = (
        f"Ерітіндіде {n_solute} моль еріген зат және {n_water} моль су бар. "
        "Еріген заттың мольдік үлесін есептеңіз. "
        "Жауапты пайызбен беріп, ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }

def variants():
    return [
        {
            "error_type": "mass_fraction_instead_of_mole_fraction",
            "error_ru": "Ученик вычислил массовую долю растворённого вещества (отношение масс), не переведя массы в количество вещества.",
            "make": _make_mass_fraction_variant,
        },
        {
            "error_type": "dividing_by_solvent_only",
            "error_ru": "Ученик разделил количество растворённого вещества на количество растворителя, а не на суммарное количество всех компонентов раствора.",
            "make": _make_denominator_variant,
        },
    ]
