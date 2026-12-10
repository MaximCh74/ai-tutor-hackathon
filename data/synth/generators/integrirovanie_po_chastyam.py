# Тема: интегрирование по частям. Генератор написан deepseek-v4-pro по названию темы.
import random


def format_fraction(num, den):
    """Возвращает строку num/den, упрощая до целого, если возможно."""
    if den == 1 or num % den == 0:
        return str(num // den)
    return f"{num}/{den}"


def make1(rng):
    """∫ k·b²·x·e^{b·x} dx = k·b·x·e^{b·x} - k·e^{b·x} + C."""
    b = rng.randint(1, 8)
    k = rng.randint(1, 6)
    a = k * b * b

    task_ru = (
        f"Вычислите неопределённый интеграл: ∫ {a}·x·e^{{{b}·x}} dx. "
        "Ответ запишите без пробелов, с константой C, используя · для умножения и ^ для степени."
    )
    task_kk = (
        f"Анықталмаған интегралды есептеңіз: ∫ {a}·x·e^{{{b}·x}} dx. "
        "Жауапты бос орынсыз, C тұрақтысымен, көбейту үшін ·, дәреже үшін ^ таңбасын қолданып жазыңыз."
    )

    correct_answer = f"{k * b}·x·e^{{{b}·x}}-{k}·e^{{{b}·x}}+C"
    student_answer = f"{k * b}·x·e^{{{b}·x}}+C"

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }


def make2(rng):
    """∫ a·x²·e^{b·x} dx = a/b·x²·e^{b·x} - 2a/b²·x·e^{b·x} + 2a/b³·e^{b·x} + C."""
    a = rng.randint(1, 8)
    b = rng.randint(1, 8)

    task_ru = (
        f"Вычислите неопределённый интеграл: ∫ {a}·x^2·e^{{{b}·x}} dx. "
        "Ответ запишите без пробелов, с константой C, используя · для умножения и ^ для степени."
    )
    task_kk = (
        f"Анықталмаған интегралды есептеңіз: ∫ {a}·x^2·e^{{{b}·x}} dx. "
        "Жауапты бос орынсыз, C тұрақтысымен, көбейту үшін ·, дәреже үшін ^ таңбасын қолданып жазыңыз."
    )

    first = format_fraction(a, b)
    second = format_fraction(2 * a, b * b)
    third = format_fraction(2 * a, b * b * b)

    correct_answer = f"{first}·x^2·e^{{{b}·x}}-{second}·x·e^{{{b}·x}}+{third}·e^{{{b}·x}}+C"
    student_answer = f"{first}·x^2·e^{{{b}·x}}+C"

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }


def make3(rng):
    """∫ a·arctg(b·x) dx = a·x·arctg(b·x) - a/(2b)·ln(1+(b·x)²) + C."""
    a = rng.randint(1, 8)
    b = rng.randint(1, 8)

    task_ru = (
        f"Вычислите неопределённый интеграл: ∫ {a}·arctg({b}·x) dx. "
        "Ответ запишите без пробелов, с константой C, используя · для умножения и ^ для степени."
    )
    task_kk = (
        f"Анықталмаған интегралды есептеңіз: ∫ {a}·arctg({b}·x) dx. "
        "Жауапты бос орынсыз, C тұрақтысымен, көбейту үшін ·, дәреже үшін ^ таңбасын қолданып жазыңыз."
    )

    second = format_fraction(a, 2 * b)

    correct_answer = f"{a}·x·arctg({b}·x)-{second}·ln(1+({b}·x)^2)+C"
    student_answer = f"{a}·x·arctg({b}·x)+C"

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }


def variants():
    """Возвращает список из трёх вариантов задач по теме «интегрирование по частям»."""
    return [
        {
            "error_type": "forgot_second_term",
            "error_ru": "Ученик забыл вычесть интеграл от v du в формуле интегрирования по частям и записал только произведение u v.",
            "make": make1,
        },
        {
            "error_type": "stopped_after_first_step",
            "error_ru": "Ученик выполнил только первый шаг интегрирования по частям и не довёл вычисление до конца.",
            "make": make2,
        },
        {
            "error_type": "omitted_log_term",
            "error_ru": "Ученик пропустил логарифмическое слагаемое, возникающее при интегрировании арктангенса.",
            "make": make3,
        },
    ]
