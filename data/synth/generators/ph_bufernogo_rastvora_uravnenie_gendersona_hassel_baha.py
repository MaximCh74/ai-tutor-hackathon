# Тема: pH буферного раствора (уравнение Гендерсона–Хассельбаха). Генератор написан deepseek-v4-pro по названию темы.
import math
from decimal import Decimal, ROUND_HALF_UP

PKA_VALUES = [3.75, 3.86, 4.20, 4.76, 4.82, 4.87]
CONC_ACID_1 = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
CONC_ACID_2 = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
VOLUMES_2 = [50, 100, 150, 200, 250]


def _fmt(value, digits):
    quantum = Decimal('0.1') if digits == 1 else Decimal('0.01')
    dec = Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)
    return format(dec, f'.{digits}f').replace('.', ',')


def _make_variant1(rng):
    pka = rng.choice(PKA_VALUES)
    c_acid = rng.choice(CONC_ACID_1)
    c_salt = rng.choice(CONC_ACID_1)
    while c_salt == c_acid:
        c_salt = rng.choice(CONC_ACID_1)

    correct = pka + math.log10(c_salt / c_acid)
    student = pka + math.log10(c_acid / c_salt)

    c_acid_txt = _fmt(c_acid, 1)
    c_salt_txt = _fmt(c_salt, 1)
    pka_txt = _fmt(pka, 2)

    task_ru = (
        f"Рассчитайте pH буферного раствора, содержащего слабую кислоту HA "
        f"(pKa = {pka_txt}) с концентрацией {c_acid_txt} моль/л и её натриевую соль NaA "
        f"с концентрацией {c_salt_txt} моль/л. Ответ округлите до десятых."
    )
    task_kk = (
        f"pKa мәні {pka_txt} болатын әлсіз HA қышқылының концентрациясы {c_acid_txt} моль/л "
        f"және оның NaA натрий тұзының концентрациясы {c_salt_txt} моль/л болатын "
        f"буферлік ерітіндінің pH мәнін есептеңіз. Жауапты ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct, 1),
        "student_answer": _fmt(student, 1),
    }


def _make_variant2(rng):
    pka = rng.choice(PKA_VALUES)
    c_acid = rng.choice(CONC_ACID_2)
    c_salt = rng.choice(CONC_ACID_2)
    v_acid = rng.choice(VOLUMES_2)
    v_salt = rng.choice(VOLUMES_2)
    while v_salt == v_acid:
        v_salt = rng.choice(VOLUMES_2)

    correct = pka + math.log10((c_salt * v_salt) / (c_acid * v_acid))
    student = pka + math.log10(c_salt / c_acid)

    c_acid_txt = _fmt(c_acid, 1)
    c_salt_txt = _fmt(c_salt, 1)
    pka_txt = _fmt(pka, 2)

    task_ru = (
        f"Смешали {v_acid} мл {c_acid_txt} М раствора слабой кислоты HA "
        f"(pKa = {pka_txt}) и {v_salt} мл {c_salt_txt} М раствора её натриевой соли NaA. "
        f"Рассчитайте pH полученного буферного раствора. Ответ округлите до сотых."
    )
    task_kk = (
        f"pKa мәні {pka_txt} болатын әлсіз HA қышқылының {v_acid} мл {c_acid_txt} М ерітіндісі "
        f"мен {v_salt} мл {c_salt_txt} М NaA ерітіндісін араластырды. "
        f"Алынған буферлік ерітіндінің pH мәнін есептеңіз. Жауапты жүздік үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct, 2),
        "student_answer": _fmt(student, 2),
    }


def variants():
    return [
        {
            "error_type": "inverted_henderson_hasselbalch_ratio",
            "error_ru": "Ученик переставил концентрации кислоты и соли в логарифме уравнения Гендерсона–Хассельбаха.",
            "make": _make_variant1,
        },
        {
            "error_type": "ignored_volume_dilution",
            "error_ru": "Ученик подставил в уравнение исходные концентрации, не учтя объёмы смешиваемых растворов.",
            "make": _make_variant2,
        },
    ]
