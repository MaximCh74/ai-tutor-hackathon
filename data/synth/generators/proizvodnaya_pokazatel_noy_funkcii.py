# Тема: производная показательной функции. Генератор написан deepseek-v4-pro по названию темы.
import random


def variants():
    def make1(rng):
        A = rng.randint(2, 9)
        k = rng.randint(2, 9)
        func_ru = "f(x) = " + str(A) + "e^{" + str(k) + "x}"
        task_ru = "Найдите производную функции " + func_ru + ". Ответ запишите выражением, например 6e^{5x}."
        func_kk = "f(x) = " + str(A) + "e^{" + str(k) + "x}"
        task_kk = func_kk + " функциясының туындысын табыңыз. Жауабын өрнек түрінде жазыңыз, мысалы 6e^{5x}."
        correct_answer = str(A * k) + "e^{" + str(k) + "x}"
        student_answer = str(A) + "e^{" + str(k) + "x}"
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_answer,
            "student_answer": student_answer,
        }

    def make2(rng):
        A = rng.randint(2, 9)
        a = rng.randint(2, 9)
        b = rng.randint(2, 9)
        c = A * b
        func_ru = "f(x) = " + str(A) + "·" + str(a) + "^{" + str(b) + "x}"
        task_ru = "Найдите производную функции " + func_ru + ". Ответ запишите выражением, например 2·3^{4x}·ln(3)."
        func_kk = "f(x) = " + str(A) + "·" + str(a) + "^{" + str(b) + "x}"
        task_kk = func_kk + " функциясының туындысын табыңыз. Жауабын өрнек түрінде жазыңыз, мысалы 2·3^{4x}·ln(3)."
        correct_answer = str(c) + "·" + str(a) + "^{" + str(b) + "x}·ln(" + str(a) + ")"
        student_answer = str(c) + "x·" + str(a) + "^{" + str(b) + "x-1}"
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_answer,
            "student_answer": student_answer,
        }

    return [
        {
            "error_type": "forgot_chain_factor",
            "error_ru": "Ученик забыл умножить производную на коэффициент при x в показателе степени.",
            "make": make1,
        },
        {
            "error_type": "power_rule_for_exponential",
            "error_ru": "Ученик применил правило дифференцирования степенной функции к показательной: умножил на показатель и уменьшил показатель на единицу, не домножив на логарифм основания.",
            "make": make2,
        },
    ]
