# Тема: квадратный корень из комплексного числа. Генератор написан deepseek-v4-pro по названию темы.
import random

def _fmt_complex(re, im):
    if im == 0:
        return str(re)
    sign = "+" if im > 0 else "-"
    abs_im = abs(im)
    im_str = "i" if abs_im == 1 else f"{abs_im}i"
    if re == 0:
        return ("" if im > 0 else "-") + im_str
    return f"{re}{sign}{im_str}"

def _make_variant1(rng):
    a = rng.randint(1, 9)
    b = rng.randint(-9, 9)
    while b == 0:
        b = rng.randint(-9, 9)

    z_re = a * a - b * b
    z_im = 2 * a * b
    z_str = _fmt_complex(z_re, z_im)

    task_ru = (
        f"Извлеките квадратный корень из комплексного числа z = {z_str}. "
        "Ответ запишите в виде ±(x+yi), где x и y — целые числа."
    )
    task_kk = (
        f"z = {z_str} комплекс санының квадрат түбірінің барлық мәндерін табыңыз. "
        "Жауапты ±(x+yi) түрінде жазыңыз, мұндағы x және y — бүтін сандар."
    )

    correct_answer = f"±({_fmt_complex(a, b)})"
    student_answer = _fmt_complex(a, b)

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }

def _make_variant2(rng):
    a = rng.randint(1, 9)
    b = rng.randint(-9, 9)
    while b == 0:
        b = rng.randint(-9, 9)

    z_re = a * a - b * b
    z_im = 2 * a * b
    z_str = _fmt_complex(z_re, z_im)

    task_ru = (
        f"Решите уравнение w² = z, где z = {z_str}. "
        "Укажите оба решения в виде ±(x+yi), где x и y — целые числа."
    )
    task_kk = (
        f"z = {z_str} болса, w² = z теңдеуін шешіңіз. "
        "Екі шешімді де ±(x+yi) түрінде жазыңыз, мұндағы x және y — бүтін сандар."
    )

    correct_answer = f"±({_fmt_complex(a, b)})"
    student_answer = f"±({_fmt_complex(a, -b)})"

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_answer,
        "student_answer": student_answer,
    }

def variants():
    return [
        {
            "error_type": "forgot_plus_minus",
            "error_ru": "Ученик записал только одно из двух значений квадратного корня, забыв знак ±.",
            "make": _make_variant1,
        },
        {
            "error_type": "imag_sign_mistake",
            "error_ru": "Ученик перепутал знак мнимой части у корней, записав a−bi вместо a+bi.",
            "make": _make_variant2,
        },
    ]
