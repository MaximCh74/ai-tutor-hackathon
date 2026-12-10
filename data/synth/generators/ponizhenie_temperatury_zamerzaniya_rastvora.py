# Тема: Понижение температуры замерзания раствора. Генератор написан deepseek-v4-pro по названию темы.
import random

K_F = 1.86

SALTS = [
    ("NaCl", 58.44, 2),
    ("KCl", 74.55, 2),
    ("CaCl2", 110.98, 3),
    ("Na2SO4", 142.04, 3),
    ("MgSO4", 120.37, 2)
]

def variants() -> list[dict]:
    return [
        {
            "error_type": "ignored_vant_hoff_factor",
            "error_ru": "Не учтён изотонический коэффициент (i) при расчёте понижения температуры замерзания раствора электролита.",
            "make": make_freezing_point_depression_electrolyte
        },
        {
            "error_type": "used_solution_mass_instead_of_solvent",
            "error_ru": "В расчёте моляльности использована масса раствора вместо массы растворителя.",
            "make": make_molar_mass_from_freezing_point
        }
    ]

def make_freezing_point_depression_electrolyte(rng: random.Random) -> dict:
    formula, molar_mass, vanthoff = rng.choice(SALTS)
    m_salt = rng.randint(2, 15)
    m_water = rng.randint(100, 300)
    n = m_salt / molar_mass
    molality = n / (m_water / 1000)
    delta_correct = vanthoff * K_F * molality
    delta_wrong = 1 * K_F * molality
    while round(delta_wrong, 1) == round(delta_correct, 1):
        formula, molar_mass, vanthoff = rng.choice(SALTS)
        m_salt = rng.randint(2, 15)
        m_water = rng.randint(100, 300)
        n = m_salt / molar_mass
        molality = n / (m_water / 1000)
        delta_correct = vanthoff * K_F * molality
        delta_wrong = 1 * K_F * molality
    correct = round(delta_correct, 1)
    wrong = round(delta_wrong, 1)
    correct_str = f"{correct}".replace('.', ',')
    wrong_str = f"{wrong}".replace('.', ',')
    task_ru = (f"В {m_water} г воды растворили {m_salt} г {formula}. "
               f"Считая, что соль диссоциирует полностью, рассчитайте понижение "
               f"температуры замерзания раствора (в °C). Криоскопическая постоянная "
               f"воды равна 1,86 K·кг/моль. Ответ округлите до десятых.")
    task_kk = (f"{m_water} г суда {m_salt} г {formula} ерітілді. "
               f"Тұз толық диссоциацияланады деп есептеп, ерітіндінің қату "
               f"температурасының төмендеуін (°C) есептеңіз. Судың криоскопиялық "
               f"тұрақтысы 1,86 K·кг/моль. Жауапты ондыққа дейін дөңгелектеңіз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str
    }

def make_molar_mass_from_freezing_point(rng: random.Random) -> dict:
    m_solute = rng.randint(5, 20)
    m_solvent = rng.randint(100, 250)
    delta_T = round(rng.uniform(0.3, 1.5), 1)
    m_solvent_kg = m_solvent / 1000
    M_correct = K_F * m_solute / (delta_T * m_solvent_kg)
    m_solution = m_solute + m_solvent
    M_wrong = K_F * m_solute / (delta_T * (m_solution / 1000))
    correct = round(M_correct, 1)
    wrong = round(M_wrong, 1)
    while correct == wrong:
        m_solute = rng.randint(5, 20)
        m_solvent = rng.randint(100, 250)
        delta_T = round(rng.uniform(0.3, 1.5), 1)
        m_solvent_kg = m_solvent / 1000
        M_correct = K_F * m_solute / (delta_T * m_solvent_kg)
        m_solution = m_solute + m_solvent
        M_wrong = K_F * m_solute / (delta_T * (m_solution / 1000))
        correct = round(M_correct, 1)
        wrong = round(M_wrong, 1)
    correct_str = f"{correct}".replace('.', ',')
    wrong_str = f"{wrong}".replace('.', ',')
    delta_T_str = f"{delta_T}".replace('.', ',')
    task_ru = (f"При растворении {m_solute} г неэлектролита в {m_solvent} г воды "
               f"температура замерзания раствора понизилась на {delta_T_str}°C. "
               f"Рассчитайте молярную массу неэлектролита (г/моль). "
               f"Криоскопическая постоянная воды равна 1,86 K·кг/моль. "
               f"Ответ округлите до десятых.")
    task_kk = (f"{m_solute} г бейэлектролитті {m_solvent} г суда еріткенде "
               f"ерітіндінің қату температурасы {delta_T_str}°C-қа төмендеді. "
               f"Бейэлектролиттің молярлық массасын (г/моль) есептеңіз. "
               f"Судың криоскопиялық тұрақтысы 1,86 K·кг/моль. "
               f"Жауапты ондыққа дейін дөңгелектеңіз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str
    }
