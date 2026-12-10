# Тема: собственные значения матрицы 2x2. Генератор написан deepseek-v4-pro по названию темы.
import math
import random


def _fmt(x):
    if abs(x) < 0.005:
        x = 0.0
    return f"{x:.2f}".replace(".", ",")


def _eigen_from_tr_det(tr, det):
    disc = tr * tr - 4 * det
    if disc < 0:
        return None
    s = math.sqrt(disc)
    e1 = (tr - s) / 2
    e2 = (tr + s) / 2
    return sorted((e1, e2))


def _make_variant1(rng):
    while True:
        a = rng.randint(-8, 8)
        d = rng.randint(-8, 8)
        b = rng.randint(1, 4)
        c = rng.randint(1, 4)

        if (a - d) ** 2 < 4 * b * c:
            continue

        tr = a + d
        det_correct = a * d - b * c
        det_wrong = a * d + b * c

        ev_correct = _eigen_from_tr_det(tr, det_correct)
        ev_wrong = _eigen_from_tr_det(tr, det_wrong)

        if ev_correct is None or ev_wrong is None:
            continue

        correct_answer = f"{_fmt(ev_correct[0])}; {_fmt(ev_correct[1])}"
        student_answer = f"{_fmt(ev_wrong[0])}; {_fmt(ev_wrong[1])}"

        if correct_answer != student_answer:
            break

    task_ru = (
        f"Найдите собственные значения матрицы A = [[{a}, {b}], [{c}, {d}]]. "
        "Запишите меньший и больший корни через точку с запятой, округлив каждый до сотых."
    )
    task_kk = (
        f"A = [[{a}, {b}], [{c}, {d}]] матрицасының меншікті мәндерін табыңыз. "
        "Кіші және үлкен түбірлерді нүктелі үтірмен жазып, әрқайсысын жүздікке дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }


def _make_variant2(rng):
    while True:
        a = rng.randint(-8, 8)
        d = rng.randint(-8, 8)
        b = rng.randint(2, 5)

        tr = a + d
        diff2 = (a - d) ** 2

        disc_correct = diff2 + 4 * b * b
        disc_wrong = diff2 + 4 * b

        s_correct = math.sqrt(disc_correct)
        s_wrong = math.sqrt(disc_wrong)

        ev_correct = sorted(((tr - s_correct) / 2, (tr + s_correct) / 2))
        ev_wrong = sorted(((tr - s_wrong) / 2, (tr + s_wrong) / 2))

        correct_answer = f"{_fmt(ev_correct[0])}; {_fmt(ev_correct[1])}"
        student_answer = f"{_fmt(ev_wrong[0])}; {_fmt(ev_wrong[1])}"

        if correct_answer != student_answer:
            break

    task_ru = (
        f"Найдите собственные значения симметричной матрицы A = [[{a}, {b}], [{b}, {d}]]. "
        "Запишите меньший и больший корни через точку с запятой, округлив каждый до сотых."
    )
    task_kk = (
        f"Симметриялы A = [[{a}, {b}], [{b}, {d}]] матрицасының меншікті мәндерін табыңыз. "
        "Кіші және үлкен түбірлерді нүктелі үтірмен жазып, әрқайсысын жүздікке дейін дөңгелектеңіз."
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
            "error_type": "determinant_sign_bc",
            "error_ru": "Ученик перепутал знак в определителе и посчитал ad+bc вместо ad-bc.",
            "make": _make_variant1,
        },
        {
            "error_type": "forgot_square_offdiag",
            "error_ru": "Ученик забыл возвести внедиагональный элемент в квадрат в дискриминанте.",
            "make": _make_variant2,
        },
    ]
