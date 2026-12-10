# Тема: Закон Джоуля — Ленца. Генератор написан deepseek-v4-pro по названию темы.
import random

def variants():
    def make_time_unit_error(rng):
        I = rng.randint(1, 10)
        R = rng.randint(1, 20)
        t_min = rng.randint(1, 30)
        t_s = 60 * t_min
        Q_correct = I * I * R * t_s
        Q_student = I * I * R * t_min
        return {
            "task_ru": f"По проводнику с сопротивлением {R} Ом течёт ток силой {I} А. Какое количество теплоты выделится в проводнике за {t_min} мин? Ответ дайте в джоулях, округлив до целого числа.",
            "task_kk": f"Кедергісі {R} Ом өткізгіштен {I} А ток өтіп тұр. Өткізгіште {t_min} минут ішінде қанша жылу мөлшері бөлінеді? Жауапты джоульмен, бүтін санға дейін дөңгелектеп беріңіз.",
            "correct_answer": str(Q_correct),
            "student_answer": str(Q_student),
        }

    def make_power_energy_error(rng):
        P = rng.randint(1, 20) * 100
        t_min = rng.randint(1, 30)
        t_s = 60 * t_min
        Q_correct = P * t_s
        Q_student = P
        return {
            "task_ru": f"Электроприбор мощностью {P} Вт работает {t_min} мин. Какое количество теплоты он выделит за это время? Ответ дайте в джоулях, округлив до целого числа.",
            "task_kk": f"Қуаты {P} Вт электр құралы {t_min} минут жұмыс істейді. Осы уақыт ішінде ол қанша жылу мөлшерін бөледі? Жауапты джоульмен, бүтін санға дейін дөңгелектеп беріңіз.",
            "correct_answer": str(Q_correct),
            "student_answer": str(Q_student),
        }

    return [
        {
            "error_type": "time_unit_conversion",
            "error_ru": "Ученик не перевёл время из минут в секунды и подставил минуты в формулу Q = I²Rt.",
            "make": make_time_unit_error,
        },
        {
            "error_type": "confused_power_and_energy",
            "error_ru": "Ученик перепутал мощность и энергию: записал в ответ мощность, не умножив её на время.",
            "make": make_power_energy_error,
        },
    ]
