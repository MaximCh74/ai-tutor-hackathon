# Тема: двойной интеграл по прямоугольной области. Генератор написан deepseek-v4-pro по названию темы.
import random

def _fmt(value: float) -> str:
    return f"{value:.2f}".replace('.', ',')

def make_variant_1(rng: random.Random) -> dict:
    a = rng.randint(0, 5)
    b = a + rng.randint(2, 6)
    c = rng.randint(0, 5)
    d = c + rng.randint(2, 6)

    integral_x = (b*b - a*a) / 2.0
    integral_y = (d*d - c*c) / 2.0

    correct = (d - c) * integral_x + (b - a) * integral_y
    student = integral_x + integral_y

    return {
        "task_ru": f"Вычислите двойной интеграл ∫∫_D (x+y) dx dy, где D = [{a}, {b}] × [{c}, {d}]. Ответ округлите до сотых.",
        "task_kk": f"D = [{a}, {b}] × [{c}, {d}] облысында ∫∫_D (x+y) dx dy интегралын есептеңіз. Жауапты жүздікке дейін дөңгелектеңіз.",
        "correct_answer": _fmt(correct),
        "student_answer": _fmt(student),
    }

def make_variant_2(rng: random.Random) -> dict:
    a = rng.randint(0, 5)
    b = a + rng.randint(2, 6)
    c = rng.randint(0, 5)
    d = c + rng.randint(2, 6)

    area = (b - a) * (d - c)
    double_integral = ((b*b - a*a) / 2.0) * ((d*d - c*c) / 2.0)

    correct = double_integral / area
    student = double_integral

    return {
        "task_ru": f"Найдите среднее значение функции f(x,y)=xy на прямоугольнике D = [{a}, {b}] × [{c}, {d}]. Ответ округлите до сотых.",
        "task_kk": f"D = [{a}, {b}] × [{c}, {d}] тіктөртбұрышында f(x,y)=xy функциясының орташа мәнін табыңыз. Жауапты жүздікке дейін дөңгелектеңіз.",
        "correct_answer": _fmt(correct),
        "student_answer": _fmt(student),
    }

def variants() -> list[dict]:
    return [
        {
            "error_type": "sum_of_single_integrals",
            "error_ru": "ученик сложил однократные интегралы по каждой переменной, не умножив их на длины интервалов другой переменной",
            "make": make_variant_1,
        },
        {
            "error_type": "not_divide_by_area",
            "error_ru": "ученик не разделил двойной интеграл на площадь прямоугольной области и получил суммарное значение вместо среднего",
            "make": make_variant_2,
        },
    ]
