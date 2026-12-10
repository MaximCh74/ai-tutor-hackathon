# Тема: Период полураспада реакции второго порядка. Генератор написан deepseek-v4-pro по названию темы.
import math
import random


def _fmt(value: float, digits: int = 1) -> str:
    """Округляет число и форматирует с десятичной запятой."""
    return f"{value:.{digits}f}".replace(".", ",")


def _make_variant1(rng: random.Random) -> dict:
    """Прямая задача: найти период полураспада для реакции второго порядка.
    Ошибка: использование формулы для реакции первого порядка."""
    k_values = [0.05 + 0.05 * i for i in range(20)]   # 0.05, 0.10, ..., 1.00
    c0_values = [0.2 + 0.2 * i for i in range(10)]    # 0.2, 0.4, ..., 2.0
    while True:
        k = rng.choice(k_values)
        c0 = rng.choice(c0_values)
        t_correct = 1.0 / (k * c0)
        t_wrong = math.log(2) / k
        correct_str = _fmt(t_correct, 1)
        wrong_str = _fmt(t_wrong, 1)
        if correct_str != wrong_str:
            break

    task_ru = (
        f"Для реакции второго порядка с константой скорости k = {k:.2f} л/(моль·с) "
        f"и начальной концентрацией реагента C0 = {c0:.1f} моль/л рассчитайте "
        f"период полураспада (в секундах). Ответ округлите до десятых."
    )
    task_kk = (
        f"Екінші ретті реакция үшін жылдамдық константасы k = {k:.2f} л/(моль·с) "
        f"және реагенттің бастапқы концентрациясы C0 = {c0:.1f} моль/л болғанда "
        f"жартылай ыдырау периодын (секундпен) есептеңіз. Жауапты ондыққа дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str,
    }


def _make_variant2(rng: random.Random) -> dict:
    """Задача на перевод единиц: ответ требуется в минутах, но ученик оставляет секунды."""
    k_values = [0.01 + 0.01 * i for i in range(15)]   # 0.01, 0.02, ..., 0.15
    c0_values = [0.5 + 0.5 * i for i in range(10)]    # 0.5, 1.0, ..., 5.0
    while True:
        k = rng.choice(k_values)
        c0 = rng.choice(c0_values)
        t_sec = 1.0 / (k * c0)
        t_min = t_sec / 60.0
        correct_str = _fmt(t_min, 1)
        wrong_str = _fmt(t_sec, 1)
        # Исключаем слишком маленькие или совпадающие ответы
        if correct_str != wrong_str and correct_str not in ("0,0", "0,1"):
            break

    task_ru = (
        f"Для реакции второго порядка с константой скорости k = {k:.3f} л/(моль·с) "
        f"и начальной концентрацией C0 = {c0:.2f} моль/л рассчитайте период "
        f"полураспада (в минутах). Ответ округлите до десятых."
    )
    task_kk = (
        f"Екінші ретті реакция үшін жылдамдық константасы k = {k:.3f} л/(моль·с) "
        f"және бастапқы концентрация C0 = {c0:.2f} моль/л болғанда жартылай ыдырау "
        f"периодын (минутпен) есептеңіз. Жауапты ондыққа дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str,
    }


def variants() -> list[dict]:
    """Возвращает список из двух вариантов задач по теме 'Период полураспада реакции второго порядка'."""
    return [
        {
            "error_type": "first_order_formula",
            "error_ru": "Ученик применил формулу периода полураспада для реакции первого порядка, не учитывая начальную концентрацию.",
            "make": _make_variant1,
        },
        {
            "error_type": "unit_conversion_seconds_to_minutes",
            "error_ru": "Ученик не перевёл секунды в минуты, оставив ответ в секундах.",
            "make": _make_variant2,
        },
    ]
