#!/bin/bash
# Lote: vários projetos numa máquina só (a conta do Colab só aceita 1 sessão de GPU por vez e o setup leva ~5-10 min).
# Uso (na raiz do kit, depois do empacotar.py de cada projeto):
#   bash lote/colab_multi.sh [--motor auto|colab|runpod] SESSAO "cr07:falas --seed 5000" "cr03:falas --seed 5000;cenas --takes 1 --seed 4000"
# Motor (padrão: GPU_MOTOR do .env; se não houver, auto): auto = Colab primeiro (A100/L4, 6 tentativas) e, sem GPU lá, RunPod
# (precisa de RUNPOD_API_KEY; RUNPOD_AUTO=nao desliga isso). Guia do RunPod: gpu/LEIA-ME.md.
# Cada projeto sobe para <base>/<proj> (Colab: /content; RunPod: /workspace, que sobrevive a uma parada do vigia); os modelos
# ficam no /content/ComfyUI (baixados uma vez só, o setup de cada projeto só completa o que faltar). Baixa cada clipe assim
# que sai para <proj>/saida/... e só desliga a máquina com tudo baixado (RunPod: apaga o pod e mostra o custo).
set -u
for _d in "$APPDATA"/Python/Python3*/Scripts; do PATH="$PATH:$_d"; done; export PATH MSYS_NO_PATHCONV=1
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"; cd "$RAIZ"
envval() { grep -h "^$1=" .env 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\r"'"'"; }
MOTOR=$(envval GPU_MOTOR); MOTOR=${MOTOR:-auto}
if [ "${1:-}" = "--motor" ]; then MOTOR=${2:-}; shift 2; fi
case "$MOTOR" in auto|colab|runpod) ;; *) echo "motor inválido: $MOTOR (use auto, colab ou runpod)"; exit 1;; esac
S=$1; shift
LOG="lote/colab-$S.log"
for item in "$@"; do P=${item%%:*}; [ -f $P/colab/ia1_entrada.zip ] || { echo "falta $P/colab/ia1_entrada.zip (rode o empacotar.py)"; exit 1; }; done
RP="python gpu/runpod_gpu.py"
M=""; gpu=""

# ---------------------------------------------------------------- 1. GPU
if [ "$MOTOR" != runpod ]; then
  for g in A100 A100 L4 A100 L4 L4; do
    t=420; [ $g = L4 ] && t=240
    out=$(timeout $t colab new -s "$S" --gpu $g 2>&1); echo "Colab $g: $(echo "$out" | tail -1 | cut -c1-100)"
    echo "$out" | grep -q READY && { gpu=$g; M=colab; break; }
    timeout 20 tail -f /dev/null
  done
fi
if [ -z "$gpu" ] && [ "$MOTOR" != colab ]; then
  if [ -z "$(envval RUNPOD_API_KEY)" ]; then
    echo "RunPod indisponível: falta RUNPOD_API_KEY no .env (ver gpu/LEIA-ME.md)"
  elif [ "$MOTOR" = auto ] && [ "$(envval RUNPOD_AUTO)" = nao ]; then
    echo "Colab sem GPU. RUNPOD_AUTO=nao: para alugar, rode de novo com --motor runpod"
  else
    [ "$MOTOR" = auto ] && echo "Colab sem GPU: alugando no RunPod"
    $RP ligar --nome "$S" 2>&1 | tee "$TEMP/rp_$S.txt"
    linha=$(grep "^PRONTO" "$TEMP/rp_$S.txt" | tail -1); rm -f "$TEMP/rp_$S.txt"
    [ -n "$linha" ] && { read -r _ POD IP PORTA PRECO gpu <<< "$linha"; M=runpod; echo "$POD" > "lote/runpod-$S.txt"; }
  fi
fi
[ -n "$gpu" ] || { echo "nenhuma GPU livre agora"; exit 1; }
if [ $M = runpod ]; then
  BASE=/workspace
  echo "GPU: $gpu no RunPod (pod $POD, US\$ $PRECO/h)"
  echo "  se este terminal fechar: python gpu/runpod_gpu.py desligar --pod $POD"
  trap 'echo; echo "interrompido: o pod $POD continua ligado (o vigia o para em 60 min). Apague com: python gpu/runpod_gpu.py desligar --pod $POD"; exit 130' INT TERM
else
  BASE=/content
  echo "GPU: $gpu no Colab"
fi

# ---------------------------------------------------------------- operações remotas (mesma interface nos dois motores)
SSHO=(-i "$HOME/.ssh/runpod_ed25519" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR
      -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=30 -o ServerAliveCountMax=4)
r_exec() {   # r_exec SEGUNDOS "comando de shell"
  local s=$1; shift
  if [ $M = colab ]; then printf '%s\n' "!$*" | timeout $((s + 30)) colab exec -s "$S" --timeout "$s" 2>/dev/null
  else timeout "$s" ssh "${SSHO[@]}" -p "$PORTA" "root@$IP" "$*"; fi
}
r_up() {     # r_up SEGUNDOS arquivo_local caminho_remoto
  local out rc
  if [ $M = colab ]; then out=$(timeout "$1" colab upload -s "$S" "$2" "$3" 2>&1); rc=$?
  else out=$(timeout "$1" scp -q "${SSHO[@]}" -P "$PORTA" "$(cygpath -u "$2" 2>/dev/null || echo "$2")" "root@$IP:$3" 2>&1); rc=$?
    [ $rc = 0 ] && out="enviado $2"; fi
  echo "$out" | tail -1; return $rc
}
r_down() {   # r_down caminho_remoto arquivo_local
  if [ $M = colab ]; then timeout 600 colab download -s "$S" "$1" "$2" >/dev/null 2>&1
  else timeout 600 scp -q "${SSHO[@]}" -P "$PORTA" "root@$IP:$1" "$2" >/dev/null 2>&1; fi
}
r_stop() {
  if [ $M = colab ]; then colab stop -s "$S" 2>&1 | tail -1
  else $RP desligar --pod "$POD" && rm -f "lote/runpod-$S.txt"; fi
}
tenta() { for k in 1 2 3; do "$@" && return 0; echo "(tentativa $k falhou: $1 $2)"; sleep 10; done; return 1; }
falha() { echo "$1: desligando"; r_stop; exit 1; }

# ---------------------------------------------------------------- 2. sobe tudo e dispara
roda="$TEMP/roda_$S.sh"
{
  echo "#!/bin/bash"
  if [ $M = runpod ]; then   # o pod vem "cru": instala o que o Colab já traz pronto
    echo "export DEBIAN_FRONTEND=noninteractive PIP_ROOT_USER_ACTION=ignore"
    echo "(apt-get -qq update && apt-get -qq install -y ffmpeg aria2 unzip libgl1 git > /dev/null) || echo 'AVISO: apt-get falhou'"
    echo "mkdir -p /content; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
  fi
} > "$roda"
tok=$(envval HF_TOKEN)
for item in "$@"; do
  P=${item%%:*}; cmds=${item#*:}; R=$BASE/$P
  tenta r_exec 150 "mkdir -p $R && echo ok" | grep -q ok || falha "a máquina não responde"
  tenta r_up 600 $P/colab/ia1_pipeline.py $R/ia1_pipeline.py || falha "não subiu $P/ia1_pipeline.py"
  tenta r_up 1800 $P/colab/ia1_entrada.zip $R/ia1_entrada.zip || falha "não subiu $P/ia1_entrada.zip"
  [ -n "$tok" ] && { printf '%s' "$tok" > "$TEMP/hf_$S.txt"; tenta r_up 120 "$TEMP/hf_$S.txt" $R/hf_token.txt; rm -f "$TEMP/hf_$S.txt"; }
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
tenta r_up 120 "$roda" $BASE/roda_multi.sh || falha "não subiu o roda_multi.sh"
VIGIA=""
if [ $M = runpod ]; then
  # vigia: sem sinal deste PC por RUNPOD_SEM_SINAL_MIN (60) ou acima de RUNPOD_MAX_HORAS (8) => PARA o pod (GPU deixa de cobrar)
  printf '%s' "$(envval RUNPOD_API_KEY)" > "$TEMP/rpk_$S.txt"
  printf '{"query":"mutation { podStop(input: {podId: \\"%s\\"}) { id } }"}' "$POD" > "$TEMP/rpq_$S.json"
  cat > "$TEMP/vigia_$S.sh" <<'EOS'
#!/bin/bash
R=$1; MAXH=$2; SEMSINAL=$3; INI=$(date +%s); touch $R/batimento
while sleep 120; do
  agora=$(date +%s); sem=$(( agora - $(stat -c %Y $R/batimento) ))
  if [ $sem -gt $((SEMSINAL * 60)) ] || [ $((agora - INI)) -gt $((MAXH * 3600)) ]; then
    echo "$(date) vigia: parando o pod (sem sinal do PC ha ${sem}s; ligado ha $(( (agora - INI) / 60 )) min)" >> $R/vigia.log
    curl -s -X POST https://api.runpod.io/graphql -H "Content-Type: application/json" \
      -H "Authorization: Bearer $(cat /root/.rpk)" -d @/root/parar.json >> $R/vigia.log 2>&1
    sleep 900
  fi
done
EOS
  tenta r_up 120 "$TEMP/rpk_$S.txt" /root/.rpk; tenta r_up 120 "$TEMP/rpq_$S.json" /root/parar.json
  tenta r_up 120 "$TEMP/vigia_$S.sh" $BASE/vigia.sh
  rm -f "$TEMP/rpk_$S.txt" "$TEMP/rpq_$S.json" "$TEMP/vigia_$S.sh"
  MAXH=$(envval RUNPOD_MAX_HORAS); SEMSINAL=$(envval RUNPOD_SEM_SINAL_MIN)
  VIGIA="chmod 600 /root/.rpk; sed -i 's/\r//' $BASE/vigia.sh; (nohup bash $BASE/vigia.sh $BASE ${MAXH:-8} ${SEMSINAL:-60} > /dev/null 2>&1 < /dev/null &);"
fi
# só dispara se ainda não houver log (não roda o lote duas vezes) e confere que o log apareceu
lanca() { r_exec 90 "sed -i 's/\r//' $BASE/roda_multi.sh && { [ -f $BASE/roda_multi.log ] || { $VIGIA (nohup bash $BASE/roda_multi.sh > $BASE/roda_multi.log 2>&1 < /dev/null &) ; } ; } ; sleep 5; [ -f $BASE/roda_multi.log ] && echo lancado" | grep -q lancado; }
tenta lanca && echo lancado || falha "não consegui disparar o lote"
# Colab: célula que segura o kernel ocupado até o FIM (em segundo plano)
[ $M = colab ] && ( printf '%s\n' "!while ! grep -q '^FIM ' $BASE/roda_multi.log; do sleep 30; done" | colab exec -s "$S" --timeout 0 >/dev/null 2>&1 ) &

# ---------------------------------------------------------------- 3. acompanha e baixa
feitos=" "
PADRAO='^\[[0-9]+/[0-9]+\] [A-Za-z0-9_-]+/[A-Za-z0-9_-]+\.mp4'
baixar_novos() {
  for s in $(grep -oE "$PADRAO" "$LOG" | awk '{print $2}' | sort -u); do
    case "$feitos" in *" $s "*) continue;; esac
    P=${s%%/*}; f=${s#*/}
    case "$f" in *_t[0-9]*.mp4) d=cenas;; *) d=falas;; esac
    mkdir -p $P/saida/$d/_antes
    [ -f $P/saida/$d/$f ] && cp $P/saida/$d/$f $P/saida/$d/_antes/ 2>/dev/null
    r_down $BASE/$P/saida/$d/$f $P/saida/$d/$f && [ -s $P/saida/$d/$f ] && { feitos="$feitos$s "; echo "$(date +%H:%M) baixado $s"; }
  done
}
for i in $(seq 1 2000); do
  [ $M = runpod ] && r_exec 60 "touch $BASE/batimento" >/dev/null 2>&1      # sinal de vida para o vigia
  r_down $BASE/roda_multi.log "$LOG"
  baixar_novos
  grep -q "^FIM " "$LOG" && break
  grep -qE "Traceback|OutOfMemory" "$LOG" && { echo "ERRO na GPU remota:"; grep -B2 -A6 -E "Traceback|OutOfMemory" "$LOG" | tail -12; break; }
  timeout 30 tail -f /dev/null
done
for tent in 1 2 3 4 5; do
  faltam=0
  for s in $(grep -oE "$PADRAO" "$LOG" | awk '{print $2}' | sort -u); do case "$feitos" in *" $s "*) ;; *) faltam=$((faltam+1));; esac; done
  [ $faltam -eq 0 ] && break
  echo "faltam $faltam clipe(s); tentando de novo ($tent/5)"; baixar_novos; timeout 20 tail -f /dev/null
done
grep -E "^FIMPROJ|^FIM " "$LOG"
if [ ${faltam:-0} -gt 0 ]; then
  echo "ATENÇÃO: $faltam clipe(s) não baixaram; a máquina continua LIGADA para não perder nada"
  if [ $M = colab ]; then echo "  sessão $S; depois: colab stop -s $S"
  else echo "  baixe com: scp -i ~/.ssh/runpod_ed25519 -P $PORTA root@$IP:$BASE/<proj>/saida/<falas|cenas>/<ID>.mp4 <proj>/saida/..."
    echo "  e depois:  python gpu/runpod_gpu.py desligar --pod $POD   (o vigia PARA o pod sozinho em 60 min)"; fi
else
  r_stop
fi
