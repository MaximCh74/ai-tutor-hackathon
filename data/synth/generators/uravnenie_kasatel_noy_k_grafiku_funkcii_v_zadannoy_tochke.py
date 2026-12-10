# Тема: уравнение касательной к графику функции в заданной точке. Генератор написан deepseek-v4-pro по названию темы.
def variants():
    def fmt(x):
        if x == int(x):
            return str(int(x))
        else:
            return f"{x:.1f}".replace('.', ',')

    def polynomial_str(a, r1, r2):
        b = -a * (r1 + r2)
        c = a * r1 * r2
        parts = [f"{a}x^2"]
        if b != 0:
            if b > 0:
                parts.append(f"+ {b}x")
            else:
                parts.append(f"- {abs(b)}x")
        if c != 0:
            if c > 0:
                parts.append(f"+ {c}")
            else:
                parts.append(f"- {abs(c)}")
        return " ".join(parts)

    def make_first(rng):
        n = rng.choice([2, 3, 4])
        a = rng.randint(1, 5)
        x0 = rng.choice([i for i in range(-5, 6) if i != 0])
        k = a * n * (x0 ** (n - 1))
        b = a * (1 - n) * (x0 ** n)
        k_err = a * (x0 ** (n - 1))
        if b < 0:
            correct = f"y = {fmt(k)}x - {fmt(abs(b))}"
        else:
            correct = f"y = {fmt(k)}x + {fmt(b)}"
        student = f"y = {fmt(k_err)}x"
        task_ru = f"Найдите уравнение касательной к графику функции f(x) = {a}x^{n} в точке с абсциссой x0 = {x0}. Ответ запишите в виде y = kx + b. Если необходимо, округлите коэффициенты до десятых."
        task_kk = f"f(x) = {a}x^{n} функциясының графигіне x0 = {x0} абсциссалы нүктесінде жүргізілген жанаманың теңдеуін жазыңыз. Жауапты y = kx + b түрінде жазыңыз. Қажет болса, коэффициенттерді ондыққа дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct,
            "student_answer": student
        }

    def make_second(rng):
        r1 = rng.randint(-4, 3)
        r2 = rng.randint(r1 + 1, 4)
        a = rng.randint(1, 3)
        poly = polynomial_str(a, r1, r2)
        x0 = (r1 + r2) / 2
        correct = fmt(x0)
        student = fmt(r1)
        task_ru = f"Дана функция f(x) = {poly}. Найдите абсциссу точки, в которой касательная к графику функции параллельна оси абсцисс. Если ответ не целый, округлите до десятых."
        task_kk = f"f(x) = {poly} функциясы берілген. Осы функцияның графигіне жүргізілген жанама абсцисса осіне параллель болатын нүктенің абсциссасын табыңыз. Жауап бүтін болмаса, ондыққа дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct,
            "student_answer": student
        }

    return [
        {
            "error_type": "derivative_power_rule_missing_multiplier",
            "error_ru": "Ученик забыл умножить на показатель степени при дифференцировании степенной функции.",
            "make": make_first
        },
        {
            "error_type": "solves_function_instead_of_derivative",
            "error_ru": "Ученик приравнял к нулю саму функцию вместо её производной для нахождения точки горизонтальной касательной.",
            "make": make_second
        }
    ]
