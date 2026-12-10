# Тема: Число инверсий в массиве. Генератор написан deepseek-v4-pro по названию темы.
def _make_variant1(rng):
    while True:
        n = rng.randint(5, 8)
        a = rng.sample(range(-10, 11), n)
        inv = 0
        noninv = 0
        for i in range(n):
            for j in range(i + 1, n):
                if a[i] > a[j]:
                    inv += 1
                elif a[i] < a[j]:
                    noninv += 1
        if inv != noninv:
            break
    arr_str = "[" + ", ".join(map(str, a)) + "]"
    task_ru = (
        f"Дан массив a = {arr_str}. Все элементы массива различны. "
        f"Найдите количество пар индексов (i, j), таких что i < j и a[i] > a[j]. "
        f"Ответ дайте целым числом."
    )
    task_kk = (
        f"a = {arr_str} массиві берілген. Массивтің барлық элементтері әртүрлі. "
        f"i < j және a[i] > a[j] болатын (i, j) индекстер жұптарының санын табыңыз. "
        f"Жауабын бүтін сан ретінде беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(inv),
        "student_answer": str(noninv),
    }

def _make_variant2(rng):
    while True:
        n = rng.randint(6, 11)
        perm = list(range(1, n + 1))
        rng.shuffle(perm)
        inv = 0
        adj = 0
        for i in range(n):
            for j in range(i + 1, n):
                if perm[i] > perm[j]:
                    inv += 1
        for i in range(n - 1):
            if perm[i] > perm[i + 1]:
                adj += 1
        if inv != adj:
            break
    arr_str = "[" + ", ".join(map(str, perm)) + "]"
    task_ru = (
        f"Дана перестановка p = {arr_str} чисел от 1 до {n}. "
        f"Найдите количество инверсий в этой перестановке, то есть пар индексов (i, j), "
        f"для которых i < j и p[i] > p[j]. Ответ дайте целым числом."
    )
    task_kk = (
        f"1-ден {n}-ге дейінгі сандардан тұратын p = {arr_str} алмастыруы берілген. "
        f"Осы алмастырудағы инверсиялар санын табыңыз, яғни i < j және p[i] > p[j] "
        f"болатын (i, j) индекстер жұптарының санын табыңыз. "
        f"Жауабын бүтін сан ретінде беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(inv),
        "student_answer": str(adj),
    }

def variants():
    return [
        {
            "error_type": "counted_non_inversions",
            "error_ru": "Ученик подсчитал количество пар, стоящих в правильном порядке, а не инверсий.",
            "make": _make_variant1,
        },
        {
            "error_type": "counted_adjacent_only",
            "error_ru": "Ученик учёл только соседние инверсии, а не все пары элементов.",
            "make": _make_variant2,
        },
    ]
