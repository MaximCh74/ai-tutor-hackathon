# Тема: интеграл от тригонометрической функции. Генератор написан deepseek-v4-pro по названию темы.
import math

_K1 = list(range(2, 51))
_K2 = [k for k in range(1, 61) if k % 4 != 0]

def _fmt(value: float) -> str:
    return f"{value:.2f}".replace('.', ',')

def make_indefinite(rng):
    k = rng.choice(_K1)
    task_ru = f"Найдите первообразную функции f(x)=sin({k}x). В ответе запишите F(x), добавьте произвольную постоянную C."
    task_kk = f"f(x)=sin({k}x) функциясының алғашқы функциясын табыңыз. Жауапқа F(x) жазып, кез келген тұрақты C қосыңыз."
    correct_answer = f"-cos({k}x)/{k} + C"
    student_answer = f"-cos({k}x) + C"
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }

def make_definite(rng):
    k = rng.choice(_K2)
    task_ru = f"Вычислите определённый интеграл ∫₀^(π/2) sin({k}x) dx. Ответ округлите до сотых."
    task_kk = f"Анықталған интегралды есептеңіз: ∫₀^(π/2) sin({k}x) dx. Жауапты жүздікке дейін дөңгелектеңіз."
    correct_value = (1 - math.cos(k * math.pi / 2)) / k
    student_value = (math.cos(k * math.pi / 2) - 1) / k
    correct_answer = _fmt(correct_value)
    student_answer = _fmt(student_value)
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }

def variants() -> list[dict]:
    return [
        {
            "error_type": "forgot_divide_by_coefficient",
            "error_ru": "Ученик забыл разделить на коэффициент при аргументе синуса.",
            "make": make_indefinite,
        },
        {
            "error_type": "wrong_antiderivative_sign",
            "error_ru": "Ученик перепутал знак первообразной синуса.",
            "make": make_definite,
        },
    ]
