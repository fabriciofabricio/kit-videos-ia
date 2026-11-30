# Escolher o short certo para uma pessoa

Processo usado no caso do Monark (13/11/2026). Ele está documentado em `automatico/caso-modelo/ROTEIRO.md`, na seção "Como o vídeo foi escolhido". Trabalhe no scratchpad e só copie para o projeto o que for usado.

## 1. Traços da pessoa
Antes de olhar os vídeos, anote em 3 a 5 itens o que é marcante no rosto e na imagem da pessoa. Use as fotos do usuário ou uma busca rápida.
Exemplo do Monark: barba cheia (a marca registrada dele), rosto mais cheio, cabelo cacheado, cenário de podcast.
O traço mais marcante vira o tema da busca (Monark → barba).

## 2. Listar todos os shorts com views
Atualize o yt-dlp antes (`pip install -U yt-dlp`), porque versão velha dá 403.
```
python -m yt_dlp --flat-playlist --print "%(id)s|%(view_count)s|%(title)s" "https://www.youtube.com/@QOVESStudio/shorts" > list.txt
```
No caso do Monark, isso trouxe 559 shorts. Leia a lista inteira, não só o começo.

## 3. Pré-selecionar de 10 a 12 candidatos pelo título
Fique com os que falam do traço principal e com alguns de formato genérico com muitas views. Depois puxe duração e views:
```
for id in ID1 ID2 ...; do python -m yt_dlp --no-update -q --skip-download --print "%(id)s|%(duration)s|%(view_count)s|%(title)s" "https://www.youtube.com/shorts/$id"; done
```

## 4. Assistir de verdade
- Baixe em baixa resolução: `-f "b[height<=480]/bv*[height<=480]+ba/b" -o "vids/%(id)s.%(ext)s"`. Se algum vier sem áudio, tente `-f ba` à parte.
- Não dependa das legendas do YouTube, porque no caso do Monark nenhuma baixou. Transcreva com faster-whisper (`WhisperModel("small", device="cpu", compute_type="int8")`, `language="en"`). Se o faster-whisper estiver instalado só para o usuário (`pip install --user`), rodar o Python com `-I` esconde o pacote. Nesse caso, rode sem `-I`.
- Monte uma folha de 12 frames por vídeo e olhe cada uma com Read:
  `ffmpeg -i <vid> -vf "fps=12/<duração>,scale=200:-1,tile=6x2" -frames:v 1 sheets/<id>.jpg`
- Avisos de "Fontconfig error" do ffmpeg podem ser ignorados.

## 5. Critérios (nesta ordem)
1. **A pessoa só aparece no gancho e no fechamento.** O miolo (estudo, gráfico, fotos do paper) precisa poder ser reaproveitado só com tradução. Quanto menos cenas dependem do rosto, mais barato e fiel fica.
2. **O tema é o traço marcante da pessoa.** A pergunta do gancho tem que despertar curiosidade na hora ("Você prefere o Monark com ou sem barba?").
3. **O tom favorece a pessoa.** A conclusão, aplicada a ela, precisa ser elogiosa ou neutra. Descarte o que usa o exemplo como caso negativo. Ex.: o "Beard Mistakes Men Make" usa o Jonah Hill como barba que "pesa" o rosto, e com o Monark isso viraria ofensa. Se o estudo sustentar, pode inverter a resposta do original (lá era "provavelmente sem barba", aqui virou "com barba").
4. **Já está provado.** Prefira o que tem mais views entre os que passam nos critérios 1 a 3.
5. **Curto e com fotos possíveis.** De 20 a 45 s. As fotos exigidas (ex. o mesmo rosto em dois estados, de frente) precisam existir ou ser fáceis de conseguir.

Separe também 1 ou 2 de plano B, de preferência sem locução: um rosto passando por variações, com texto e música.

## 6. Registrar
No `ROTEIRO.md`, seção "Como o vídeo foi escolhido", inclua:
- quantos shorts foram listados;
- a tabela dos candidatos (ID, título, duração, views);
- os critérios;
- o motivo do escolhido e o motivo de **cada** descarte relevante;
- o plano B.
