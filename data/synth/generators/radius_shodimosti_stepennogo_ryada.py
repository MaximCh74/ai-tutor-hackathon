# Тема: радиус сходимости степенного ряда. Генератор написан deepseek-v4-pro по названию темы.
import random

def variants():
    return [
        {
            "error_type": "forgot_reciprocal",
            "error_ru": "Ученик вычислил предел отношения коэффициентов, но забыл, что радиус равен обратной величине этого предела, и записал сам предел.",
            "make": make_variant1
        },
        {
            "error_type": "interval_length_as_radius",
            "error_ru": "Ученик нашёл интервал сходимости и записал его длину (удвоенный радиус) вместо радиуса.",
            "make": make_variant2
        }
    ]

def make_variant1(rng):
    q_options = [2, 4, 5]
    q = rng.choice(q_options)
    if q == 2:
        t = rng.randint(2, 20)
        while t == 4:
            t = rng.randint(2, 20)
    else:
        t = rng.randint(2, 20)
    R = (q ** q) / t
    L = t / (q ** q)
    correct = f"{R:.4f}".replace('.', ',')
    student = f"{L:.4f}".replace('.', ',')
    task_ru = (
        f"Найдите радиус сходимости степенного ряда "
        f"сумма от n=1 до ∞ ( {t}^n * (n!)^{q} / (({q} n)!) * x^n ). "
        f"Ответ округлите до 4 знаков после запятой, десятичный разделитель — запятая."
    )
    task_kk = (
        f"n=1-ден ∞-ке дейінгі қосынды ( {t}^n * (n!)^{q} / (({q} n)!) * x^n ) "
        f"дәрежелік қатарының жинақтылық радиусын табыңыз. "
        f"Жауапты үтірден кейін 4 таңбаға дейін дөңгелектеңіз, ондық бөлшек бөлгіші — үтір."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student
    }

def make_variant2(rng):
    a = rng.randint(-5, 5)
    c = rng.randint(2, 10)
    if a >= 0:
        center_ru = f"x - {a}"
        center_kk = f"x - {a}"
    else:
        center_ru = f"x + {-a}"
        center_kk = f"x + {-a}"
    correct = str(c)
    student = str(2 * c)
    task_ru = (
        f"Найдите радиус сходимости степенного ряда "
        f"сумма от n=1 до ∞ ( ({center_ru})^n / ({c}^n * sqrt(n)) ). "
        f"Ответ дайте целым числом."
    )
    task_kk = (
        f"n=1-ден ∞-ке дейінгі қосынды ( ({center_kk})^n / ({c}^n * sqrt(n)) ) "
        f"дәрежелік қатарының жинақтылық радиусын табыңыз. "
        f"Жауапты бүтін санмен беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student
    }
