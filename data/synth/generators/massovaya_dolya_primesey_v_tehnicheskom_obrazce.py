# Тема: Массовая доля примесей в техническом образце. Генератор написан deepseek-v4-pro по названию темы.
import random

def _fmt_num(x, decimals=0, strip_zeros=False):
    if decimals <= 0:
        s = str(int(round(x)))
    else:
        s = f"{x:.{decimals}f}"
        if strip_zeros and '.' in s:
            s = s.rstrip('0').rstrip('.')
    return s.replace('.', ',')

def variants():
    def make_first(rng):
        while True:
            m_sample = rng.randint(20, 80)
            max_k = (m_sample - 1) // 5
            if max_k < 1:
                continue
            k = rng.randint(1, max_k)
            m_caco3 = 5 * k
            v_co2 = m_caco3 * 0.224
            w_imp = (m_sample - m_caco3) / m_sample * 100
            correct = _fmt_num(round(w_imp, 1), 1)
            student = _fmt_num(round(100 - w_imp, 1), 1)
            if correct != student:
                break

        v_str = _fmt_num(v_co2, 2, True)
        m_str = str(m_sample)
        task_ru = (
            f"Технический образец известняка (CaCO3) массой {m_str} г "
            f"обработали избытком соляной кислоты. При этом выделилось {v_str} л "
            f"углекислого газа (н.у.). Вычислите массовую долю примесей в образце (%). "
            f"Ответ дайте в процентах, округлив до десятых."
        )
        task_kk = (
            f"Массасы {m_str} г техникалық әктас (CaCO3) үлгісін артық мөлшердегі "
            f"тұз қышқылымен өңдеді. Бұл кезде {v_str} л көмірқышқыл газы бөлінді (қ.ж.). "
            f"Үлгідегі қоспалардың массалық үлесін есептеңіз (%). "
            f"Жауапты пайызбен беріп, ондыққа дейін дөңгелектеңіз."
        )
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct,
            "student_answer": student,
        }

    def make_second(rng):
        while True:
            m_sample = rng.randint(50, 1000)
            w_imp = rng.randint(1, 49)
            m_pure = m_sample * (100 - w_imp) / 100
            m_imp = m_sample * w_imp / 100
            correct = _fmt_num(round(m_pure), 0)
            student = _fmt_num(round(m_imp), 0)
            if correct != student:
                break

        m_str = str(m_sample)
        w_str = str(w_imp)
        task_ru = (
            f"Массовая доля примесей в техническом образце соды (Na2CO3) массой "
            f"{m_str} г составляет {w_str}%. Вычислите массу чистого карбоната натрия "
            f"в этом образце. Ответ дайте в граммах, округлив до целых."
        )
        task_kk = (
            f"Массасы {m_str} г техникалық сода (Na2CO3) үлгісіндегі қоспалардың "
            f"массалық үлесі {w_str}% құрайды. Осы үлгідегі таза натрий карбонатының "
            f"массасын есептеңіз. Жауапты граммен беріп, бүтін санға дейін дөңгелектеңіз."
        )
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": correct,
            "student_answer": student,
        }

    return [
        {
            "error_type": "mass_fraction_of_pure_substance_instead_of_impurities",
            "error_ru": "Ученик вычислил массовую долю чистого вещества, а не примесей, и записал её как ответ.",
            "make": make_first,
        },
        {
            "error_type": "mass_of_impurities_instead_of_pure_substance",
            "error_ru": "Ученик вычислил массу примесей, а не массу чистого вещества.",
            "make": make_second,
        },
    ]
