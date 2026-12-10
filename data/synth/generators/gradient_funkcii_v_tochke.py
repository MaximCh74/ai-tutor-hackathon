# Тема: градиент функции в точке. Генератор написан deepseek-v4-pro по названию темы.
import math
import random


def _fmt(x, digits=1):
    return f"{x:.{digits}f}".replace('.', ',')


def _poly_term(coef, var, first=False):
    if coef == 0:
        return None
    abs_coef = abs(coef)
    if abs_coef == 1:
        coef_str = ""
    else:
        coef_str = str(abs_coef)
    if first:
        sign = "-" if coef < 0 else ""
    else:
        sign = " + " if coef > 0 else " - "
    return f"{sign}{coef_str}{var}"


def variants():
    def make_variant1(rng):
        while True:
            A = rng.randint(1, 5)
            B = rng.randint(1, 5)
            C = rng.randint(1, 5)
            D = rng.randint(-5, 5)
            E = rng.randint(-5, 5)
            x0 = rng.randint(-3, 3)
            y0 = rng.randint(-3, 3)

            fx = 2 * A * x0 + C * y0 + D
            fy = 2 * B * y0 + C * x0 + E
            if fx != fy:
                break

        terms = []
        term = _poly_term(A, "x^2", True)
        if term:
            terms.append(term)
        for coef, var in [(B, "y^2"), (C, "xy")]:
            term = _poly_term(coef, var, False)
            if term:
                terms.append(term)
        for coef, var in [(D, "x"), (E, "y")]:
            term = _poly_term(coef, var, False)
            if term:
                terms.append(term)

        expr = "".join(terms)
        task_ru = (
            f"Найдите градиент функции f(x,y)={expr} в точке M({x0}; {y0}). "
            "В ответе укажите координаты градиента через точку с запятой; числа округлите до десятых."
        )
        task_kk = (
            f"f(x,y)={expr} функциясының M({x0}; {y0}) нүктесіндегі градиентін табыңыз. "
            "Жауапта градиент векторының координаталарын нүктелі үтір арқылы көрсетіңіз; "
            "сандарды ондық таңбаға дейін дөңгелектеңіз."
        )

        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": f"{_fmt(fx)};{_fmt(fy)}",
            "student_answer": f"{_fmt(fy)};{_fmt(fx)}",
        }

    def make_variant2(rng):
        while True:
            A = rng.randint(1, 2)
            B = rng.randint(1, 2)
            C = rng.randint(1, 2)
            x0 = rng.randint(-2, 2)
            y0 = rng.randint(-2, 2)
            u = B * x0 * x0 + C * y0 * y0
            if u <= 10 and (x0, y0) != (0, 0):
                break

        factor = A * math.exp(u)
        fx = factor * 2 * B * x0
        fy = factor * 2 * C * y0

        def mono(coef, var):
            return var if coef == 1 else f"{coef}{var}"

        exp_expr = f"{mono(B, 'x^2')} + {mono(C, 'y^2')}"
        if A == 1:
            func_expr = f"e^{{{exp_expr}}}"
        else:
            func_expr = f"{A}e^{{{exp_expr}}}"

        task_ru = (
            f"Найдите градиент функции f(x,y)={func_expr} в точке M({x0}; {y0}). "
            "В ответе укажите координаты градиента через точку с запятой; числа округлите до десятых."
        )
        task_kk = (
            f"f(x,y)={func_expr} функциясының M({x0}; {y0}) нүктесіндегі градиентін табыңыз. "
            "Жауапта градиент векторының координаталарын нүктелі үтір арқылы көрсетіңіз; "
            "сандарды ондық таңбаға дейін дөңгелектеңіз."
        )

        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": f"{_fmt(fx)};{_fmt(fy)}",
            "student_answer": f"{_fmt(factor)};{_fmt(factor)}",
        }

    return [
        {
            "error_type": "swapped_gradient_components",
            "error_ru": "Ученик перепутал порядок координат градиента: записал (∂f/∂y; ∂f/∂x) вместо (∂f/∂x; ∂f/∂y).",
            "make": make_variant1,
        },
        {
            "error_type": "omitted_inner_derivative",
            "error_ru": "Ученик при дифференцировании сложной функции не умножил производную экспоненты на производную показателя степени.",
            "make": make_variant2,
        },
    ]
