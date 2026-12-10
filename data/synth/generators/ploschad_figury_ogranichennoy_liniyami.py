# Тема: площадь фигуры, ограниченной линиями. Генератор написан deepseek-v4-pro по названию темы.
import random


def _fmt(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def variants():
    def make1(rng):
        k = rng.randint(1, 6)
        a = rng.randint(3, 12)
        k_str = "" if k == 1 else str(k)
        correct = 4 * k * a**3 / 3
        student = 2 * k * a**3
        task_ru = (
            f"Найдите площадь фигуры, ограниченной параболой y = {k_str}x² "
            f"и прямой y = {k * a * a}. "
            "Ответ дайте в квадратных единицах, округлите до десятых."
        )
        task_kk = (
            f"y = {k_str}x² параболасы және y = {k * a * a} түзуімен шектелген "
            "фигураның ауданын табыңыз. "
            "Жауапты шаршы бірлікпен, ондыққа дейін дөңгелектеп беріңіз."
        )
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": _fmt(correct),
            "student_answer": _fmt(student),
        }

    def make2(rng):
        m = rng.randint(1, 4)
        a = rng.randint(3, 12)
        m_str = "" if m == 1 else str(m)
        correct = m * a**4 / 2
        student = 0.0
        task_ru = (
            f"Найдите площадь фигуры, ограниченной графиком функции y = {m_str}x³ - {m * a * a}x "
            f"и осью абсцисс на отрезке [-{a}; {a}]. "
            "Ответ дайте в квадратных единицах, округлите до десятых."
        )
        task_kk = (
            f"y = {m_str}x³ - {m * a * a}x функциясының графигі және Ox осімен "
            f"[-{a}; {a}] кесіндісінде шектелген фигураның ауданын табыңыз. "
            "Жауапты шаршы бірлікпен, ондыққа дейін дөңгелектеп беріңіз."
        )
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": _fmt(correct),
            "student_answer": _fmt(student),
        }

    return [
        {
            "error_type": "forgot_subtract_lower",
            "error_ru": "Ученик не вычел нижнюю функцию и вычислил площадь прямоугольника под верхней прямой.",
            "make": make1,
        },
        {
            "error_type": "ignored_sign_change",
            "error_ru": "Ученик не разбил отрезок интегрирования на участки знакопостоянства и получил нулевую площадь.",
            "make": make2,
        },
    ]
