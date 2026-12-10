# Тема: Количество цветов в палитре при заданной глубине цвета. Генератор написан deepseek-v4-pro по названию темы.
import random

def _make_variant1(rng):
    while True:
        i = rng.randint(1, 44)
        if i not in (2, 4):
            break
    correct = str(2 ** i)
    student = str(i ** 2)
    task_ru = f"Глубина цвета равна {i} бит. Сколько цветов может содержать палитра? Ответ запишите в виде целого числа."
    task_kk = f"Түс тереңдігі {i} бит. Палитра қанша түсті қамтуы мүмкін? Жауапты бүтін сан түрінде жазыңыз."
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": correct, "student_answer": student}

def _make_variant2(rng):
    k = rng.randint(2, 41)
    lower = 2 ** (k - 1) + 1
    upper = 2 ** k - 1
    N = rng.randint(lower, upper)
    correct = str(k)
    student = str(k - 1)
    task_ru = f"Для кодирования {N} цветов в палитре необходимо минимальное целое количество бит. Найдите это количество бит. Ответ запишите в виде целого числа."
    task_kk = f"Палитрада {N} түсті кодтау үшін қажетті ең аз бүтін бит санын табыңыз. Жауапты бүтін сан түрінде жазыңыз."
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": correct, "student_answer": student}

def variants():
    return [
        {
            "error_type": "base_exponent_confusion",
            "error_ru": "Ученик перепутал основание и показатель степени: вместо 2^i вычислил i^2.",
            "make": _make_variant1
        },
        {
            "error_type": "floor_instead_of_ceil",
            "error_ru": "Ученик округлил логарифм вниз вместо округления вверх, получив недостаточное количество бит.",
            "make": _make_variant2
        }
    ]
