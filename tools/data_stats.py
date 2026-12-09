"""Статистика открытых данных: распределения, длины эталонов в токенах, пересечение тем."""
import sys
import pandas as pd
from transformers import AutoTokenizer

tr = pd.read_csv("data/train.csv", dtype=str, keep_default_na=False)
ck = pd.read_csv("data/check.csv", dtype=str, keep_default_na=False)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")

def vc(df, col, n=60):
    s = df[col].value_counts()
    return s.head(n).to_string()

for name, df in [("TRAIN", tr), ("CHECK", ck)]:
    print(f"\n##### {name}: {len(df)} записей")
    for col in ["subject", "language", "level", "is_correct"]:
        print(f"\n-- {col}\n{vc(df, col)}")
    print(f"\n-- subject x language\n{pd.crosstab(df.subject, df.language)}")
    print(f"\n-- тем: {df.topic.nunique()}, типов ошибок: {df.error_type.nunique()}")

print("\n-- error_type (train)\n" + vc(tr, "error_type", 100))
print("\n-- error_type по предметам (train)")
for s, g in tr.groupby("subject"):
    print(s, g.error_type.nunique(), sorted(g.error_type.unique()))

print("\n-- темы train по предметам")
for s, g in tr.groupby("subject"):
    print(f"{s}: {g.topic.nunique()} тем")
tt, ct = set(tr.topic), set(ck.topic)
print(f"\nТем в check: {len(ct)}; из них нет в train: {len(ct - tt)} -> {sorted(ct - tt)}")
et_t, et_c = set(tr.error_type), set(ck.error_type)
print(f"Типов ошибок в check нет в train: {sorted(et_c - et_t)}")
# пересечение задач
print("Совпадающих задач train∩check:", len(set(tr.task) & set(ck.task)))

def ntok(s):
    return len(tok(s, add_special_tokens=False)["input_ids"])

import json
def ref_json(r):
    return json.dumps({"diagnosis": r.ref_diagnosis,
                       "hint_steps": [h.strip() for h in r.ref_hints.split("|") if h.strip()],
                       "check_question": r.ref_check}, ensure_ascii=False)
tr["ref_tok"] = [ntok(ref_json(r)) for r in tr.itertuples()]
tr["task_tok"] = [ntok(t) for t in tr.task]
tr["n_hints"] = [len([h for h in x.split("|") if h.strip()]) for x in tr.ref_hints]
print("\n-- длина эталонного JSON в токенах (train)")
print(tr.groupby("language").ref_tok.describe().round(1).to_string())
print(tr.groupby("is_correct").ref_tok.describe().round(1).to_string())
print("\n-- длина условия в токенах")
print(tr.groupby("language").task_tok.describe().round(1).to_string())
print("\n-- число шагов в ref_hints\n" + tr.n_hints.value_counts().sort_index().to_string())

# утечка в эталонах по leak.py
sys.path.insert(0, ".")
from app.leak import leaks_answer, is_same_answer
lk = 0; agree = 0
for r in tr.itertuples():
    same = is_same_answer(r.student_answer, r.correct_answer)
    agree += (same == (r.is_correct == "true"))
    if not same and leaks_answer(" ".join([r.ref_diagnosis, r.ref_hints, r.ref_check]), r.correct_answer, r.task):
        lk += 1
print(f"\nis_same_answer совпадает с is_correct: {agree}/{len(tr)}")
print(f"Эталонов train с утечкой по leak.py: {lk}")
# примеры ответов
print("\n-- образцы correct_answer")
print(tr.correct_answer.sample(40, random_state=1).tolist())
