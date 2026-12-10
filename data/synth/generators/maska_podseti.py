# Тема: маска подсети. Генератор написан deepseek-v4-pro по названию темы.
import random

def int_to_dotted(ip_int):
    return f"{(ip_int >> 24) & 0xFF}.{(ip_int >> 16) & 0xFF}.{(ip_int >> 8) & 0xFF}.{ip_int & 0xFF}"

def mask_last_octet(prefix):
    return 256 - (1 << (32 - prefix))

def make_variant1(rng):
    p = rng.randint(25, 30)
    host_bits = 32 - p
    usable = (1 << host_bits) - 2
    x = rng.randint(0, 255)
    network_int = (192 << 24) | (168 << 16) | (x << 8) | 0
    h = rng.randint(1, usable)
    ip_int = network_int + h
    ip_str = int_to_dotted(ip_int)
    correct = str(usable)
    student = str(1 << host_bits)
    task_ru = f"Для узла с IP-адресом {ip_str} и длиной префикса /{p} определите количество доступных адресов (узлов) в этой подсети. Ответ дайте целым числом."
    task_kk = f"IP мекенжайы {ip_str} және префикс ұзындығы /{p} берілген түйін үшін осы ішкі желідегі қолжетімді адрестер (түйіндер) санын анықтаңыз. Жауапты бүтін сан ретінде беріңіз."
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": correct, "student_answer": student}

def make_variant2(rng):
    original_prefix = 24
    possible_new = [25, 26, 27, 29, 30]
    new_prefix = rng.choice(possible_new)
    x = rng.randint(0, 255)
    last_octet = mask_last_octet(new_prefix)
    subnets = 1 << (new_prefix - original_prefix)
    hosts_per_subnet = 1 << (32 - new_prefix)
    correct = str(subnets)
    student = str(hosts_per_subnet)
    task_ru = f"Сеть 192.168.{x}.0/24 разбивается на подсети с маской 255.255.255.{last_octet}. Сколько подсетей получится? Ответ дайте целым числом."
    task_kk = f"192.168.{x}.0/24 желісі 255.255.255.{last_octet} маскасы бар ішкі желілерге бөлінеді. Қанша ішкі желі пайда болады? Жауапты бүтін сан ретінде беріңіз."
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": correct, "student_answer": student}

def make_variant3(rng):
    original_prefix = 24
    n_c = rng.randint(3, 7)
    if rng.random() < 0.5:
        H = (1 << (n_c - 1)) - 1
    else:
        H = 1 << (n_c - 1)
    x = rng.randint(0, 255)
    correct_prefix = 32 - n_c
    student_prefix = 32 - (n_c - 1)
    correct = str(correct_prefix)
    student = str(student_prefix)
    task_ru = f"В сети 192.168.{x}.0/24 требуется создать подсети, в каждой из которых должно быть не менее {H} узлов. Какую минимальную длину префикса нужно использовать? Ответ дайте целым числом."
    task_kk = f"192.168.{x}.0/24 желісінде әрқайсысында кемінде {H} түйін болатын ішкі желілер құру қажет. Қандай минималды префикс ұзындығын қолдану керек? Жауапты бүтін сан ретінде беріңіз."
    return {"task_ru": task_ru, "task_kk": task_kk, "correct_answer": correct, "student_answer": student}

def variants():
    return [
        {
            "error_type": "usable_hosts_forgot_subtract_two",
            "error_ru": "Ученик не вычел адрес сети и широковещательный адрес при подсчёте числа доступных узлов.",
            "make": make_variant1
        },
        {
            "error_type": "subnets_vs_hosts",
            "error_ru": "Ученик вычислил количество узлов в подсети вместо количества подсетей.",
            "make": make_variant2
        },
        {
            "error_type": "prefix_hosts_off_by_two",
            "error_ru": "Ученик не учёл адрес сети и широковещательный адрес при расчёте минимальной длины префикса.",
            "make": make_variant3
        }
    ]
