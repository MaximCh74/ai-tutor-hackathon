# Тема: Отношение скоростей эффузии газов (закон Грэма). Генератор написан deepseek-v4-pro по названию темы.
import math
import random
from decimal import Decimal, ROUND_HALF_UP

# Список газов: (русское название, казахское название, молярная масса)
GASES_RU_KK = [
    ("водород", "сутегі", 2),
    ("гелий", "гелий", 4),
    ("метан", "метан", 16),
    ("аммиак", "аммиак", 17),
    ("неон", "неон", 20),
    ("азот", "азот", 28),
    ("кислород", "оттегі", 32),
    ("аргон", "аргон", 40),
    ("углекислый газ", "көмірқышқыл газы", 44),
    ("хлор", "хлор", 71),
]

def round2_str(x: float) -> str:
    """Округляет float до сотых по правилам математики и возвращает строку с запятой."""
    s = f"{x:.10f}"
    d = Decimal(s)
    rounded = d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return str(rounded).replace('.', ',')

def make_variant1(rng: random.Random) -> dict:
    """Вариант 1: отношение скоростей эффузии двух газов."""
    while True:
        i, j = rng.sample(range(len(GASES_RU_KK)), 2)
        gas1_ru, gas1_kk, M1 = GASES_RU_KK[i]
        gas2_ru, gas2_kk, M2 = GASES_RU_KK[j]
        # Правильная формула: v1/v2 = sqrt(M2/M1)
        correct_val = math.sqrt(M2 / M1)
        # Ошибочная формула: v1/v2 = sqrt(M1/M2)
        student_val = math.sqrt(M1 / M2)
        correct_str = round2_str(correct_val)
        student_str = round2_str(student_val)
        if correct_str != student_str:
            break
    task_ru = f"Найдите отношение скорости эффузии {gas1_ru} к скорости эффузии {gas2_ru}. Ответ округлите до сотых."
    task_kk = f"{gas1_kk} эффузия жылдамдығының {gas2_kk} эффузия жылдамдығына қатынасын табыңыз. Жауапты жүздікке дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }

def make_variant2(rng: random.Random) -> dict:
    """Вариант 2: отношение молярных масс по временам эффузии."""
    while True:
        t1 = rng.randint(20, 100)
        t2 = rng.randint(20, 100)
        if t1 == t2:
            continue
        ratio = t1 / t2
        squared = ratio ** 2
        correct_str = round2_str(squared)
        student_str = round2_str(ratio)
        if correct_str != student_str:
            break
    task_ru = f"Одинаковые объёмы двух газов эффундируют через одинаковые отверстия. Время эффузии первого газа — {t1} с, второго — {t2} с. Найдите отношение молярной массы первого газа к молярной массе второго. Ответ округлите до сотых."
    task_kk = f"Екі газдың бірдей көлемдері бірдей тесіктер арқылы эффузияланады. Бірінші газдың эффузия уақыты — {t1} с, екінші газдың — {t2} с. Бірінші газдың молярлық массасының екінші газдың молярлық массасына қатынасын табыңыз. Жауапты жүздікке дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }

def variants() -> list[dict]:
    return [
        {
            "error_type": "wrong_ratio_direction",
            "error_ru": "Ученик перепутал направление отношения и использовал формулу v1/v2 = √(M1/M2) вместо v1/v2 = √(M2/M1).",
            "make": make_variant1,
        },
        {
            "error_type": "missing_square_for_time_ratio",
            "error_ru": "Ученик не возвёл отношение времён в квадрат и посчитал отношение молярных масс равным отношению времён.",
            "make": make_variant2,
        },
    ]
