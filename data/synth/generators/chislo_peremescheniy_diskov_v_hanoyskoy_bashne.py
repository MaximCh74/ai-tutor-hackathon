# Тема: Число перемещений дисков в Ханойской башне. Генератор написан deepseek-v4-pro по названию темы.
import random
from decimal import Decimal, ROUND_HALF_UP

def variants():
    def make1(rng):
        n = rng.randint(1, 40)
        correct = 2**n - 1
        student = 2**n
        task_ru = f"В классической задаче о Ханойской башне с тремя стержнями минимальное число перемещений для n дисков равно 2^n − 1. Дано: n = {n}. Найдите минимальное количество перемещений. Ответ укажите целым числом."
        task_kk = f"Үш өзегі бар классикалық Ханой мұнарасы есебінде n диск үшін минималды жылжыту саны 2^n − 1 формуласымен есептеледі. Берілгені: n = {n}. Минималды жылжыту санын табыңыз. Жауапты бүтін санмен көрсетіңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(student)
        }

    def make2(rng):
        while True:
            n1 = rng.randint(1, 15)
            k = rng.randint(2, 8)
            n2 = n1 + k
            numerator = Decimal(2**n2 - 1)
            denominator = Decimal(2**n1 - 1)
            exact = numerator / denominator
            correct = exact.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            student = Decimal(2**k).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            if correct != student:
                break
        correct_str = str(correct).replace('.', ',')
        student_str = str(student).replace('.', ',')
        task_ru = f"Число дисков в Ханойской башне увеличили с n₁ = {n1} до n₂ = {n2}. Во сколько раз увеличилось минимальное число перемещений? Ответ округлите до сотых."
        task_kk = f"Ханой мұнарасындағы дисктер саны n₁ = {n1}-ден n₂ = {n2}-ге дейін арттырылды. Минималды жылжыту саны неше есе өсті? Жауапты жүздік үлеске дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_str,
            "student_answer": student_str
        }

    return [
        {
            "error_type": "forgot_subtract_one",
            "error_ru": "Ученик использовал формулу 2^n вместо 2^n − 1.",
            "make": make1
        },
        {
            "error_type": "incorrect_ratio",
            "error_ru": "Ученик сократил выражение, не учитывая вычитание единицы, и получил отношение степеней двойки.",
            "make": make2
        }
    ]
