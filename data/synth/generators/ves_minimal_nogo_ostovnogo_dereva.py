# Тема: Вес минимального остовного дерева. Генератор написан deepseek-v4-pro по названию темы.
import random

def _kruskal_weight(n, edges):
    parent = list(range(n))
    rank = [0] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra == rb:
            return False
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        return True

    total = 0
    cnt = 0
    for u, v, w in sorted(edges, key=lambda x: x[2]):
        if union(u, v):
            total += w
            cnt += 1
            if cnt == n - 1:
                break
    return total

def _dijkstra_tree_weight(n, edges):
    adj = [[0] * n for _ in range(n)]
    for u, v, w in edges:
        adj[u][v] = adj[v][u] = w

    INF = 10**9
    dist = [INF] * n
    pred = [-1] * n
    used = [False] * n
    dist[0] = 0

    for _ in range(n):
        u = -1
        best = INF
        for i in range(n):
            if not used[i] and dist[i] < best:
                best = dist[i]
                u = i
        if u == -1:
            break
        used[u] = True
        for v in range(n):
            if adj[u][v] and not used[v]:
                nd = dist[u] + adj[u][v]
                if nd < dist[v]:
                    dist[v] = nd
                    pred[v] = u

    total = 0
    for v in range(1, n):
        total += adj[pred[v]][v]
    return total

def make1(rng):
    n = rng.randint(4, 7)
    order = [(0, 1), (0, 2), (1, 2)]
    for v in range(3, n):
        c = rng.choice([0, 1, 2])
        order.append((c, v))

    existing = set(order)
    for i in range(n):
        for j in range(i + 1, n):
            if (i, j) not in existing:
                order.append((i, j))

    m = len(order)
    weights = rng.sample(range(1, 10000), m)
    weights.sort()

    edges = [(u, v, weights[idx]) for idx, (u, v) in enumerate(order)]
    display_edges = edges[:]
    rng.shuffle(display_edges)
    edge_strs = [f"({u + 1}, {v + 1}, {w})" for u, v, w in display_edges]
    edge_list = ", ".join(edge_strs)

    mst_weight = _kruskal_weight(n, edges)
    sorted_weights = sorted(w for _, _, w in edges)
    student_weight = sum(sorted_weights[:n - 1])

    if mst_weight == student_weight:
        return make1(rng)

    task_ru = (
        f"Дан связный неориентированный взвешенный граф с рёбрами (u, v, вес): "
        f"{edge_list}. Найдите вес минимального остовного дерева. Ответ — целое число."
    )
    task_kk = (
        f"Байланысқан бағытталмаған салмақталған граф берілген, қабырғалары (u, v, салмағы): "
        f"{edge_list}. Минималды өстік ағаштың салмағын табыңыз. Жауап — бүтін сан."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(mst_weight),
        "student_answer": str(student_weight),
    }

def make2(rng):
    while True:
        n = rng.randint(4, 6)
        m = n * (n - 1) // 2
        weights = rng.sample(range(1, 2000), m)

        edges = []
        idx = 0
        for i in range(n):
            for j in range(i + 1, n):
                edges.append((i, j, weights[idx]))
                idx += 1

        mst_weight = _kruskal_weight(n, edges)
        dijkstra_weight = _dijkstra_tree_weight(n, edges)

        if mst_weight != dijkstra_weight:
            break

    adj = [[0] * n for _ in range(n)]
    for u, v, w in edges:
        adj[u][v] = adj[v][u] = w

    rows = []
    for i in range(n):
        rows.append(" ".join(str(x) for x in adj[i]))
    matrix_str = "\n".join(rows)

    task_ru = (
        f"Дан полный взвешенный неориентированный граф на {n} вершинах. "
        f"Матрица весов (0 на диагонали):\n{matrix_str}\n"
        f"Найдите вес минимального остовного дерева. Ответ — целое число."
    )
    task_kk = (
        f"{n} төбесі бар толық салмақталған бағытталмаған граф берілген. "
        f"Салмақ матрицасы (диагоналында 0):\n{matrix_str}\n"
        f"Минималды өстік ағаштың салмағын табыңыз. Жауап — бүтін сан."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(mst_weight),
        "student_answer": str(dijkstra_weight),
    }

def variants():
    return [
        {
            "error_type": "ignore_cycles_kruskal",
            "error_ru": "при нахождении МОД сложил N−1 самых лёгких ребра без проверки на циклы (нарушил алгоритм Краскала).",
            "make": make1,
        },
        {
            "error_type": "prim_dijkstra_confusion",
            "error_ru": "построил дерево кратчайших путей из первой вершины по алгоритму Дейкстры и сложил веса его рёбер вместо веса минимального остовного дерева.",
            "make": make2,
        },
    ]
