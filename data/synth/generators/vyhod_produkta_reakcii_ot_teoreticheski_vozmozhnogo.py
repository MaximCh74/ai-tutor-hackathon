# Тема: Выход продукта реакции от теоретически возможного. Генератор написан deepseek-v4-pro по названию темы.
import random

REACTIONS = [
    {
        'equation': '2Mg + O2 -> 2MgO',
        'reagent_ru': 'магний', 'reagent_ru_gen': 'магния',
        'reagent_kk': 'магний',
        'product_ru': 'оксид магния', 'product_ru_gen': 'оксида магния',
        'product_kk': 'магний оксиді',
        'M_reagent': 24,
        'M_product': 40,
    },
    {
        'equation': 'Fe + S -> FeS',
        'reagent_ru': 'железо', 'reagent_ru_gen': 'железа',
        'reagent_kk': 'темір',
        'product_ru': 'сульфид железа(II)', 'product_ru_gen': 'сульфида железа(II)',
        'product_kk': 'темір(II) сульфиді',
        'M_reagent': 56,
        'M_product': 88,
    },
    {
        'equation': 'Zn + S -> ZnS',
        'reagent_ru': 'цинк', 'reagent_ru_gen': 'цинка',
        'reagent_kk': 'мырыш',
        'product_ru': 'сульфид цинка', 'product_ru_gen': 'сульфида цинка',
        'product_kk': 'мырыш сульфиді',
        'M_reagent': 65,
        'M_product': 97,
    },
    {
        'equation': 'Ca + Cl2 -> CaCl2',
        'reagent_ru': 'кальций', 'reagent_ru_gen': 'кальция',
        'reagent_kk': 'кальций',
        'product_ru': 'хлорид кальция', 'product_ru_gen': 'хлорида кальция',
        'product_kk': 'кальций хлориді',
        'M_reagent': 40,
        'M_product': 111,
    },
]


def _fmt(value, digits=1):
    return f"{value:.{digits}f}".replace('.', ',')


def _make_variant1(rng):
    reaction = rng.choice(REACTIONS)
    m = rng.randint(10, 200) / 10.0
    y = rng.randint(60, 95)
    M_reag = reaction['M_reagent']
    M_prod = reaction['M_product']

    correct_value = round(m / M_reag * M_prod * y / 100.0, 1)
    wrong_value = round(m * y / 100.0, 1)

    attempts = 0
    while correct_value == wrong_value and attempts < 100:
        m = rng.randint(10, 200) / 10.0
        y = rng.randint(60, 95)
        correct_value = round(m / M_reag * M_prod * y / 100.0, 1)
        wrong_value = round(m * y / 100.0, 1)
        attempts += 1

    m_str = _fmt(m, 1)
    task_ru = (f"Дана реакция: {reaction['equation']}. В реакцию вступило {m_str} г "
               f"{reaction['reagent_ru_gen']} (второй реагент в избытке). Определите массу "
               f"{reaction['product_ru_gen']}, если выход продукта реакции составляет {y}% "
               f"от теоретически возможного. Ответ округлите до десятых.")
    task_kk = (f"{reaction['equation']} реакциясы берілген. Реакцияға {m_str} г "
               f"{reaction['reagent_kk']} алынды (екінші реагент артық мөлшерде). "
               f"{reaction['product_kk']} массасын анықтаңыз, егер реакция өнімінің шығымы "
               f"теориялық мүмкін болатын шығымнан {y}% болса. Жауапты ондық үлеске дейін дөңгелектеңіз.")

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct_value, 1),
        "student_answer": _fmt(wrong_value, 1),
    }


def _make_variant2(rng):
    while True:
        n1 = rng.uniform(0.05, 0.2)
        n2 = n1 * rng.uniform(1.8, 3.0)
        m_Fe = round(n1 * 56, 2)
        m_S = round(n2 * 32, 2)
        n_Fe_round = m_Fe / 56.0
        n_S_round = m_S / 32.0
        if n_S_round > n_Fe_round and m_S > m_Fe:
            break

    y = rng.randint(60, 95)
    correct_value = round(m_Fe / 56.0 * 88.0 * y / 100.0, 1)
    wrong_value = round(m_S / 32.0 * 88.0 * y / 100.0, 1)

    attempts = 0
    while correct_value == wrong_value and attempts < 100:
        while True:
            n1 = rng.uniform(0.05, 0.2)
            n2 = n1 * rng.uniform(1.8, 3.0)
            m_Fe = round(n1 * 56, 2)
            m_S = round(n2 * 32, 2)
            n_Fe_round = m_Fe / 56.0
            n_S_round = m_S / 32.0
            if n_S_round > n_Fe_round and m_S > m_Fe:
                break
        y = rng.randint(60, 95)
        correct_value = round(m_Fe / 56.0 * 88.0 * y / 100.0, 1)
        wrong_value = round(m_S / 32.0 * 88.0 * y / 100.0, 1)
        attempts += 1

    m_Fe_str = _fmt(m_Fe, 2)
    m_S_str = _fmt(m_S, 2)
    task_ru = (f"Дана реакция: Fe + S -> FeS. Для реакции взято {m_Fe_str} г железа и "
               f"{m_S_str} г серы. Вычислите массу сульфида железа(II), полученного при "
               f"выходе продукта реакции {y}% от теоретически возможного. Ответ округлите до десятых.")
    task_kk = (f"Fe + S -> FeS реакциясы берілген. Реакцияға {m_Fe_str} г темір және "
               f"{m_S_str} г күкірт алынды. Реакция өнімінің шығымы теориялық мүмкін "
               f"болатын шығымнан {y}% болғанда түзілген темір(II) сульфидінің массасын "
               f"есептеңіз. Жауапты ондық үлеске дейін дөңгелектеңіз.")

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct_value, 1),
        "student_answer": _fmt(wrong_value, 1),
    }


def variants():
    return [
        {
            "error_type": "no_mole_conversion",
            "error_ru": "Ученик не выполнил пересчёт массы исходного вещества в массу продукта по уравнению реакции, а сразу умножил массу реагента на выход.",
            "make": _make_variant1,
        },
        {
            "error_type": "excess_reactant",
            "error_ru": "Ученик определил количество продукта по реагенту, взятому в избытке, а не по недостатку.",
            "make": _make_variant2,
        },
    ]
