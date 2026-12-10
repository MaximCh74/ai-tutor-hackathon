# Тема: наибольшее и наименьшее значение функции на отрезке. Генератор написан deepseek-v4-pro по названию темы.
def fmt_num(x):
    return f"{x:.1f}".replace(".", ",")


def make1(rng):
    p = rng.randint(1, 4)
    q = rng.randint(p + 1, min(p + 4, 7))
    L = rng.randint(-5, p - 1)
    R = q + rng.randint(2, 4)
    d = rng.choice([-3, -2, -1, 1, 2, 3, 4, 5])

    def f(x):
        return 2 * x**3 - 3 * (p + q) * x**2 + 6 * p * q * x + d

    while f(R) <= f(p):
        R += 1

    b_coef = 3 * (p + q)
    c_coef = 6 * p * q

    if d > 0:
        formula = f"2x^3 - {b_coef}x^2 + {c_coef}x + {d}"
    else:
        formula = f"2x^3 - {b_coef}x^2 + {c_coef}x - {abs(d)}"

    correct_answer = fmt_num(f(R))
    student_answer = fmt_num(f(p))

    task_ru = (
        f"Найдите наибольшее значение функции f(x)={formula} "
        f"на отрезке [{L}; {R}]. Ответ округлите до десятых."
    )
    task_kk = (
        f"f(x)={formula} функциясының [{L}; {R}] кесіндісіндегі "
        f"ең үлкен мәнін табыңыз. Жауапты ондық үлестерге дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }


def make2(rng):
    L = rng.randint(-5, 2)
    R = rng.randint(L + 1, L + 5)

    side = rng.randint(0, 1)
    if side == 0:
        k = 0
        while k == 0:
            k = rng.randint(-8, L - 1)
    else:
        k = rng.randint(max(R + 1, 1), 8)

    c = 0
    while c == 0:
        c = rng.randint(-10, 10)

    def f(x):
        return x * x - 2 * k * x + c

    correct_answer = fmt_num(min(f(L), f(R)))
    student_answer = fmt_num(f(k))

    if k >= 0:
        formula = f"x^2 - {2 * k}x"
    else:
        formula = f"x^2 + {2 * abs(k)}x"

    if c > 0:
        formula += f" + {c}"
    else:
        formula += f" - {abs(c)}"

    task_ru = (
        f"Найдите наименьшее значение функции f(x)={formula} "
        f"на отрезке [{L}; {R}]. Ответ округлите до десятых."
    )
    task_kk = (
        f"f(x)={formula} функциясының [{L}; {R}] кесіндісіндегі "
        f"ең кіші мәнін табыңыз. Жауапты ондық үлестерге дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }


def variants():
    return [
        {
            "error_type": "ignores_endpoints",
            "error_ru": "Ученик не проверил значения функции на концах отрезка и выбрал ответ только среди стационарных точек.",
            "make": make1,
        },
        {
            "error_type": "uses_stationary_point_outside_interval",
            "error_ru": "Ученик не проверил, что найденная стационарная точка принадлежит заданному отрезку, и подставил её в функцию.",
            "make": make2,
        },
    ]
