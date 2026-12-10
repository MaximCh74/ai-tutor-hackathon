# Тема: Центростремительное ускорение. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

def _fmt(number, digits):
    return f"{number:.{digits}f}".replace(".", ",")

def _make_variant1(rng):
    R = rng.randint(20, 200)
    v_kmh = rng.randint(10, 120)
    v_ms = v_kmh / 3.6
    correct = v_ms ** 2 / R
    student = v_kmh ** 2 / R
    task_ru = (f"Автомобиль движется по окружности радиусом {R} м со скоростью {v_kmh} км/ч. "
               f"Найдите его центростремительное ускорение. Ответ дайте в м/с², округлив до десятых.")
    task_kk = (f"Автомобиль радиусы {R} м шеңбер бойымен {v_kmh} км/сағ жылдамдықпен қозғалады. "
               f"Оның центрге тартқыш үдеуін табыңыз. Жауапты м/с²-пен, ондық үлеске дейін дөңгелектеп беріңіз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct, 1),
        "student_answer": _fmt(student, 1)
    }

def _make_variant2(rng):
    R = rng.randint(1, 10)
    f = rng.randint(2, 8)
    correct = 4 * math.pi ** 2 * f ** 2 * R
    student = 4 * math.pi ** 2 * R / f ** 2
    task_ru = (f"Колесо радиусом {R} м вращается с частотой {f} об/с. "
               f"Найдите центростремительное ускорение точки на ободе. Ответ дайте в м/с², округлив до сотых.")
    task_kk = (f"Радиусы {R} м дөңгелек {f} айн/с жиілікпен айналады. "
               f"Оның шетіндегі нүктенің центрге тартқыш үдеуін табыңыз. Жауапты м/с²-пен, жүздік үлеске дейін дөңгелектеп беріңіз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct, 2),
        "student_answer": _fmt(student, 2)
    }

def variants():
    return [
        {
            "error_type": "unit_conversion_omitted",
            "error_ru": "Ученик не перевёл скорость из км/ч в м/с перед подстановкой в формулу.",
            "make": _make_variant1
        },
        {
            "error_type": "frequency_used_as_period",
            "error_ru": "Ученик перепутал частоту и период, подставив частоту в формулу для периода.",
            "make": _make_variant2
        }
    ]
