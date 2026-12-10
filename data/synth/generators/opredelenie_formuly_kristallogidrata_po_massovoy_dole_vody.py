# Тема: Определение формулы кристаллогидрата по массовой доле воды. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

def round_half_up(x):
    if x >= 0:
        return int(math.floor(x + 0.5))
    else:
        return int(math.ceil(x - 0.5))

def correct_n_from_w(M, w_percent):
    w = w_percent / 100.0
    if w <= 0 or w >= 1:
        return None
    return w * M / (18.0 * (1.0 - w))

def wrong_n_denominator(M, w_percent):
    w = w_percent / 100.0
    return w * M / 18.0

def wrong_n_molar(M_wrong, w_percent):
    w = w_percent / 100.0
    if w <= 0 or w >= 1:
        return None
    return w * M_wrong / (18.0 * (1.0 - w))

SALTS_1 = [
    {"ru": "карбоната натрия", "kk": "натрий карбонаты", "M": 106.0},
    {"ru": "сульфата натрия", "kk": "натрий сульфаты", "M": 142.0},
    {"ru": "сульфата магния", "kk": "магний сульфаты", "M": 120.0},
    {"ru": "хлорида кальция", "kk": "кальций хлориді", "M": 111.0},
    {"ru": "карбоната калия", "kk": "калий карбонаты", "M": 138.0},
    {"ru": "сульфита натрия", "kk": "натрий сульфиті", "M": 126.0},
    {"ru": "тиосульфата натрия", "kk": "натрий тиосульфаты", "M": 158.0},
    {"ru": "сульфата алюминия", "kk": "алюминий сульфаты", "M": 342.0},
    {"ru": "фосфата натрия", "kk": "натрий фосфаты", "M": 164.0},
    {"ru": "нитрата кальция", "kk": "кальций нитраты", "M": 164.0},
    {"ru": "хлорида бария", "kk": "барий хлориді", "M": 208.0},
    {"ru": "сульфата цинка", "kk": "мырыш сульфаты", "M": 161.0},
]

SALT_PAIRS_2 = [
    [
        {"ru": "сульфата железа(II)", "kk": "темір(II) сульфаты", "M": 152.0},
        {"ru": "сульфата железа(III)", "kk": "темір(III) сульфаты", "M": 400.0},
    ],
    [
        {"ru": "хлорида хрома(II)", "kk": "хром(II) хлориді", "M": 123.0},
        {"ru": "хлорида хрома(III)", "kk": "хром(III) хлориді", "M": 158.5},
    ],
    [
        {"ru": "сульфата олова(II)", "kk": "қалайы(II) сульфаты", "M": 215.0},
        {"ru": "сульфата олова(IV)", "kk": "қалайы(IV) сульфаты", "M": 311.0},
    ],
    [
        {"ru": "сульфата меди(I)", "kk": "мыс(I) сульфаты", "M": 239.0},
        {"ru": "сульфата меди(II)", "kk": "мыс(II) сульфаты", "M": 160.0},
    ],
]

def make_variant1(rng):
    while True:
        salt = rng.choice(SALTS_1)
        n = rng.randint(1, 10)
        M = salt["M"]
        w_exact = 18.0 * n / (M + 18.0 * n) * 100.0
        w_percent = round(w_exact, 1)
        n_recovered_float = correct_n_from_w(M, w_percent)
        if n_recovered_float is None:
            continue
        n_recovered = round_half_up(n_recovered_float)
        if n_recovered != n:
            continue
        n_wrong_float = wrong_n_denominator(M, w_percent)
        n_wrong = round_half_up(n_wrong_float)
        if n_wrong == n or n_wrong <= 0:
            continue
        w_str = f"{w_percent:.1f}".replace('.', ',')
        task_ru = (f"Массовая доля воды в кристаллогидрате {salt['ru']} равна {w_str}%. "
                   f"Определите число молекул воды в формуле кристаллогидрата. "
                   f"Ответ округлите до целого.")
        task_kk = (f"{salt['kk']} кристаллогидратындағы судың массалық үлесі {w_str}%. "
                   f"Кристаллогидрат формуласындағы су молекулаларының санын анықтаңыз. "
                   f"Жауапты бүтін санға дейін дөңгелектеңіз.")
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(n),
            "student_answer": str(n_wrong),
        }

def make_variant2(rng):
    while True:
        pair = rng.choice(SALT_PAIRS_2)
        idx_correct = rng.randint(0, 1)
        idx_wrong = 1 - idx_correct
        salt_correct = pair[idx_correct]
        salt_wrong = pair[idx_wrong]
        M_correct = salt_correct["M"]
        M_wrong = salt_wrong["M"]
        n = rng.randint(1, 10)
        w_exact = 18.0 * n / (M_correct + 18.0 * n) * 100.0
        w_percent = round(w_exact, 1)
        n_recovered_float = correct_n_from_w(M_correct, w_percent)
        if n_recovered_float is None:
            continue
        n_recovered = round_half_up(n_recovered_float)
        if n_recovered != n:
            continue
        n_wrong_float = wrong_n_molar(M_wrong, w_percent)
        if n_wrong_float is None:
            continue
        n_wrong = round_half_up(n_wrong_float)
        if n_wrong == n or n_wrong <= 0:
            continue
        w_str = f"{w_percent:.1f}".replace('.', ',')
        task_ru = (f"Массовая доля воды в кристаллогидрате {salt_correct['ru']} равна {w_str}%. "
                   f"Определите число молекул воды в формуле кристаллогидрата. "
                   f"Ответ округлите до целого.")
        task_kk = (f"{salt_correct['kk']} кристаллогидратындағы судың массалық үлесі {w_str}%. "
                   f"Кристаллогидрат формуласындағы су молекулаларының санын анықтаңыз. "
                   f"Жауапты бүтін санға дейін дөңгелектеңіз.")
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(n),
            "student_answer": str(n_wrong),
        }

def variants():
    return [
        {
            "error_type": "denominator_salt_only",
            "error_ru": "Ученик при составлении выражения для массовой доли воды использовал массу безводной соли вместо массы кристаллогидрата в знаменателе.",
            "make": make_variant1,
        },
        {
            "error_type": "wrong_valence",
            "error_ru": "Ученик перепутал валентность металла и использовал неверную молярную массу безводной соли.",
            "make": make_variant2,
        },
    ]
