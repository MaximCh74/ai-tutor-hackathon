# Тема: Значение выражения в постфиксной записи. Генератор написан deepseek-v4-pro по названию темы.
from fractions import Fraction
from decimal import Decimal, ROUND_HALF_UP

def format_fraction(value, places=2):
    dec = Decimal(value.numerator) / Decimal(value.denominator)
    quant = dec.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    s = f"{quant:.{places}f}"
    return s.replace('.', ',')

def eval_postfix_normal(tokens):
    stack = []
    for token in tokens:
        if isinstance(token, int):
            stack.append(Fraction(token, 1))
        else:
            b = stack.pop()
            a = stack.pop()
            if token == '+':
                res = a + b
            elif token == '-':
                res = a - b
            elif token == '*':
                res = a * b
            elif token == '/':
                res = a / b
            stack.append(res)
    return stack[0]

def eval_postfix_swapped(tokens):
    stack = []
    for token in tokens:
        if isinstance(token, int):
            stack.append(Fraction(token, 1))
        else:
            b = stack.pop()
            a = stack.pop()
            if token == '+':
                res = a + b
            elif token == '-':
                res = b - a
            elif token == '*':
                res = a * b
            elif token == '/':
                res = b / a
            stack.append(res)
    return stack[0]

def eval_postfix_intdiv(tokens):
    stack = []
    for token in tokens:
        if isinstance(token, int):
            stack.append(Fraction(token, 1))
        else:
            b = stack.pop()
            a = stack.pop()
            if token == '+':
                res = a + b
            elif token == '-':
                res = a - b
            elif token == '*':
                res = a * b
            elif token == '/':
                res = Fraction(a.numerator // b.numerator, 1)
            stack.append(res)
    return stack[0]

def make_variant1(rng):
    while True:
        a = rng.randint(1, 20)
        b = rng.randint(1, 20)
        if a == b:
            continue
        c = rng.randint(1, 20)
        op1 = rng.choice(['-', '/'])
        op2 = rng.choice(['+', '*'])
        tokens = [a, b, op1, c, op2]
        postfix = ' '.join(map(str, tokens))
        correct_val = eval_postfix_normal(tokens)
        student_val = eval_postfix_swapped(tokens)
        correct = format_fraction(correct_val, 2)
        student = format_fraction(student_val, 2)
        if correct != student:
            break
    task_ru = f"Вычислите значение выражения в постфиксной записи: {postfix}. Ответ округлите до двух знаков после запятой, используйте запятую как десятичный разделитель."
    task_kk = f"Постфиксті жазбадағы өрнектің мәнін есептеңіз: {postfix}. Жауапты екі ондық таңбаға дейін дөңгелектеп, ондық бөлшекті үтірмен жазыңыз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student
    }

def make_variant2(rng):
    while True:
        a = rng.randint(1, 20)
        b = rng.randint(1, 20)
        c = rng.randint(1, 20)
        if a % b == 0:
            continue
        tokens = [a, b, '/', c, '+']
        postfix = ' '.join(map(str, tokens))
        correct_val = eval_postfix_normal(tokens)
        student_val = eval_postfix_intdiv(tokens)
        correct = format_fraction(correct_val, 2)
        student = format_fraction(student_val, 2)
        if correct != student:
            break
    task_ru = f"Вычислите значение выражения в постфиксной записи: {postfix}. Ответ округлите до двух знаков после запятой, используйте запятую как десятичный разделитель."
    task_kk = f"Постфиксті жазбадағы өрнектің мәнін есептеңіз: {postfix}. Жауапты екі ондық таңбаға дейін дөңгелектеп, ондық бөлшекті үтірмен жазыңыз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student
    }

def variants():
    return [
        {
            "error_type": "operand_order_swap",
            "error_ru": "Ученик применяет вычитание или деление к операндам в обратном порядке.",
            "make": make_variant1
        },
        {
            "error_type": "integer_division_instead_of_real",
            "error_ru": "Ученик выполняет целочисленное деление вместо обычного деления.",
            "make": make_variant2
        }
    ]
