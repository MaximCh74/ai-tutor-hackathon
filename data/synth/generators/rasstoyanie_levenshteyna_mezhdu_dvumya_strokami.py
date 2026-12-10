# Тема: Расстояние Левенштейна между двумя строками. Генератор написан deepseek-v4-pro по названию темы.
import random

def lcs_length(a, b):
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i-1] == b[j-1]:
                dp[i][j] = dp[i-1][j-1] + 1
            else:
                dp[i][j] = max(dp[i-1][j], dp[i][j-1])
    return dp[m][n]

def levenshtein_distance(a, b):
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if a[i-1] == b[j-1] else 1
            dp[i][j] = min(dp[i-1][j] + 1, dp[i][j-1] + 1, dp[i-1][j-1] + cost)
    return dp[m][n]

def generate_string(rng, min_len=2, max_len=5, alphabet='abcde'):
    length = rng.randint(min_len, max_len)
    return ''.join(rng.choice(alphabet) for _ in range(length))

def make_variant1(rng):
    while True:
        s1 = generate_string(rng)
        s2 = generate_string(rng)
        if s1 == s2:
            continue
        correct = levenshtein_distance(s1, s2)
        lcs = lcs_length(s1, s2)
        student = len(s1) + len(s2) - 2 * lcs
        if student != correct:
            break
    task_ru = f'Даны две строки: A = "{s1}" и B = "{s2}". Вычислите расстояние Левенштейна (минимальное число операций вставки, удаления или замены одного символа). Ответ запишите целым числом.'
    task_kk = f'Екі жол берілген: A = "{s1}" және B = "{s2}". Левенштейн қашықтығын есептеңіз (бір таңбаны кірістіру, жою немесе ауыстыру операцияларының ең аз саны). Жауапты бүтін санмен жазыңыз.'
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": str(correct), "student_answer": str(student)}

def make_variant2(rng):
    while True:
        s1 = generate_string(rng)
        s2 = generate_string(rng)
        if s1 == s2:
            continue
        correct = levenshtein_distance(s1, s2)
        diff_len = abs(len(s1) - len(s2))
        mismatches = sum(1 for i in range(min(len(s1), len(s2))) if s1[i] != s2[i])
        student = diff_len + mismatches
        if student != correct:
            break
    task_ru = f'Даны две строки: A = "{s1}" и B = "{s2}". Вычислите расстояние Левенштейна (минимальное число операций вставки, удаления или замены одного символа). Ответ запишите целым числом.'
    task_kk = f'Екі жол берілген: A = "{s1}" және B = "{s2}". Левенштейн қашықтығын есептеңіз (бір таңбаны кірістіру, жою немесе ауыстыру операцияларының ең аз саны). Жауапты бүтін санмен жазыңыз.'
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": str(correct), "student_answer": str(student)}

def variants():
    return [
        {
            "error_type": "lcs_based_distance_ignores_substitution_cost_one",
            "error_ru": "Ученик не учёл, что замена символа считается одной операцией, и вычислил расстояние как сумму длин строк минус удвоенная длина наибольшей общей подпоследовательности.",
            "make": make_variant1
        },
        {
            "error_type": "left_alignment_hamming_with_length_diff",
            "error_ru": "Ученик вычислил расстояние как разницу длин плюс количество несовпадающих символов при выравнивании строк с начала, не учтя возможность вставок и удалений в середине.",
            "make": make_variant2
        }
    ]
