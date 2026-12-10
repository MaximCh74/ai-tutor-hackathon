# Тема: Энергия фотона. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

# Физические константы (СИ)
H = 6.62607015e-34          # постоянная Планка, Дж·с
E_CHARGE = 1.602176634e-19  # элементарный заряд, Кл

def make_variant1(rng: random.Random) -> dict:
    """Длина волны -> энергия. Ошибка: неверный коэффициент 12400 вместо 1240."""
    lam = rng.randint(400, 700)  # нм
    correct = 1240 / lam
    student = 12400 / lam
    correct_str = f"{correct:.1f}".replace('.', ',')
    student_str = f"{student:.1f}".replace('.', ',')
    task_ru = (f"Длина волны фотона λ = {lam} нм. Вычислите энергию фотона "
               f"в электрон-вольтах, используя формулу E(эВ) = 1240 / λ(нм). "
               f"Ответ округлите до десятых.")
    task_kk = (f"Фотонның толқын ұзындығы λ = {lam} нм. Энергиясын "
               f"электронвольтпен есептеңіз, E(эВ) = 1240 / λ(нм) формуласын "
               f"қолданыңыз. Жауапты ондық үлеске дейін дөңгелектеңіз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }

def make_variant2(rng: random.Random) -> dict:
    """Частота -> энергия. Ошибка: использование ħ вместо h."""
    nu = rng.randint(300, 800)  # ТГц
    nu_hz = nu * 1e12
    correct = H * nu_hz / E_CHARGE
    student = (H / (2 * math.pi)) * nu_hz / E_CHARGE
    correct_str = f"{correct:.2f}".replace('.', ',')
    student_str = f"{student:.2f}".replace('.', ',')
    task_ru = (f"Частота фотона ν = {nu} ТГц. Найдите энергию фотона "
               f"в электрон-вольтах, округлите до сотых.")
    task_kk = (f"Фотонның жиілігі ν = {nu} ТГц. Фотонның энергиясын "
               f"электронвольтпен табыңыз, жүздік үлеске дейін дөңгелектеңіз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": student_str,
    }

def variants() -> list[dict]:
    """Возвращает 2 варианта задач по теме «Энергия фотона»."""
    return [
        {
            "error_type": "wrong_wavelength_energy_constant",
            "error_ru": "Ученик использовал коэффициент 12400 вместо 1240 в формуле E(эВ)=1240/λ(нм).",
            "make": make_variant1,
        },
        {
            "error_type": "reduced_planck_constant",
            "error_ru": "Ученик использовал приведённую постоянную Планка ħ вместо обычной h.",
            "make": make_variant2,
        },
    ]
