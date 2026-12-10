# Тема: ЭДС индукции в движущемся проводнике. Генератор написан deepseek-v4-pro по названию темы.
from random import Random
from decimal import Decimal, ROUND_HALF_UP

B_LIST_1 = [Decimal('0.2'), Decimal('0.3'), Decimal('0.4'), Decimal('0.5'), Decimal('0.6'),
             Decimal('0.7'), Decimal('0.8'), Decimal('0.9'), Decimal('1.0'), Decimal('1.1'), Decimal('1.2')]
L_CM_LIST_1 = [20, 30, 40, 50, 60, 70, 80, 90, 100]
V_LIST_1 = [5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20]

B_V_LIST_2 = [Decimal('30'), Decimal('35'), Decimal('40'), Decimal('45'), Decimal('50'), Decimal('55'), Decimal('60')]
B_H_LIST_2 = [Decimal('10'), Decimal('12'), Decimal('14'), Decimal('16'), Decimal('18'), Decimal('20')]
L_LIST_2 = [20, 25, 30, 35, 40, 45, 50, 55, 60]
V_LIST_2 = [200, 220, 240, 250, 270, 300, 320, 350, 380, 400]


def _q(value: Decimal) -> str:
    return str(value.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)).replace('.', ',')


def _fmt_num(value: Decimal) -> str:
    return str(value).replace('.', ',')


def make_v1(rng: Random) -> dict:
    B = rng.choice(B_LIST_1)
    l_cm = rng.choice(L_CM_LIST_1)
    v = rng.choice(V_LIST_1)

    correct = B * l_cm * v * Decimal(10)
    student = B * l_cm * v * Decimal(1000)

    task_ru = (f"Проводник длиной {l_cm} см движется со скоростью {v} м/с "
               f"в однородном магнитном поле с индукцией {_fmt_num(B)} Тл "
               f"перпендикулярно линиям магнитной индукции. "
               f"Найдите ЭДС индукции в проводнике. Ответ дайте в милливольтах, округлив до десятых.")
    task_kk = (f"Ұзындығы {l_cm} см өткізгіш индукциясы {_fmt_num(B)} Тл біртекті магнит өрісінде "
               f"магнит индукциясы сызықтарына перпендикуляр {v} м/с жылдамдықпен қозғалады. "
               f"Өткізгіштегі индукция ЭҚК-ін табыңыз. Жауапты милливольтпен, ондық таңбаға дейін дөңгелектеп беріңіз.")

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _q(correct),
        "student_answer": _q(student),
    }


def make_v2(rng: Random) -> dict:
    B_v = rng.choice(B_V_LIST_2)
    B_h = rng.choice(B_H_LIST_2)
    L = rng.choice(L_LIST_2)
    v = rng.choice(V_LIST_2)

    correct = B_v * L * v / Decimal('1000')
    student = B_h * L * v / Decimal('1000')

    task_ru = (f"Самолёт летит горизонтально со скоростью {v} м/с. Размах крыльев самолёта равен {L} м. "
               f"Вертикальная составляющая индукции магнитного поля Земли составляет {_fmt_num(B_v)} мкТл, "
               f"горизонтальная — {_fmt_num(B_h)} мкТл. "
               f"Найдите ЭДС индукции, возникающую между концами крыльев. "
               f"Ответ дайте в милливольтах, округлив до десятых.")
    task_kk = (f"Ұшақ {v} м/с жылдамдықпен көлденең ұшады. Ұшақ қанаттарының ұштары арасындағы қашықтық {L} м. "
               f"Жер магнит өрісі индукциясының вертикаль құраушысы {_fmt_num(B_v)} мкТл, "
               f"горизонталь құраушысы {_fmt_num(B_h)} мкТл. "
               f"Қанат ұштары арасындағы индукция ЭҚК-ін табыңыз. Жауапты милливольтпен, ондық таңбаға дейін дөңгелектеп беріңіз.")

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _q(correct),
        "student_answer": _q(student),
    }


def variants() -> list:
    return [
        {
            "error_type": "length_cm_not_converted_to_m",
            "error_ru": "Ученик подставил длину проводника в сантиметрах в формулу, не переведя её в метры.",
            "make": make_v1,
        },
        {
            "error_type": "used_horizontal_component_instead_of_vertical",
            "error_ru": "Ученик взял горизонтальную составляющую магнитного поля Земли вместо вертикальной.",
            "make": make_v2,
        },
    ]
