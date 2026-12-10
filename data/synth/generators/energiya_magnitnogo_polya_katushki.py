# Тема: Энергия магнитного поля катушки. Генератор написан deepseek-v4-pro по названию темы.
import random
from decimal import Decimal, ROUND_HALF_UP

def format_display(x):
    if x == int(x):
        return str(int(x))
    s = str(x)
    if '.' in s:
        s = s.rstrip('0').rstrip('.')
    return s.replace('.', ',')

def fmt_ans(x, digits=2):
    d = Decimal(str(x)).quantize(Decimal('1.' + '0' * digits), rounding=ROUND_HALF_UP)
    return f"{d:.{digits}f}".replace('.', ',')

def make_variant1(rng):
    L_choices = [0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]
    I_choices = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]

    while True:
        L = rng.choice(L_choices)
        I = rng.choice(I_choices)
        W = 0.5 * L * I * I
        W_student = L * I * I
        correct = fmt_ans(W, 2)
        student = fmt_ans(W_student, 2)
        if correct != student:
            break

    task_ru = (
        f"Катушка индуктивностью {format_display(L)} Гн подключена к источнику постоянного тока. "
        f"Сила тока в катушке {format_display(I)} А. Найдите энергию магнитного поля катушки. "
        f"Ответ дайте в джоулях, округлите до сотых."
    )
    task_kk = (
        f"Индуктивтігі {format_display(L)} Гн катушка тұрақты ток көзіне қосылған. "
        f"Катушкадағы ток күші {format_display(I)} А. Катушканың магнит өрісінің энергиясын табыңыз. "
        f"Жауапты джоульмен беріп, жүздікке дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }

def make_variant2(rng):
    while True:
        W = rng.randint(1, 10)
        I = rng.randint(1, 5)
        L_correct = 2 * W / (I * I)
        L_student = W / (I * I)
        correct = fmt_ans(L_correct, 2)
        student = fmt_ans(L_student, 2)
        if correct != student:
            break

    task_ru = (
        f"Энергия магнитного поля катушки при силе тока {format_display(I)} А равна {format_display(W)} Дж. "
        f"Найдите индуктивность катушки. Ответ дайте в генри, округлите до сотых."
    )
    task_kk = (
        f"Ток күші {format_display(I)} А болғанда катушканың магнит өрісінің энергиясы {format_display(W)} Дж. "
        f"Катушканың индуктивтілігін табыңыз. Жауапты генримен беріп, жүздікке дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student,
    }

def variants():
    return [
        {
            "error_type": "forgot_half_in_energy_formula",
            "error_ru": "Ученик использовал формулу W = L I^2, забыв разделить произведение на два.",
            "make": make_variant1,
        },
        {
            "error_type": "forgot_multiply_by_two_finding_inductance",
            "error_ru": "Ученик выразил индуктивность из формулы энергии, забыв умножить энергию на два.",
            "make": make_variant2,
        },
    ]
