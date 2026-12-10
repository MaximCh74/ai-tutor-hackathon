# Тема: формула полной вероятности. Генератор написан deepseek-v4-pro по названию темы.
import random

SHARES = [10, 20, 30, 40, 60, 70, 80, 90]

def make_variant1(rng):
    while True:
        a = rng.choice(SHARES)
        b, c = rng.sample(range(1, 11), 2)
        correct_exact = (a * b + (100 - a) * c) / 100.0
        student_exact = (b + c) / 2.0
        correct = round(correct_exact, 1)
        student = round(student_exact, 1)
        if correct != student:
            break
    correct_str = f"{correct:.1f}".replace('.', ',')
    student_str = f"{student:.1f}".replace('.', ',')
    task_ru = f"На заводе два цеха производят одинаковые детали. Первый цех выпускает {a}% всей продукции, и среди его деталей {b}% бракованных. Второй цех выпускает {100-a}% продукции, брак составляет {c}%. Найдите вероятность (в процентах) того, что случайно выбранная деталь окажется бракованной. Ответ округлите до десятых."
    task_kk = f"Зауытта екі цех бірдей бөлшектер шығарады. Бірінші цех барлық өнімнің {a}%‑ын шығарады, оның бөлшектерінің {b}%‑ы ақаулы. Екінші цех өнімнің {100-a}%‑ын шығарады, ақау үлесі {c}%. Кездейсоқ алынған бөлшектің ақаулы болу ықтималдығын (пайызбен) табыңыз. Жауапты ондық үлеске дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }

def make_variant2(rng):
    while True:
        w1 = rng.randint(1, 5)
        b1 = rng.randint(1, 5)
        w2 = rng.randint(1, 5)
        b2 = rng.randint(1, 5)
        w3 = rng.randint(1, 5)
        b3 = rng.randint(1, 5)
        props = [w1/(w1+b1), w2/(w2+b2), w3/(w3+b3)]
        correct_exact = sum(props) / 3
        total_white = w1 + w2 + w3
        total_balls = w1 + b1 + w2 + b2 + w3 + b3
        student_exact = total_white / total_balls
        correct = round(correct_exact, 2)
        student = round(student_exact, 2)
        if correct != student:
            break
    correct_str = f"{correct:.2f}".replace('.', ',')
    student_str = f"{student:.2f}".replace('.', ',')
    task_ru = f"В трёх коробках лежат белые и чёрные шары. В первой коробке {w1} белых и {b1} чёрных шаров, во второй — {w2} белых и {b2} чёрных, в третьей — {w3} белых и {b3} чёрных. Наугад выбирают коробку, а затем из неё наугад вынимают шар. Найдите вероятность того, что вынутый шар окажется белым. Ответ округлите до сотых."
    task_kk = f"Үш қорапта ақ және қара шарлар бар. Бірінші қорапта {w1} ақ және {b1} қара шар, екіншісінде — {w2} ақ және {b2} қара, үшіншісінде — {w3} ақ және {b3} қара шар бар. Кездейсоқ қорап таңдалады, содан кейін одан кездейсоқ шар алынады. Алынған шардың ақ болу ықтималдығын табыңыз. Жауапты жүздік үлеске дейін дөңгелектеңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }

def variants():
    return [
        {
            "error_type": "unweighted_average",
            "error_ru": "Ученик нашёл среднее арифметическое процентов брака двух цехов, не учтя долю продукции каждого цеха.",
            "make": make_variant1,
        },
        {
            "error_type": "total_balls_proportion",
            "error_ru": "Ученик вычислил долю белых шаров среди всех шаров, не учтя, что коробки выбираются равновероятно.",
            "make": make_variant2,
        }
    ]
