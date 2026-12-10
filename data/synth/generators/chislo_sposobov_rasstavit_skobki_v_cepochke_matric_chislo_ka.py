# Тема: Число способов расставить скобки в цепочке матриц (число Каталана). Генератор написан deepseek-v4-pro по названию темы.
import random
from math import comb

def _catalan(k: int) -> int:
    return comb(2 * k, k) // (k + 1)

def _make_matrix(rng):
    n = rng.randint(2, 41)
    correct = _catalan(n - 1)
    student = _catalan(n)
    task_ru = f"Дана цепочка из {n} матриц. Сколько существует способов полностью расставить скобки в произведении этих матриц? Ответ — целое число, округление не требуется."
    task_kk = f"{n} матрицадан тұратын тізбек берілген. Осы матрицалардың көбейтіндісіне жақшаларды толық қоюдың неше тәсілі бар? Жауап — бүтін сан, дөңгелектеу қажет емес."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student)
    }

def _make_triangulation(rng):
    n = rng.randint(3, 42)
    correct = _catalan(n - 2)
    student = _catalan(n - 1)
    task_ru = f"Дан выпуклый {n}-угольник. Сколько существует способов разбить его на треугольники непересекающимися диагоналями? Ответ — целое число, округление не требуется."
    task_kk = f"Дөңес {n}-бұрыш берілген. Оны қиылыспайтын диагональдармен үшбұрыштарға бөлудің неше тәсілі бар? Жауап — бүтін сан, дөңгелектеу қажет емес."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student)
    }

def variants():
    return [
        {
            "error_type": "catalan_matrix_index_off_by_one",
            "error_ru": "Ученик использовал число Каталана для цепочки на одну матрицу длиннее, взяв следующий индекс.",
            "make": _make_matrix
        },
        {
            "error_type": "catalan_triangulation_index_off_by_one",
            "error_ru": "Ученик использовал число Каталана для многоугольника на одну вершину больше, взяв следующий индекс.",
            "make": _make_triangulation
        }
    ]
