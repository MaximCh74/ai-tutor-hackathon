# Тема: Расстояние Хэмминга между двумя двоичными словами. Генератор написан deepseek-v4-pro по названию темы.
import math

def variants():
    # Вариант 1
    def make_variant1(rng):
        n = rng.choice([7, 9, 11, 13])
        a = ''.join(rng.choice('01') for _ in range(n))
        b = ''.join(rng.choice('01') for _ in range(n))
        dist = sum(1 for ca, cb in zip(a, b) if ca != cb)
        student = n - dist
        task_ru = f"Даны два двоичных слова A = {a} и B = {b}. Найдите расстояние Хэмминга между ними. Ответ — целое число."
        task_kk = f"Екі екілік сөз A = {a} және B = {b} берілген. Олардың арасындағы Хэмминг қашықтығын табыңыз. Жауап — бүтін сан."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(dist),
            "student_answer": str(student)
        }

    # Вариант 2
    def make_variant2(rng):
        n = rng.randint(8, 15)
        k = rng.randint(1, n - 1)
        s = ''.join(rng.choice('01') for _ in range(n))
        correct = math.comb(n, k)
        student = correct * (2 ** k)
        task_ru = f"Дано двоичное слово S = {s}. Сколько существует двоичных слов длины {n}, расстояние Хэмминга от которых до S равно {k}? Ответ — целое число."
        task_kk = f"S = {s} екілік сөзі берілген. Ұзындығы {n} болатын, S-тен Хэмминг қашықтығы {k}-ге тең болатын қанша екілік сөз бар? Жауап — бүтін сан."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(student)
        }

    return [
        {
            "error_type": "counting_matches_instead_of_mismatches",
            "error_ru": "Ученик подсчитал число совпадающих позиций вместо числа различий.",
            "make": make_variant1
        },
        {
            "error_type": "multiplying_combinations_by_2_power_k",
            "error_ru": "Ученик умножил число сочетаний на 2^k, считая, что в каждой изменяемой позиции можно выбрать любое из двух значений.",
            "make": make_variant2
        }
    ]
