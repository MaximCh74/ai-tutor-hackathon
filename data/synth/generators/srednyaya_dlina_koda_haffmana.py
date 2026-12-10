# Тема: Средняя длина кода Хаффмана. Генератор написан deepseek-v4-pro по названию темы.
import math

def _huffman_lengths(weights):
    n = len(weights)
    depths = [0] * n
    groups = [(weights[i], [i]) for i in range(n)]
    while len(groups) > 1:
        groups.sort(key=lambda x: x[0])
        w1, indices1 = groups.pop(0)
        w2, indices2 = groups.pop(0)
        for idx in indices1 + indices2:
            depths[idx] += 1
        groups.append((w1 + w2, indices1 + indices2))
    return depths

def _fmt(x):
    return f"{x:.2f}".replace('.', ',')

def _make_unweighted_average(rng):
    while True:
        n = rng.randint(5, 7)
        freqs = [rng.randint(1, 9) for _ in range(n)]
        depths = _huffman_lengths(freqs)
        total = sum(freqs)
        correct = sum(f * d for f, d in zip(freqs, depths)) / total
        wrong = sum(depths) / len(depths)
        if f"{correct:.2f}" != f"{wrong:.2f}":
            letters = "abcdefgh"[:n]
            freq_str = ", ".join(f"{ch}={f}" for ch, f in zip(letters, freqs))
            task_ru = (
                f"Для кодирования сообщения используется код Хаффмана. "
                f"Частоты букв (количество вхождений) в сообщении: {freq_str}. "
                f"Найдите среднюю длину кодового слова (в битах на символ). "
                f"Ответ округлите до двух знаков после запятой, в качестве десятичного разделителя используйте запятую."
            )
            task_kk = (
                f"Хабарламаны кодтау үшін Хаффман коды қолданылады. "
                f"Әріптердің хабарламадағы жиіліктері (кездесу саны): {freq_str}. "
                f"Кодтық сөздің орташа ұзындығын (символға шаққанда битпен) табыңыз. "
                f"Жауапты екі ондық таңбаға дейін дөңгелектеп, ондық бөлшекті үтірмен жазыңыз."
            )
            return {
                "task_ru": task_ru,
                "task_kk": task_kk,
                "correct_answer": _fmt(correct),
                "student_answer": _fmt(wrong),
            }

def _make_entropy_mistake(rng):
    while True:
        n = rng.randint(4, 6)
        cuts = sorted(rng.sample(range(1, 100), n - 1))
        parts = []
        prev = 0
        for c in cuts:
            parts.append(c - prev)
            prev = c
        parts.append(100 - prev)
        rng.shuffle(parts)
        depths = _huffman_lengths(parts)
        correct = sum(p * d for p, d in zip(parts, depths)) / 100.0
        entropy = -sum((p / 100.0) * math.log2(p / 100.0) for p in parts)
        if f"{correct:.2f}" != f"{entropy:.2f}":
            letters = "abcdefgh"[:n]
            prob_str = ", ".join(f"{ch}={p}%" for ch, p in zip(letters, parts))
            task_ru = (
                f"Алфавит содержит {n} символов. "
                f"Вероятности появления символов: {prob_str}. "
                f"Постройте код Хаффмана и найдите среднюю длину кодового слова (в битах на символ). "
                f"Ответ округлите до двух знаков после запятой, в качестве десятичного разделителя используйте запятую."
            )
            task_kk = (
                f"Әліпби {n} таңбадан тұрады. "
                f"Әр таңбаның пайда болу ықтималдығы: {prob_str}. "
                f"Хаффман кодын құрып, кодтық сөздің орташа ұзындығын (символға шаққанда битпен) табыңыз. "
                f"Жауапты екі ондық таңбаға дейін дөңгелектеп, ондық бөлшекті үтірмен жазыңыз."
            )
            return {
                "task_ru": task_ru,
                "task_kk": task_kk,
                "correct_answer": _fmt(correct),
                "student_answer": _fmt(entropy),
            }

def variants():
    return [
        {
            "error_type": "unweighted_average",
            "error_ru": "Ученик нашёл простое среднее арифметическое длин кодовых слов, не взвесив их по частотам символов.",
            "make": _make_unweighted_average,
        },
        {
            "error_type": "entropy_instead_of_average",
            "error_ru": "Ученик вычислил энтропию Шеннона вместо фактической средней длины кода Хаффмана.",
            "make": _make_entropy_mistake,
        },
    ]
