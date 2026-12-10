# Тема: Момент силы (равновесие рычага). Генератор написан deepseek-v4-pro по названию темы.
import random
from decimal import Decimal, ROUND_HALF_UP

G = Decimal('9.8')


def _fmt(value, ndigits):
    if ndigits == 0:
        dec = Decimal(value).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        return str(int(dec))
    if ndigits == 1:
        dec = Decimal(value).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
        return f"{dec:.1f}".replace('.', ',')
    raise ValueError('unsupported ndigits')


def make_variant1(rng):
    while True:
        d1 = rng.randint(20, 40)
        d2 = rng.randint(50, 80)
        F1 = rng.randint(10, 200)

        correct = Decimal(F1) * Decimal(d1) / Decimal(d2)
        student = Decimal(F1) * Decimal(d2) / Decimal(d1)

        correct_str = _fmt(correct, 1)
        student_str = _fmt(student, 1)

        if correct_str != student_str:
            break

    task_ru = (
        f"Невесомый рычаг находится в равновесии. Левое плечо рычага равно {d1} см, "
        f"правое — {d2} см. К левому концу приложена сила {F1} Н, направленная вертикально вниз. "
        f"Какую силу (в ньютонах) нужно приложить к правому концу вертикально вниз, "
        f"чтобы рычаг остался в равновесии? Ответ округлите до десятых."
    )
    task_kk = (
        f"Салмақсыз иінтірек тепе-теңдікте тұр. Иінтіректің сол жақ иіні {d1} см, "
        f"оң жақ иіні {d2} см. Сол жақ ұшына тік төмен бағытталған {F1} Н күш түсірілген. "
        f"Иінтірек тепе-теңдікте қалуы үшін оң жақ ұшына тік төмен қарай қандай күш "
        f"(ньютонмен) түсіру керек? Жауапты ондыққа дейін дөңгелектеңіз."
    )

    return {
        'task_ru': task_ru,
        'task_kk': task_kk,
        'correct_answer': correct_str,
        'student_answer': student_str,
    }


def make_variant2(rng):
    while True:
        mass = rng.randint(10, 100)
        length = rng.randint(2, 4)

        correct = Decimal(mass) * G / Decimal(2)
        student = Decimal(mass) * G

        correct_str = _fmt(correct, 0)
        student_str = _fmt(student, 0)

        if correct_str != student_str:
            break

    task_ru = (
        f"Однородный стержень длиной {length} м и массой {mass} кг закреплён шарнирно за один конец. "
        f"Его удерживают в горизонтальном положении с помощью вертикальной силы, приложенной к другому концу. "
        f"Какую силу (в ньютонах) нужно приложить? g = 9,8 м/с². Ответ округлите до целых."
    )
    task_kk = (
        f"Ұзындығы {length} м, массасы {mass} кг біртекті сырық бір ұшынан топсалы бекітілген. "
        f"Оны екінші ұшына тік күш түсіру арқылы көлденең күйде ұстап тұр. "
        f"Қандай күш (ньютонмен) түсіру керек? g = 9,8 м/с². Жауапты бүтінге дейін дөңгелектеңіз."
    )

    return {
        'task_ru': task_ru,
        'task_kk': task_kk,
        'correct_answer': correct_str,
        'student_answer': student_str,
    }


def variants():
    return [
        {
            'error_type': 'swapped_lever_arms',
            'error_ru': 'Ученик перепутал плечи в правиле моментов и использовал обратное отношение плеч.',
            'make': make_variant1,
        },
        {
            'error_type': 'weight_at_end_not_center',
            'error_ru': 'Ученик считал, что вся сила тяжести стержня приложена к свободному концу, а не к центру тяжести.',
            'make': make_variant2,
        },
    ]
