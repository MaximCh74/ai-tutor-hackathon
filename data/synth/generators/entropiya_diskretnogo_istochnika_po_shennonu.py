# Тема: Энтропия дискретного источника по Шеннону. Генератор написан deepseek-v4-pro по названию темы.
import math
import random


def _format(value, digits=2):
    return f"{value:.{digits}f}".replace(".", ",")


def _composition(rng, total, n):
    if n == 1:
        return [total]
    cuts = sorted(rng.sample(range(1, total), n - 1))
    prev = 0
    result = []
    for cut in cuts:
        result.append(cut - prev)
        prev = cut
    result.append(total - prev)
    return result


def _entropy_bits(probs):
    return -sum(p * math.log2(p) for p in probs)


def _entropy_nats(probs):
    return -sum(p * math.log(p) for p in probs)


def make_variant_1(rng):
    n = rng.randint(2, 5)
    total = rng.randint(n, 12)
    counts = _composition(rng, total, n)
    probs = [c / total for c in counts]
    prob_strs = [f"{c}/{total}" for c in counts]

    correct = _entropy_bits(probs)
    wrong = _entropy_nats(probs)

    task_ru = (
        f"Источник порождает символы с вероятностями {', '.join(prob_strs)}. "
        "Найдите энтропию дискретного источника по Шеннону в битах. "
        "Ответ округлите до сотых и запишите с десятичной запятой."
    )
    task_kk = (
        f"Дереккөз таңбаларды {', '.join(prob_strs)} ықтималдықтарымен шығарады. "
        "Шеннон бойынша дискретті дереккөздің энтропиясын битпен есептеңіз. "
        "Жауапты жүздікке дейін дөңгелектеп, ондық үтірмен жазыңыз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _format(correct),
        "student_answer": _format(wrong),
    }


def make_variant_2(rng):
    n = rng.randint(2, 5)
    total = 100
    counts = _composition(rng, total, n)
    percent_strs = [f"{c}%" for c in counts]

    correct_probs = [c / 100 for c in counts]
    correct = _entropy_bits(correct_probs)
    wrong = -sum(c * math.log2(c) for c in counts)

    task_ru = (
        f"Алфавит источника состоит из {n} символов с вероятностями {', '.join(percent_strs)}. "
        "Найдите энтропию источника по Шеннону в битах. "
        "Ответ округлите до сотых и запишите с десятичной запятой."
    )
    task_kk = (
        f"Дереккөз әліпбиі {n} таңбадан тұрады, ықтималдықтары: {', '.join(percent_strs)}. "
        "Шеннон бойынша энтропияны битпен есептеңіз. "
        "Жауапты жүздікке дейін дөңгелектеп, ондық үтірмен жазыңыз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _format(correct),
        "student_answer": _format(wrong),
    }


def variants() -> list[dict]:
    return [
        {
            "error_type": "natural_log_instead_of_log2",
            "error_ru": "Ученик вычислил энтропию, используя натуральный логарифм вместо логарифма по основанию 2.",
            "make": make_variant_1,
        },
        {
            "error_type": "percent_not_converted",
            "error_ru": "Ученик подставил проценты в формулу энтропии, не переведя их в доли единицы.",
            "make": make_variant_2,
        },
    ]
