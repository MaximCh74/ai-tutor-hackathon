# Тема: Закон всемирного тяготения. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

G = 6.67430e-11

def _fmt_one_dec(value: float) -> str:
    return f"{value:.1f}".replace('.', ',')

def make_first(rng: random.Random) -> dict:
    m1_t = rng.randint(100, 1000)
    m2_t = rng.randint(100, 1000)
    r_m = rng.randint(10, 100)
    m1_kg = m1_t * 1000.0
    m2_kg = m2_t * 1000.0

    F_correct_N = G * m1_kg * m2_kg / (r_m ** 2)
    F_student_N = G * m1_kg * m2_kg / r_m

    correct_uN = F_correct_N * 1e6
    student_uN = F_student_N * 1e6

    task_ru = (
        f"Два тела массами {m1_t} т и {m2_t} т находятся на расстоянии {r_m} м друг от друга. "
        "Рассчитайте силу их гравитационного притяжения. "
        "Ответ выразите в микроньютонах и округлите до десятых."
    )
    task_kk = (
        f"Массалары {m1_t} т және {m2_t} т екі дене бір-бірінен {r_m} м қашықтықта орналасқан. "
        "Олардың гравитациялық тартылыс күшін есептеңіз. "
        "Жауапты микроньютонмен беріп, ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt_one_dec(correct_uN),
        "student_answer": _fmt_one_dec(student_uN),
    }

def make_second(rng: random.Random) -> dict:
    M_kg = rng.uniform(2.0e24, 8.0e24)
    T_h = rng.uniform(4.0, 24.0)
    T_s = T_h * 3600.0

    r_orbit_m = (G * M_kg * T_s**2 / (4.0 * math.pi**2)) ** (1.0 / 3.0)

    R_m = rng.uniform(0.2 * r_orbit_m, 0.8 * r_orbit_m)

    h_km = (r_orbit_m - R_m) / 1000.0
    r_km = r_orbit_m / 1000.0

    M_24 = M_kg / 1.0e24
    R_km = R_m / 1000.0

    M_str = f"{M_24:.1f}·10^24"
    R_str = f"{R_km:.1f}"
    T_str = f"{T_h:.1f}"

    task_ru = (
        f"Спутник обращается вокруг планеты массой M = {M_str} кг по круговой орбите "
        f"с периодом T = {T_str} ч. Радиус планеты R = {R_str} км. "
        "На какой высоте над поверхностью планеты находится спутник? "
        "Ответ выразите в километрах и округлите до десятых."
    )
    task_kk = (
        f"Серік массасы M = {M_str} кг планетаны T = {T_str} сағ периодпен дөңгелек орбитамен айналады. "
        f"Планетаның радиусы R = {R_str} км. "
        "Серік планета бетінен қандай биіктікте орналасқан? "
        "Жауапты километрмен беріп, ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt_one_dec(h_km),
        "student_answer": _fmt_one_dec(r_km),
    }

def variants() -> list[dict]:
    return [
        {
            "error_type": "missing_square_distance",
            "error_ru": "Ученик не возвёл расстояние между телами в квадрат в знаменателе закона всемирного тяготения.",
            "make": make_first,
        },
        {
            "error_type": "orbital_radius_as_height",
            "error_ru": "Ученик принял радиус орбиты за высоту над поверхностью, не вычтя радиус планеты.",
            "make": make_second,
        },
    ]
