"""SFT Qwen3.5-0.8B на data/train.csv → слияние LoRA → GGUF (llama.cpp b13075) → model.gguf.

Запуск (Kaggle, GPU T4, Internet On) из корня клона репозитория:
    python kaggle/train_sft.py

Переменные окружения (значения по умолчанию = финальная модель):
    HOLDOUT=0        1 — отложить темы VALID_TOPICS для проверки обобщения (эксперимент)
    EXTRA_CSV=       доп. обучающие записи: CSV через запятую, пути от корня репозитория, столбцы как
                     в data/train.csv (синтетика tools/synth_topics.py); в проверочную часть не идут
    EPOCHS=3  LR=2e-4  LORA_R=64  LORA_ALPHA=64  BATCH=8  SEED=42
    OUTTYPE=q8_0     тип GGUF из convert_hf_to_gguf.py (q8_0 / f16 / bf16)
    QUANTS=          доп. кванты через llama-quantize, напр. "Q6_K,Q5_K_M,Q4_K_M"; после @ — тип матрицы
                     словаря: "Q4_K_M@q4_k" = llama-quantize --token-embedding-type q4_k … Q4_K_M
    FINAL_QUANT=     какой из квантов становится model.gguf (файл для релиза); пусто — model.gguf = OUTTYPE
    OUT_DIR=/kaggle/working

Почему слияние «вручную»: веса LoRA вливаются прямо в копию исходных safetensors
Qwen/Qwen3.5-0.8B (те же имена тензоров, конфиг, MTP-голова и визуальная часть),
и конвертация идёт тем же скриптом, что у базового образа организаторов. Так GGUF
структурно совпадает с /opt/models/base.gguf.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.prompting import USE_CARDS, prompt_text, target_text  # noqa: E402

BASE = "Qwen/Qwen3.5-0.8B"
LLAMA_TAG = "b13075"  # та же версия llama.cpp, что в базовом образе
SEED = int(os.getenv("SEED", "42"))
HOLDOUT = os.getenv("HOLDOUT", "0") == "1"
EXTRA_CSV = [p for p in os.getenv("EXTRA_CSV", "").split(",") if p.strip()]
EPOCHS = float(os.getenv("EPOCHS", "3"))
LR = float(os.getenv("LR", "2e-4"))
LORA_R = int(os.getenv("LORA_R", "64"))
LORA_ALPHA = int(os.getenv("LORA_ALPHA", "64"))
BATCH = int(os.getenv("BATCH", "8"))
# Сколько примеров идёт в видеокарту за раз; градиент копится до BATCH (T4 не вмещает 8 сразу)
MICRO_BATCH = min(int(os.getenv("MICRO_BATCH", "2")), BATCH)
# Справочник (CARDS=1): доля обучающих примеров без карточки — чтобы промпт без неё не был для модели новым
# (на незнакомых темах карточка находится не всегда)
CARD_DROP = float(os.getenv("CARD_DROP", "0.15"))
# Замер потерь на отложенных темах каждые N шагов (0 — только по эпохам)
EVAL_EVERY = int(os.getenv("EVAL_EVERY", "0"))
OUTTYPE = os.getenv("OUTTYPE", "q8_0")
QUANTS = [q for q in os.getenv("QUANTS", "").split(",") if q]
FINAL_QUANT = os.getenv("FINAL_QUANT", "")
if FINAL_QUANT and FINAL_QUANT not in QUANTS:
    QUANTS.append(FINAL_QUANT)
OUT = Path(os.getenv("OUT_DIR", "/kaggle/working"))
WORK = Path(os.getenv("WORK_DIR", "/kaggle/tmp" if Path("/kaggle").exists() else "/tmp/sft"))
MAX_STEPS = int(os.getenv("MAX_STEPS", "0"))  # >0 — короткий прогон для проверки кода

# Темы, целиком отложенные для проверки обобщения (имитация незнакомых тем жюри)
VALID_TOPICS = {
    "КПД цикла Карно", "формула Байеса", "законы Фарадея", "маска подсети",
    "интегрирование по частям",
}
# Линейные слои языковой части, на которые вешаем LoRA (визуальная часть и MTP не трогаем)
TARGETS = r".*language_model\.layers\.\d+\.(self_attn\.(q|k|v|o)_proj|linear_attn\.(in_proj_qkv|in_proj_z|out_proj)|mlp\.(gate|up|down)_proj)"


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def sh(cmd: str) -> None:
    log("$ " + cmd)
    subprocess.run(cmd, shell=True, check=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_rows() -> tuple[list[dict], list[dict]]:
    with (ROOT / "data" / "train.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    extra = []
    for name in EXTRA_CSV:
        with (ROOT / name.strip()).open(encoding="utf-8") as f:
            extra += list(csv.DictReader(f))
    if not HOLDOUT:
        return rows + extra, []
    train = [r for r in rows if r["topic"] not in VALID_TOPICS]
    valid = [r for r in rows if r["topic"] in VALID_TOPICS]
    return train + extra, valid


def main() -> None:
    import numpy as np
    import torch
    from peft import LoraConfig, get_peft_model

    # В образе Kaggle стоит старый torchao (0.10), и peft падает на нём ImportError при создании LoRA,
    # хотя квантование torchao нам не нужно. Говорим peft, что torchao нет (без pip install).
    import importlib
    for _mod in ("peft.import_utils", "peft.utils.quantization_utils", "peft.tuners.lora.torchao"):
        try:
            _m = importlib.import_module(_mod)
        except ImportError:
            continue
        if hasattr(_m, "is_torchao_available"):
            _m.is_torchao_available = lambda: False
    from transformers import AutoModelForImageTextToText, AutoTokenizer

    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)

    train_rows, valid_rows = load_rows()
    log(f"train {len(train_rows)}, valid (отложенные темы) {len(valid_rows)}, holdout={HOLDOUT}")

    tok = AutoTokenizer.from_pretrained(BASE)

    def encode(row: dict, training: bool) -> dict:
        drop = training and random.Random(f"{SEED}:{row['id']}").random() < CARD_DROP
        p = tok(prompt_text(row, USE_CARDS and not drop), add_special_tokens=False)["input_ids"]
        t = tok(target_text(row), add_special_tokens=False)["input_ids"]
        return {"ids": p + t, "labels": [-100] * len(p) + t}

    train = [encode(r, True) for r in train_rows]
    valid = [encode(r, False) for r in valid_rows]
    if USE_CARDS:
        from app.cards import find_card
        found = sum(1 for r in valid_rows if find_card(r)[0])
        log(f"справочник: карточка в промпте у {found} из {len(valid_rows)} отложенных записей, "
            f"в обучении без карточки {CARD_DROP:.0%}")
    lens = sorted(len(x["ids"]) for x in train)
    log(f"токенов в примере: медиана {lens[len(lens) // 2]}, макс {lens[-1]}")

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = AutoModelForImageTextToText.from_pretrained(BASE, dtype=torch.float32).to(dev)
    model.config.use_cache = False
    lcfg = LoraConfig(r=LORA_R, lora_alpha=LORA_ALPHA, lora_dropout=0.05,
                      target_modules=TARGETS, bias="none")
    model = get_peft_model(model, lcfg)
    model.print_trainable_parameters()

    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],
                            lr=LR, weight_decay=0.0)
    steps_per_epoch = math.ceil(len(train) / BATCH)
    total = MAX_STEPS or math.ceil(steps_per_epoch * EPOCHS)
    warm = max(1, int(0.05 * total))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
    use_amp = dev == "cuda" and os.getenv("FP16", "1") == "1"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    def batches(data: list[dict], shuffle: bool, size: int = MICRO_BATCH):
        idx = list(range(len(data)))
        if shuffle:
            random.shuffle(idx)
        for i in range(0, len(idx), size):
            chunk = [data[j] for j in idx[i:i + size]]
            n = max(len(x["ids"]) for x in chunk)
            ids = torch.full((len(chunk), n), tok.pad_token_id or 0, dtype=torch.long)
            lab = torch.full((len(chunk), n), -100, dtype=torch.long)
            att = torch.zeros((len(chunk), n), dtype=torch.long)
            for k, x in enumerate(chunk):  # правое выравнивание не нужно: паддинг справа
                ids[k, :len(x["ids"])] = torch.tensor(x["ids"])
                lab[k, :len(x["labels"])] = torch.tensor(x["labels"])
                att[k, :len(x["ids"])] = 1
            yield ids.to(dev), lab.to(dev), att.to(dev)

    core = model.get_base_model()  # LoRA вставлена внутрь слоёв, поэтому можно звать части модели напрямую

    def loss_of(ids, lab, att):
        """Та же кросс-энтропия, что у model(..., labels=...), но логиты считаются только там,
        где есть цель. Словарь — 248 тыс. токенов: логиты по всей длине не помещаются в память."""
        hidden = core.model(input_ids=ids, attention_mask=att)[0]
        keep = lab[:, 1:] != -100
        logits = core.lm_head(hidden[:, :-1][keep])
        return torch.nn.functional.cross_entropy(logits.float(), lab[:, 1:][keep])

    def evaluate() -> float:
        if not valid:
            return float("nan")
        model.eval()
        tot, cnt = 0.0, 0
        with torch.no_grad():
            for ids, lab, att in batches(valid, False):
                with torch.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                    loss = loss_of(ids, lab, att)
                n = int((lab[:, 1:] != -100).sum())
                tot += float(loss) * n
                cnt += n
        model.train()
        return tot / max(cnt, 1)

    accum = max(1, BATCH // MICRO_BATCH)
    log(f"шагов: {total} (эпох {EPOCHS}, batch {BATCH} = {accum} × {MICRO_BATCH}), "
        f"valid loss до обучения: {evaluate():.4f}")
    model.train()
    step, t0 = 0, time.time()

    def optimizer_step() -> None:
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(opt)
        scaler.update()
        opt.zero_grad(set_to_none=True)
        sched.step()

    def after_step(train_loss: float) -> None:
        if step % 20 == 0 or step == 1:
            mem = torch.cuda.max_memory_allocated() / 2**30 if dev == "cuda" else 0.0
            log(f"step {step}/{total} loss {train_loss:.4f} lr {sched.get_last_lr()[0]:.2e} "
                f"{(time.time() - t0) / step:.2f} с/шаг, пик памяти {mem:.1f} ГБ")
        if step % steps_per_epoch == 0:
            log(f"эпоха {step // steps_per_epoch}: valid loss {evaluate():.4f}")
        elif EVAL_EVERY and step % EVAL_EVERY == 0:
            log(f"step {step}: valid loss {evaluate():.4f}")

    while step < total:
        pending, run_loss = 0, 0.0
        for ids, lab, att in batches(train, True):
            with torch.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                loss = loss_of(ids, lab, att)
            scaler.scale(loss / accum).backward()
            pending += 1
            run_loss += float(loss)
            if pending < accum:
                continue
            optimizer_step()
            step += 1
            after_step(run_loss / pending)
            pending, run_loss = 0, 0.0
            if step >= total:
                break
        if pending and step < total:  # хвост эпохи — неполный шаг
            optimizer_step()
            step += 1
            after_step(run_loss / pending)
    log(f"обучение заняло {(time.time() - t0) / 60:.1f} мин, valid loss {evaluate():.4f}")

    # ---- слияние LoRA прямо в исходные safetensors
    model = model.merge_and_unload()
    merged = {k: v.detach().cpu() for k, v in model.state_dict().items()}
    del model
    torch.cuda.empty_cache()

    from huggingface_hub import snapshot_download
    from safetensors.torch import load_file, save_file

    src = Path(snapshot_download(BASE))
    dst = WORK / "merged-hf"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=False)
    import re
    pat = re.compile(TARGETS.replace(r".*language_model", r"model\.language_model") + r"\.weight$")
    replaced = 0
    for st in sorted(dst.glob("*.safetensors")):
        tensors = load_file(st)
        for key in list(tensors):
            if pat.match(key):
                if key not in merged:
                    raise KeyError(f"нет слитого тензора для {key}")
                tensors[key] = merged[key].to(tensors[key].dtype).contiguous()
                replaced += 1
        st.unlink()  # копия могла быть жёсткой ссылкой на кэш — пишем новый файл
        save_file(tensors, str(st), metadata={"format": "pt"})
    expected = 6 * 7 + 18 * 6  # слои полного внимания: q,k,v,o + mlp×3; линейного: qkv,z,out + mlp×3
    log(f"заменено тензоров: {replaced} (ожидалось {expected})")
    if replaced != expected:
        raise RuntimeError("слияние затронуло не все целевые слои")

    # ---- конвертация в GGUF тем же llama.cpp, что в базовом образе
    src_dir = WORK / "llama-src"
    if not src_dir.exists():
        sh(f"git clone -q --depth 1 --branch {LLAMA_TAG} https://github.com/ggml-org/llama.cpp {src_dir}")
    gguf = OUT / "model.gguf"
    # convert_hf_to_gguf.py сам подключает gguf-py из клона (без pip install)
    sh(f"{sys.executable} {src_dir}/convert_hf_to_gguf.py {dst} --outtype {OUTTYPE} --outfile {gguf}")

    if QUANTS:
        bin_dir = WORK / "llama-bin"
        if not bin_dir.exists():
            bin_dir.mkdir()
            sh(f"curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_TAG}/"
               f"llama-{LLAMA_TAG}-bin-ubuntu-x64.tar.gz | tar xz -C {bin_dir}")
        quant = next(bin_dir.rglob("llama-quantize"))
        f16 = WORK / "model-f16.gguf"
        sh(f"{sys.executable} {src_dir}/convert_hf_to_gguf.py {dst} --outtype f16 --outfile {f16}")
        for q in QUANTS:
            qtype, _, emb = q.partition("@")
            out = OUT / f"model-{qtype}{'-e' + emb if emb else ''}.gguf"
            flag = f"--token-embedding-type {emb} " if emb else ""
            sh(f"LD_LIBRARY_PATH={quant.parent} {quant} {flag}{f16} {out} {qtype}")
            if q == FINAL_QUANT:  # в релиз идёт этот файл: он и есть model.gguf
                gguf.rename(OUT / f"model-{OUTTYPE}.gguf")
                out.rename(gguf)

    log("готово. SHA-256:")
    for g in sorted(OUT.glob("model*.gguf")):
        log(f"  {g.name}  {g.stat().st_size / 2**20:.0f} МБ  {sha256(g)}")
    (OUT / "train_config.json").write_text(json.dumps({
        "base": BASE, "llama_tag": LLAMA_TAG, "seed": SEED, "holdout": HOLDOUT, "extra_csv": EXTRA_CSV,
        "valid_topics": sorted(VALID_TOPICS) if HOLDOUT else [], "epochs": EPOCHS, "lr": LR,
        "lora_r": LORA_R, "lora_alpha": LORA_ALPHA, "batch": BATCH, "micro_batch": MICRO_BATCH, "outtype": OUTTYPE,
        "quants": QUANTS, "final_quant": FINAL_QUANT or OUTTYPE,
        "answer_format": os.getenv("ANSWER_FORMAT", "json") or "json", "train_records": len(train_rows), "cards": USE_CARDS, "card_drop": CARD_DROP if USE_CARDS else None,
        "card_holdout": os.getenv("CARD_HOLDOUT", "0") == "1",
        "versions": {m: __import__(m).__version__ for m in ("torch", "transformers", "peft", "safetensors")},
        "python": sys.version.split()[0],
    }, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
