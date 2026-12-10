# Тема: Первое начало термодинамики. Генератор написан deepseek-v4-pro по названию темы.
import random


def fmt(x):
    return f"{x:.1f}".replace(".", ",")


def make1(rng):
    q_tenths = rng.randint(1000, 9999)
    a_tenths = rng.randint(500, q_tenths - 500)

    q = q_tenths / 10
    a = a_tenths / 10
    correct = (q_tenths - a_tenths) / 10
    wrong = (q_tenths + a_tenths) / 10

    q_str = fmt(q)
    a_str = fmt(a)

    task_ru = (
        f"Газу передали количество теплоты Q = {q_str} Дж. "
        f"Газ при этом совершил работу A = {a_str} Дж. "
        f"На сколько изменилась внутренняя энергия газа? "
        f"Ответ дайте в джоулях, округлив до десятых."
    )
    task_kk = (
        f"Газға Q = {q_str} Дж жылу мөлшері берілді. "
        f"Газ осы кезде A = {a_str} Дж жұмыс атқарды. "
        f"Газдың ішкі энергиясы қаншаға өзгерді? "
        f"Жауапты джоульмен беріңіз, ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": fmt(correct),
        "student_answer": fmt(wrong),
    }


def make2(rng):
    p_pa = rng.randint(100000, 500000)
    delta_v_l = rng.randint(2, 30)
    v1 = rng.randint(1, 10)
    v2 = v1 + delta_v_l

    correct = round(p_pa * delta_v_l / 1000, 1)
    wrong = p_pa * delta_v_l

    task_ru = (
        f"При изобарном расширении идеального газа давление постоянно "
        f"и равно p = {p_pa} Па. Объём газа увеличился с V1 = {v1} л "
        f"до V2 = {v2} л. Какую работу совершил газ? "
        f"Ответ дайте в джоулях, округлив до десятых."
    )
    task_kk = (
        f"Изобаралық ұлғаюда идеал газдың қысымы тұрақты және p = {p_pa} Па. "
        f"Газдың көлемі V1 = {v1} л-ден V2 = {v2} л-ге дейін артты. "
        f"Газ қандай жұмыс атқарды? "
        f"Жауапты джоульмен беріп, ондық үлеске дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": fmt(correct),
        "student_answer": fmt(wrong),
    }


def variants():
    return [
        {
            "error_type": "work_sign_error",
            "error_ru": "Ученик перепутал знак работы в первом начале термодинамики и сложил количество теплоты с работой газа вместо вычитания.",
            "make": make1,
        },
        {
            "error_type": "volume_unit_conversion_error",
            "error_ru": "Ученик не перевёл объём из литров в кубические метры при вычислении работы газа.",
            "make": make2,
        },
    ]
