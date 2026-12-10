# Тема: Энергия связи атомного ядра. Генератор написан deepseek-v4-pro по названию темы.
import random

def fmt(x: float, digits: int) -> str:
    return f"{x:.{digits}f}".replace('.', ',')

def make_proton_error(rng: random.Random) -> dict:
    m_p = 1.00728
    m_n = 1.00866
    m_H = 1.00783
    while True:
        Z = rng.randint(2, 30)
        N = rng.randint(2, 40)
        delta_m = rng.uniform(0.1, 1.5)
        m_atom = Z * m_H + N * m_n - delta_m
        m_atom = round(m_atom, 5)
        E_corr = (Z * m_H + N * m_n - m_atom) * 931.5
        E_err = (Z * m_p + N * m_n - m_atom) * 931.5
        corr_ans = fmt(round(E_corr, 1), 1)
        err_ans = fmt(round(E_err, 1), 1)
        if corr_ans != err_ans:
            break
    task_ru = (f"Вычислите энергию связи ядра, состоящего из {Z} протонов и {N} нейтронов. "
               f"Масса атома этого ядра равна {fmt(m_atom,5)} а.е.м. Масса протона 1,00728 а.е.м., "
               f"масса нейтрона 1,00866 а.е.м., масса атома водорода 1,00783 а.е.м. "
               f"Ответ выразите в МэВ и округлите до десятых.")
    task_kk = (f"{Z} протон мен {N} нейтроннан тұратын ядроның байланыс энергиясын есептеңіз. "
               f"Осы ядро атомының массасы {fmt(m_atom,5)} а.е.м. Протон массасы 1,00728 а.е.м., "
               f"нейтрон массасы 1,00866 а.е.м., сутек атомының массасы 1,00783 а.е.м. "
               f"Жауапты МэВ-пен көрсетіп, ондық үлеске дейін дөңгелектеңіз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": corr_ans,
        "student_answer": err_ans,
    }

def make_divide_error(rng: random.Random) -> dict:
    E = rng.randint(100, 1000)
    corr_defect = E / 931.5
    err_defect = E * 931.5
    corr_ans = fmt(round(corr_defect, 2), 2)
    err_ans = fmt(round(err_defect, 2), 2)
    task_ru = (f"Энергия связи ядра равна {E} МэВ. Найдите дефект массы этого ядра в а.е.м., "
               f"округлив ответ до сотых.")
    task_kk = (f"Ядроның байланыс энергиясы {E} МэВ-ге тең. Осы ядроның масса ақауын а.е.м.-мен тауып, "
               f"жүздік үлеске дейін дөңгелектеңіз.")
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": corr_ans,
        "student_answer": err_ans,
    }

def variants() -> list:
    return [
        {
            "error_type": "proton_instead_hydrogen",
            "error_ru": "Ученик использовал массу протона вместо массы атома водорода при расчёте дефекта массы, не учтя массу электронов.",
            "make": make_proton_error,
        },
        {
            "error_type": "multiply_instead_divide",
            "error_ru": "Ученик перепутал операции: умножил энергию связи на переводной коэффициент вместо деления.",
            "make": make_divide_error,
        },
    ]
