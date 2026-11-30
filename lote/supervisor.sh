#!/bin/bash
# Insiste no Colab até conseguir GPU (o Google responde "Service Unavailable" em horários cheios) e roda os lotes em sequência.
# Uso: bash lote/supervisor.sh NOME "proj:cmds" ...   (mesmos argumentos do colab_multi.sh)
cd "$(dirname "$0")/.."
for _d in "$APPDATA"/Python/Python3*/Scripts; do PATH="$PATH:$_d"; done; export PATH MSYS_NO_PATHCONV=1
N=$1; shift
for k in $(seq 1 60); do
  until colab usage 2>&1 | grep -q "Active assignments: 0"; do timeout 30 tail -f /dev/null; done
  bash lote/colab_multi.sh "$N" "$@" > lote/$N.out 2>&1
  if grep -q "nenhuma GPU" lote/$N.out; then
    echo "$(date +%H:%M) tentativa $k: sem GPU; nova tentativa em 4 min"; timeout 240 tail -f /dev/null; continue
  fi
  echo "$(date +%H:%M) $N terminou:"; tail -4 lote/$N.out; exit 0
done
echo "desisti depois de 60 tentativas"; exit 1
