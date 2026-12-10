# Тема: сумма первых n членов арифметической прогрессии. Генератор написан deepseek-v4-pro по названию темы.
import random
from fractions import Fraction
from decimal import Decimal

def _fmt(x: Fraction) -> str:
    if x.denominator == 1:
        return str(x.numerator)
    dec = Decimal(x.numerator) / Decimal(x.denominator)
    return str(dec).replace('.', ',')

def _make1(rng: random.Random) -> dict:
    a1 = rng.randint(-20, 20)
    d = rng.choice([i for i in range(-10, 11) if i != 0])
    n = rng.randint(5, 40)
    correct = Fraction(n, 1) * (2 * a1 + (n - 1) * d) / 2
    student = Fraction(n, 1) * (2 * a1 + n * d) / 2
    task_ru = (
        f"Первый член арифметической прогрессии равен {a1}, разность равна {d}. "
        f"Найдите сумму первых {n} членов этой прогрессии. "
        f"При необходимости округлите ответ до десятых; в ответ запишите только число."
    )
    task_kk = (
        f"Арифметикалық прогрессияның бірінші мүшесі {a1}-ге, айырмасы {d}-ге тең. "
        f"Осы прогрессияның алғашқы {n} мүшесінің қосындысын табыңыз. "
        f"Қажет болса, жауапты ондық үлеске дейін дөңгелектеп, тек санды жазыңыз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct),
        "student_answer": _fmt(student),
    }

def _make2(rng: random.Random) -> dict:
    n = rng.randint(5, 30)
    a1 = rng.randint(-20, 20)
    an = rng.randint(-20, 20)
    while a1 + an == 0:
        an = rng.randint(-20, 20)
    correct = Fraction(n, 1) * (a1 + an) / 2
    student = Fraction(n, 1) * (a1 + an)
    task_ru = (
        f"Первый член арифметической прогрессии равен {a1}, {n}-й член равен {an}. "
        f"Найдите сумму первых {n} членов этой прогрессии. "
        f"При необходимости округлите ответ до десятых; в ответ запишите только число."
    )
    task_kk = (
        f"Арифметикалық прогрессияның бірінші мүшесі {a1}-ге, {n}-ші мүшесі {an}-ге тең. "
        f"Осы прогрессияның алғашқы {n} мүшесінің қосындысын табыңыз. "
        f"Қажет болса, жауапты ондық үлеске дейін дөңгелектеп, тек санды жазыңыз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct),
        "student_answer": _fmt(student),
    }

def variants() -> list[dict]:
    return [
        {
            "error_type": "off_by_one_common_difference",
            "error_ru": "Ученик умножил разность на n, а не на n−1.",
            "make": _make1,
        },
        {
            "error_type": "forgot_to_divide_by_two",
            "error_ru": "Ученик не разделил на 2 произведение количества членов и суммы крайних членов.",
            "make": _make2,
        },
    ]
