# Тема: законы Фарадея. Генератор написан deepseek-v4-pro по названию темы.
import random

F = 96500.0
V_M = 22.4

METALS_1 = [
    {"name_ru": "меди(II)", "name_kk": "мыс(II)", "M": 63.55, "n": 2},
    {"name_ru": "серебра(I)", "name_kk": "күміс(I)", "M": 107.87, "n": 1},
    {"name_ru": "цинка(II)", "name_kk": "мырыш(II)", "M": 65.38, "n": 2},
    {"name_ru": "алюминия(III)", "name_kk": "алюминий(III)", "M": 26.98, "n": 3},
    {"name_ru": "никеля(II)", "name_kk": "никель(II)", "M": 58.69, "n": 2},
    {"name_ru": "олова(II)", "name_kk": "қалайы(II)", "M": 118.71, "n": 2},
]

PAIRS_3 = [
    {
        "name1_ru": "меди(II)", "name2_ru": "серебра(I)",
        "metal1_ru": "меди", "metal2_ru": "серебра",
        "name1_kk": "мыс(II)", "name2_kk": "күміс(I)",
        "metal1_kk": "мыс", "metal2_kk": "күміс",
        "M1": 63.55, "n1": 2, "M2": 107.87, "n2": 1,
    },
    {
        "name1_ru": "цинка(II)", "name2_ru": "серебра(I)",
        "metal1_ru": "цинка", "metal2_ru": "серебра",
        "name1_kk": "мырыш(II)", "name2_kk": "күміс(I)",
        "metal1_kk": "мырыш", "metal2_kk": "күміс",
        "M1": 65.38, "n1": 2, "M2": 107.87, "n2": 1,
    },
    {
        "name1_ru": "никеля(II)", "name2_ru": "серебра(I)",
        "metal1_ru": "никеля", "metal2_ru": "серебра",
        "name1_kk": "никель(II)", "name2_kk": "күміс(I)",
        "metal1_kk": "никель", "metal2_kk": "күміс",
        "M1": 58.69, "n1": 2, "M2": 107.87, "n2": 1,
    },
    {
        "name1_ru": "железа(II)", "name2_ru": "серебра(I)",
        "metal1_ru": "железа", "metal2_ru": "серебра",
        "name1_kk": "темір(II)", "name2_kk": "күміс(I)",
        "metal1_kk": "темір", "metal2_kk": "күміс",
        "M1": 55.85, "n1": 2, "M2": 107.87, "n2": 1,
    },
    {
        "name1_ru": "меди(II)", "name2_ru": "золота(III)",
        "metal1_ru": "меди", "metal2_ru": "золота",
        "name1_kk": "мыс(II)", "name2_kk": "алтын(III)",
        "metal1_kk": "мыс", "metal2_kk": "алтын",
        "M1": 63.55, "n1": 2, "M2": 196.97, "n2": 3,
    },
    {
        "name1_ru": "цинка(II)", "name2_ru": "золота(III)",
        "metal1_ru": "цинка", "metal2_ru": "золота",
        "name1_kk": "мырыш(II)", "name2_kk": "алтын(III)",
        "metal1_kk": "мырыш", "metal2_kk": "алтын",
        "M1": 65.38, "n1": 2, "M2": 196.97, "n2": 3,
    },
]

def _fmt(value, decimals):
    return f"{value:.{decimals}f}".replace('.', ',')

def _make_v1(rng):
    met = rng.choice(METALS_1)
    I = rng.randint(1, 5)
    t = rng.randint(20, 180)
    correct_mass = met["M"] * I * t * 60.0 / (met["n"] * F)
    student_mass = met["M"] * I * t / (met["n"] * F)
    task_ru = (
        f"Через водный раствор соли {met['name_ru']} пропускали постоянный ток силой {I} А "
        f"в течение {t} мин. Вычислите массу металла, выделившегося на катоде. "
        "Ответ дайте в граммах, округлите до сотых."
    )
    task_kk = (
        f"{met['name_kk']} тұзының сулы ерітіндісі арқылы {t} минут бойы {I} А тұрақты ток өткізілді. "
        "Катодта бөлінген металдың массасын есептеңіз. "
        "Жауапты граммен, жүздікке дейін дөңгелектеп беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct_mass, 2),
        "student_answer": _fmt(student_mass, 2),
    }

def _make_v2(rng):
    I = rng.randint(1, 5)
    t = rng.randint(20, 180)
    correct_vol = V_M * I * t * 60.0 / (4.0 * F)
    student_vol = V_M * I * t * 60.0 / (2.0 * F)
    task_ru = (
        f"При электролизе водного раствора щелочи через раствор пропускали ток силой {I} А "
        f"в течение {t} мин. Какой объём кислорода (н.у.) выделится на аноде? "
        "Ответ дайте в литрах, округлите до сотых."
    )
    task_kk = (
        f"Сілтінің сулы ерітіндісін электролиздеу кезінде ерітіндіден {t} минут бойы {I} А ток өтті. "
        "Анодта бөлінетін оттегінің көлемі (қ.ж.) қанша? "
        "Жауапты литрмен, жүздікке дейін дөңгелектеп беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct_vol, 2),
        "student_answer": _fmt(student_vol, 2),
    }

def _make_v3(rng):
    pair = rng.choice(PAIRS_3)
    m1 = rng.randint(1, 10)
    correct_mass = m1 * pair["M2"] * pair["n1"] / (pair["M1"] * pair["n2"])
    student_mass = m1 * pair["M2"] / pair["M1"]
    task_ru = (
        f"Через два последовательно соединенных электролизера с растворами солей "
        f"{pair['name1_ru']} и {pair['name2_ru']} пропускали одинаковый ток. "
        f"За время электролиза на катоде первого электролизера выделилось {m1} г {pair['metal1_ru']}. "
        f"Какая масса {pair['metal2_ru']} выделилась на катоде второго электролизера? "
        "Ответ дайте в граммах, округлите до десятых."
    )
    task_kk = (
        f"Бірінші электролизерде {pair['name1_kk']} тұзының, екіншісінде {pair['name2_kk']} тұзының ерітіндісі бар "
        "екі электролизер тізбектей жалғанған. Бірдей ток өткенде бірінші электролизер катодында "
        f"{m1} г {pair['metal1_kk']} бөлінді. Екінші электролизер катодында қанша грамм {pair['metal2_kk']} бөлінді? "
        "Жауапты граммен, ондыққа дейін дөңгелектеп беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct_mass, 1),
        "student_answer": _fmt(student_mass, 1),
    }

def variants():
    return [
        {
            "error_type": "time_not_converted_to_seconds",
            "error_ru": "Ученик не перевёл минуты в секунды при расчёте времени электролиза.",
            "make": _make_v1,
        },
        {
            "error_type": "wrong_electron_number_oxygen",
            "error_ru": "Ученик взял неверное количество электронов на молекулу кислорода.",
            "make": _make_v2,
        },
        {
            "error_type": "atomic_mass_instead_of_equivalent",
            "error_ru": "Ученик использовал атомные массы вместо эквивалентных масс при сравнении по второму закону Фарадея.",
            "make": _make_v3,
        },
    ]
