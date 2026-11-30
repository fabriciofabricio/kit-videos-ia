#!/bin/bash
# folha.sh saida.jpg img1 img2 ... -> folha com até 6 por linha, 216x384 cada, com o nome
out=$1; shift; args=(); f=""; n=0
for i in "$@"; do args+=(-i "$i"); b=$(basename "$i" .jpg); f+="[$n]scale=216:384,drawtext=fontfile=modelos/video-ia/fontes/segoeui.ttf:text='$b':fontcolor=yellow:fontsize=28:x=6:y=6:box=1:boxcolor=black@0.6[v$n];"; n=$((n+1)); done
cols=6; rows=$(( (n+cols-1)/cols )); lay=""; for ((k=0;k<n;k++)); do lay+="[v$k]"; done
for ((k=n;k<rows*cols;k++)); do f+="color=c=black:s=216x384:d=1[v$k];"; lay+="[v$k]"; done
pos=""; for ((k=0;k<rows*cols;k++)); do x=$(( (k%cols)*216 )); y=$(( (k/cols)*384 )); pos+="${x}_${y}|"; done
ffmpeg -hide_banner -loglevel error -y "${args[@]}" -filter_complex "${f}${lay}xstack=inputs=$((rows*cols)):layout=${pos%|}" -frames:v 1 "$out"
