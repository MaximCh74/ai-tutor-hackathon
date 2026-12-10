# Образ решения команды. Базовый образ организатора уже содержит llama.cpp (CPU),
# Python с зависимостями сервиса и базовую модель Qwen3.5-0.8B (/opt/models/base.gguf).
# Сборка базового образа — base/Dockerfile.
ARG BASE_IMAGE=ghcr.io/pavlentiyys/ai-hackathon-base:latest
FROM ${BASE_IMAGE}

WORKDIR /srv/tutor
COPY requirements.txt .
RUN pip3 install --no-cache-dir --break-system-packages -r requirements.txt

COPY app/ app/
COPY prompts/ prompts/
COPY data/train.csv data/train.csv
COPY data/cards/ data/cards/
# n-gram кэш для ускорения (docker/entrypoint.sh, SPEC_NGRAM=1); собирает tools/ngram_cache.py
COPY data/ngram/ data/ngram/
COPY models/ models/
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Релизная конфигурация: модель обучена с карточками справочника в промпте (CARDS=1) и отвечает
# строками (ANSWER_FORMAT=lines), JSON собирает код сервиса. Значения должны совпадать с теми,
# с которыми ноутбук Kaggle обучил models/model.gguf (train_config.json в выводе ноутбука).
ENV TUTOR_BACKEND=llamacpp \
    MODEL_PATH=/srv/tutor/models/model.gguf \
    LLAMA_URL=http://127.0.0.1:8081 \
    LLAMA_THREADS=4 \
    CARDS=1 \
    ANSWER_FORMAT=lines

EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
