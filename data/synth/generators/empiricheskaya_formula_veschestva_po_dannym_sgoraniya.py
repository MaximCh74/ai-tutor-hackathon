# Тема: Эмпирическая формула вещества по данным сгорания. Генератор написан deepseek-v4-pro по названию темы.
import random
from math import gcd

def _fmt(x, y, z=0):
    s = "C"
    if x != 1:
        s += str(x)
    s += "H"
    if y != 1:
        s += str(y)
    if z:
        s += "O"
        if z != 1:
            s += str(z)
    return s

def _make_variant1(rng):
    while True:
        x = rng.randint(1, 5)
        h = rng.randint(1, x + 1)
        y = 2 * h
        z = rng.randint(1, 4)
        if gcd(gcd(x, y), z) == 1:
            break
    k = rng.randint(1, 5)
    m_sample = (12 * x + y + 16 * z) * k
    m_co2 = 44 * x * k
    m_h2o = 9 * y * k

    correct = _fmt(x, y, z)
    g = gcd(x, y)
    student = _fmt(x // g, y // g, 0)

    task_ru = (
        f"При полном сгорании органического вещества массой {m_sample} г "
        f"образовалось {m_co2} г углекислого газа и {m_h2o} г воды. "
        f"Определите эмпирическую формулу вещества. "
        f"Ответ запишите формулой без пробелов (например, C2H6O)."
    )
    task_kk = (
        f"Массасы {m_sample} г органикалық зат толық жанғанда "
        f"{m_co2} г көмірқышқыл газы және {m_h2o} г су түзілді. "
        f"Заттың эмпирикалық формуласын анықтаңыз. "
        f"Жауапты формула түрінде бос орынсыз жазыңыз (мысалы, C2H6O)."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }

def _make_variant2(rng):
    a = rng.randint(1, 8)
    if a == 1:
        h = 2
    else:
        h = rng.randint(a - 1, a + 1)
    b = 2 * h
    k = rng.randint(1, 5)

    m_sample = (12 * a + b) * k
    m_co2 = 44 * a * k
    m_h2o = 9 * b * k

    g = gcd(a, b)
    correct = _fmt(a // g, b // g, 0)

    g2 = gcd(2 * a, b)
    student = _fmt((2 * a) // g2, b // g2, 0)

    task_ru = (
        f"При сгорании углеводорода массой {m_sample} г "
        f"образовалось {m_co2} г углекислого газа и {m_h2o} г воды. "
        f"Определите эмпирическую формулу углеводорода. "
        f"Ответ запишите формулой без пробелов (например, C3H8)."
    )
    task_kk = (
        f"Массасы {m_sample} г көмірсутек жағылғанда "
        f"{m_co2} г көмірқышқыл газы және {m_h2o} г су түзілді. "
        f"Көмірсутектің эмпирикалық формуласын анықтаңыз. "
        f"Жауапты формула түрінде бос орынсыз жазыңыз (мысалы, C3H8)."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }

def variants():
    return [
        {
            "error_type": "ignores_oxygen",
            "error_ru": "Ученик не определил кислород по разности масс и записал формулу только из углерода и водорода.",
            "make": _make_variant1,
        },
        {
            "error_type": "forgets_two_hydrogen",
            "error_ru": "Ученик при расчёте количества водорода не учёл, что в молекуле воды два атома водорода.",
            "make": _make_variant2,
        },
    ]
