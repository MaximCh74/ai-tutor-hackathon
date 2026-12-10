# Тема: Сила Ампера. Генератор написан deepseek-v4-pro по названию темы.
import math
import random

ANGLES = (10,15,20,25,30,35,40,50,55,60,65,70,75,80)
B_VALUES = (0.1,0.2,0.4,0.5,0.8,1.0,1.2,1.5,2.0)
L_VALUES = (0.05,0.1,0.15,0.2,0.25,0.3,0.5,0.6,0.8,1.0)
I_VALUES = (0.5,1,2,3,5,8,10)

I1_I2_VALUES = (10,20,30,40,50)
D_CM_VALUES = (1,2,3,4,5,6,7,8,9,10)
L2_VALUES = (0.5,0.8,1.0,1.2,1.5,2.0)

def _fmt(num, decimals):
    return f"{num:.{decimals}f}".replace(".", ",")

def _fmt_par(x):
    return f"{x:g}".replace(".", ",")

def _make_first(rng):
    L = rng.choice(L_VALUES)
    I = rng.choice(I_VALUES)
    B = rng.choice(B_VALUES)
    angle = rng.choice(ANGLES)
    rad = math.radians(angle)
    force_correct_mn = I * B * L * math.sin(rad) * 1000
    force_wrong_mn = I * B * L * math.cos(rad) * 1000
    correct_s = _fmt(force_correct_mn, 1)
    wrong_s = _fmt(force_wrong_mn, 1)

    task_ru = (
        f"Прямолинейный проводник длиной {_fmt_par(L)} м с током {_fmt_par(I)} А "
        f"находится в однородном магнитном поле с индукцией {_fmt_par(B)} Тл. "
        f"Угол между проводником и линиями поля равен {angle}°. "
        f"Найдите силу Ампера в мН и округлите до десятых."
    )
    task_kk = (
        f"Ұзындығы {_fmt_par(L)} м, ток күші {_fmt_par(I)} А түзу өткізгіш "
        f"индукциясы {_fmt_par(B)} Тл біртекті магнит өрісінде орналасқан. "
        f"Өткізгіш пен өріс сызықтары арасындағы бұрыш {angle}°. "
        f"Ампер күшін мН-мен тауып, ондық үлеске дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_s,
        "student_answer": wrong_s,
    }

def _make_second(rng):
    I1 = rng.choice(I1_I2_VALUES)
    I2 = rng.choice(I1_I2_VALUES)
    d_cm = rng.choice(D_CM_VALUES)
    L = rng.choice(L2_VALUES)
    mu0 = 4 * math.pi * 1e-7
    d_m = d_cm / 100.0
    force_correct_mn = mu0 * I1 * I2 * L / (2 * math.pi * d_m) * 1000
    force_wrong_mn = mu0 * I1 * I2 * L / (2 * math.pi * d_cm) * 1000
    correct_s = _fmt(force_correct_mn, 2)
    wrong_s = _fmt(force_wrong_mn, 2)

    task_ru = (
        f"Два длинных прямых параллельных проводника с токами {I1} А и {I2} А "
        f"находятся на расстоянии {d_cm} см друг от друга. "
        f"Найдите силу взаимодействия на участке длиной {_fmt_par(L)} м. "
        f"Ответ дайте в мН и округлите до сотых."
    )
    task_kk = (
        f"Токтары {I1} А және {I2} А болатын екі ұзын түзу параллель өткізгіш "
        f"бір-бірінен {d_cm} см қашықтықта орналасқан. "
        f"Ұзындығы {_fmt_par(L)} м бөлікке әсер ететін күшті табыңыз. "
        f"Жауапты мН-мен беріп, жүздік үлеске дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_s,
        "student_answer": wrong_s,
    }

def variants():
    return [
        {
            "error_type": "sin_cos_confusion",
            "error_ru": "Ученик использует в формуле силы Ампера косинус угла вместо синуса.",
            "make": _make_first,
        },
        {
            "error_type": "cm_to_m_not_converted",
            "error_ru": "Ученик не переводит расстояние между проводниками из сантиметров в метры.",
            "make": _make_second,
        },
    ]
