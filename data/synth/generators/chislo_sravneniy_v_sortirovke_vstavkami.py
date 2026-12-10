# Тема: Число сравнений в сортировке вставками. Генератор написан deepseek-v4-pro по названию темы.
import random

def count_comparisons_correct(arr):
    comps = 0
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            comps += 1
            j -= 1
        if j >= 0:
            comps += 1
    return comps

def count_comparisons_student_error(arr):
    comps = 0
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            comps += 1
            j -= 1
    return comps

def make_variant1(rng):
    n = rng.randint(5, 44)
    task_ru = f"Дан массив из {n} элементов, отсортированный в порядке убывания. Сколько сравнений элементов выполнит сортировка вставками? В ответе укажите только целое число."
    task_kk = f"{n} элементтен тұратын, кему ретімен сұрыпталған массив берілген. Кірістіру арқылы сұрыптау кезінде қанша элементтерді салыстыру орындалады? Жауапта тек бүтін санды көрсетіңіз."
    correct = str(n * (n - 1) // 2)
    student = str(n * n // 2)
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student
    }

def make_variant2(rng):
    while True:
        length = rng.randint(6, 10)
        arr = [rng.randint(1, 30) for _ in range(length)]
        correct = count_comparisons_correct(arr)
        student = count_comparisons_student_error(arr)
        if correct != student:
            break
    arr_str = ", ".join(map(str, arr))
    task_ru = f"Дан массив: {arr_str}. Сколько сравнений элементов выполнит сортировка вставками? В ответе укажите только целое число."
    task_kk = f"Берілген массив: {arr_str}. Кірістіру арқылы сұрыптау кезінде қанша элементтерді салыстыру орындалады? Жауапта тек бүтін санды көрсетіңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student)
    }

def variants() -> list[dict]:
    return [
        {
            "error_type": "wrong_formula_quadratic",
            "error_ru": "Ученик использовал приближённую формулу n²/2 вместо точной n(n−1)/2 для максимального числа сравнений.",
            "make": make_variant1
        },
        {
            "error_type": "missed_last_comparison",
            "error_ru": "Ученик не учёл сравнение, при котором элемент не сдвигается, а остаётся на месте (остановка из-за a[j] ≤ key).",
            "make": make_variant2
        }
    ]
