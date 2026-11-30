#!/bin/bash
# folha de revisão: 6 quadros por plano (linha por plano). Uso: bash ferramentas/folha_takes.sh saida.jpg S04 S07 ...
out=$1; shift; i=0; args=""
for s in "$@"; do
  f=saida/falas/$s.mp4; [ -f $f ] || f=saida/cenas/${s}_t1.mp4
  n=$(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $f)
  st=$(( n / 6 )); [ $st -lt 1 ] && st=1
  ffmpeg -v error -y -i $f -vf "select='not(mod(n\,$st))',scale=150:-1,drawtext=text='$s':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black,tile=6x1" -frames:v 1 _l$i.png 2>/dev/null
  args="$args -i _l$i.png"; i=$((i+1))
done
ffmpeg -v error -y $args -filter_complex "vstack=$i" $out; rm -f _l*.png
