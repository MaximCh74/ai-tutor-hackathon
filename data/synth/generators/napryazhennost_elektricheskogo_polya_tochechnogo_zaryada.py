# Тема: Напряжённость электрического поля точечного заряда. Генератор написан deepseek-v4-pro по названию темы.
import math

def _round_half_up(x):
    return int(math.floor(x + 0.5))

def variants():
    def make1(rng):
        q_list = list(range(2, 21, 2))
        r_list = list(range(10, 61, 5))
        q = rng.choice(q_list)
        r = rng.choice(r_list)
        correct = _round_half_up(90000 * q / (r * r))
        wrong = _round_half_up(900 * q / r)
        task_ru = f"Найдите напряжённость электрического поля точечного заряда {q} нКл на расстоянии {r} см от него. Ответ выразите в Н/Кл и округлите до целого."
        task_kk = f"{q} нКл нүктелік зарядтың өзінен {r} см қашықтықтағы электр өрісінің кернеулігін табыңыз. Жауапты Н/Кл-мен беріп, бүтінге дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(wrong)
        }

    def make2(rng):
        q_list = list(range(2, 21, 2))
        r_target_list = list(range(10, 61, 5))
        q = rng.choice(q_list)
        r_target = rng.choice(r_target_list)
        E_float = 90000 * q / (r_target * r_target)
        E = _round_half_up(E_float)
        correct = _round_half_up(300 * math.sqrt(q / E))
        wrong = _round_half_up(900 * q / E)
        task_ru = f"На каком расстоянии от точечного заряда {q} нКл напряжённость электрического поля равна {E} Н/Кл? Ответ выразите в сантиметрах и округлите до целого."
        task_kk = f"{q} нКл нүктелік зарядтың электр өрісінің кернеулігі {E} Н/Кл болатын қашықтықты табыңыз. Жауапты сантиметрмен беріп, бүтінге дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(wrong)
        }

    return [
        {
            "error_type": "forgot_square_distance",
            "error_ru": "Ученик забыл возвести расстояние в квадрат, то есть использовал формулу потенциала вместо формулы напряжённости.",
            "make": make1
        },
        {
            "error_type": "forgot_square_root",
            "error_ru": "Ученик не извлёк квадратный корень при выражении расстояния из формулы напряжённости.",
            "make": make2
        }
    ]
