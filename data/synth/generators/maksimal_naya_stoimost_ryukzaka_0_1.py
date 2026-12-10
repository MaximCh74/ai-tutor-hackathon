# Тема: Максимальная стоимость рюкзака 0/1. Генератор написан deepseek-v4-pro по названию темы.
def knapsack_01(weights, values, W):
    n = len(weights)
    dp = [[0] * (W + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(W + 1):
            if weights[i - 1] <= j:
                dp[i][j] = max(dp[i - 1][j],
                               dp[i - 1][j - weights[i - 1]] + values[i - 1])
            else:
                dp[i][j] = dp[i - 1][j]
    return dp[n][W]


def knapsack_unbounded(weights, values, W):
    n = len(weights)
    dp = [0] * (W + 1)
    for j in range(1, W + 1):
        for i in range(n):
            if weights[i] <= j:
                val = dp[j - weights[i]] + values[i]
                if val > dp[j]:
                    dp[j] = val
    return dp[W]


def greedy_knapsack(weights, values, W):
    items = list(zip(weights, values))
    items.sort(key=lambda x: x[1] / x[0], reverse=True)
    total = 0
    remaining = W
    for w, v in items:
        if w <= remaining:
            total += v
            remaining -= w
    return total


def make_variant1(rng):
    while True:
        n = rng.randint(4, 6)
        weights = [rng.randint(1, 15) for _ in range(n)]
        values = [rng.randint(1, 30) for _ in range(n)]
        W = rng.randint(10, 50)
        optimal = knapsack_01(weights, values, W)
        greedy = greedy_knapsack(weights, values, W)
        if optimal != greedy:
            break

    weights_str = ", ".join(map(str, weights))
    values_str = ", ".join(map(str, values))
    task_ru = (f"Даны предметы с весами: {weights_str} и стоимостями: {values_str}. "
               f"Вместимость рюкзака: {W}. Найдите максимальную суммарную стоимость предметов, "
               f"которые можно положить в рюкзак, если каждый предмет можно брать не более одного раза. "
               f"Ответ дайте целым числом.")
    task_kk = (f"Салмақтары: {weights_str} және құндары: {values_str} болатын заттар берілген. "
               f"Рюкзак сыйымдылығы: {W}. Әр затты бір реттен артық алуға болмайтын болса, "
               f"рюкзакқа салуға болатын заттардың максималды жалпы құнын табыңыз. "
               f"Жауапты бүтін санмен жазыңыз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(optimal),
        "student_answer": str(greedy)
    }


def make_variant2(rng):
    while True:
        n = rng.randint(3, 5)
        weights = [rng.randint(1, 10) for _ in range(n)]
        values = [rng.randint(1, 20) for _ in range(n)]
        W = rng.randint(10, 40)
        optimal01 = knapsack_01(weights, values, W)
        optimal_unbounded = knapsack_unbounded(weights, values, W)
        if optimal01 != optimal_unbounded:
            break

    weights_str = ", ".join(map(str, weights))
    values_str = ", ".join(map(str, values))
    task_ru = (f"Даны предметы с весами: {weights_str} и стоимостями: {values_str}. "
               f"Вместимость рюкзака: {W}. Найдите максимальную суммарную стоимость предметов, "
               f"которые можно положить в рюкзак, если каждый предмет можно брать не более одного раза. "
               f"Ответ дайте целым числом.")
    task_kk = (f"Салмақтары: {weights_str} және құндары: {values_str} болатын заттар берілген. "
               f"Рюкзак сыйымдылығы: {W}. Әр затты бір реттен артық алуға болмайтын болса, "
               f"рюкзакқа салуға болатын заттардың максималды жалпы құнын табыңыз. "
               f"Жауапты бүтін санмен жазыңыз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(optimal01),
        "student_answer": str(optimal_unbounded)
    }


def variants():
    return [
        {
            "error_type": "greedy_by_value_density",
            "error_ru": "Ученик применил жадный алгоритм, выбирая предметы по убыванию удельной стоимости (стоимость/вес), вместо динамического программирования, из-за чего пропустил оптимальную комбинацию.",
            "make": make_variant1
        },
        {
            "error_type": "confused_zero_one_with_unbounded",
            "error_ru": "Ученик использовал формулу пересчёта как для неограниченного рюкзака, что позволяет брать один предмет несколько раз.",
            "make": make_variant2
        }
    ]
