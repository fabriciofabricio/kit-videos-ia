#!/bin/bash
# Insiste até conseguir GPU e roda os lotes em sequência. Modo auto (padrão): Colab primeiro e, sem GPU lá, RunPod
# (o colab_multi.sh decide); só repete se NENHUM dos dois tiver máquina.
# Uso: bash lote/supervisor.sh [--motor auto|colab|runpod] NOME "proj:cmds" ...   (mesmos argumentos do colab_multi.sh)
cd "$(dirname "$0")/.."
for _d in "$APPDATA"/Python/Python3*/Scripts; do PATH="$PATH:$_d"; done; export PATH MSYS_NO_PATHCONV=1
MOT=()
if [ "${1:-}" = "--motor" ]; then MOT=(--motor "$2"); shift 2; fi
N=$1; shift
for k in $(seq 1 60); do
  # a conta do Colab só aceita 1 sessão de GPU: espera a anterior acabar (não se aplica a --motor runpod)
  if [ "${MOT[1]:-}" != runpod ]; then
    until colab usage 2>&1 | grep -q "Active assignments: 0"; do timeout 30 tail -f /dev/null; done
  fi
  bash lote/colab_multi.sh "${MOT[@]}" "$N" "$@" > lote/$N.out 2>&1
  if grep -q "nenhuma GPU" lote/$N.out; then
    echo "$(date +%H:%M) tentativa $k: sem GPU; nova tentativa em 4 min"; timeout 240 tail -f /dev/null; continue
  fi
  echo "$(date +%H:%M) $N terminou:"; tail -4 lote/$N.out; exit 0
done
echo "desisti depois de 60 tentativas"; exit 1
