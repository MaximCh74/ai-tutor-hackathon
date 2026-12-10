# Тема: Растворимость соли в присутствии общего иона. Генератор написан deepseek-v4-pro по названию темы.
import math

SALTS_1 = [
    {"name_ru": "хлорида серебра(I)", "name_kk": "күміс(I) хлориді", "formula": "AgCl", "Ksp": 1.8e-10, "solution_ru": "NaCl", "solution_kk": "NaCl"},
    {"name_ru": "сульфата бария", "name_kk": "барий сульфаты", "formula": "BaSO4", "Ksp": 1.1e-10, "solution_ru": "Na₂SO₄", "solution_kk": "Na₂SO₄"},
    {"name_ru": "хлорида меди(I)", "name_kk": "мыс(I) хлориді", "formula": "CuCl", "Ksp": 1.2e-6, "solution_ru": "NaCl", "solution_kk": "NaCl"},
    {"name_ru": "хлорида таллия(I)", "name_kk": "таллий(I) хлориді", "formula": "TlCl", "Ksp": 1.7e-4, "solution_ru": "NaCl", "solution_kk": "NaCl"},
    {"name_ru": "сульфата стронция", "name_kk": "стронций сульфаты", "formula": "SrSO4", "Ksp": 3.2e-7, "solution_ru": "Na₂SO₄", "solution_kk": "Na₂SO₄"},
    {"name_ru": "сульфата свинца(II)", "name_kk": "қорғасын(II) сульфаты", "formula": "PbSO4", "Ksp": 1.6e-8, "solution_ru": "Na₂SO₄", "solution_kk": "Na₂SO₄"},
    {"name_ru": "хромата бария", "name_kk": "барий хроматы", "formula": "BaCrO4", "Ksp": 1.2e-10, "solution_ru": "Na₂CrO₄", "solution_kk": "Na₂CrO₄"},
]

SALTS_2 = [
    {"name_ru": "иодида свинца(II)", "name_kk": "қорғасын(II) йодиді", "formula": "PbI2", "Ksp": 7.1e-9, "solution_ru": "KI", "solution_kk": "KI"},
    {"name_ru": "хлорида свинца(II)", "name_kk": "қорғасын(II) хлориді", "formula": "PbCl2", "Ksp": 1.6e-5, "solution_ru": "NaCl", "solution_kk": "NaCl"},
    {"name_ru": "фторида магния", "name_kk": "магний фториді", "formula": "MgF2", "Ksp": 6.4e-9, "solution_ru": "NaF", "solution_kk": "NaF"},
    {"name_ru": "фторида бария", "name_kk": "барий фториді", "formula": "BaF2", "Ksp": 1.7e-6, "solution_ru": "NaF", "solution_kk": "NaF"},
    {"name_ru": "бромида свинца(II)", "name_kk": "қорғасын(II) бромиді", "formula": "PbBr2", "Ksp": 4.6e-6, "solution_ru": "NaBr", "solution_kk": "NaBr"},
    {"name_ru": "гидроксида кальция", "name_kk": "кальций гидроксиді", "formula": "Ca(OH)2", "Ksp": 5.5e-6, "solution_ru": "NaOH", "solution_kk": "NaOH"},
    {"name_ru": "фторида стронция", "name_kk": "стронций фториді", "formula": "SrF2", "Ksp": 2.5e-9, "solution_ru": "NaF", "solution_kk": "NaF"},
]

CONCENTRATIONS_1 = [(0.01, "0,01"), (0.02, "0,02"), (0.05, "0,05"), (0.1, "0,1"), (0.2, "0,2"), (0.5, "0,5"), (1.0, "1")]
CONCENTRATIONS_2 = [(0.01, "0,01"), (0.02, "0,02"), (0.05, "0,05"), (0.1, "0,1"), (0.2, "0,2"), (0.5, "0,5")]

def format_ksp(val):
    s = f"{val:.1e}"
    mantissa, exp = s.split('e')
    mantissa = mantissa.replace('.', ',')
    exp_int = int(exp)
    superscript_map = {'-': '⁻', '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'}
    sup_exp = ''.join(superscript_map[ch] for ch in str(exp_int))
    return f"{mantissa}·10{sup_exp}"

def make_variant1(rng):
    while True:
        salt = rng.choice(SALTS_1)
        conc_value, conc_str = rng.choice(CONCENTRATIONS_1)
        Ksp = salt["Ksp"]
        C = conc_value
        s_correct_mol = Ksp / C
        s_correct_nmol = s_correct_mol * 1e9
        correct_answer = format(s_correct_nmol, ".1f").replace('.', ',')
        s_wrong_mol = math.sqrt(Ksp)
        s_wrong_nmol = s_wrong_mol * 1e9
        student_answer = format(s_wrong_nmol, ".1f").replace('.', ',')
        if correct_answer != student_answer:
            break
    ksp_str = format_ksp(Ksp)
    task_ru = f"Вычислите растворимость {salt['name_ru']} (в нмоль/л, округлите до десятых) в {conc_str} М растворе {salt['solution_ru']}, если ПР({salt['formula']}) = {ksp_str}."
    task_kk = f"Ерігіштікті есептеңіз {salt['name_kk']} (нмоль/л, ондыққа дейін дөңгелектеңіз) {conc_str} М {salt['solution_kk']} ерітіндісінде, егер ПР({salt['formula']}) = {ksp_str}."
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": correct_answer, "student_answer": student_answer}

def make_variant2(rng):
    while True:
        salt = rng.choice(SALTS_2)
        conc_value, conc_str = rng.choice(CONCENTRATIONS_2)
        Ksp = salt["Ksp"]
        C = conc_value
        s_correct_mol = Ksp / (C ** 2)
        s_correct_umol = s_correct_mol * 1e6
        correct_answer = format(s_correct_umol, ".2f").replace('.', ',')
        s_wrong_mol = Ksp / C
        s_wrong_umol = s_wrong_mol * 1e6
        student_answer = format(s_wrong_umol, ".2f").replace('.', ',')
        if correct_answer != student_answer:
            break
    ksp_str = format_ksp(Ksp)
    task_ru = f"Вычислите растворимость {salt['name_ru']} (в мкмоль/л, округлите до сотых) в {conc_str} М растворе {salt['solution_ru']}, если ПР({salt['formula']}) = {ksp_str}."
    task_kk = f"Ерігіштікті есептеңіз {salt['name_kk']} (мкмоль/л, жүздікке дейін дөңгелектеңіз) {conc_str} М {salt['solution_kk']} ерітіндісінде, егер ПР({salt['formula']}) = {ksp_str}."
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": correct_answer, "student_answer": student_answer}

def variants():
    return [
        {
            "error_type": "ignore_common_ion",
            "error_ru": "Ученик вычислил растворимость в чистой воде, не учтя присутствие общего иона.",
            "make": make_variant1
        },
        {
            "error_type": "forget_stoichiometry",
            "error_ru": "Ученик забыл возвести концентрацию общего иона в степень, соответствующую стехиометрическому коэффициенту.",
            "make": make_variant2
        }
    ]
