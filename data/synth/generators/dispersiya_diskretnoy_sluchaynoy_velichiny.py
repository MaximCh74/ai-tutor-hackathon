# Тема: дисперсия дискретной случайной величины. Генератор написан deepseek-v4-pro по названию темы.
from decimal import Decimal, localcontext, ROUND_HALF_UP
from fractions import Fraction
import random


def _format_prob(k: int) -> str:
    return f"{k/10:.1f}".replace('.', ',')


def _format_dec(d: Decimal) -> str:
    return str(d).replace('.', ',')


def _round_frac_to_2(fr: Fraction) -> Decimal:
    d = Decimal(fr.numerator) / Decimal(fr.denominator)
    return d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _frac_to_dec(fr: Fraction) -> Decimal:
    return Decimal(fr.numerator) / Decimal(fr.denominator)


def variants() -> list[dict]:
    def make_var1(rng: random.Random) -> dict:
        while True:
            values = rng.sample(range(2, 10), 3)
            k1 = rng.randint(1, 8)
            k2 = rng.randint(1, 9 - k1)
            k3 = 10 - k1 - k2
            p1, p2, p3 = Fraction(k1, 10), Fraction(k2, 10), Fraction(k3, 10)

            e = values[0]*p1 + values[1]*p2 + values[2]*p3
            e2 = values[0]**2 * p1 + values[1]**2 * p2 + values[2]**2 * p3
            correct = e2 - e*e
            wrong = e2 - e

            correct_rounded = _round_frac_to_2(correct)
            wrong_rounded = _round_frac_to_2(wrong)
            if correct_rounded != wrong_rounded:
                break

        p1_str = _format_prob(k1)
        p2_str = _format_prob(k2)
        p3_str = _format_prob(k3)
        x1, x2, x3 = values

        task_ru = (f"Дан закон распределения дискретной случайной величины X: "
                   f"значения {x1}, {x2}, {x3}; вероятности {p1_str}, {p2_str}, {p3_str}. "
                   f"Найдите дисперсию D(X). Ответ округлите до сотых.")
        task_kk = (f"X дискретті кездейсоқ шамасының үлестіру заңы берілген: "
                   f"мәндері {x1}, {x2}, {x3}; ықтималдықтары {p1_str}, {p2_str}, {p3_str}. "
                   f"D(X) дисперсиясын табыңыз. Жауапты жүздікке дейін дөңгелектеңіз.")

        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": _format_dec(correct_rounded),
            "student_answer": _format_dec(wrong_rounded),
        }

    def make_var2(rng: random.Random) -> dict:
        while True:
            values = rng.sample(range(1, 10), 3)
            k1 = rng.randint(1, 8)
            k2 = rng.randint(1, 9 - k1)
            k3 = 10 - k1 - k2
            p1, p2, p3 = Fraction(k1, 10), Fraction(k2, 10), Fraction(k3, 10)

            e = values[0]*p1 + values[1]*p2 + values[2]*p3
            e2 = values[0]**2 * p1 + values[1]**2 * p2 + values[2]**2 * p3
            var_frac = e2 - e*e

            var_dec = _frac_to_dec(var_frac)
            with localcontext() as ctx:
                ctx.prec = 50
                std_dev = var_dec.sqrt()

            correct_rounded = std_dev.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            wrong_rounded = var_dec.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            if correct_rounded != wrong_rounded:
                break

        p1_str = _format_prob(k1)
        p2_str = _format_prob(k2)
        p3_str = _format_prob(k3)
        x1, x2, x3 = values

        task_ru = (f"Дан закон распределения дискретной случайной величины X: "
                   f"значения {x1}, {x2}, {x3}; вероятности {p1_str}, {p2_str}, {p3_str}. "
                   f"Найдите среднее квадратическое отклонение σ(X). Ответ округлите до сотых.")
        task_kk = (f"X дискретті кездейсоқ шамасының үлестіру заңы берілген: "
                   f"мәндері {x1}, {x2}, {x3}; ықтималдықтары {p1_str}, {p2_str}, {p3_str}. "
                   f"σ(X) орташа квадраттық ауытқуын табыңыз. Жауапты жүздікке дейін дөңгелектеңіз.")

        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": _format_dec(correct_rounded),
            "student_answer": _format_dec(wrong_rounded),
        }

    return [
        {
            "error_type": "forgot_square_mean",
            "error_ru": "Ученик вычислил дисперсию по формуле D(X) = M(X²) – M(X), забыв возвести математическое ожидание в квадрат.",
            "make": make_var1,
        },
        {
            "error_type": "variance_instead_of_stddev",
            "error_ru": "Ученик перепутал дисперсию и среднее квадратическое отклонение: вычислил D(X) вместо σ(X).",
            "make": make_var2,
        },
    ]
