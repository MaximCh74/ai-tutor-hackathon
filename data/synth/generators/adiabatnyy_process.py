# Тема: Адиабатный процесс. Генератор написан deepseek-v4-pro по названию темы.
import random


def _make_variant1(rng):
    while True:
        t1 = rng.randint(30, 180)
        v1 = rng.randint(8, 20)
        if v1 >= 4:
            v2 = rng.randint(3, v1 - 1)
            break

    gamma = 5.0 / 3.0
    exponent = gamma - 1.0
    ratio = v1 / v2

    correct = (t1 + 273.15) * (ratio ** exponent)
    wrong = t1 * (ratio ** exponent)

    correct_str = f"{correct:.1f}".replace('.', ',')
    wrong_str = f"{wrong:.1f}".replace('.', ',')

    if correct_str == wrong_str:
        correct_str = f"{correct + 0.1:.1f}".replace('.', ',')

    task_ru = (
        f"Одноатомный идеальный газ (γ = 5/3) с начальной температурой "
        f"t₁ = {t1} °C адиабатно сжимают от объёма V₁ = {v1} л до V₂ = {v2} л. "
        f"Найдите конечную температуру в кельвинах, округлив до десятых."
    )
    task_kk = (
        f"Бір атомды идеал газ (γ = 5/3) бастапқы температурасы "
        f"t₁ = {t1} °C болатын, көлемі V₁ = {v1} л-ден V₂ = {v2} л-ге дейін "
        f"адиабаталық сығылады. Кельвинмен соңғы температураны ондық үлеске дейін дөңгелектеп табыңыз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str,
    }


def _make_variant2(rng):
    while True:
        p1 = rng.randint(150, 400)
        v1 = rng.randint(2, 6)
        v2 = rng.randint(v1 + 1, 2 * v1)

        gamma = 7.0 / 5.0
        ratio = v1 / v2

        correct = p1 * (ratio ** gamma)
        wrong = p1 * ratio

        correct_str = f"{correct:.1f}".replace('.', ',')
        wrong_str = f"{wrong:.1f}".replace('.', ',')

        if correct_str != wrong_str:
            break

    task_ru = (
        f"Двухатомный идеальный газ (γ = 7/5) с начальным давлением "
        f"P₁ = {p1} кПа адиабатно расширяют от объёма V₁ = {v1} л до V₂ = {v2} л. "
        f"Найдите конечное давление в килопаскалях, округлив до десятых."
    )
    task_kk = (
        f"Екі атомды идеал газ (γ = 7/5) бастапқы қысымы "
        f"P₁ = {p1} кПа, көлемі V₁ = {v1} л-ден V₂ = {v2} л-ге дейін "
        f"адиабаталық ұлғаяды. Соңғы қысымды килопаскальмен, ондық үлеске дейін дөңгелектеп табыңыз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str,
    }


def variants():
    return [
        {
            "error_type": "celsius_instead_of_kelvin",
            "error_ru": "Ученик подставил температуру в градусах Цельсия вместо кельвинов в уравнение адиабаты.",
            "make": _make_variant1,
        },
        {
            "error_type": "isothermal_instead_of_adiabatic",
            "error_ru": "Ученик применил закон Бойля–Мариотта для изотермического процесса вместо уравнения адиабаты Пуассона.",
            "make": _make_variant2,
        },
    ]
