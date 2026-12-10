# Тема: Молекулярная формула по относительной плотности газа. Генератор написан deepseek-v4-pro по названию темы.
import random
from math import gcd

def _format_formula(c, h, o):
    parts = []
    if c:
        parts.append("C" + (str(c) if c > 1 else ""))
    if h:
        parts.append("H" + (str(h) if h > 1 else ""))
    if o:
        parts.append("O" + (str(o) if o > 1 else ""))
    return "".join(parts)

def _gcd3(a, b, c):
    return gcd(gcd(a, b), c)

def _generate_empirical(rng, max_c):
    while True:
        c = rng.randint(1, max_c)
        h = rng.randint(1, 2 * c)
        o = rng.randint(0, 2)
        if _gcd3(c, h, o) == 1:
            return c, h, o

def _make_variant1(rng):
    c, h, o = _generate_empirical(rng, 4)
    true_c, true_h, true_o = 2 * c, 2 * h, 2 * o
    m_emp = 12 * c + h + 16 * o
    m_true = 2 * m_emp
    d = m_emp
    w_c = 12 * true_c / m_true * 100
    w_h = true_h / m_true * 100
    w_o = 16 * true_o / m_true * 100
    w_c_s = f"{w_c:.2f}".replace('.', ',')
    w_h_s = f"{w_h:.2f}".replace('.', ',')
    w_o_s = f"{w_o:.2f}".replace('.', ',')

    if o > 0:
        task_ru = (
            f"Относительная плотность паров вещества по водороду равна {d}. "
            f"Массовые доли углерода и водорода: {w_c_s}% и {w_h_s}%, "
            f"остальное — кислород. Найдите молекулярную формулу вещества. "
            f"Запишите формулу без пробелов."
        )
        task_kk = (
            f"Зат буының сутек бойынша салыстырмалы тығыздығы {d}-ға тең. "
            f"Көміртек пен сутектің массалық үлестері: {w_c_s}% және {w_h_s}%, "
            f"қалғаны — оттек. Заттың молекулалық формуласын табыңыз. "
            f"Формуланы бос орынсыз жазыңыз."
        )
    else:
        task_ru = (
            f"Относительная плотность паров вещества по водороду равна {d}. "
            f"Вещество состоит только из углерода и водорода, массовые доли: "
            f"углерод — {w_c_s}%, водород — {w_h_s}%. "
            f"Найдите молекулярную формулу вещества. Запишите формулу без пробелов."
        )
        task_kk = (
            f"Зат буының сутек бойынша салыстырмалы тығыздығы {d}-ға тең. "
            f"Зат тек көміртек пен сутектен тұрады, массалық үлестер: "
            f"көміртек — {w_c_s}%, сутек — {w_h_s}%. "
            f"Заттың молекулалық формуласын табыңыз. Формуланы бос орынсыз жазыңыз."
        )

    correct = _format_formula(true_c, true_h, true_o)
    student = _format_formula(c, h, o)
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }

def _make_variant2(rng):
    c, h, o = _generate_empirical(rng, 4)
    true_c, true_h, true_o = 4 * c, 4 * h, 4 * o
    m_emp = 12 * c + h + 16 * o
    m_true = 4 * m_emp
    d = m_true // 2
    w_c = 12 * true_c / m_true * 100
    w_h = true_h / m_true * 100
    w_o = 16 * true_o / m_true * 100
    w_c_s = f"{w_c:.2f}".replace('.', ',')
    w_h_s = f"{w_h:.2f}".replace('.', ',')
    w_o_s = f"{w_o:.2f}".replace('.', ',')

    if o > 0:
        task_ru = (
            f"Относительная плотность паров вещества по водороду равна {d}. "
            f"Массовые доли углерода и водорода: {w_c_s}% и {w_h_s}%, "
            f"остальное — кислород. Найдите молекулярную формулу вещества. "
            f"Запишите формулу без пробелов."
        )
        task_kk = (
            f"Зат буының сутек бойынша салыстырмалы тығыздығы {d}-ға тең. "
            f"Көміртек пен сутектің массалық үлестері: {w_c_s}% және {w_h_s}%, "
            f"қалғаны — оттек. Заттың молекулалық формуласын табыңыз. "
            f"Формуланы бос орынсыз жазыңыз."
        )
    else:
        task_ru = (
            f"Относительная плотность паров вещества по водороду равна {d}. "
            f"Вещество состоит только из углерода и водорода, массовые доли: "
            f"углерод — {w_c_s}%, водород — {w_h_s}%. "
            f"Найдите молекулярную формулу вещества. Запишите формулу без пробелов."
        )
        task_kk = (
            f"Зат буының сутек бойынша салыстырмалы тығыздығы {d}-ға тең. "
            f"Зат тек көміртек пен сутектен тұрады, массалық үлестер: "
            f"көміртек — {w_c_s}%, сутек — {w_h_s}%. "
            f"Заттың молекулалық формуласын табыңыз. Формуланы бос орынсыз жазыңыз."
        )

    correct = _format_formula(true_c, true_h, true_o)
    student = _format_formula(c, h, o)
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }

def variants():
    return [
        {
            "error_type": "density_as_molar_mass",
            "error_ru": "Ученик использовал относительную плотность как молярную массу, не умножив её на 2 для водорода.",
            "make": _make_variant1,
        },
        {
            "error_type": "divided_density_by_two",
            "error_ru": "Ученик перепутал множитель и делитель в формуле относительной плотности: вычислил молярную массу как D/2 вместо 2D.",
            "make": _make_variant2,
        },
    ]
