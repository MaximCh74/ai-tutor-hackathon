# Тема: Закон преломления света. Генератор написан deepseek-v4-pro по названию темы.
import math

def _fmt(x, digits):
    return f"{x:.{digits}f}".replace(".", ",")

def _make_variant1(rng):
    n_options = [1.3, 1.4, 1.5, 1.6, 1.7, 1.8]
    alpha = rng.randint(10, 30)
    n = rng.choice(n_options)
    sin_alpha = math.sin(math.radians(alpha))
    beta = math.degrees(math.asin(sin_alpha / n))
    beta_wrong = math.degrees(math.asin(n * sin_alpha))
    n_fmt = _fmt(n, 1)
    task_ru = (
        f"Луч света переходит из воздуха в среду с показателем преломления {n_fmt}. "
        f"Угол падения α = {alpha}°. Найдите угол преломления в градусах и округлите до десятых."
    )
    task_kk = (
        f"Жарық сәулесі ауадан сыну көрсеткіші {n_fmt} болатын ортаға өтеді. "
        f"Түсу бұрышы α = {alpha}°. Сыну бұрышын градуспен тауып, ондыққа дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(beta, 1),
        "student_answer": _fmt(beta_wrong, 1),
    }

def _make_variant2(rng):
    alpha = rng.randint(40, 80)
    beta = rng.randint(10, alpha - 10)
    n = math.sin(math.radians(alpha)) / math.sin(math.radians(beta))
    n_wrong = 1 / n
    task_ru = (
        f"Луч света переходит из воздуха в неизвестную среду. Угол падения α = {alpha}°, "
        f"угол преломления β = {beta}°. Найдите показатель преломления среды относительно воздуха. "
        f"Ответ округлите до сотых."
    )
    task_kk = (
        f"Жарық сәулесі ауадан белгісіз ортаға өтеді. Түсу бұрышы α = {alpha}°, "
        f"сыну бұрышы β = {beta}°. Ауаға қатысты ортаның сыну көрсеткішін табыңыз. "
        f"Жауапты жүздікке дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(n, 2),
        "student_answer": _fmt(n_wrong, 2),
    }

def variants():
    return [
        {
            "error_type": "swapped_refractive_indices_angle",
            "error_ru": "Ученик перепутал показатели преломления и использовал формулу sin β = n sin α вместо sin β = sin α / n.",
            "make": _make_variant1,
        },
        {
            "error_type": "reciprocal_refractive_index",
            "error_ru": "Ученик перепутал числитель и знаменатель и вычислил n = sin β / sin α вместо n = sin α / sin β.",
            "make": _make_variant2,
        },
    ]
