#!/bin/bash
# Roda o lote do colab/ia1_pipeline.py de ponta a ponta numa GPU remota: Colab (CLI) ou RunPod (aluguel, via ../gpu/runpod_gpu.py).
# Uso (dentro da pasta do projeto, depois do empacotar.py):
#   bash ferramentas/colab_rodar.sh [--motor auto|colab|runpod] "falas --refazer --seed 3000" ["cenas --takes 2 --seed 4000 --refazer"]
# Motor (padrão: GPU_MOTOR do .env (raiz do kit); se não houver, auto):
#   auto   = Colab primeiro (A100 x3, L4 x2); sem GPU lá, aluga no RunPod (precisa de RUNPOD_API_KEY; RUNPOD_AUTO=nao desliga isso)
#   colab  = só Colab          runpod = direto no RunPod (guia: gpu/LEIA-ME.md)
# Cada argumento é um comando do colab/ia1_pipeline.py (roda em sequência). O que ele faz:
#  1. consegue a GPU (Colab: "Service Unavailable" = falta de máquina no Google; RunPod: 1ª GPU livre da lista, >= 40 GB);
#  2. sobe ia1_pipeline.py + colab/ia1_entrada.zip, baixa os modelos (~10 min) e roda os comandos em segundo plano;
#  3. Colab: MANTÉM UMA CÉLULA RODANDO até o fim (sem isso a sessão caiu com o kernel "ocioso" e perdeu tudo de /content);
#     RunPod: um vigia no pod PARA a máquina se este PC sumir por 60 min (ou passar de RUNPOD_MAX_HORAS), para não cobrar à toa;
#  4. baixa cada clipe assim que fica pronto (saida/falas/<S>.mp4, saida/cenas/<S>_tN.mp4); a versão anterior vai para _antes/;
#  5. desliga a máquina no fim (RunPod: apaga o pod e mostra o custo). Log local: colab-rodar.log
set -u
for _d in "$APPDATA"/Python/Python3*/Scripts; do PATH="$PATH:$_d"; done; export PATH MSYS_NO_PATHCONV=1
P=$(basename "$PWD")
[ -f colab/ia1_entrada.zip ] || { echo "falta colab/ia1_entrada.zip (rode o empacotar.py)"; exit 1; }
envval() { grep -h "^$1=" ../.env 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\r"'"'"; }
MOTOR=$(envval GPU_MOTOR); MOTOR=${MOTOR:-auto}
if [ "${1:-}" = "--motor" ]; then MOTOR=${2:-}; shift 2; fi
case "$MOTOR" in auto|colab|runpod) ;; *) echo "motor inválido: $MOTOR (use auto, colab ou runpod)"; exit 1;; esac
RP="python ../gpu/runpod_gpu.py"
M=""; gpu=""

# ---------------------------------------------------------------- 1. GPU
if [ "$MOTOR" != runpod ]; then
  for g in A100 A100 A100 L4 L4; do
    out=$(timeout 180 colab new -s "$P" --gpu $g 2>&1); echo "Colab $g: $(echo "$out" | tail -1 | cut -c1-90)"
    echo "$out" | grep -q READY && { gpu=$g; M=colab; break; }
  done
fi
if [ -z "$gpu" ] && [ "$MOTOR" != colab ]; then
  if [ -z "$(envval RUNPOD_API_KEY)" ]; then
    echo "RunPod indisponível: falta RUNPOD_API_KEY no .env (raiz do kit) (ver gpu/LEIA-ME.md)"
  elif [ "$MOTOR" = auto ] && [ "$(envval RUNPOD_AUTO)" = nao ]; then
    echo "Colab sem GPU. RUNPOD_AUTO=nao: para alugar, rode de novo com --motor runpod"
  else
    [ "$MOTOR" = auto ] && echo "Colab sem GPU: alugando no RunPod"
    $RP ligar --nome "$P" 2>&1 | tee "$TEMP/rp_$P.txt"
    linha=$(grep "^PRONTO" "$TEMP/rp_$P.txt" | tail -1); rm -f "$TEMP/rp_$P.txt"
    [ -n "$linha" ] && { read -r _ POD IP PORTA PRECO gpu <<< "$linha"; M=runpod; echo "$POD" > runpod-pod.txt; }
  fi
fi
[ -n "$gpu" ] || { echo "nenhuma GPU livre agora; tente de novo em alguns minutos"; exit 1; }
if [ $M = runpod ]; then
  R=/workspace/$P                        # disco do pod que sobrevive a uma parada do vigia (os clipes não se perdem)
  echo "GPU: $gpu no RunPod (pod $POD, US\$ $PRECO/h)"
  echo "  se este terminal fechar: python ../gpu/runpod_gpu.py desligar --pod $POD"
  trap 'echo; echo "interrompido: o pod $POD continua ligado (o vigia o para em 60 min). Apague com: python ../gpu/runpod_gpu.py desligar --pod $POD"; exit 130' INT TERM
else
  R=/content/$P
  echo "GPU: $gpu no Colab"
fi

# ---------------------------------------------------------------- operações remotas (mesma interface nos dois motores)
SSHO=(-i "$HOME/.ssh/runpod_ed25519" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR
      -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=30 -o ServerAliveCountMax=4)
r_exec() {   # r_exec SEGUNDOS "comando de shell"
  local s=$1; shift
  if [ $M = colab ]; then printf '%s\n' "!$*" | timeout $((s + 30)) colab exec -s "$P" --timeout "$s" 2>/dev/null
  else timeout "$s" ssh "${SSHO[@]}" -p "$PORTA" "root@$IP" "$*"; fi
}
r_up() {     # r_up SEGUNDOS arquivo_local caminho_remoto
  local out rc
  if [ $M = colab ]; then out=$(timeout "$1" colab upload -s "$P" "$2" "$3" 2>&1); rc=$?
  else out=$(timeout "$1" scp -q "${SSHO[@]}" -P "$PORTA" "$(cygpath -u "$2" 2>/dev/null || echo "$2")" "root@$IP:$3" 2>&1); rc=$?
    [ $rc = 0 ] && out="enviado $(basename "$2")"; fi
  echo "$out" | tail -1; return $rc
}
r_down() {   # r_down caminho_remoto arquivo_local
  if [ $M = colab ]; then timeout 600 colab download -s "$P" "$1" "$2" >/dev/null 2>&1
  else timeout 600 scp -q "${SSHO[@]}" -P "$PORTA" "root@$IP:$1" "$2" >/dev/null 2>&1; fi
}
r_stop() {
  if [ $M = colab ]; then colab stop -s "$P" 2>&1 | tail -1
  else $RP desligar --pod "$POD" && rm -f runpod-pod.txt; fi
}
# 30/11/2026 (nv1): a conexão caiu num exec e o --timeout do Colab não valeu (travou 37 min com a A100 ligada).
# Agora: limite de tempo real em toda operação e até 3 tentativas; se não responder, desliga.
tenta() { for k in 1 2 3; do "$@" && return 0; echo "(tentativa $k falhou: $1 $2)"; sleep 10; done; return 1; }
falha() { echo "$1: desligando"; r_stop; exit 1; }

# ---------------------------------------------------------------- 2. sobe tudo e dispara
tenta r_exec 150 "mkdir -p $R && echo ok" | grep -q ok || falha "a máquina não responde"
tenta r_up 600 colab/ia1_pipeline.py $R/ia1_pipeline.py || falha "não subiu o ia1_pipeline.py"
tenta r_up 1800 colab/ia1_entrada.zip $R/ia1_entrada.zip || falha "não subiu o ia1_entrada.zip"
# token do Hugging Face (o LTX-2.5 é gated): linha HF_TOKEN=... no .env (raiz do kit)
tok=$(envval HF_TOKEN)
[ -n "$tok" ] && { printf '%s' "$tok" > "$TEMP/hf_$P.txt"; tenta r_up 120 "$TEMP/hf_$P.txt" $R/hf_token.txt; rm -f "$TEMP/hf_$P.txt"; }
{
  echo "#!/bin/bash"
  if [ $M = runpod ]; then   # o pod vem "cru": instala o que o Colab já traz pronto
    echo "export DEBIAN_FRONTEND=noninteractive PIP_ROOT_USER_ACTION=ignore"
    echo "(apt-get -qq update && apt-get -qq install -y ffmpeg aria2 unzip libgl1 git > /dev/null) || echo 'AVISO: apt-get falhou'"
    echo "mkdir -p /content; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
  fi
  echo "cd $R"
  echo "export IA1_DRIVE=$R"
  echo "python ia1_pipeline.py setup --so-modelos"
  echo 'echo "setup terminou $(date)"'
  echo "rm -rf /content/ia1_entrada && mkdir -p /content/ia1_entrada && cd /content/ia1_entrada && unzip -q -o $R/ia1_entrada.zip && cd $R"
  for c in "$@"; do echo "python ia1_pipeline.py $c"; done
  echo 'echo "FIM $(date)"'
} > "$TEMP/roda_$P.sh"
tenta r_up 120 "$TEMP/roda_$P.sh" $R/roda.sh || falha "não subiu o roda.sh"
VIGIA=""
if [ $M = runpod ]; then
  # vigia: sem sinal deste PC por RUNPOD_SEM_SINAL_MIN (60) ou acima de RUNPOD_MAX_HORAS (8) => PARA o pod (GPU deixa de cobrar)
  printf '%s' "$(envval RUNPOD_API_KEY)" > "$TEMP/rpk_$P.txt"
  printf '{"query":"mutation { podStop(input: {podId: \\"%s\\"}) { id } }"}' "$POD" > "$TEMP/rpq_$P.json"
  cat > "$TEMP/vigia_$P.sh" <<'EOS'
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
  tenta r_up 120 "$TEMP/rpk_$P.txt" /root/.rpk; tenta r_up 120 "$TEMP/rpq_$P.json" /root/parar.json
  tenta r_up 120 "$TEMP/vigia_$P.sh" $R/vigia.sh
  rm -f "$TEMP/rpk_$P.txt" "$TEMP/rpq_$P.json" "$TEMP/vigia_$P.sh"
  MAXH=$(envval RUNPOD_MAX_HORAS); SEMSINAL=$(envval RUNPOD_SEM_SINAL_MIN)
  VIGIA="chmod 600 /root/.rpk; sed -i 's/\r//' vigia.sh; (nohup bash vigia.sh $R ${MAXH:-8} ${SEMSINAL:-60} > /dev/null 2>&1 < /dev/null &);"
fi
# 30/11/2026 (nv1): o disparo perdeu a conexão 2 vezes e o script ficou parado sem baixar nada. Agora: tempo-limite real,
# só dispara se ainda não houver roda.log (não roda o lote duas vezes) e confere que o roda.log apareceu.
lanca() { r_exec 90 "cd $R && sed -i 's/\r//' roda.sh && { [ -f roda.log ] || { $VIGIA (nohup bash roda.sh > roda.log 2>&1 < /dev/null &) ; } ; } ; sleep 5; [ -f roda.log ] && echo lancado" | grep -q lancado; }
tenta lanca && echo lancado || falha "não consegui disparar o lote"
# Colab: célula que segura o kernel ocupado até o FIM (em segundo plano)
[ $M = colab ] && ( printf '%s\n' "!while ! grep -q FIM $R/roda.log; do sleep 30; done" | colab exec -s "$P" --timeout 0 >/dev/null 2>&1 ) &

# ---------------------------------------------------------------- 3. acompanha e baixa
mkdir -p saida/falas/_antes saida/cenas/_antes
feitos=" "
# nomes aceitos: qualquer id de plano (S01, E01, S07b, S14x12, S05_t1…). Antes (ia5/ia6) só "S…": no ia6e3 os planos E01…
# não foram baixados e a máquina foi desligada com os 50 clipes dentro (perdidos).
PADRAO='^\[[0-9]+/[0-9]+\] [A-Za-z0-9_-]+\.mp4'
baixar_novos() {
  for s in $(grep -oE "$PADRAO" colab-rodar.log | awk '{print $2}' | sort -u); do
    case "$feitos" in *" $s "*) continue;; esac
    case "$s" in *_t[0-9]*.mp4) d=cenas;; *) d=falas;; esac
    [ -f saida/$d/$s ] && cp saida/$d/$s saida/$d/_antes/ 2>/dev/null
    r_down $R/saida/$d/$s saida/$d/$s && [ -s saida/$d/$s ] && { feitos="$feitos$s "; echo "$(date +%H:%M) baixado $d/$s"; }
  done
}
for i in $(seq 1 600); do
  [ $M = runpod ] && r_exec 60 "touch $R/batimento" >/dev/null 2>&1      # sinal de vida para o vigia
  r_down $R/roda.log colab-rodar.log
  baixar_novos
  grep -q "^FIM" colab-rodar.log && break
  grep -qE "Traceback|Erro|OutOfMemory" colab-rodar.log && { echo "ERRO na GPU remota:"; tail -8 colab-rodar.log; break; }
  timeout 30 tail -f /dev/null
done
# trava de segurança: só desliga a máquina quando TODO clipe gerado estiver aqui (senão eles se perdem com ela)
for tent in 1 2 3 4 5; do
  faltam=0
  for s in $(grep -oE "$PADRAO" colab-rodar.log | awk '{print $2}' | sort -u); do
    case "$feitos" in *" $s "*) ;; *) faltam=$((faltam+1));; esac
  done
  [ $faltam -eq 0 ] && break
  echo "faltam $faltam clipe(s) para baixar; tentando de novo ($tent/5)"; baixar_novos; timeout 20 tail -f /dev/null
done
grep -E "^\[|FIM" colab-rodar.log | tail -3
if [ ${faltam:-0} -gt 0 ]; then
  echo "ATENÇÃO: $faltam clipe(s) não baixaram. A máquina CONTINUA LIGADA para não perder nada:"
  if [ $M = colab ]; then
    echo "  baixe com: colab download -s $P $R/saida/falas/<ID>.mp4 saida/falas/<ID>.mp4   e depois: colab stop -s $P"
  else
    echo "  baixe com: scp -i ~/.ssh/runpod_ed25519 -P $PORTA root@$IP:$R/saida/falas/<ID>.mp4 saida/falas/"
    echo "  e depois:  python ../gpu/runpod_gpu.py desligar --pod $POD   (o vigia PARA o pod sozinho em 60 min)"
  fi
else
  r_stop
fi
