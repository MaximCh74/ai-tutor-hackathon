# Тема: нахождение области определения логарифмической функции. Генератор написан deepseek-v4-pro по названию темы.
def _fmt_linear(coef, const):
    if coef == 1:
        coef_str = "x"
    else:
        coef_str = f"{coef}x"
    if const > 0:
        return f"{coef_str} + {const}"
    if const < 0:
        return f"{coef_str} - {abs(const)}"
    return coef_str


def _make_variant1(rng):
    a = rng.randint(1, 3)
    c = rng.randint(1, 3)
    r2 = rng.randint(0, 10)
    offset = rng.randint(1, 3)
    r1 = r2 + offset

    base_str = _fmt_linear(a, -a * r1)
    arg_str = _fmt_linear(c, -c * r2)

    if a == 1:
        correct = r1 + 2
    else:
        correct = r1 + 1
    student = r2 + 1

    task_ru = r"Найдите наименьшее целое значение x, при котором функция \(y=\log_{%s}(%s)\) определена. В ответ запишите это целое число." % (base_str, arg_str)
    task_kk = r"\(y=\log_{%s}(%s)\) функциясының анықталу облысындағы ең кіші бүтін x мәнін табыңыз. Жауапқа осы бүтін санды жазыңыз." % (base_str, arg_str)

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student),
    }


def _make_variant2(rng):
    a = rng.randint(2, 5)
    k = rng.randint(1, 3)
    m = rng.randint(1, 20)

    b = 1 - k * m
    expr_str = _fmt_linear(k, b)

    correct = m + 1
    student = m

    task_ru = r"Найдите наименьшее целое значение x, при котором функция \(f(x)=\frac{1}{\log_{%d}(%s)}\) определена. В ответ запишите это целое число." % (a, expr_str)
    task_kk = r"\(f(x)=\frac{1}{\log_{%d}(%s)}\) функциясының анықталу облысындағы ең кіші бүтін x мәнін табыңыз. Жауапқа осы бүтін санды жазыңыз." % (a, expr_str)

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student),
    }


def variants():
    return [
        {
            "error_type": "forgot_log_base_conditions",
            "error_ru": "Ученик учёл только положительность подлогарифмического выражения и не проверил условия на основание логарифма.",
            "make": _make_variant1,
        },
        {
            "error_type": "forgot_log_equals_zero_point",
            "error_ru": "Ученик учёл только положительность подлогарифмического выражения и не исключил точку, в которой логарифм равен нулю.",
            "make": _make_variant2,
        },
    ]
