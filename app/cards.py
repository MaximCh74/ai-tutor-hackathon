"""Офлайн-справочник: классификатор темы по тексту условия и подбор карточки.

Классика, не вторая модель: TF-IDF по символьным n-граммам (3–5) внутри слов, косинусное
сходство, только среди тем того же предмета.

1. Центроиды тем по условиям открытого train.csv. Сходство ≥ CARD_T_TASK (0.40) — тема
   знакомая, берём её карточку. На знакомых темах верных 100 % (мин. сходство 0.52), у
   чужих тем максимум 0.30, так что порог с запасом с обеих сторон.
2. Иначе тема незнакомая: ищем по тексту самих карточек (~150 тем, включая соседние).
   Сходство ≥ CARD_T_CARD (0.15) — подставляем, ниже порога — без карточки.
   Проверка на 5 отложенных темах (их условия из индекса убраны, карточки написаны только
   по названию): своя карточка у 62 % записей, чужих карточек 0 %, у 38 % карточки нет.

CARD_HOLDOUT=1 — убрать условия 5 отложенных тем из индекса (эксперимент и его оценка).
Чистый Python, без зависимостей: индекс строится за доли секунды при старте сервиса.
"""

from __future__ import annotations

import csv
import json
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARDS_PATH = Path(os.getenv("CARDS_PATH", ROOT / "data" / "cards" / "cards.json"))
TRAIN_PATH = Path(os.getenv("TRAIN_PATH", ROOT / "data" / "train.csv"))
HOLDOUT_TOPICS = {
    "КПД цикла Карно", "формула Байеса", "законы Фарадея", "маска подсети",
    "интегрирование по частям",
}
_WORD = re.compile(r"[a-zа-яёәғқңөұүһі]+", re.I)


def _grams(text: str, n_min: int = 3, n_max: int = 5) -> Counter:
    out: Counter = Counter()
    for w in _WORD.findall(text.lower().replace("ё", "е")):
        w = f" {w} "
        for n in range(n_min, n_max + 1):
            for i in range(len(w) - n + 1):
                out[w[i:i + n]] += 1
    return out


def card_text(c: dict) -> str:
    parts = [c.get("topic_ru", ""), c.get("topic_kk", ""), c.get("rule_ru", ""), c.get("rule_kk", "")]
    for k in ("keywords_ru", "keywords_kk"):  # ключевые слова — дважды: это слова из условий задач
        parts += list(c.get(k) or []) * 2
    return " ".join(p for p in parts if p)


def _cos(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(g, 0.0) for g, x in a.items())


def _normed(v: dict[str, float]) -> dict[str, float]:
    n = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {g: x / n for g, x in v.items()}


class CardIndex:
    def __init__(self, cards: list[dict], tasks: list[dict]):
        self.cards = cards
        self.by_topic = {c["topic_ru"]: c for c in cards}
        task_tfs = [_grams(r["task"]) for r in tasks]
        card_tfs = [_grams(card_text(c)) for c in cards]
        df: Counter = Counter()
        for tf in task_tfs + card_tfs:
            df.update(tf.keys())
        n = len(task_tfs) + len(card_tfs)
        self.idf = {g: math.log((1 + n) / (1 + d)) + 1 for g, d in df.items()}

        sums: dict[str, Counter] = defaultdict(Counter)
        self.topic_subject: dict[str, str] = {}
        for r, tf in zip(tasks, task_tfs):
            for g, x in self._vec(tf).items():
                sums[r["topic"]][g] += x
            self.topic_subject[r["topic"]] = r["subject"]
        self.centroids = {t: _normed(dict(c)) for t, c in sums.items()}
        self.card_vecs = [self._vec(tf) for tf in card_tfs]

    def _vec(self, tf: Counter) -> dict[str, float]:
        return _normed({g: (1 + math.log(c)) * self.idf[g] for g, c in tf.items() if g in self.idf})

    def best_topic(self, task: str, subject: str | None) -> tuple[float, str | None]:
        q = self._vec(_grams(task))
        return max(((_cos(q, c), t) for t, c in self.centroids.items()
                    if not subject or self.topic_subject[t] == subject), default=(0.0, None))

    def best_card(self, task: str, subject: str | None) -> tuple[float, dict | None]:
        q = self._vec(_grams(task))
        return max(((_cos(q, v), c) for c, v in zip(self.cards, self.card_vecs)
                    if not subject or c.get("subject") == subject),
                   key=lambda t: t[0], default=(0.0, None))


_INDEX: CardIndex | None = None


def index() -> CardIndex | None:
    global _INDEX
    if _INDEX is None and CARDS_PATH.exists():
        holdout = os.getenv("CARD_HOLDOUT", "0") == "1"
        tasks = []
        if TRAIN_PATH.exists():
            with TRAIN_PATH.open(encoding="utf-8") as f:
                tasks = [r for r in csv.DictReader(f) if not (holdout and r["topic"] in HOLDOUT_TOPICS)]
        _INDEX = CardIndex(json.loads(CARDS_PATH.read_text(encoding="utf-8")), tasks)
    return _INDEX


def find_card(row: dict) -> tuple[dict | None, str]:
    """Карточка для записи и способ, которым её нашли: task / card / none."""
    idx = index()
    if idx is None:
        return None, "none"
    t_task = float(os.getenv("CARD_T_TASK", "0.40"))
    t_card = float(os.getenv("CARD_T_CARD", "0.15"))
    s, topic = idx.best_topic(row["task"], row.get("subject"))
    if topic and s >= t_task and topic in idx.by_topic:
        return idx.by_topic[topic], "task"
    s, card = idx.best_card(row["task"], row.get("subject"))
    if card and s >= t_card:
        return card, "card"
    return None, "none"


def card_line(card: dict, language: str) -> str:
    lang = "kk" if language == "kk" else "ru"
    return f"Справка: {card.get(f'rule_{lang}', '')} Типичная ошибка: {card.get(f'error_{lang}', '')}".strip()
