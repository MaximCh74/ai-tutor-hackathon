# Тема: Математический маятник. Генератор написан deepseek-v4-pro по названию темы.
import math

def _fmt(x, n):
    return f"{x:.{n}f}".replace('.', ',')

def variants():
    def make_missing_2pi(rng):
        L_cm = rng.randint(40, 120)
        g = 9.8
        L_m = L_cm / 100.0
        correct_period = 2 * math.pi * math.sqrt(L_m / g)
        student_period = math.sqrt(L_m / g)
        return {
            "task_ru": f"Математический маятник длиной {L_cm} см совершает малые колебания. Ускорение свободного падения считайте равным 9,8 м/с². Найдите период колебаний (в секундах), округлив до десятых.",
            "task_kk": f"Ұзындығы {L_cm} см математикалық маятник кіші тербелістер жасайды. Еркін түсу үдеуін 9,8 м/с² деп алыңыз. Тербеліс периодын (секундпен) табыңыз, ондыққа дейін дөңгелектеңіз.",
            "correct_answer": _fmt(correct_period, 1),
            "student_answer": _fmt(student_period, 1),
        }

    def make_period_frequency_swap(rng):
        t = rng.randint(20, 60)
        N = rng.randint(5, 15)
        T = t / N
        nu = N / t
        return {
            "task_ru": f"Математический маятник за {t} с совершает {N} полных колебаний. Определите период колебаний маятника (в секундах), округлив до сотых.",
            "task_kk": f"Математикалық маятник {t} с ішінде {N} толық тербеліс жасайды. Маятниктің тербеліс периодын (секундпен) анықтаңыз, жүздікке дейін дөңгелектеңіз.",
            "correct_answer": _fmt(T, 2),
            "student_answer": _fmt(nu, 2),
        }

    return [
        {
            "error_type": "missing_2pi_period",
            "error_ru": "Ученик забыл умножить на 2π при вычислении периода по формуле.",
            "make": make_missing_2pi,
        },
        {
            "error_type": "period_frequency_swap",
            "error_ru": "Ученик перепутал период и частоту, вычислив частоту вместо периода.",
            "make": make_period_frequency_swap,
        }
    ]
