# Тема: сумма телескопического числового ряда. Генератор написан deepseek-v4-pro по названию темы.
import random
import math

def variants():
    def make_variant1(rng):
        N = rng.randint(5, 60)
        correct_value = N / (N + 1)
        correct_answer = f"{correct_value:.2f}".replace('.', ',')
        student_value = 1.0
        student_answer = f"{student_value:.2f}".replace('.', ',')
        task_ru = f"Найдите сумму ряда: 1/(1·2) + 1/(2·3) + ... + 1/({N}·{N+1}). Ответ округлите до двух знаков после запятой."
        task_kk = f"Қатардың қосындысын табыңыз: 1/(1·2) + 1/(2·3) + ... + 1/({N}·{N+1}). Жауапты үтірден кейін екі таңбаға дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_answer,
            "student_answer": student_answer,
        }

    def make_variant2(rng):
        N = rng.randint(5, 60)
        correct_value = math.sqrt(N + 1) - 1.0
        student_value = math.sqrt(N + 1)
        correct_answer = f"{correct_value:.2f}".replace('.', ',')
        student_answer = f"{student_value:.2f}".replace('.', ',')
        task_ru = f"Найдите сумму: 1/(√1+√2) + 1/(√2+√3) + ... + 1/(√{N}+√{N+1}). Ответ округлите до двух знаков после запятой."
        task_kk = f"Қосындыны табыңыз: 1/(√1+√2) + 1/(√2+√3) + ... + 1/(√{N}+√{N+1}). Жауапты үтірден кейін екі таңбаға дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_answer,
            "student_answer": student_answer,
        }

    return [
        {
            "error_type": "limit_instead_of_partial_sum",
            "error_ru": "Ученик вычислил предел бесконечного ряда, а не частичную сумму конечного ряда.",
            "make": make_variant1,
        },
        {
            "error_type": "forgot_first_term",
            "error_ru": "Ученик забыл вычесть первый член ряда после упрощения и сокращения.",
            "make": make_variant2,
        },
    ]
