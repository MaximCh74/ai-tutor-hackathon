# Тема: Относительное понижение давления пара раствора (закон Рауля). Генератор написан deepseek-v4-pro по названию темы.
import random

_SOLUTE_OPTIONS = [
    ("глюкоза", "глюкоза", 180.0),
    ("сахароза", "сахароза", 342.0),
    ("мочевина", "мочевина", 60.0),
    ("фруктоза", "фруктоза", 180.0),
    ("этиленгликоль", "этиленгликоль", 62.0),
]
_M_WATER = 18.0


def _fmt(value: float) -> str:
    """Форматирует число с одной десятой долей и десятичной запятой."""
    return f"{value:.1f}".replace('.', ',')


def _make_variant1(rng: random.Random) -> dict:
    while True:
        ru_name, kk_name, m_solute_molar = rng.choice(_SOLUTE_OPTIONS)
        m_solute = rng.randint(30, 200)
        m_solvent = rng.randint(50, 200)

        n_solvent = m_solvent / _M_WATER
        n_solute = m_solute / m_solute_molar

        correct_ratio = n_solute / (n_solvent + n_solute)
        student_ratio = n_solute / n_solvent

        correct_percent = correct_ratio * 100
        student_percent = student_ratio * 100

        # Отбрасываем слишком разбавленные или слишком концентрированные растворы
        if not (2 <= correct_percent <= 25):
            continue
        # Разница между ответами должна быть заметна после округления
        if abs(correct_percent - student_percent) < 0.05:
            continue

        correct_str = _fmt(correct_percent)
        student_str = _fmt(student_percent)

        if correct_str == student_str:
            continue
        break

    task_ru = (f"Раствор, содержащий {m_solute} г {ru_name} (нелетучее неэлектролитное вещество) "
               f"в {m_solvent} г воды, находится при постоянной температуре. "
               f"Вычислите относительное понижение давления пара растворителя над раствором. "
               f"Ответ выразите в процентах, округлите до десятых.")
    task_kk = (f"Құрамында {m_solute} г {kk_name} (ұшпайтын электролит емес зат) және {m_solvent} г су бар "
               f"ерітінді тұрақты температурада тұр. Еріткіштің бу қысымының салыстырмалы төмендеуін есептеңіз. "
               f"Жауапты пайызбен беріп, ондыққа дейін дөңгелектеңіз.")

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }


def _make_variant2(rng: random.Random) -> dict:
    while True:
        p0 = rng.randint(200, 800)          # давление пара чистого растворителя, мм рт. ст.
        max_delta = int(0.6 * p0)           # не более 60% понижения
        if max_delta < 20:
            continue
        delta_p = rng.randint(20, max_delta)  # абсолютное понижение давления
        p_solution = p0 - delta_p           # давление пара над раствором

        relative_percent = delta_p / p0 * 100
        correct_str = _fmt(relative_percent)
        student_str = _fmt(float(delta_p))  # ученик даёт абсолютное понижение

        if correct_str == student_str:
            continue
        break

    task_ru = (f"Давление насыщенного пара чистого растворителя при некоторой температуре равно {p0} мм рт. ст., "
               f"а давление пара над раствором равно {p_solution} мм рт. ст. "
               f"Вычислите относительное понижение давления пара (в процентах). "
               f"Ответ округлите до десятых.")
    task_kk = (f"Белгілі бір температурада таза еріткіштің қаныққан бу қысымы {p0} мм сын. бағ., "
               f"ал ерітінді үстіндегі бу қысымы {p_solution} мм сын. бағ. "
               f"Бу қысымының салыстырмалы төмендеуін (пайызбен) есептеңіз. "
               f"Жауапты ондыққа дейін дөңгелектеңіз.")

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }


def variants() -> list[dict]:
    """Возвращает список из двух вариантов задач по закону Рауля."""
    return [
        {
            "error_type": "neglect_solute_in_denominator",
            "error_ru": "Ученик пренебрёг количеством растворённого вещества в знаменателе формулы закона Рауля, используя упрощённую формулу для разбавленных растворов.",
            "make": _make_variant1,
        },
        {
            "error_type": "absolute_vs_relative_drop",
            "error_ru": "Ученик вычислил абсолютное понижение давления пара вместо относительного, не разделив его на давление пара чистого растворителя.",
            "make": _make_variant2,
        },
    ]
