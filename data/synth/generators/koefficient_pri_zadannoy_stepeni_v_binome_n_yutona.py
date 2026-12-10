# Тема: коэффициент при заданной степени в биноме Ньютона. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

def variants():
    def make_variant1(rng):
        n = rng.randint(4, 9)
        k = rng.randint(1, n - 1)
        a = rng.randint(2, 6)
        b = rng.randint(2, 6)

        correct = math.comb(n, k) * (a ** k) * (b ** (n - k))
        student = math.comb(n, k) * (a ** k)

        task_ru = f"Найдите коэффициент при x^{k} в разложении бинома ({a}x + {b})^{n}."
        task_kk = f"({a}x + {b})^{n} биномының жіктелуіндегі x^{k} мүшесінің коэффициентін табыңыз."

        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(student)
        }

    def make_variant2(rng):
        while True:
            n = rng.randint(4, 8)
            p = rng.randint(2, 3)
            q = rng.randint(1, 2)
            a = rng.randint(2, 3)
            b_abs = rng.randint(2, 3)

            candidates = []
            for k in range(1, n):
                if (n - k) % 2 == 1:  # гарантируем нечётность n-k для различия знаков
                    m = p * k - q * (n - k)
                    if m >= 0:
                        candidates.append(k)

            if candidates:
                k = rng.choice(candidates)
                m = p * k - q * (n - k)
                break

        correct = math.comb(n, k) * (a ** k) * ((-b_abs) ** (n - k))
        student = math.comb(n, k) * (a ** k) * (b_abs ** (n - k))

        task_ru = f"Найдите коэффициент при x^{m} в разложении бинома ({a}x^{p} - {b_abs}x^{{-q}})^{n}."
        task_kk = f"({a}x^{p} - {b_abs}x^{{-q}})^{n} биномының жіктелуіндегі x^{m} мүшесінің коэффициентін табыңыз."

        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(student)
        }

    return [
        {
            "error_type": "forgot_free_term_power",
            "error_ru": "Ученик не умножил биномиальный коэффициент на степень свободного члена бинома.",
            "make": make_variant1
        },
        {
            "error_type": "lost_minus_sign",
            "error_ru": "Ученик потерял знак минус у второго члена бинома при вычислении коэффициента.",
            "make": make_variant2
        }
    ]
