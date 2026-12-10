# Тема: Молярная концентрация раствора (молярность). Генератор написан deepseek-v4-pro по названию темы.
import random
from decimal import Decimal, ROUND_HALF_UP


def format_decimal(value: Decimal, places: int) -> str:
    quantum = Decimal(1).scaleb(-places)
    rounded = value.quantize(quantum, rounding=ROUND_HALF_UP)
    return str(rounded).replace('.', ',')


def make_variant1(rng: random.Random) -> dict:
    substances = [
        ("гидроксид натрия", "натрий гидроксиді", Decimal("40.0")),
        ("хлорид натрия", "натрий хлориді", Decimal("58.5")),
        ("гидроксид калия", "калий гидроксиді", Decimal("56.1")),
        ("серная кислота", "күкірт қышқылы", Decimal("98.0")),
        ("соляная кислота", "тұз қышқылы", Decimal("36.5")),
        ("карбонат натрия", "натрий карбонаты", Decimal("106.0")),
        ("нитрат калия", "калий нитраты", Decimal("101.1")),
        ("сульфат магния", "магний сульфаты", Decimal("120.4")),
    ]

    while True:
        sub_ru, sub_kk, molar_mass = rng.choice(substances)
        mass_g = rng.randint(10, 120)
        volume_ml = rng.randint(100, 1000)

        correct = Decimal(1000 * mass_g) / (molar_mass * Decimal(volume_ml))
        if Decimal("0.5") <= correct <= Decimal("4.0"):
            break

    student = correct / Decimal(1000)

    m_str = format_decimal(molar_mass, 1)
    correct_str = format_decimal(correct, 3)
    student_str = format_decimal(student, 3)

    task_ru = (
        f"В воде растворили {mass_g} г {sub_ru} (M = {m_str} г/моль) "
        f"и довели объём раствора до {volume_ml} мл. "
        f"Вычислите молярную концентрацию раствора (моль/л). "
        f"Ответ округлите до тысячных."
    )
    task_kk = (
        f"Суда {mass_g} г {sub_kk} ерітіліп (M = {m_str} г/моль), "
        f"ерітінді көлемі {volume_ml} мл-ге дейін жеткізілді. "
        f"Ерітіндінің молярлық концентрациясын есептеңіз (моль/л). "
        f"Жауапты мыңдық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }


def make_variant2(rng: random.Random) -> dict:
    c1_options = [
        Decimal("1.0"), Decimal("1.5"), Decimal("2.0"), Decimal("2.5"),
        Decimal("3.0"), Decimal("4.0"), Decimal("5.0")
    ]
    c2_options = [
        Decimal("0.5"), Decimal("1.0"), Decimal("1.5"), Decimal("2.0"), Decimal("2.5")
    ]

    while True:
        c1 = rng.choice(c1_options)
        c2 = rng.choice(c2_options)
        if c2 < c1 and c1 / c2 <= Decimal("10"):
            break

    v1_ml = rng.randint(100, 500)

    final_volume = Decimal(v1_ml) * c1 / c2
    water_added = final_volume - Decimal(v1_ml)

    c1_str = format_decimal(c1, 1)
    c2_str = format_decimal(c2, 1)
    correct_str = format_decimal(water_added, 1)
    student_str = format_decimal(final_volume, 1)

    task_ru = (
        f"К {v1_ml} мл раствора с молярной концентрацией {c1_str} моль/л "
        f"добавили воду так, что концентрация стала {c2_str} моль/л. "
        f"Какой объём воды (мл) добавили? Считайте, что объёмы аддитивны. "
        f"Ответ округлите до десятых."
    )
    task_kk = (
        f"Молярлық концентрациясы {c1_str} моль/л {v1_ml} мл ерітіндіге су қосып, "
        f"концентрациясын {c2_str} моль/л-ге дейін төмендетті. "
        f"Қанша миллилитр су қосылды? Көлемдер аддитивті деп есептеңіз. "
        f"Жауапты ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }


def variants() -> list[dict]:
    return [
        {
            "error_type": "ml_to_l_conversion",
            "error_ru": "Ученик подставил объём в миллилитрах в формулу, не переведя его в литры.",
            "make": make_variant1,
        },
        {
            "error_type": "final_volume_instead_of_added",
            "error_ru": "Ученик вычислил конечный объём раствора, но не вычел исходный объём, чтобы найти объём добавленной воды.",
            "make": make_variant2,
        },
    ]
