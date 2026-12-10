# Тема: Минимальное число монет для суммы. Генератор написан deepseek-v4-pro по названию темы.
import random

def min_coins_dp(coins, amount):
    dp = [0] + [float('inf')] * amount
    for i in range(1, amount + 1):
        for c in coins:
            if c <= i:
                dp[i] = min(dp[i], dp[i - c] + 1)
    return dp[amount] if dp[amount] != float('inf') else None

def greedy_coins(coins, amount):
    sorted_coins = sorted(coins, reverse=True)
    count = 0
    remaining = amount
    for c in sorted_coins:
        if c <= remaining:
            q, remaining = divmod(remaining, c)
            count += q
    if remaining == 0:
        return count
    return None

def format_coins_ru(coins):
    if len(coins) == 1:
        return str(coins[0])
    return ", ".join(str(c) for c in coins[:-1]) + " и " + str(coins[-1])

def format_coins_kk(coins):
    if len(coins) == 1:
        return str(coins[0])
    return ", ".join(str(c) for c in coins[:-1]) + " және " + str(coins[-1])

def make_variant1(rng):
    base_sets = [
        (1, 3, 4),
        (1, 4, 5),
        (1, 5, 6),
        (1, 3, 7),
        (1, 4, 7),
        (1, 5, 8),
        (1, 6, 10),
        (1, 7, 10),
        (1, 3, 8),
        (1, 4, 9),
        (1, 5, 9),
        (1, 6, 9),
        (1, 7, 9),
        (1, 3, 10),
        (1, 4, 10),
        (1, 5, 10),
        (1, 6, 7),
        (1, 3, 6),
        (1, 2, 7),
        (1, 4, 6)
    ]
    pool = []
    for coins in base_sets:
        for amount in range(1, 61):
            opt = min_coins_dp(coins, amount)
            greedy = greedy_coins(coins, amount)
            if opt is not None and greedy is not None and opt < greedy:
                pool.append((coins, amount))
    if pool:
        coins, amount = rng.choice(pool)
    else:
        # fallback (not expected)
        coins = (1, 3, 4)
        amount = 6
    correct = min_coins_dp(coins, amount)
    student = greedy_coins(coins, amount)
    coins_ru = format_coins_ru(coins)
    coins_kk = format_coins_kk(coins)
    task_ru = f"У вас есть неограниченное количество монет номиналом {coins_ru} тенге. Дана сумма {amount} тенге. Найдите минимальное количество монет, необходимое для набора этой суммы. Ответ запишите целым числом."
    task_kk = f"Сізде номиналы {coins_kk} теңге болатын шектеусіз монеталар бар. {amount} теңге сомасы берілген. Осы соманы жинау үшін қажетті монеталардың ең аз санын табыңыз. Жауапты бүтін санмен көрсетіңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct) if correct is not None else "",
        "student_answer": str(student) if student is not None else ""
    }

def make_variant2(rng):
    coins = (1, 2, 5, 10, 20, 50, 100)
    N = rng.randint(1, 200)
    sum_tenge = f"{N}.01"
    amount_correct = N * 100 + 1
    amount_student = N * 100
    correct = min_coins_dp(coins, amount_correct)
    student = min_coins_dp(coins, amount_student)
    task_ru = f"У вас есть неограниченное количество монет номиналом 1, 2, 5, 10, 20, 50 и 100 тиын. Дана сумма {sum_tenge} тенге. Найдите минимальное количество монет, необходимое для набора этой суммы (в тиынах). Ответ запишите целым числом."
    task_kk = f"Сізде номиналы 1, 2, 5, 10, 20, 50 және 100 тиын болатын шектеусіз монеталар бар. {sum_tenge} теңге сомасы берілген. Осы соманы (тиынмен) жинау үшін қажетті монеталардың ең аз санын табыңыз. Жауапты бүтін санмен көрсетіңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student)
    }

def variants():
    return [
        {
            "error_type": "greedy_non_canonical",
            "error_ru": "Ученик применил жадный алгоритм, не проверив, что данные номиналы не канонические.",
            "make": make_variant1
        },
        {
            "error_type": "truncate_fractional_part",
            "error_ru": "Ученик отбросил дробную часть тенге при переводе суммы в тиыны.",
            "make": make_variant2
        }
    ]
