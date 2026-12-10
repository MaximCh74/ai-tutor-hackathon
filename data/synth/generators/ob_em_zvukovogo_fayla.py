# Тема: Объём звукового файла. Генератор написан deepseek-v4-pro по названию темы.
from decimal import Decimal, ROUND_HALF_UP


FREQ_HZ = [8000, 11025, 22050, 44100, 48000, 96000]


def _fmt(value, digits=0):
    quantum = Decimal(1).scaleb(-digits)
    d = Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)
    if digits == 0:
        s = str(int(d))
    else:
        s = str(d)
    return s.replace('.', ',')


def _fmt_freq(hz):
    if hz % 1000 == 0:
        return str(hz // 1000)
    khz = f"{hz / 1000:.3f}".rstrip('0').rstrip('.')
    return khz.replace('.', ',')


def _make_variant1(rng):
    freq_hz = rng.choice(FREQ_HZ)
    bits = rng.choice([8, 12, 16, 24, 32])
    mins = rng.randint(1, 12)

    total_bits = freq_hz * bits * 2 * mins * 60
    size_mb = total_bits / (8 * 1024 * 1024)
    wrong_size_mb = size_mb / 2

    freq_str = _fmt_freq(freq_hz)

    task_ru = (
        f"Звуковой файл записан в стереоформате с частотой дискретизации {freq_str} кГц "
        f"и глубиной кодирования {bits} бит. Длительность звучания составляет {mins} мин. "
        f"Считайте, что 1 Мбайт = 1024 Кбайт, 1 Кбайт = 1024 байт. "
        f"Определите информационный объём файла в мегабайтах. "
        f"Ответ округлите до одного знака после запятой."
    )
    task_kk = (
        f"Дыбыстық файл стереоформатта, дискретизация жиілігі {freq_str} кГц "
        f"және кодтау тереңдігі {bits} бит болып жазылған. Дыбыс ұзақтығы {mins} мин. "
        f"1 Мбайт = 1024 Кбайт, 1 Кбайт = 1024 байт деп есептеңіз. "
        f"Файлдың ақпараттық көлемін мегабайтпен анықтаңыз. "
        f"Жауапты ондық үтірден кейін бір таңбаға дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(size_mb, 1),
        "student_answer": _fmt(wrong_size_mb, 1),
    }


def _make_variant2(rng):
    size_mb = rng.randint(10, 200)
    mins = rng.randint(2, 10)

    total_bits = size_mb * 1024 * 1024 * 8
    correct_kbps = total_bits / (mins * 60) / 1000
    wrong_kbps = total_bits / mins / 1000

    task_ru = (
        f"Аудиофайл объёмом {size_mb} Мбайт имеет длительность {mins} мин. "
        f"Считайте, что 1 Мбайт = 1024 Кбайт, 1 Кбайт = 1024 байт, 1 кбит = 1000 бит. "
        f"Определите битрейт аудиофайла в кбит/с. Ответ округлите до целого числа."
    )
    task_kk = (
        f"Аудиофайлдың көлемі {size_mb} Мбайт, ұзақтығы {mins} мин. "
        f"1 Мбайт = 1024 Кбайт, 1 Кбайт = 1024 байт, 1 кбит = 1000 бит деп есептеңіз. "
        f"Аудиофайлдың битрейтін кбит/с-пен анықтаңыз. "
        f"Жауапты бүтін санға дейін дөңгелектеңіз."
    )

    return {
        "task_ru": task_ru,
        "task_kk": task_kk,
        "correct_answer": _fmt(correct_kbps, 0),
        "student_answer": _fmt(wrong_kbps, 0),
    }


def variants():
    return [
        {
            "error_type": "forgot_stereo_multiplier",
            "error_ru": "Ученик не учёл количество каналов и рассчитал объём монофонического файла вместо стерео.",
            "make": _make_variant1,
        },
        {
            "error_type": "forgot_minutes_to_seconds",
            "error_ru": "Ученик забыл перевести минуты в секунды и подставил время в минутах в формулу битрейта.",
            "make": _make_variant2,
        },
    ]
