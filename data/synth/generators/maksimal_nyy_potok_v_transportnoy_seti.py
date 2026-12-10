# Тема: Максимальный поток в транспортной сети. Генератор написан deepseek-v4-pro по названию темы.
def _bfs(cap, flow, s, t, parent):
    n = len(cap)
    visited = [False] * n
    q = [s]
    visited[s] = True
    parent[s] = s
    head = 0
    while head < len(q) and not visited[t]:
        u = q[head]
        head += 1
        for v in range(n):
            if not visited[v] and cap[u][v] - flow[u][v] > 0:
                visited[v] = True
                parent[v] = u
                if v == t:
                    break
                q.append(v)
    return visited[t]


def _max_flow_ek(edges, source, sink):
    vertices = sorted(set([u for u, v, c in edges] + [v for u, v, c in edges]))
    idx = {v: i for i, v in enumerate(vertices)}
    n = len(vertices)
    cap = [[0] * n for _ in range(n)]
    for u, v, c in edges:
        cap[idx[u]][idx[v]] += c
    flow = [[0] * n for _ in range(n)]
    total = 0
    while True:
        parent = [-1] * n
        if not _bfs(cap, flow, idx[source], idx[sink], parent):
            break
        inc = 10 ** 9
        v = idx[sink]
        while v != idx[source]:
            u = parent[v]
            inc = min(inc, cap[u][v] - flow[u][v])
            v = u
        v = idx[sink]
        while v != idx[source]:
            u = parent[v]
            flow[u][v] += inc
            flow[v][u] -= inc
            v = u
        total += inc
    return total


def _max_flow_with_vertex_caps(edges, source, sink, vertex_caps):
    new_edges = []
    for u, v, c in edges:
        u_node = u if (u == source or u == sink) else f"{u}_out"
        v_node = v if (v == source or v == sink) else f"{v}_in"
        new_edges.append((u_node, v_node, c))
    for v, capv in vertex_caps.items():
        new_edges.append((f"{v}_in", f"{v}_out", capv))
    return _max_flow_ek(new_edges, source, sink)


def _make_v1(rng):
    while True:
        cSA = rng.randint(8, 22)
        cSB = rng.randint(8, 22)
        sum_out = cSA + cSB
        m = (sum_out - 1) // 2
        if m < 1:
            continue
        cCT = rng.randint(1, m)
        cDT = rng.randint(1, m)
        cAC = rng.randint(3, 25)
        cAD = rng.randint(3, 25)
        cBC = rng.randint(3, 25)
        cBD = rng.randint(3, 25)

        edges = [
            ("S", "A", cSA), ("S", "B", cSB),
            ("A", "C", cAC), ("A", "D", cAD),
            ("B", "C", cBC), ("B", "D", cBD),
            ("C", "T", cCT), ("D", "T", cDT)
        ]
        correct = _max_flow_ek(edges, "S", "T")
        student = sum_out
        if correct > 0 and student != correct:
            break

    edge_str = "; ".join(f"{u}→{v}: {c}" for u, v, c in edges)
    task_ru = (
        f"Дана транспортная сеть с вершинами S, A, B, C, D, T и ориентированными рёбрами "
        f"с пропускными способностями: {edge_str}. Найдите максимальный поток от истока S к стоку T. "
        f"Ответ дайте целым числом."
    )
    task_kk = (
        f"Төбелері S, A, B, C, D, T болатын және өткізу қабілеттері бар бағытталған қабырғалары: {edge_str} "
        f"транспорттық желі берілген. S көзінен T құйылысына дейінгі максималды ағынды табыңыз. "
        f"Жауапты бүтін санмен беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student)
    }


def _make_v2(rng):
    while True:
        cSA = rng.randint(8, 25)
        cSB = rng.randint(8, 25)
        cAC = rng.randint(5, 25)
        cAD = rng.randint(5, 25)
        cBC = rng.randint(5, 25)
        cBD = rng.randint(5, 25)
        cCT = rng.randint(5, 25)
        cDT = rng.randint(5, 25)

        edges = [
            ("S", "A", cSA), ("S", "B", cSB),
            ("A", "C", cAC), ("A", "D", cAD),
            ("B", "C", cBC), ("B", "D", cBD),
            ("C", "T", cCT), ("D", "T", cDT)
        ]
        edge_only = _max_flow_ek(edges, "S", "T")
        if edge_only < 3:
            continue

        m = (edge_only - 1) // 2
        if m < 1:
            continue
        cC = rng.randint(1, m)
        cD = rng.randint(1, m)
        cA = rng.randint(5, 35)
        cB = rng.randint(5, 35)

        vertex_caps = {"A": cA, "B": cB, "C": cC, "D": cD}
        correct = _max_flow_with_vertex_caps(edges, "S", "T", vertex_caps)
        student = edge_only
        if correct > 0 and student != correct:
            break

    edge_str = "; ".join(f"{u}→{v}: {c}" for u, v, c in edges)
    vertex_str = ", ".join(f"{v}: {c}" for v, c in [("A", cA), ("B", cB), ("C", cC), ("D", cD)])
    task_ru = (
        f"Дана транспортная сеть с рёбрами и пропускными способностями: {edge_str}. "
        f"Кроме того, пропускная способность каждой вершины (кроме S и T) ограничена: {vertex_str}. "
        f"Найдите максимальный поток от S к T с учётом ограничений на пропускные способности вершин. "
        f"Ответ дайте целым числом."
    )
    task_kk = (
        f"Қабырғалары мен өткізу қабілеттері: {edge_str} транспорттық желі берілген. "
        f"Сонымен қатар, әрбір төбенің (S пен T-дан басқа) өткізу қабілеті шектелген: {vertex_str}. "
        f"Төбелердің өткізу қабілеттерін ескере отырып, S көзінен T құйылысына дейінгі максималды ағынды табыңыз. "
        f"Жауапты бүтін санмен беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(correct),
        "student_answer": str(student)
    }


def variants():
    return [
        {
            "error_type": "sum_source_outgoing",
            "error_ru": "Ученик сложил пропускные способности всех рёбер, выходящих из источника, и принял эту сумму за максимальный поток, не проверив ограничения внутри сети.",
            "make": _make_v1
        },
        {
            "error_type": "ignore_vertex_capacities",
            "error_ru": "Ученик рассчитал максимальный поток только по пропускным способностям рёбер, не учтя ограничения на пропускную способность вершин.",
            "make": _make_v2
        }
    ]
