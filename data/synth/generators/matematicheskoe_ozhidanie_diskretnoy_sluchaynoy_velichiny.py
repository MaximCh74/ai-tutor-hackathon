# Тема: математическое ожидание дискретной случайной величины. Генератор написан deepseek-v4-pro по названию темы.
import random
from fractions import Fraction

def _format_decimal(value, digits):
    return f"{float(value):.{digits}f}".replace('.', ',')

def _make_variant1(rng):
    while True:
        n = rng.randint(2, 4)
        weights = rng.sample(range(1, 7), n)
        values = rng.sample(range(1, 11), n)
        total_weight = sum(weights)
        probabilities = [Fraction(w, total_weight) for w in weights]
        correct = sum(values[i] * probabilities[i] for i in range(n))
        student = sum(values) / n
        correct_str = _format_decimal(correct, 1)
        student_str = _format_decimal(student, 1)
        if correct_str != student_str:
            break
    x_str = "; ".join(str(v) for v in values)
    p_str = "; ".join(f"{w}/{total_weight}" for w in weights)
    task_ru = f"Случайная величина X задана рядом распределения: X: {x_str}; P: {p_str}. Найдите математическое ожидание M(X). Ответ округлите до десятых."
    task_kk = f"Кездейсоқ X шамасының үлестіру қатары берілген: X: {x_str}; P: {p_str}. X шамасының математикалық күтімін табыңыз. Жауапты ондық үлеске дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }

def _make_variant2(rng):
    while True:
        k1 = rng.randint(5, 20)
        k2 = rng.randint(5, 20)
        p1 = Fraction(1, k1)
        p2 = Fraction(1, k2)
        if p1 + p2 >= 1:
            continue
        A = rng.randint(100, 1000) // 10 * 10
        B = rng.randint(100, 1000) // 10 * 10
        while B == A:
            B = rng.randint(100, 1000) // 10 * 10
        C = rng.randint(50, 300) // 10 * 10
        correct = p1 * A + p2 * B - C
        student = p1 * A + p2 * B
        correct_str = _format_decimal(correct, 2)
        student_str = _format_decimal(student, 2)
        if correct_str != student_str:
            break
    task_ru = f"Лотерейный билет стоит {C} тенге. Вероятность выиграть {A} тенге равна 1/{k1}, вероятность выиграть {B} тенге равна 1/{k2}, в остальных случаях выигрыш отсутствует. Найдите математическое ожидание чистого выигрыша (прибыли) покупателя билета. Ответ округлите до сотых."
    task_kk = f"Лотерея билеті {C} теңге тұрады. {A} теңге ұтып алу ықтималдығы 1/{k1}, {B} теңге ұтып алу ықтималдығы 1/{k2}, қалған жағдайларда ұтыс жоқ. Билет сатып алушы үшін таза ұтыстың (пайданың) математикалық күтімін табыңыз. Жауапты жүздік үлеске дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }

def variants():
    return [
        {
            "error_type": "mean_instead_of_expected_value",
            "error_ru": "Ученик нашёл среднее арифметическое значений, не учитывая вероятности.",
            "make": _make_variant1
        },
        {
            "error_type": "forgot_to_subtract_price",
            "error_ru": "Ученик вычислил математическое ожидание выигрыша, но не вычел стоимость билета.",
            "make": _make_variant2
        }
    ]
