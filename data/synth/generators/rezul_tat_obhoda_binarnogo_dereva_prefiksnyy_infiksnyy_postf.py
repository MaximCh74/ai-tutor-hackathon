# Тема: Результат обхода бинарного дерева (префиксный, инфиксный, постфиксный). Генератор написан deepseek-v4-pro по названию темы.
import random

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class Node:
    __slots__ = ("val", "left", "right")

    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


def random_tree(rng, n, values):
    if n == 0:
        return None
    left_n = rng.randint(0, n - 1)
    right_n = n - 1 - left_n
    val = next(values)
    return Node(val, random_tree(rng, left_n, values), random_tree(rng, right_n, values))


def tree_to_string(node):
    if node is None:
        return ""
    left = tree_to_string(node.left)
    right = tree_to_string(node.right)
    val = str(node.val)
    if left and right:
        return f"{val}({left},{right})"
    if left:
        return f"{val}({left},)"
    if right:
        return f"{val}(,{right})"
    return val


def preorder(node):
    if node is None:
        return []
    return [str(node.val)] + preorder(node.left) + preorder(node.right)


def inorder(node):
    if node is None:
        return []
    return inorder(node.left) + [str(node.val)] + inorder(node.right)


def postorder(node):
    if node is None:
        return []
    return postorder(node.left) + postorder(node.right) + [str(node.val)]


def rnl(node):
    if node is None:
        return []
    return rnl(node.right) + [str(node.val)] + rnl(node.left)


def make_variant1(rng):
    while True:
        n = rng.randint(6, 9)
        labels = rng.sample(ALPHABET, n)
        root = random_tree(rng, n, iter(labels))
        tree = tree_to_string(root)
        correct = ",".join(postorder(root))
        student = ",".join(preorder(root))
        if correct != student:
            return {
                "task_ru": f"Дано бинарное дерево с латинскими буквами в узлах в записи X(L,R), где X — корень, L — левое поддерево, R — правое; пустое поддерево — пустая строка: {tree}. Выполните постфиксный обход (левое поддерево → правое поддерево → корень) и запишите буквы через запятую без пробелов.",
                "task_kk": f"Түйіндерінде латын әріптері бар бинарлық ағаш X(L,R) жазуында берілген, мұндағы X — түбір, L — сол жақ ішкі ағаш, R — оң жақ ішкі ағаш; бос ішкі ағаш — бос жол: {tree}. Постфикстік айналымды орындаңыз (сол жақ ішкі ағаш → оң жақ ішкі ағаш → түбір) және әріптерді үтір арқылы бос орынсыз жазыңыз.",
                "correct_answer": correct,
                "student_answer": student,
            }


def make_variant2(rng):
    while True:
        n = rng.randint(6, 9)
        labels = rng.sample(ALPHABET, n)
        root = random_tree(rng, n, iter(labels))
        tree = tree_to_string(root)
        correct = ",".join(inorder(root))
        student = ",".join(rnl(root))
        if correct != student:
            return {
                "task_ru": f"Дано бинарное дерево с латинскими буквами в узлах в записи X(L,R), где X — корень, L — левое поддерево, R — правое; пустое поддерево — пустая строка: {tree}. Выполните симметричный (центрированный) обход (левое поддерево → корень → правое поддерево) и запишите буквы через запятую без пробелов.",
                "task_kk": f"Түйіндерінде латын әріптері бар бинарлық ағаш X(L,R) жазуында берілген, мұндағы X — түбір, L — сол жақ ішкі ағаш, R — оң жақ ішкі ағаш; бос ішкі ағаш — бос жол: {tree}. Инфикстік (симметриялы) айналымды орындаңыз (сол жақ ішкі ағаш → түбір → оң жақ ішкі ағаш) және әріптерді үтір арқылы бос орынсыз жазыңыз.",
                "correct_answer": correct,
                "student_answer": student,
            }


def variants():
    return [
        {
            "error_type": "preorder_instead_of_postorder",
            "error_ru": "Ученик перепутал порядки обхода и записал последовательность префиксного обхода вместо постфиксного.",
            "make": make_variant1,
        },
        {
            "error_type": "right_before_left_in_inorder",
            "error_ru": "Ученик перепутал порядок обхода поддеревьев и выполнил симметричный обход как правое поддерево — корень — левое поддерево.",
            "make": make_variant2,
        },
    ]
