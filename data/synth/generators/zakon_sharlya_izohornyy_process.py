# Тема: Закон Шарля (изохорный процесс). Генератор написан deepseek-v4-pro по названию темы.
import random

def _fmt(x):
    return f"{x:.1f}".replace('.', ',')

def _make_variant1(rng):
    t1 = rng.randint(10, 30)
    t2 = rng.randint(80, 120)
    P1 = rng.randint(80, 120)
    correct = P1 * (t2 + 273) / (t1 + 273)
    student = P1 * t2 / t1
    correct_str = _fmt(correct)
    student_str = _fmt(student)
    task_ru = f"В закрытом сосуде находится газ при температуре {t1} °C и давлении {P1} кПа. Газ нагревают до {t2} °C. Определите давление газа (в кПа) после нагревания. Ответ округлите до десятых."
    task_kk = f"Жабық ыдыстағы газдың температурасы {t1} °C, қысымы {P1} кПа. Газды {t2} °C-қа дейін қыздырғанда қысымы қандай болады (кПа)? Жауапты ондыққа дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }

def _make_variant2(rng):
    T1 = rng.randint(250, 400)
    P1 = rng.randint(100, 300)
    P2 = rng.randint(50, 350)
    while P2 == P1:
        P2 = rng.randint(50, 350)
    correct = T1 * P2 / P1
    student = T1 * P1 / P2
    correct_str = _fmt(correct)
    student_str = _fmt(student)
    task_ru = f"В закрытом сосуде находится газ при температуре {T1} К и давлении {P1} кПа. После изменения температуры давление газа стало {P2} кПа. Определите конечную температуру газа (в кельвинах). Ответ округлите до десятых."
    task_kk = f"Жабық ыдыстағы газдың температурасы {T1} К, қысымы {P1} кПа. Температура өзгергеннен кейін қысымы {P2} кПа болды. Газдың соңғы температурасын (К) анықтаңыз. Жауапты ондыққа дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }

def variants():
    return [
        {
            "error_type": "celsius_instead_of_kelvin",
            "error_ru": "Ученик использовал температуры в градусах Цельсия вместо абсолютной температуры в кельвинах.",
            "make": _make_variant1
        },
        {
            "error_type": "inverted_pressure_ratio",
            "error_ru": "Ученик перепутал отношение давлений при вычислении конечной температуры.",
            "make": _make_variant2
        }
    ]
