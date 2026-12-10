# Тема: Парциальное давление газа в смеси (закон Дальтона). Генератор написан deepseek-v4-pro по названию темы.
import random

GASES = (
    ("водород", "сутегі", 2),
    ("гелий", "гелий", 4),
    ("метан", "метан", 16),
    ("азот", "азот", 28),
    ("кислород", "оттегі", 32),
    ("углекислый газ", "көмірқышқыл газы", 44),
)

def make_type1(rng):
    idx1 = rng.randrange(len(GASES))
    idx2 = rng.randrange(len(GASES))
    while idx2 == idx1:
        idx2 = rng.randrange(len(GASES))
    gas1_rus, gas1_kz, _ = GASES[idx1]
    gas2_rus, gas2_kz, _ = GASES[idx2]
    p = rng.randint(10, 90)
    P_total = rng.randint(80, 120)
    correct_val = P_total * p / 100.0
    wrong_val = P_total * p
    correct_answer = f"{correct_val:.1f}".replace(".", ",")
    student_answer = f"{wrong_val:.1f}".replace(".", ",")
    task_ru = (
        f"Общее давление газовой смеси, состоящей из {gas1_rus} и {gas2_rus}, "
        f"равно {P_total} кПа. Объёмная доля {gas1_rus} составляет {p}%. "
        f"Найдите парциальное давление {gas1_rus}. Ответ дайте в кПа, округлив до десятых."
    )
    task_kk = (
        f"Құрамында {gas1_kz} және {gas2_kz} бар газ қоспасының жалпы қысымы {P_total} кПа. "
        f"{gas1_kz} газының көлемдік үлесі {p}%. "
        f"{gas1_kz} газының парциалды қысымын табыңыз. "
        f"Жауапты кПа-мен, ондық таңбаға дейін дөңгелектеп жазыңыз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }

def make_type2(rng):
    while True:
        idx1 = rng.randrange(len(GASES))
        idx2 = rng.randrange(len(GASES))
        while idx2 == idx1:
            idx2 = rng.randrange(len(GASES))
        gas1_rus, gas1_kz, M1 = GASES[idx1]
        gas2_rus, gas2_kz, M2 = GASES[idx2]
        if M1 == M2:
            continue
        m1 = rng.randint(1, 20)
        m2 = rng.randint(1, 20)
        P_total = rng.randint(80, 120)
        if m1 * M2 == m2 * M1:
            continue
        n1 = m1 / M1
        n2 = m2 / M2
        total_mol = n1 + n2
        correct_val = (n1 / total_mol) * P_total
        wrong_val = (m1 / (m1 + m2)) * P_total
        correct_answer = f"{correct_val:.1f}".replace(".", ",")
        student_answer = f"{wrong_val:.1f}".replace(".", ",")
        if correct_answer == student_answer:
            continue
        break
    task_ru = (
        f"Газовая смесь состоит из {gas1_rus} массой {m1} г и {gas2_rus} массой {m2} г. "
        f"Общее давление смеси равно {P_total} кПа. "
        f"Найдите парциальное давление {gas1_rus}. Ответ дайте в кПа, округлив до десятых."
    )
    task_kk = (
        f"Газ қоспасы массасы {m1} г {gas1_kz} және массасы {m2} г {gas2_kz}-дан тұрады. "
        f"Қоспаның жалпы қысымы {P_total} кПа. "
        f"{gas1_kz} газының парциалды қысымын табыңыз. "
        f"Жауапты кПа-мен, ондық таңбаға дейін дөңгелектеп жазыңыз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }

def variants():
    return [
        {
            "error_type": "percent_not_converted_to_fraction",
            "error_ru": "Ученик не перевёл объёмный процент газа в мольную долю и умножил общее давление на числовое значение процента, а не на процент, делённый на 100.",
            "make": make_type1,
        },
        {
            "error_type": "mass_fraction_instead_of_mole_fraction",
            "error_ru": "Ученик использовал массовую долю газа вместо мольной доли и умножил общее давление на отношение масс, не пересчитав массы в количества вещества.",
            "make": make_type2,
        },
    ]
