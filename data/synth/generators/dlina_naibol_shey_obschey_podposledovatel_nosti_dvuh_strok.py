# Тема: Длина наибольшей общей подпоследовательности двух строк. Генератор написан deepseek-v4-pro по названию темы.
import random

_ALPHABET = "ABC"
_MIN_LEN = 4
_MAX_LEN = 8

def _random_string(rng, alphabet, min_len, max_len):
    length = rng.randint(min_len, max_len)
    return ''.join(rng.choice(alphabet) for _ in range(length))

def _lcs_length(s1, s2):
    n, m = len(s1), len(s2)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    return dp[n][m]

def _longest_common_substring(s1, s2):
    n, m = len(s1), len(s2)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    result = 0
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
                if dp[i][j] > result:
                    result = dp[i][j]
            else:
                dp[i][j] = 0
    return result

def _common_char_count(s1, s2):
    count1 = {}
    for ch in s1:
        count1[ch] = count1.get(ch, 0) + 1
    count2 = {}
    for ch in s2:
        count2[ch] = count2.get(ch, 0) + 1
    total = 0
    for ch in count1:
        if ch in count2:
            total += min(count1[ch], count2[ch])
    return total

def make_variant1(rng):
    while True:
        s1 = _random_string(rng, _ALPHABET, _MIN_LEN, _MAX_LEN)
        s2 = _random_string(rng, _ALPHABET, _MIN_LEN, _MAX_LEN)
        correct = _lcs_length(s1, s2)
        wrong = _longest_common_substring(s1, s2)
        if correct != wrong:
            break
    task_ru = f"Даны две строки: S1 = '{s1}', S2 = '{s2}'. Найдите длину наибольшей общей подпоследовательности (LCS) этих строк. Ответ запишите целым числом."
    task_kk = f"S1 = '{s1}' және S2 = '{s2}' екі жол берілген. Осы жолдардың ең ұзын ортақ ішкі реттілігінің (LCS) ұзындығын табыңыз. Жауапты бүтін сан ретінде жазыңыз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(wrong)
    }

def make_variant2(rng):
    while True:
        s1 = _random_string(rng, _ALPHABET, _MIN_LEN, _MAX_LEN)
        s2 = _random_string(rng, _ALPHABET, _MIN_LEN, _MAX_LEN)
        correct = _lcs_length(s1, s2)
        wrong = _common_char_count(s1, s2)
        if correct != wrong:
            break
    task_ru = f"Даны две строки: S1 = '{s1}', S2 = '{s2}'. Найдите длину наибольшей общей подпоследовательности (LCS) этих строк. Ответ запишите целым числом."
    task_kk = f"S1 = '{s1}' және S2 = '{s2}' екі жол берілген. Осы жолдардың ең ұзын ортақ ішкі реттілігінің (LCS) ұзындығын табыңыз. Жауапты бүтін сан ретінде жазыңыз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(wrong)
    }

def variants():
    return [
        {
            "error_type": "longest_common_substring",
            "error_ru": "Ученик вычислил длину наибольшей общей подстроки вместо длины наибольшей общей подпоследовательности.",
            "make": make_variant1
        },
        {
            "error_type": "common_char_count",
            "error_ru": "Ученик посчитал количество общих символов без учёта их порядка вместо длины наибольшей общей подпоследовательности.",
            "make": make_variant2
        }
    ]
