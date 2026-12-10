# Тема: Цикломатическая сложность программы. Генератор написан deepseek-v4-pro по названию темы.
import random

def _make_variant1(rng: random.Random) -> dict:
    N = rng.randint(5, 15)
    k = rng.randint(1, 10)
    E = N - 1 + k
    correct = str(k + 1)
    student = str(k)
    task_ru = (
        f"Для связного графа потока управления известно число узлов {N} "
        f"и число рёбер {E}. Вычислите цикломатическую сложность по формуле "
        f"Маккейба. Ответ — целое число."
    )
    task_kk = (
        f"Басқару ағынының байланысқан графында түйіндер саны {N} және "
        f"қабырғалар саны {E} белгілі. Маккейб бойынша цикломатикалық "
        f"күрделілікті есептеңіз. Жауап — бүтін сан."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }

def _make_variant2(rng: random.Random) -> dict:
    n_constructs = rng.randint(3, 12)
    max_compound = min(5, n_constructs)
    n_compound = rng.randint(1, max_compound)
    lines = []
    for i in range(n_constructs):
        is_compound = (i < n_compound)
        if rng.random() < 0.5:
            ctype = "if"
        else:
            ctype = "while"
        if is_compound:
            op = rng.choice(["&&", "||"])
            line = f"{ctype} (A {op} B) {{ ... }}"
        else:
            line = f"{ctype} (A) {{ ... }}"
        lines.append(line)
    code_str = "\n".join(lines)
    correct = str(n_constructs + n_compound + 1)
    student = str(n_constructs + 1)
    task_ru = (
        f"Дан псевдокод:\n{code_str}\n"
        "Вычислите цикломатическую сложность программы по методу Маккейба "
        "(число простых решений плюс 1). Простым условием считается каждый "
        "элементарный предикат в управляющих конструкциях (например, в условии "
        "(A && B) два простых условия). В ответе укажите целое число."
    )
    task_kk = (
        f"Псевдокод берілген:\n{code_str}\n"
        "Маккейб әдісі бойынша бағдарламаның цикломатикалық күрделілігін "
        "есептеңіз (қарапайым шарттар саны плюс 1). Қарапайым шарт ретінде "
        "басқару конструкцияларындағы әрбір элементар предикат есептеледі "
        "(мысалы, (A && B) шартында екі қарапайым шарт бар). Жауапта бүтін "
        "санды көрсетіңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }

def variants() -> list[dict]:
    return [
        {
            "error_type": "forgot_plus_two",
            "error_ru": "Ученик забыл прибавить двойку в формуле Маккейба для одной программы.",
            "make": _make_variant1,
        },
        {
            "error_type": "ignored_compound_conditions",
            "error_ru": "Ученик не учитывал составные условия, считая каждый условный оператор за одно решение.",
            "make": _make_variant2,
        },
    ]
