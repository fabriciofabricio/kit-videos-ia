#!/bin/bash
# criativos10: vários projetos numa sessão só do Colab (a conta só aceita 1 sessão de GPU por vez e o setup leva ~10 min).
# Uso (na raiz do kit, depois do empacotar.py de cada projeto):
#   bash lote/colab_multi.sh SESSAO "cr07:falas --seed 5000" "cr05:falas --seed 5000" "cr03:falas --seed 5000;cenas --takes 1 --seed 4000"
# Cada projeto sobe para /content/<proj>; os modelos ficam no /content/ComfyUI (baixados uma vez só, o setup de cada projeto só
# completa o que faltar). Baixa cada clipe assim que sai para <proj>/saida/... e só desliga a máquina com tudo baixado.
set -u
for _d in "$APPDATA"/Python/Python3*/Scripts; do PATH="$PATH:$_d"; done; export PATH MSYS_NO_PATHCONV=1
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"; cd "$RAIZ"
S=$1; shift
LOG="lote/colab-$S.log"
gpu=""
for g in A100 A100 L4 A100 L4 L4; do
  t=420; [ $g = L4 ] && t=240
  out=$(timeout $t colab new -s "$S" --gpu $g 2>&1); echo "$g: $(echo "$out" | tail -1 | cut -c1-100)"
  echo "$out" | grep -q READY && { gpu=$g; break; }
  timeout 20 tail -f /dev/null
done
[ -n "$gpu" ] || { echo "nenhuma GPU livre agora"; exit 1; }
echo "GPU: $gpu"
roda="$TEMP/roda_$S.sh"; echo "#!/bin/bash" > "$roda"
for item in "$@"; do
  P=${item%%:*}; cmds=${item#*:}; R=/content/$P
  printf '%s\n' "!mkdir -p $R" | colab exec -s "$S" --timeout 120 >/dev/null 2>&1
  colab upload -s "$S" $P/colab/ia1_pipeline.py $R/ia1_pipeline.py | tail -1
  colab upload -s "$S" $P/colab/ia1_entrada.zip $R/ia1_entrada.zip | tail -1
  tok=$(grep -h "^HF_TOKEN=" .env 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\r')
  [ -n "$tok" ] && { printf '%s' "$tok" > "$TEMP/hf_$S.txt"; colab upload -s "$S" "$TEMP/hf_$S.txt" $R/hf_token.txt | tail -1; rm -f "$TEMP/hf_$S.txt"; }
  cat >> "$roda" <<EOS
echo "PROJETO $P \$(date)"
cd $R && export IA1_DRIVE=$R
python ia1_pipeline.py setup --so-modelos
rm -rf /content/ia1_entrada && mkdir -p /content/ia1_entrada && cd /content/ia1_entrada && unzip -q -o $R/ia1_entrada.zip && cd $R
EOS
  IFS=';' read -ra cs <<< "$cmds"
  for c in "${cs[@]}"; do echo "python ia1_pipeline.py $c 2>&1 | sed -u 's#^\[\([0-9]*/[0-9]*\)\] #[\1] $P/#'" >> "$roda"; done
  echo "echo \"FIMPROJ $P \$(date)\"" >> "$roda"
done
echo 'echo "FIM $(date)"' >> "$roda"
colab upload -s "$S" "$roda" /content/roda_multi.sh | tail -1
printf '%s\n' "!sed -i 's/\r//' /content/roda_multi.sh && (nohup bash /content/roda_multi.sh > /content/roda_multi.log 2>&1 &) ; echo lancado" | colab exec -s "$S" --timeout 60 | tail -1
( printf '%s\n' "!while ! grep -q '^FIM ' /content/roda_multi.log; do sleep 30; done" | colab exec -s "$S" --timeout 0 >/dev/null 2>&1 ) &
feitos=" "
PADRAO='^\[[0-9]+/[0-9]+\] cr[0-9]+/[A-Za-z0-9_-]+\.mp4'
baixar_novos() {
  for s in $(grep -oE "$PADRAO" "$LOG" | awk '{print $2}' | sort -u); do
    case "$feitos" in *" $s "*) continue;; esac
    P=${s%%/*}; f=${s#*/}
    case "$f" in *_t[0-9]*.mp4) d=cenas;; *) d=falas;; esac
    mkdir -p $P/saida/$d/_antes
    [ -f $P/saida/$d/$f ] && cp $P/saida/$d/$f $P/saida/$d/_antes/ 2>/dev/null
    colab download -s "$S" /content/$P/saida/$d/$f $P/saida/$d/$f >/dev/null 2>&1 && [ -s $P/saida/$d/$f ] && { feitos="$feitos$s "; echo "$(date +%H:%M) baixado $s"; }
  done
}
for i in $(seq 1 2000); do
  colab download -s "$S" /content/roda_multi.log "$LOG" >/dev/null 2>&1
  baixar_novos
  grep -q "^FIM " "$LOG" && break
  grep -E "^FIMPROJ" "$LOG" | while read -r l; do :; done
  grep -qE "Traceback|OutOfMemory" "$LOG" && { echo "ERRO no Colab:"; grep -B2 -A6 -E "Traceback|OutOfMemory" "$LOG" | tail -12; break; }
  timeout 30 tail -f /dev/null
done
for tent in 1 2 3 4 5; do
  faltam=0
  for s in $(grep -oE "$PADRAO" "$LOG" | awk '{print $2}' | sort -u); do case "$feitos" in *" $s "*) ;; *) faltam=$((faltam+1));; esac; done
  [ $faltam -eq 0 ] && break
  echo "faltam $faltam clipe(s); tentando de novo ($tent/5)"; baixar_novos; timeout 20 tail -f /dev/null
done
grep -E "^FIMPROJ|^FIM " "$LOG"
if [ ${faltam:-0} -gt 0 ]; then echo "ATENÇÃO: $faltam clipe(s) não baixaram; sessão $S continua LIGADA"; else colab stop -s "$S" 2>&1 | tail -1; fi
