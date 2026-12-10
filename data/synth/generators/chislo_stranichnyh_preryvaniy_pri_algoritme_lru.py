# Тема: Число страничных прерываний при алгоритме LRU. Генератор написан deepseek-v4-pro по названию темы.
import random

def _simulate_lru(refs, frames):
    memory = []
    faults = 0
    replacements = 0
    for page in refs:
        if page in memory:
            memory.remove(page)
            memory.append(page)
        else:
            faults += 1
            if len(memory) >= frames:
                replacements += 1
                memory.pop(0)
            memory.append(page)
    return faults, replacements

def _simulate_fifo(refs, frames):
    memory = []
    faults = 0
    for page in refs:
        if page in memory:
            continue
        else:
            faults += 1
            if len(memory) >= frames:
                memory.pop(0)
            memory.append(page)
    return faults

def _make_variant1(rng):
    while True:
        m = rng.randint(4, 6)
        length = rng.randint(10, 18)
        frames = rng.randint(2, 4)
        refs = [rng.randint(1, m) for _ in range(length)]
        lru, _ = _simulate_lru(refs, frames)
        fifo = _simulate_fifo(refs, frames)
        if lru != fifo:
            break
    refs_str = ", ".join(str(x) for x in refs)
    task_ru = (
        f"Для последовательности обращений к страницам: {refs_str}. "
        f"В памяти выделено {frames} кадра. Вычислите число страничных прерываний "
        "при использовании алгоритма LRU. Ответ дайте целым числом."
    )
    task_kk = (
        f"Беттерге жүгіну тізбегі: {refs_str}. Жадта {frames} кадр бөлінген. "
        "LRU алгоритмін қолданғандағы беттік үзілістер санын есептеңіз. "
        "Жауапты бүтін санмен беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(lru),
        "student_answer": str(fifo),
    }

def _make_variant2(rng):
    while True:
        m = rng.randint(4, 6)
        length = rng.randint(10, 18)
        frames = rng.randint(2, 4)
        refs = [rng.randint(1, m) for _ in range(length)]
        total, replacements = _simulate_lru(refs, frames)
        if replacements > 0:
            break
    refs_str = ", ".join(str(x) for x in refs)
    task_ru = (
        f"Для последовательности обращений к страницам: {refs_str}. "
        f"В памяти выделено {frames} кадра. Вычислите число страничных прерываний "
        "при использовании алгоритма LRU. Ответ дайте целым числом."
    )
    task_kk = (
        f"Беттерге жүгіну тізбегі: {refs_str}. Жадта {frames} кадр бөлінген. "
        "LRU алгоритмін қолданғандағы беттік үзілістер санын есептеңіз. "
        "Жауапты бүтін санмен беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(total),
        "student_answer": str(replacements),
    }

def variants():
    return [
        {
            "error_type": "lru_counted_as_fifo",
            "error_ru": "Ученик использовал правило FIFO (вытеснял страницу, загруженную раньше всех) вместо LRU (вытеснял страницу, к которой дольше всех не обращались).",
            "make": _make_variant1,
        },
        {
            "error_type": "only_replacements_counted",
            "error_ru": "Ученик посчитал только страничные замены после заполнения кадров и не учёл обязательные начальные прерывания.",
            "make": _make_variant2,
        },
    ]
