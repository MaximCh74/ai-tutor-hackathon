# Тема: Электродный потенциал по уравнению Нернста. Генератор написан deepseek-v4-pro по названию темы.
import math

METALS = [
    {"system": "Ag⁺/Ag", "ion": "Ag⁺", "E0": 0.80, "z": 1},
    {"system": "Cu²⁺/Cu", "ion": "Cu²⁺", "E0": 0.34, "z": 2},
    {"system": "Zn²⁺/Zn", "ion": "Zn²⁺", "E0": -0.76, "z": 2},
    {"system": "Fe²⁺/Fe", "ion": "Fe²⁺", "E0": -0.44, "z": 2},
    {"system": "Ni²⁺/Ni", "ion": "Ni²⁺", "E0": -0.25, "z": 2},
    {"system": "Pb²⁺/Pb", "ion": "Pb²⁺", "E0": -0.13, "z": 2},
    {"system": "Sn²⁺/Sn", "ion": "Sn²⁺", "E0": -0.14, "z": 2},
    {"system": "Al³⁺/Al", "ion": "Al³⁺", "E0": -1.66, "z": 3},
    {"system": "Mg²⁺/Mg", "ion": "Mg²⁺", "E0": -2.37, "z": 2},
    {"system": "Cd²⁺/Cd", "ion": "Cd²⁺", "E0": -0.40, "z": 2},
    {"system": "Cr³⁺/Cr", "ion": "Cr³⁺", "E0": -0.74, "z": 3},
]

CONC_LIST_V1 = [
    (0.0001, "0,0001"),
    (0.0002, "0,0002"),
    (0.0005, "0,0005"),
    (0.001, "0,001"),
    (0.002, "0,002"),
    (0.005, "0,005"),
    (0.01, "0,01"),
    (0.02, "0,02"),
    (0.05, "0,05"),
    (0.1, "0,1"),
    (0.2, "0,2"),
    (0.5, "0,5"),
    (2.0, "2"),
    (5.0, "5"),
]

CONC_LIST_V2 = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 2.0, 5.0]

def format_comma(value, decimals):
    if abs(value) < 0.5 * 10 ** (-decimals):
        value = 0.0
    s = f"{value:.{decimals}f}"
    return s.replace('.', ',')

def make_variant1(rng):
    while True:
        metal = rng.choice(METALS)
        conc_float, conc_str = rng.choice(CONC_LIST_V1)
        correct_e = metal["E0"] + (0.0592 / metal["z"]) * math.log10(conc_float)
        wrong_e = metal["E0"] + (0.0592 / metal["z"]) * math.log(conc_float)
        correct_rounded = round(correct_e, 2)
        wrong_rounded = round(wrong_e, 2)
        if correct_rounded == wrong_rounded:
            continue
        correct_answer = format_comma(correct_rounded, 2)
        student_answer = format_comma(wrong_rounded, 2)
        E0_str = format_comma(metal["E0"], 2)
        task_ru = (
            f"Рассчитайте электродный потенциал электрода {metal['system']} при 25 °C, "
            f"если концентрация ионов {metal['ion']} равна {conc_str} моль/л. "
            f"Стандартный потенциал E°({metal['system']}) = {E0_str} В. "
            f"Ответ дайте в вольтах, округлив до сотых."
        )
        task_kk = (
            f"{metal['system']} электродының 25 °C температурадағы электродтық потенциалын есептеңіз, "
            f"егер {metal['ion']} иондарының концентрациясы {conc_str} моль/л болса. "
            f"Стандартты потенциал E°({metal['system']}) = {E0_str} В. "
            f"Жауапты вольтпен, жүздікке дейін дөңгелектеп беріңіз."
        )
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_answer,
            "student_answer": student_answer,
        }

def make_variant2(rng):
    metals_z2 = [m for m in METALS if m["z"] >= 2]
    while True:
        metal = rng.choice(metals_z2)
        target_conc = rng.choice(CONC_LIST_V2)
        E_exact = metal["E0"] + (0.0592 / metal["z"]) * math.log10(target_conc)
        E_display = round(E_exact, 3)
        correct_C = 10 ** ((E_display - metal["E0"]) * metal["z"] / 0.0592)
        wrong_C = 10 ** ((E_display - metal["E0"]) / 0.0592)
        correct_rounded = round(correct_C, 3)
        wrong_rounded = round(wrong_C, 3)
        if correct_rounded == wrong_rounded or correct_rounded <= 0 or wrong_rounded <= 0:
            continue
        correct_answer = format_comma(correct_rounded, 3)
        student_answer = format_comma(wrong_rounded, 3)
        E_str = format_comma(E_display, 3)
        E0_str = format_comma(metal["E0"], 2)
        task_ru = (
            f"Электродный потенциал электрода {metal['system']} при 25 °C равен {E_str} В. "
            f"Стандартный потенциал E°({metal['system']}) = {E0_str} В. "
            f"Рассчитайте концентрацию ионов {metal['ion']} в растворе (моль/л). "
            f"Ответ округлите до трёх знаков после запятой."
        )
        task_kk = (
            f"{metal['system']} электродының 25 °C температурадағы электродтық потенциалы {E_str} В. "
            f"Стандартты потенциал E°({metal['system']}) = {E0_str} В. "
            f"Ерітіндідегі {metal['ion']} иондарының концентрациясын есептеңіз (моль/л). "
            f"Жауапты ондық үтірден кейін үш таңбаға дейін дөңгелектеп беріңіз."
        )
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_answer,
            "student_answer": student_answer,
        }

def variants():
    return [
        {
            "error_type": "ln_instead_of_log10",
            "error_ru": "Ученик использовал натуральный логарифм вместо десятичного при расчёте потенциала.",
            "make": make_variant1,
        },
        {
            "error_type": "missing_z_in_exponent",
            "error_ru": "Ученик не учёл число переносимых электронов при переходе от потенциала к концентрации.",
            "make": make_variant2,
        },
    ]
