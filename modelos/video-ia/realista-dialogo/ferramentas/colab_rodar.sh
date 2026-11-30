#!/bin/bash
# Vídeo-diálogo PS2 (receita do ia5): roda o lote do Colab de ponta a ponta pela Colab CLI, sem navegador.
# Uso (dentro da pasta do projeto, depois do empacotar.py):
#   bash ferramentas/colab_rodar.sh "falas --refazer --seed 3000" ["cenas --takes 2 --seed 4000 --refazer"]
# Cada argumento é um comando do colab/ia1_pipeline.py (roda em sequência). O que ele faz:
#  1. pede uma A100 (3 tentativas: "Service Unavailable" = falta de máquina no Google); senão L4 (~2x mais lenta, serve);
#  2. sobe ia1_pipeline.py + colab/ia1_entrada.zip, baixa os modelos (~10 min) e roda os comandos em segundo plano;
#  3. MANTÉM UMA CÉLULA RODANDO até o fim (sem isso a sessão caiu com o kernel "ocioso" e perdeu tudo de /content);
#  4. baixa cada clipe assim que fica pronto (saida/falas/<S>.mp4, saida/cenas/<S>_tN.mp4); a versão anterior vai para _antes/;
#  5. desliga a máquina no fim (para de gastar unidades). Log local: colab-rodar.log
set -u
for _d in "$APPDATA"/Python/Python3*/Scripts; do PATH="$PATH:$_d"; done; export PATH MSYS_NO_PATHCONV=1
P=$(basename "$PWD"); R=/content/$P
[ -f colab/ia1_entrada.zip ] || { echo "falta colab/ia1_entrada.zip (rode o empacotar.py)"; exit 1; }
gpu=""
for g in A100 A100 A100 L4 L4; do
  out=$(timeout 180 colab new -s "$P" --gpu $g 2>&1); echo "$g: $(echo "$out" | tail -1 | cut -c1-90)"
  echo "$out" | grep -q READY && { gpu=$g; break; }
done
[ -n "$gpu" ] || { echo "nenhuma GPU livre agora; tente de novo em alguns minutos"; exit 1; }
echo "GPU: $gpu"
cat > "$TEMP/roda_$P.sh" <<EOS
#!/bin/bash
cd $R
export IA1_DRIVE=$R
python ia1_pipeline.py setup --so-modelos
echo "setup terminou \$(date)"
rm -rf /content/ia1_entrada && mkdir -p /content/ia1_entrada && cd /content/ia1_entrada && unzip -q -o $R/ia1_entrada.zip && cd $R
EOS
for c in "$@"; do echo "python ia1_pipeline.py $c" >> "$TEMP/roda_$P.sh"; done
echo 'echo "FIM $(date)"' >> "$TEMP/roda_$P.sh"
printf '%s\n' "!mkdir -p $R" | colab exec -s "$P" --timeout 120 >/dev/null 2>&1
colab upload -s "$P" colab/ia1_pipeline.py $R/ia1_pipeline.py | tail -1
colab upload -s "$P" colab/ia1_entrada.zip $R/ia1_entrada.zip | tail -1
# token do Hugging Face (o LTX-2.5 é gated): linha HF_TOKEN=... no .env (raiz do kit)
tok=$(grep -h "^HF_TOKEN=" ../.env 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\r')
[ -n "$tok" ] && { printf '%s' "$tok" > "$TEMP/hf_$P.txt"; colab upload -s "$P" "$TEMP/hf_$P.txt" $R/hf_token.txt | tail -1; rm -f "$TEMP/hf_$P.txt"; }
colab upload -s "$P" "$TEMP/roda_$P.sh" $R/roda.sh | tail -1
printf '%s\n' "!cd $R && sed -i 's/\r//' roda.sh && (nohup bash roda.sh > roda.log 2>&1 &) ; echo lancado" | colab exec -s "$P" --timeout 60 | tail -1
# célula que segura o kernel ocupado até o FIM (em segundo plano)
( printf '%s\n' "!while ! grep -q FIM $R/roda.log; do sleep 30; done" | colab exec -s "$P" --timeout 0 >/dev/null 2>&1 ) &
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
    colab download -s "$P" $R/saida/$d/$s saida/$d/$s >/dev/null 2>&1 && [ -s saida/$d/$s ] && { feitos="$feitos$s "; echo "$(date +%H:%M) baixado $d/$s"; }
  done
}
for i in $(seq 1 600); do
  colab download -s "$P" $R/roda.log colab-rodar.log >/dev/null 2>&1
  baixar_novos
  grep -q "^FIM" colab-rodar.log && break
  grep -qE "Traceback|Erro|OutOfMemory" colab-rodar.log && { echo "ERRO no Colab:"; tail -8 colab-rodar.log; break; }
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
  echo "ATENÇÃO: $faltam clipe(s) não baixaram. A máquina CONTINUA LIGADA (sessão $P) para não perder nada:"
  echo "  baixe com: colab download -s $P $R/saida/falas/<ID>.mp4 saida/falas/<ID>.mp4   e depois: colab stop -s $P"
else
  colab stop -s "$P" 2>&1 | tail -1
fi
