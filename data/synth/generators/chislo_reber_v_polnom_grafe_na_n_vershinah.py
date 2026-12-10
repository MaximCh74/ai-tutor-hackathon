# Тема: Число рёбер в полном графе на n вершинах. Генератор написан deepseek-v4-pro по названию темы.
import math

def variants():
    return [
        {
            "error_type": "forgot_divide_by_two",
            "error_ru": "Ученик перемножил количество вершин на количество вершин без одной, но забыл разделить произведение на два.",
            "make": make_edges_from_vertices,
        },
        {
            "error_type": "wrong_reverse_sqrt_rounding",
            "error_ru": "Ученик при обратном решении взял приближённую формулу n≈√(2m) и округлил её до ближайшего целого, не добавив единицу под корень и не поделив пополам.",
            "make": make_vertices_from_edges,
        },
    ]


def make_edges_from_vertices(rng):
    n = rng.randint(6, 80)
    correct = n * (n - 1) // 2
    student = n * (n - 1)
    return {
        "task_ru": f"В полном графе {n} вершин. Сколько в нём рёбер? В ответе укажите целое число.",
        "task_kk": f"Толық графта {n} төбе бар. Онда неше қабырға бар? Жауапта бүтін санды көрсетіңіз.",
        "correct_answer": str(correct),
        "student_answer": str(student),
    }


def make_vertices_from_edges(rng):
    n = rng.randint(5, 100)
    m = n * (n - 1) // 2
    student = round(math.sqrt(2 * m))
    return {
        "task_ru": f"В полном графе {m} рёбер. Сколько в нём вершин? В ответе укажите целое число.",
        "task_kk": f"Толық графта {m} қабырға бар. Онда неше төбе бар? Жауапта бүтін санды көрсетіңіз.",
        "correct_answer": str(n),
        "student_answer": str(student),
    }
