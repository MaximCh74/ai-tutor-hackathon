# Тема: Закон Архимеда. Генератор написан deepseek-v4-pro по названию темы.
def variants():
    return [
        {
            "error_type": "forgot_g",
            "error_ru": "Ученик вычислил массу вытесненной жидкости, забыв умножить на ускорение свободного падения.",
            "make": make_variant1
        },
        {
            "error_type": "used_above_water_fraction",
            "error_ru": "Ученик перепутал доли: взял часть объема над водой вместо погруженной.",
            "make": make_variant2
        }
    ]

def make_variant1(rng):
    V_cm3 = rng.randint(200, 800)
    rho = rng.randint(900, 1200)
    g = 10
    V_m3 = V_cm3 / 1_000_000
    correct_F = rho * g * V_m3
    correct_answer = format_number(correct_F, 1)
    student_F = rho * V_m3
    student_answer = format_number(student_F, 1)
    
    task_ru = f"Тело объемом {V_cm3} см³ полностью погружено в жидкость плотностью {rho} кг/м³. " \
              f"Найдите силу Архимеда, действующую на тело. Ускорение свободного падения g = 10 м/с². " \
              f"Ответ дайте в ньютонах и округлите до десятых."
    task_kk = f"Көлемі {V_cm3} см³ болатын дене тығыздығы {rho} кг/м³ сұйықтыққа толық батырылған. " \
              f"Денеге әсер ететін Архимед күшін табыңыз. Еркін түсу үдеуі g = 10 м/с². " \
              f"Жауапты ньютонмен беріңіз және ондық үлеске дейін дөңгелектеңіз."
    
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer
    }

def make_variant2(rng):
    rho = rng.randint(800, 1200)
    n = rng.randint(20, 80)
    while n == 50:
        n = rng.randint(20, 80)
    correct_density = int(rho * n / 100 + 0.5)
    student_density = int(rho * (100 - n) / 100 + 0.5)
    correct_answer = str(correct_density)
    student_answer = str(student_density)
    
    task_ru = f"Тело плавает в жидкости плотностью {rho} кг/м³, причем объем погруженной части составляет {n}% от всего объема тела. " \
              f"Найдите плотность тела. Ответ дайте в кг/м³ и округлите до целых."
    task_kk = f"Дене тығыздығы {rho} кг/м³ сұйықтықта жүзіп жүр, батырылған бөлігінің көлемі дене көлемінің {n}% құрайды. " \
              f"Дененің тығыздығын табыңыз. Жауапты кг/м³-пен беріңіз және бүтінге дейін дөңгелектеңіз."
    
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer
    }

def format_number(value, digits):
    factor = 10 ** digits
    rounded = int(value * factor + 0.5) / factor
    return f"{rounded:.{digits}f}".replace('.', ',')
