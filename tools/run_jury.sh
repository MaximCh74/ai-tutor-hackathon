#!/usr/bin/env bash
# Собирает образ с models/model.gguf и запускает его командой жюри (docs/TZ.md) в закрытой
# сети evalnet. Печатает адрес сервиса и время старта.
#   tools/run_jury.sh [тег] [-e KEY=VAL ...]     # -e — только для наших экспериментов, жюри их не передаёт
#   tools/run_jury.sh --stop [тег]
set -euo pipefail
cd "$(dirname "$0")/.."

if [ "${1:-}" = "--stop" ]; then
  docker rm -f "tutor-$(echo "${2:-ai-tutor:dev}" | tr -c 'a-zA-Z0-9\n' '-')" >/dev/null 2>&1 || true
  exit 0
fi

TAG="${1:-ai-tutor:dev}"
[ $# -gt 0 ] && shift
NAME="tutor-$(echo "$TAG" | tr -c 'a-zA-Z0-9\n' '-')"

docker network inspect evalnet >/dev/null 2>&1 || docker network create --internal evalnet >/dev/null
docker build -q -t "$TAG" . >/dev/null
docker rm -f "$NAME" >/dev/null 2>&1 || true

T0=$(date +%s.%N)
docker run -d --rm --name "$NAME" --network=evalnet --cpuset-cpus=0-3 --cpus=4 \
  --memory=8g --memory-swap=8g --read-only --tmpfs /tmp:size=512m "$@" "$TAG" >/dev/null
IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$NAME")

for _ in $(seq 1 240); do
  if curl -sf -m 2 "http://$IP:8000/health" >/dev/null 2>&1; then
    printf 'старт %.1f с\n' "$(echo "$(date +%s.%N) - $T0" | bc)" >&2
    echo "http://$IP:8000"
    exit 0
  fi
  sleep 0.5
done
echo "сервис не поднялся за 120 с; журнал:" >&2
docker logs --tail 30 "$NAME" >&2
exit 1
