# Тема: Разбиение виртуального адреса на номер страницы и смещение. Генератор написан deepseek-v4-pro по названию темы.
def _make_var1(rng):
    page_size_bits = rng.randint(12, 20)
    page_size = 2 ** page_size_bits
    while True:
        address = rng.randint(page_size, 2**32 - 1)
        page_number = address // page_size
        offset = address % page_size
        if page_number != offset:
            break
    correct = str(page_number)
    student = str(offset)
    task_ru = f"Виртуальный адрес равен {address} байт, размер страницы {page_size} байт. Найдите номер страницы. Ответ дайте целым числом."
    task_kk = f"Виртуалды адрес {address} байт, парақ өлшемі {page_size} байт. Парақ нөмірін табыңыз. Жауапты бүтін санмен беріңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student
    }

def _make_var2(rng):
    address_bits = rng.choice([16, 20, 24, 32, 48, 64])
    page_size_bits = rng.randint(12, min(20, address_bits - 1))
    page_size = 2 ** page_size_bits
    page_number_bits = address_bits - page_size_bits
    num_pages = 2 ** page_number_bits
    correct = str(page_number_bits)
    student = str(num_pages)
    task_ru = f"Разрядность виртуального адреса составляет {address_bits} бит, размер страницы {page_size} байт (2^{page_size_bits}). Сколько бит отводится под номер страницы? Ответ дайте целым числом."
    task_kk = f"Виртуалды адрестің разрядтылығы {address_bits} бит, парақ өлшемі {page_size} байт (2^{page_size_bits}). Парақ нөміріне қанша бит бөлінеді? Жауапты бүтін санмен беріңіз."
    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": correct,
        "student_answer": student
    }

def variants():
    return [
        {
            "error_type": "page_offset_confusion",
            "error_ru": "Ученик перепутал номер страницы и смещение и записал смещение вместо номера страницы.",
            "make": _make_var1
        },
        {
            "error_type": "page_count_instead_of_bits",
            "error_ru": "Ученик вычислил количество страниц, а не количество бит, отводимых под номер страницы.",
            "make": _make_var2
        }
    ]
