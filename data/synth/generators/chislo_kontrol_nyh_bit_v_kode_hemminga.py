# Тема: Число контрольных бит в коде Хэмминга. Генератор написан deepseek-v4-pro по названию темы.
def _min_k_correct(m: int) -> int:
    k = 1
    while (1 << k) < m + k + 1:
        k += 1
    return k


def _min_k_naive(m: int) -> int:
    k = 0
    while (1 << k) < m:
        k += 1
    return k


def _make_variant1(rng):
    K = rng.randint(4, 10)
    m = rng.randint((1 << (K - 1)) - K + 1, (1 << (K - 1)))
    correct = _min_k_correct(m)
    student = _min_k_naive(m)
    while correct == student:
        K = rng.randint(4, 10)
        m = rng.randint((1 << (K - 1)) - K + 1, (1 << (K - 1)))
        correct = _min_k_correct(m)
        student = _min_k_naive(m)
    task_ru = (
        f"Для передачи m информационных бит кодом Хэмминга, исправляющим одиночную ошибку, "
        f"подберите минимальное число контрольных бит k. Дано: m = {m}. Ответ — целое число."
    )
    task_kk = (
        f"Жалғыз қатені түзететін Хэмминг кодымен m ақпараттық бит беру үшін "
        f"ең аз бақылау биттерінің санын k таңдаңыз. Берілгені: m = {m}. Жауап — бүтін сан."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student),
    }


def _make_variant2(rng):
    k = rng.randint(4, 43)
    correct = 2**k - k - 1
    student = 2**k - 1
    task_ru = (
        f"Код Хэмминга, исправляющий одиночную ошибку, содержит k контрольных бит. "
        f"Каково максимальное количество информационных бит m? Дано: k = {k}. Ответ — целое число."
    )
    task_kk = (
        f"Жалғыз қатені түзететін Хэмминг кодында k бақылау биті бар. "
        f"Ақпараттық биттердің ең көп саны m қандай? Берілгені: k = {k}. Жауап — бүтін сан."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student),
    }


def variants():
    return [
        {
            "error_type": "forgetting_check_bits_in_inequality",
            "error_ru": "Ученик забыл добавить контрольные биты к информационным при проверке достаточности k.",
            "make": _make_variant1,
        },
        {
            "error_type": "not_subtracting_check_bits_from_total",
            "error_ru": "Ученик не вычел контрольные биты из максимальной длины кодового слова.",
            "make": _make_variant2,
        },
    ]
