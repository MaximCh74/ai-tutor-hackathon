# Тема: Растворимость малорастворимой соли из произведения растворимости. Генератор написан deepseek-v4-pro по названию темы.
import random
import math

SALTS_AB2 = [
    {"name_ru": "фторид кальция", "name_kk": "кальций фториді", "formula": "CaF₂", "M": 78.07},
    {"name_ru": "гидроксид магния", "name_kk": "магний гидроксиді", "formula": "Mg(OH)₂", "M": 58.32},
    {"name_ru": "хлорид свинца(II)", "name_kk": "қорғасын(II) хлориді", "formula": "PbCl₂", "M": 278.1},
    {"name_ru": "фторид бария", "name_kk": "барий фториді", "formula": "BaF₂", "M": 175.32},
    {"name_ru": "фторид стронция", "name_kk": "стронций фториді", "formula": "SrF₂", "M": 125.62}
]

SALTS_AB2_VARIANT2 = [
    {"name_ru": "хлорид свинца(II)", "name_kk": "қорғасын(II) хлориді", "formula": "PbCl₂", "M": 278.1},
    {"name_ru": "иодид свинца(II)", "name_kk": "қорғасын(II) иодиді", "formula": "PbI₂", "M": 461.0},
    {"name_ru": "фторид бария", "name_kk": "барий фториді", "formula": "BaF₂", "M": 175.32},
    {"name_ru": "фторид стронция", "name_kk": "стронций фториді", "formula": "SrF₂", "M": 125.62}
]

def format_scientific(value):
    s = f"{value:.2e}"
    s = s.replace('.', ',')
    return s

def make_variant1(rng):
    salt = rng.choice(SALTS_AB2)
    Ksp = rng.uniform(4e-12, 1e-7)
    s_mol_correct = (Ksp / 4) ** (1/3)
    correct_mmol = round(s_mol_correct * 1000, 2)
    s_mol_wrong = Ksp ** (1/3)
    student_mmol = round(s_mol_wrong * 1000, 2)
    if correct_mmol == student_mmol:
        return make_variant1(rng)
    correct_str = f"{correct_mmol:.2f}".replace('.', ',')
    student_str = f"{student_mmol:.2f}".replace('.', ',')
    Ksp_str = f"{Ksp:.2e}".replace('.', ',')
    task_ru = f"Произведение растворимости {salt['name_ru']} ({salt['formula']}) равно {Ksp_str}. Вычислите растворимость этой соли в ммоль/л. Ответ округлите до сотых."
    task_kk = f"{salt['name_kk']} ({salt['formula']}) ерігіштік көбейтіндісі {Ksp_str} тең. Осы тұздың ерігіштігін ммоль/л-де есептеңіз. Жауапты жүздікке дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }

def make_variant2(rng):
    salt = rng.choice(SALTS_AB2_VARIANT2)
    S = rng.uniform(0.1, 20)
    S = round(S, 4)
    s_mol = S / salt["M"]
    correct_Ksp = 4 * s_mol ** 3
    student_Ksp = 4 * S ** 3
    correct_str = format_scientific(correct_Ksp)
    student_str = format_scientific(student_Ksp)
    if correct_str == student_str:
        return make_variant2(rng)
    S_str = f"{S:.4f}".replace('.', ',')
    task_ru = f"Растворимость {salt['name_ru']} ({salt['formula']}) в воде составляет {S_str} г/л. Вычислите произведение растворимости этой соли. Ответ запишите в виде a·10^b, где a округлите до сотых."
    task_kk = f"{salt['name_kk']} ({salt['formula']}) судағы ерігіштігі {S_str} г/л. Осы тұздың ерігіштік көбейтіндісін есептеңіз. Жауапты a·10^b түрінде жазыңыз, мұндағы a жүздікке дейін дөңгелектенеді."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }

def variants():
    return [
        {
            "error_type": "incorrect_stoichiometry_coefficient",
            "error_ru": "Ученик не учёл стехиометрический коэффициент при концентрации аниона (взял концентрацию аниона равной s вместо 2s), что привело к формуле s = ∛(Ksp) вместо s = ∛(Ksp/4).",
            "make": make_variant1
        },
        {
            "error_type": "forgot_molar_mass_conversion",
            "error_ru": "Ученик не перевёл растворимость из г/л в моль/л, подставив в формулу Ksp значение в г/л.",
            "make": make_variant2
        }
    ]
