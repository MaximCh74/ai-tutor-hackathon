# Тема: Расчёт теплоты по данным калориметрии. Генератор написан deepseek-v4-pro по названию темы.
from decimal import Decimal, ROUND_HALF_UP
import random

SPECIFIC_HEAT = Decimal('4.18')
ONE_TENTH = Decimal('0.1')

def _fmt(value):
    return str(value.quantize(ONE_TENTH, rounding=ROUND_HALF_UP)).replace('.', ',')

def _make1(rng):
    m = rng.randint(50, 450)
    t1 = rng.randint(10, 30)
    t2 = rng.randint(40, 100)
    delta = t2 - t1

    correct = SPECIFIC_HEAT * m * delta
    student = SPECIFIC_HEAT * m * t2

    return {
        "task_ru": f"В калориметре находится {m} г воды. Воду нагрели от {t1} °C до {t2} °C. Какое количество теплоты получила вода? Удельная теплоёмкость воды 4,18 Дж/(г·°C). Ответ округлите до десятых.",
        "task_kk": f"Калориметрде {m} г су бар. Суды {t1} °C-тан {t2} °C-қа дейін қыздырды. Су қанша жылу мөлшерін алды? Судың меншікті жылу сыйымдылығы 4,18 Дж/(г·°C). Жауапты ондық үлеске дейін дөңгелектеңіз.",
        "correct_answer": _fmt(correct),
        "student_answer": _fmt(student),
    }

def _make2(rng):
    m_salt = rng.randint(5, 20)
    m_water = rng.randint(80, 200)
    t1 = rng.randint(30, 50)
    t2 = rng.randint(15, t1 - 1)
    delta = t1 - t2

    total = m_salt + m_water
    correct = SPECIFIC_HEAT * total * delta
    student = SPECIFIC_HEAT * m_water * delta

    return {
        "task_ru": f"В калориметре растворили {m_salt} г соли в {m_water} г воды. Температура раствора понизилась с {t1} °C до {t2} °C. Какое количество теплоты поглотилось при растворении? Удельная теплоёмкость раствора 4,18 Дж/(г·°C). Ответ округлите до десятых.",
        "task_kk": f"Калориметрде {m_water} г суда {m_salt} г тұз ерітілді. Ерітіндінің температурасы {t1} °C-тан {t2} °C-қа дейін төмендеді. Еру кезінде қанша жылу мөлшері сіңірілді? Ерітіндінің меншікті жылу сыйымдылығы 4,18 Дж/(г·°C). Жауапты ондық үлеске дейін дөңгелектеңіз.",
        "correct_answer": _fmt(correct),
        "student_answer": _fmt(student),
    }

def variants():
    return [
        {
            "error_type": "final_temp_instead_of_delta",
            "error_ru": "Ученик подставил конечную температуру вместо изменения температуры и рассчитал теплоту без вычитания начальной температуры.",
            "make": _make1,
        },
        {
            "error_type": "water_mass_instead_of_solution_mass",
            "error_ru": "Ученик не учёл массу растворённого вещества и рассчитал теплоту только по массе воды, а не по массе раствора.",
            "make": _make2,
        },
    ]
