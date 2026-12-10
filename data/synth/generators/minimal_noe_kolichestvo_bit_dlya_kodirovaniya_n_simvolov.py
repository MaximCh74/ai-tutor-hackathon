# Тема: Минимальное количество бит для кодирования N символов. Генератор написан deepseek-v4-pro по названию темы.
import math

def variants():
    def make_variant1(rng):
        while True:
            N = rng.randint(3, 200)
            if (N & (N - 1)) != 0:
                break
        correct = math.ceil(math.log2(N))
        student = (N).bit_length() - 1
        task_ru = f"Мощность алфавита составляет {N} символов. Какое минимальное количество бит потребуется для кодирования одного символа такого алфавита? Ответ дайте целым числом бит."
        task_kk = f"Алфавиттің қуаты {N} символдан тұрады. Осы алфавиттің бір символын кодтау үшін қажетті ең аз бит саны қанша? Жауапты бүтін бит санымен беріңіз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(student)
        }

    def make_variant2(rng):
        while True:
            N = rng.randint(3, 200)
            K = rng.randint(2, 100)
            bN = math.ceil(math.log2(N))
            bK = math.ceil(math.log2(K))
            if bN != bK:
                break
        correct = K * bN
        student = K * bK
        task_ru = f"Сообщение состоит из {K} символов алфавита мощностью {N}. Каждый символ кодируется одинаковым минимально возможным целым числом бит. Определите информационный объем сообщения в битах."
        task_kk = f"Хабарлама қуаты {N} болатын алфавиттің {K} символынан тұрады. Әр символ бірдей ең аз мүмкін бүтін бит санымен кодталады. Хабарламаның ақпараттық көлемін битпен анықтаңыз."
        return {
            "task_ru": task_ru,
            "task_kk": task_kk,
            "correct_answer": str(correct),
            "student_answer": str(student)
        }

    return [
        {
            "error_type": "floor_instead_of_ceil",
            "error_ru": "Ученик округлил результат логарифма в меньшую сторону вместо округления в большую.",
            "make": make_variant1
        },
        {
            "error_type": "confuse_alphabet_size_and_message_length",
            "error_ru": "Ученик перепутал мощность алфавита и длину сообщения при вычислении количества бит на символ.",
            "make": make_variant2
        }
    ]
