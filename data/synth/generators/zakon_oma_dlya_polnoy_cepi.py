# Тема: Закон Ома для полной цепи. Генератор написан deepseek-v4-pro по названию темы.
import random

def variants():
    def make1(rng):
        E = rng.randint(3, 12)
        r = rng.randint(1, 20) / 10.0
        R = rng.randint(1, 20)
        I_correct = E / (R + r)
        I_wrong = E / R
        correct = f"{I_correct:.2f}".replace('.', ',')
        wrong = f"{I_wrong:.2f}".replace('.', ',')
        task_ru = f"Источник с ЭДС {E} В и внутренним сопротивлением {r} Ом замкнут на внешнее сопротивление {R} Ом. Найдите силу тока в цепи. Ответ укажите в амперах, округлите до сотых."
        task_kk = f"ЭҚК {E} В және ішкі кедергісі {r} Ом болатын ток көзі {R} Ом сыртқы кедергіге қосылған. Тізбектегі ток күшін табыңыз. Жауапты ампермен көрсетіп, жүздікке дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct,
            "student_answer": wrong
        }

    def make2(rng):
        E = rng.randint(3, 12)
        r = rng.randint(1, 20) / 10.0
        R = rng.randint(1, 20)
        U_correct = E * R / (R + r)
        U_wrong = E
        correct = f"{U_correct:.2f}".replace('.', ',')
        wrong = f"{U_wrong:.2f}".replace('.', ',')
        task_ru = f"ЭДС источника {E} В, внутреннее сопротивление {r} Ом. К источнику подключен резистор сопротивлением {R} Ом. Найдите напряжение на зажимах источника (на внешнем резисторе). Ответ укажите в вольтах, округлите до сотых."
        task_kk = f"Ток көзінің ЭҚК {E} В, ішкі кедергісі {r} Ом. Ток көзіне {R} Ом кедергісі бар резистор қосылған. Ток көзінің қысқыштарындағы кернеуді (сыртқы резистордағы кернеуді) табыңыз. Жауапты вольтпен көрсетіп, жүздікке дейін дөңгелектеңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct,
            "student_answer": wrong
        }

    return [
        {
            "error_type": "missing_internal_resistance",
            "error_ru": "Ученик не учёл внутреннее сопротивление источника, применив закон Ома для участка цепи вместо закона Ома для полной цепи.",
            "make": make1
        },
        {
            "error_type": "terminal_voltage_equals_emf",
            "error_ru": "Ученик принял напряжение на зажимах источника равным ЭДС, не вычислив падение напряжения на внутреннем сопротивлении.",
            "make": make2
        }
    ]
