# Тема: Моляльность раствора. Генератор написан deepseek-v4-pro по названию темы.
import random
import decimal

def format_number(value, digits=1):
    """Округляет число до указанного количества знаков после запятой и возвращает строку с запятой."""
    d = decimal.Decimal(str(value)).quantize(decimal.Decimal('0.' + '0'*digits), rounding=decimal.ROUND_HALF_UP)
    s = str(d)
    return s.replace('.', ',')

def make_variant1(rng):
    while True:
        M = rng.randint(50, 150)
        m_solute = rng.randint(10, 60)
        m_solution = rng.randint(m_solute + 20, 500)
        mass_solvent = m_solution - m_solute
        molality_correct = (m_solute / M) * (1000 / mass_solvent)
        molality_wrong = (m_solute / M) * (1000 / m_solution)
        correct_str = format_number(molality_correct, 1)
        wrong_str = format_number(molality_wrong, 1)
        if correct_str != wrong_str:
            break
    task_ru = f"Раствор содержит {m_solute} г вещества (молярная масса {M} г/моль), общая масса раствора {m_solution} г. Вычислите моляльность раствора (моль/кг). Ответ округлите до десятых и запишите без единиц."
    task_kk = f"Ерітіндіде {m_solute} г зат бар (молярлық массасы {M} г/моль), ерітіндінің жалпы массасы {m_solution} г. Ерітіндінің молялдығын (моль/кг) есептеңіз. Жауапты ондыққа дейін дөңгелектеп, бірліксіз жазыңыз."
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": correct_str, "student_answer": wrong_str}

def make_variant2(rng):
    while True:
        M = rng.randint(40, 200)
        m_solvent_g = rng.randint(100, 500)
        molality = round(rng.uniform(0.1, 2.0), 1)
        n_correct = molality * (m_solvent_g / 1000)
        mass_correct = n_correct * M
        n_wrong = molality * m_solvent_g
        mass_wrong = n_wrong * M
        correct_str = format_number(mass_correct, 1)
        wrong_str = format_number(mass_wrong, 1)
        if correct_str != wrong_str:
            break
    molality_str = str(molality).replace('.', ',')
    task_ru = f"Сколько граммов соли (молярная масса {M} г/моль) необходимо растворить в {m_solvent_g} г воды, чтобы получить раствор с моляльностью {molality_str} моль/кг? Ответ дайте в граммах, округлив до десятых."
    task_kk = f"Молярлық массасы {M} г/моль тұздың қанша грамын {m_solvent_g} г суда еріту керек, молялдығы {molality_str} моль/кг ерітінді алу үшін? Жауапты граммен, ондыққа дейін дөңгелектеп беріңіз."
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": correct_str, "student_answer": wrong_str}

def variants():
    return [
        {
            "error_type": "molality_uses_total_mass_instead_of_solvent_mass",
            "error_ru": "Ученик использовал массу всего раствора вместо массы растворителя при расчёте моляльности.",
            "make": make_variant1,
        },
        {
            "error_type": "molality_forgot_to_convert_solvent_mass_to_kg",
            "error_ru": "Ученик подставил массу растворителя в граммах, забыв перевести её в килограммы, при расчёте количества вещества.",
            "make": make_variant2,
        }
    ]
