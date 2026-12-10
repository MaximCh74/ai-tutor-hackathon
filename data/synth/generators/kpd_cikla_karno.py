# Тема: КПД цикла Карно. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

def _format_percent(value: float) -> str:
    tenths = math.floor(value * 10 + 0.5)
    return f"{tenths // 10},{tenths % 10:01d}"

def variants() -> list[dict]:
    def make1(rng: random.Random) -> dict:
        while True:
            T_hot_C = rng.randint(200, 500)
            T_cold_C = rng.randint(20, 100)
            T_hot_K = T_hot_C + 273
            T_cold_K = T_cold_C + 273
            correct = (T_hot_K - T_cold_K) / T_hot_K * 100
            student = (T_hot_C - T_cold_C) / T_hot_C * 100
            correct_str = _format_percent(correct)
            student_str = _format_percent(student)
            if correct_str != student_str:
                break
        task_ru = f"Температура нагревателя идеальной тепловой машины {T_hot_C} °C, холодильника {T_cold_C} °C. Найдите КПД цикла Карно в процентах, округлив до десятых."
        task_kk = f"Идеал жылу машинасының қыздырғышының температурасы {T_hot_C} °C, суытқыштың температурасы {T_cold_C} °C. Карно циклінің ПӘК-ін пайызбен тауып, ондық үлеске дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_str,
            "student_answer": student_str,
        }

    def make2(rng: random.Random) -> dict:
        while True:
            T_hot = rng.randint(400, 900)
            T_cold = rng.randint(100, T_hot - 100)
            correct = (1 - T_cold / T_hot) * 100
            student = (T_cold / T_hot) * 100
            correct_str = _format_percent(correct)
            student_str = _format_percent(student)
            if correct_str != student_str:
                break
        task_ru = f"Температура нагревателя идеальной тепловой машины {T_hot} К, холодильника {T_cold} К. Найдите КПД цикла Карно в процентах, округлив до десятых."
        task_kk = f"Идеал жылу машинасының қыздырғышының температурасы {T_hot} К, суытқыштың температурасы {T_cold} К. Карно циклінің ПӘК-ін пайызбен тауып, ондық үлеске дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_str,
            "student_answer": student_str,
        }

    def make3(rng: random.Random) -> dict:
        while True:
            Q_hot = rng.randint(500, 2000)
            Q_cold = rng.randint(100, Q_hot - 100)
            correct = (Q_hot - Q_cold) / Q_hot * 100
            student = Q_cold / Q_hot * 100
            correct_str = _format_percent(correct)
            student_str = _format_percent(student)
            if correct_str != student_str:
                break
        task_ru = f"Идеальная тепловая машина за цикл получает от нагревателя {Q_hot} Дж теплоты и отдаёт холодильнику {Q_cold} Дж. Найдите КПД цикла Карно в процентах, округлив до десятых."
        task_kk = f"Идеал жылу машинасы бір циклде қыздырғыштан {Q_hot} Дж жылу алады және суытқышқа {Q_cold} Дж жылу береді. Карно циклінің ПӘК-ін пайызбен тауып, ондық үлеске дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct_str,
            "student_answer": student_str,
        }

    return [
        {
            "error_type": "celsius_instead_of_kelvin",
            "error_ru": "Ученик подставил температуры в градусах Цельсия в формулу КПД, не переведя их в кельвины.",
            "make": make1,
        },
        {
            "error_type": "forgot_subtract_from_one",
            "error_ru": "Ученик вычислил отношение температур холодильника и нагревателя, но забыл вычесть его из единицы.",
            "make": make2,
        },
        {
            "error_type": "used_cold_heat_fraction",
            "error_ru": "Ученик использовал отношение отданной теплоты к полученной вместо отношения разности теплот к полученной.",
            "make": make3,
        },
    ]
