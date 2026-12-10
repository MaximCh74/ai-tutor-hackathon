# Тема: Дифракционная решётка. Генератор написан deepseek-v4-pro по названию темы.
import math
import random


def _format_decimal(value, digits=2):
    """Format a float with given digits after decimal, using comma as decimal separator."""
    return f"{value:.{digits}f}".replace('.', ',')


def _make_variant1(rng):
    while True:
        m = rng.choice([1, 2])
        phi = rng.randint(10, 70)
        if phi == 45:
            continue
        lambda_nm = rng.randint(400, 700)
        phi_rad = math.radians(phi)
        sin_val = math.sin(phi_rad)
        cos_val = math.cos(phi_rad)
        if abs(sin_val) < 1e-12 or abs(cos_val) < 1e-12:
            continue
        d_correct_mkm = m * lambda_nm / (sin_val * 1000.0)
        d_wrong_mkm = m * lambda_nm / (cos_val * 1000.0)
        correct_str = _format_decimal(d_correct_mkm, 2)
        wrong_str = _format_decimal(d_wrong_mkm, 2)
        if correct_str != wrong_str:
            break

    task_ru = (
        f"На дифракционную решётку нормально падает монохроматический свет "
        f"с длиной волны {lambda_nm} нм. Максимум {m}-го порядка наблюдается под углом {phi}°. "
        f"Определите период решётки. Ответ дайте в микрометрах, округлите до сотых."
    )
    task_kk = (
        f"Дифракциялық торға толқын ұзындығы {lambda_nm} нм монохромат жарық перпендикуляр түседі. "
        f"{m}-ші ретті максимум {phi}° бұрышпен байқалады. "
        f"Тордың периодын анықтаңыз. Жауапты микрометрмен беріп, жүздікке дейін дөңгелектеңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct_str,
        "student_answer": wrong_str,
    }


def _make_variant2(rng):
    while True:
        N = rng.randint(200, 1000)   # штрихов на мм
        lambda_nm = rng.randint(400, 700)
        d_nm = 1_000_000.0 / N
        ratio = d_nm / lambda_nm
        # если отношение целое, floor и ceil совпадают — пропускаем
        if abs(ratio - round(ratio)) < 1e-12:
            continue
        k_max = math.floor(ratio)
        k_wrong = math.ceil(ratio)
        if k_max != k_wrong:
            break

    task_ru = (
        f"Дифракционная решётка имеет {N} штрихов на миллиметр. На неё нормально падает свет "
        f"с длиной волны {lambda_nm} нм. Определите наибольший порядок дифракционного максимума. "
        f"Ответ дайте целым числом."
    )
    task_kk = (
        f"Дифракциялық тордың әр миллиметрінде {N} сызық бар. Оған толқын ұзындығы {lambda_nm} нм "
        f"жарық перпендикуляр түседі. Дифракциялық максимумның ең үлкен ретін анықтаңыз. "
        f"Жауапты бүтін санмен беріңіз."
    )
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": str(k_max),
        "student_answer": str(k_wrong),
    }


def variants():
    return [
        {
            "error_type": "cos_instead_of_sin",
            "error_ru": "Ученик использовал косинус вместо синуса в формуле дифракционной решётки.",
            "make": _make_variant1,
        },
        {
            "error_type": "round_up_instead_of_floor",
            "error_ru": "Ученик округлил отношение d/λ в большую сторону, не учитывая, что порядок максимума должен быть целым и не превышать d/λ.",
            "make": _make_variant2,
        },
    ]
