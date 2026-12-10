# Тема: Скорость передачи данных и время передачи файла. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

def round_to_tenth(x):
    return math.floor(x * 10 + 0.5) / 10.0

def format_num(x):
    return f"{x:.1f}".replace('.', ',')

def make_1(rng):
    while True:
        X = rng.randint(5, 100)
        Y = rng.randint(10, 200)
        correct_time = X * 8.0 / Y
        student_time = X / Y
        correct_rounded = round_to_tenth(correct_time)
        student_rounded = round_to_tenth(student_time)
        correct_str = format_num(correct_rounded)
        student_str = format_num(student_rounded)
        if correct_str != student_str:
            break
    return {
        "task_ru": f"Файл размером {X} Мбайт передаётся по каналу связи со скоростью {Y} Мбит/с. Найдите время передачи в секундах, округлите до десятых.",
        "task_kk": f"Файлдың өлшемі {X} Мбайт, байланыс арнасының жылдамдығы {Y} Мбит/с. Тасымалдау уақытын секундпен тауып, ондық үлеске дейін дөңгелектеңіз.",
        "correct_answer": correct_str,
        "student_answer": student_str
    }

def make_2(rng):
    while True:
        Y = rng.randint(10, 100)
        T = rng.randint(1, 5)
        t_sec = T * 60
        correct_volume = Y * t_sec / 8.0
        student_volume = Y * T / 8.0
        correct_rounded = round_to_tenth(correct_volume)
        student_rounded = round_to_tenth(student_volume)
        correct_str = format_num(correct_rounded)
        student_str = format_num(student_rounded)
        if correct_str != student_str:
            break
    return {
        "task_ru": f"Файл передавался по каналу связи со скоростью {Y} Мбит/с в течение {T} минут. Найдите размер файла в мегабайтах, округлите до десятых.",
        "task_kk": f"Файл байланыс арнасы арқылы {Y} Мбит/с жылдамдықпен {T} минут бойы тасымалданды. Файлдың өлшемін мегабайтпен тауып, ондық үлеске дейін дөңгелектеңіз.",
        "correct_answer": correct_str,
        "student_answer": student_str
    }

def variants():
    return [
        {
            "error_type": "forgot_byte_to_bit_conversion",
            "error_ru": "Ученик не перевёл мегабайты в мегабиты (не умножил размер файла на 8), поэтому время получилось в 8 раз меньше.",
            "make": make_1
        },
        {
            "error_type": "did_not_convert_minutes_to_seconds",
            "error_ru": "Ученик не перевёл минуты в секунды, поэтому размер файла получился в 60 раз меньше.",
            "make": make_2
        }
    ]
