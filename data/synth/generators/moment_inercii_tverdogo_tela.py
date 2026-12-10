# Тема: Момент инерции твёрдого тела. Генератор написан deepseek-v4-pro по названию темы.
import random
from decimal import Decimal, ROUND_HALF_UP

MASSES_DISK = (2, 3, 4, 5, 6, 7, 8, 9, 10)
RADII_DISK = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5)

MASSES_ROD = (2, 3, 4, 5, 6, 7, 8, 9, 10)
LENGTHS_ROD = (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0)


def fmt_decimal(value: Decimal, decimals: int) -> str:
    quant = Decimal('0.1') if decimals == 1 else Decimal('0.01')
    d = value.quantize(quant, rounding=ROUND_HALF_UP)
    return format(d, 'f').replace('.', ',')


def make_disk(rng: random.Random) -> dict:
    m_float = rng.choice(MASSES_DISK)
    R_float = rng.choice(RADII_DISK)

    m = Decimal(str(m_float))
    R = Decimal(str(R_float))

    correct = Decimal('1.5') * m * R * R
    student = Decimal('0.5') * m * R * R

    task_ru = (
        f"Тонкий однородный диск массой {m_float} кг и радиусом {R_float} м "
        "вращается вокруг оси, перпендикулярной плоскости диска и проходящей через точку на ободе. "
        "Найдите момент инерции диска относительно этой оси. "
        "Ответ выразите в кг·м², округлите до десятых."
    )
    task_kk = (
        f"Массасы {m_float} кг, радиусы {R_float} м біртекті жұқа диск "
        "жазықтығына перпендикуляр және жиегіндегі нүкте арқылы өтетін осьтің айналасында айналады. "
        "Осы оське қатысты дисктің инерция моментін табыңыз. "
        "Жауапты кг·м² бірлігінде беріп, ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": fmt_decimal(correct, 1),
        "student_answer": fmt_decimal(student, 1),
    }


def make_rod(rng: random.Random) -> dict:
    m_float = rng.choice(MASSES_ROD)
    L_float = rng.choice(LENGTHS_ROD)

    m = Decimal(str(m_float))
    L = Decimal(str(L_float))

    correct = (Decimal('1') / Decimal('3')) * m * L * L
    student = (Decimal('1') / Decimal('12')) * m * L * L

    task_ru = (
        f"Тонкий однородный стержень массой {m_float} кг и длиной {L_float} м "
        "вращается вокруг оси, перпендикулярной стержню и проходящей через один из его концов. "
        "Найдите момент инерции стержня относительно этой оси. "
        "Ответ выразите в кг·м², округлите до сотых."
    )
    task_kk = (
        f"Массасы {m_float} кг, ұзындығы {L_float} м біртекті жіңішке стержень "
        "оған перпендикуляр және бір ұшы арқылы өтетін осьтің айналасында айналады. "
        "Стерженьнің осы оське қатысты инерция моментін табыңыз. "
        "Жауапты кг·м² бірлігінде беріп, жүздік үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": fmt_decimal(correct, 2),
        "student_answer": fmt_decimal(student, 2),
    }


def variants() -> list[dict]:
    return [
        {
            "error_type": "ignored_parallel_axis_theorem",
            "error_ru": "Ученик вычислил момент инерции относительно центра масс, не применив теорему Штейнера.",
            "make": make_disk,
        },
        {
            "error_type": "used_center_formula_for_end",
            "error_ru": "Ученик использовал формулу момента инерции стержня относительно оси, проходящей через центр масс, хотя ось проходит через конец.",
            "make": make_rod,
        },
    ]
