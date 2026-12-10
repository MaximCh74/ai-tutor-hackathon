# Тема: Основное уравнение МКТ (давление идеального газа). Генератор написан deepseek-v4-pro по названию темы.
import random
from decimal import Decimal, ROUND_HALF_UP

def _comma(x):
    return f"{x}".replace('.', ',')


def _fmt_dec(x, digits=1):
    q = Decimal('0.1') if digits == 1 else Decimal('0.01')
    return str(x.quantize(q, rounding=ROUND_HALF_UP)).replace('.', ',')


def variants():
    def make1(rng):
        rho_float = round(rng.uniform(0.5, 2.0), 2)
        rho = Decimal(str(rho_float))
        v = rng.randint(400, 700)
        v_dec = Decimal(v)

        p_corr_kpa = (rho * v_dec * v_dec) / Decimal(3) / Decimal(1000)
        p_st_kpa = (rho * v_dec * v_dec) / Decimal(1000)

        rho_s = _comma(rho_float)
        task_ru = (
            f"Плотность газа равна {rho_s} кг/м³, средняя квадратичная "
            f"скорость его молекул {v} м/с. Определите давление газа "
            f"(в кПа), округлив до десятых."
        )
        task_kk = (
            f"Газдың тығыздығы {rho_s} кг/м³, молекулаларының орташа "
            f"квадраттық жылдамдығы {v} м/с. Газ қысымын анықтаңыз "
            f"(кПа), ондық үлеске дейін дөңгелектеңіз."
        )

        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": _fmt_dec(p_corr_kpa, 1),
            "student_answer": _fmt_dec(p_st_kpa, 1),
        }

    def make2(rng):
        n_base_float = round(rng.uniform(1.5, 5.0), 2)
        n_base = Decimal(str(n_base_float))
        p_kpa = rng.randint(80, 160)

        p_pa = Decimal(p_kpa) * Decimal(1000)
        n_real = n_base * Decimal('1e25')

        e_avg_corr = (Decimal(3) / Decimal(2)) * (p_pa / n_real)
        e_21_corr = e_avg_corr * Decimal('1e21')

        e_avg_st = (Decimal(2) / Decimal(3)) * (p_pa / n_real)
        e_21_st = e_avg_st * Decimal('1e21')

        n_s = _comma(n_base_float)
        task_ru = (
            f"Давление газа {p_kpa} кПа, концентрация молекул "
            f"{n_s}·10²⁵ м⁻³. Определите среднюю кинетическую энергию "
            f"поступательного движения одной молекулы (в 10⁻²¹ Дж), "
            f"округлив до десятых."
        )
        task_kk = (
            f"Газдың қысымы {p_kpa} кПа, молекулалар концентрациясы "
            f"{n_s}·10²⁵ м⁻³. Бір молекуланың ілгерілемелі қозғалысының "
            f"орташа кинетикалық энергиясын анықтаңыз (10⁻²¹ Дж), "
            f"ондық үлеске дейін дөңгелектеңіз."
        )

        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": _fmt_dec(e_21_corr, 1),
            "student_answer": _fmt_dec(e_21_st, 1),
        }

    return [
        {
            "error_type": "missing_factor_one_third",
            "error_ru": "Ученик забыл коэффициент одна треть в формуле давления идеального газа.",
            "make": make1,
        },
        {
            "error_type": "confused_coefficients_2_3_and_3_2",
            "error_ru": "Ученик перепутал коэффициенты две третьих и три вторых в формуле, связывающей давление и среднюю кинетическую энергию.",
            "make": make2,
        },
    ]
