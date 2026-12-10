# Тема: Степень диссоциации слабого электролита. Генератор написан deepseek-v4-pro по названию темы.
import random


def _fmt_num(x, digits):
    return f"{x:.{digits}f}".replace('.', ',')


def make_variant1(rng):
    C = round(rng.uniform(0.100, 0.500), 3)
    alpha_percent = rng.randint(1, 10)
    correct = round(C * alpha_percent / 100, 3)
    student = round(C * alpha_percent, 3)

    C_str = _fmt_num(C, 3)
    correct_str = _fmt_num(correct, 3)
    student_str = _fmt_num(student, 3)

    task_ru = (
        f"Водный раствор уксусной кислоты CH₃COOH имеет молярную концентрацию {C_str} моль/л. "
        f"Степень диссоциации кислоты равна {alpha_percent}%. "
        f"Найдите концентрацию ионов водорода [H⁺] (моль/л). Ответ округлите до тысячных."
    )
    task_kk = (
        f"Сірке қышқылы CH₃COOH сулы ерітіндісінің молярлық концентрациясы {C_str} моль/л. "
        f"Қышқылдың диссоциациялану дәрежесі {alpha_percent}% тең. "
        f"Сутек иондарының концентрациясын [H⁺] (моль/л) табыңыз. Жауапты мыңдық үлестерге дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }


def make_variant2(rng):
    alpha_dol = round(rng.uniform(0.05, 0.25), 4)
    C = round(rng.uniform(0.100, 0.500), 3)
    Kd = round(alpha_dol**2 * C / (1 - alpha_dol), 5)

    correct_alpha_percent = alpha_dol * 100
    correct = round(correct_alpha_percent, 1)
    student = round(alpha_dol, 3)

    Kd_str = _fmt_num(Kd, 5)
    C_str = _fmt_num(C, 3)
    correct_str = _fmt_num(correct, 1)
    student_str = _fmt_num(student, 3)

    task_ru = (
        f"Для слабого электролита HA в водном растворе константа диссоциации Kд = {Kd_str} (моль/л), "
        f"а начальная концентрация C = {C_str} моль/л. "
        f"Найдите степень диссоциации α (в процентах). Ответ округлите до десятых."
    )
    task_kk = (
        f"Әлсіз электролит HA сулы ерітіндісінде диссоциациялану константасы Kд = {Kd_str} (моль/л), "
        f"ал бастапқы концентрациясы C = {C_str} моль/л. "
        f"Диссоциациялану дәрежесін α (пайызбен) табыңыз. Жауапты ондық таңбаға дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str
    }


def variants():
    return [
        {
            "error_type": "percent_not_converted_to_fraction",
            "error_ru": "Ученик не перевёл проценты в десятичную дробь при вычислении концентрации ионов.",
            "make": make_variant1
        },
        {
            "error_type": "forgot_to_multiply_by_100",
            "error_ru": "Ученик нашёл степень диссоциации в долях, но не умножил на 100 для перевода в проценты.",
            "make": make_variant2
        }
    ]
