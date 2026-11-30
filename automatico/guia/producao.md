# Produção: do short original ao mp4

Base: o pipeline de `automatico/caso-modelo/`. Ferramentas em Python, cenas em HTML + GSAP, render com HyperFrames (`npx hyperframes@0.8.181`). O render precisa de internet (fontes e GSAP vêm de CDN).

## Estrutura do projeto novo
Copie do caso de referência:
- `ferramentas/` inteira;
- `trocas/LEIA-ME.txt` (o `trocas.json` é escrito de novo para as imagens deste short; veja `trocas.md`);
- `LEIA-ME.md`, adaptado ao short novo.

Não copie `out/`, `build/`, `fotos-*`, `variantes/*/media` nem `comum/audio/*` (exceto `sfx/`, se o efeito for o mesmo).

```
template/index.html     as cenas DESTE short (escrito do zero a cada short)
comum/config.js         T (tempos), sfx, textos da tela, cores, marca, audio.corrige/pausa
comum/media/            imagens do miolo (estudo, gráficos, rostos do original)
comum/audio/            voz_eleven.mp3 -> voz.wav, palavras.json, legendas.js, sfx/
variantes/<v>/          config.js (window.CFG = variante({...})), fotos.json, media/
referencia/             o short original e a análise
```

Variantes:
- **Com personagem:** uma variante por pessoa ou foto (`variantes/<pessoa>/`).
- **Sem personagem:** uma variante só (`variantes/br/`), sem `fotos.json`.

Partes do pipeline que dependem do short e precisam de ajuste ao copiar:
- `montar.py` exige `pessoa_com.png` e `pessoa_sem.png` (linha `for f in (...)`). Troque pela lista de mídias que este template usa.
- `fazer.py`, passo 3 (fotos), só roda quando existe `fotos.json`. Se o short não tem um par com/sem, use um script de enquadramento próprio (`"script"` no `fotos.json`) ou prepare as fotos à mão.
- `verificar.py` confere o formato, `T.fim`, a última palavra, os efeitos e se há quadro preto. Ele serve como está, desde que a config tenha `T.fim` e `sfx`.

## Parte 1: analisar o original
Salve tudo em `referencia/`:
1. Baixe o short em 1080p: `python -m yt_dlp -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o "referencia/<nome>_<id>_1080p.%(ext)s" <url>`.
2. Tire frames com o tempo marcado, a cada 0,5 s: `ffmpeg -i ref.mp4 -vf "fps=2,scale=270:-1,drawtext=text='%{pts\:hms}':x=5:y=5:fontsize=18:fontcolor=red,tile=6x5" frames_%02d.jpg`. Olhe todos com Read.
3. Transcreva com o tempo de cada palavra (faster-whisper "medium", `language="en"`, `word_timestamps=True`).
4. Faça a **tabela de cenas** no `ROTEIRO.md`: tempo | fala | o que está na tela | como entra e sai (corte, empurrão, giro, dissolve) | animação de texto (digitado, embaralhado, desenhado) | efeito sonoro.
5. Descubra os efeitos sonoros: olhe as pausas num envelope RMS de 0,05 s. Silêncio digital (zero absoluto) nas pausas quer dizer que não há trilha. Transientes agudos regulares são efeito (ex. o tique-taque do relógio). Tire o efeito direto de uma pausa limpa para `comum/audio/sfx/` e reuse no mesmo volume relativo à voz. No original da barba, o tique tinha ~20% do pico da voz.
6. Marque na tabela de cenas toda aparição da marca QOVES: logo, marca d'água, texto, site ou @ na fala. Todas vão ser trocadas pela marca escolhida na pergunta da marca.
7. Guarde as imagens do miolo (gráficos, fotos do estudo) tiradas dos frames em 1080p em `comum/media/`, uma por arquivo, com nome claro. Se o paper for público, prefira as figuras do paper. Liste todas no `trocas/trocas.json` e gere o `trocas/MAPA.jpg` (`trocas.md`).

## Parte 2: roteiro pt-BR
- Uma frase em pt-BR para cada frase do original, com o mesmo ritmo. O português sai de 15 a 25% mais longo, então enxugue para caber perto do tempo original.
- **Com personagem:** o gancho e o fechamento citam a pessoa pelo nome ("Você prefere o Monark com ou sem barba?"). Se o estudo sustentar, ajuste a conclusão para ficar favorável a ela.
- **Sem personagem:** tradução fiel. Mantenha os exemplos do original (são imagens da própria Qoves).
- O CTA final segue o padrão "Quer saber se <tema> te favorece? Faça sua análise facial completa, no link da bio."
- Traduza todos os rótulos de tela (gráficos, eixos, legendas) e liste-os no `ROTEIRO.md`.
- `NARRACAO.txt`: só a fala, uma frase por parágrafo, sem tempos nem marcações. Escreva os números por extenso e, se precisar, a grafia fonética de nomes estrangeiros. Esse arquivo vai direto para a API do ElevenLabs (veja `elevenlabs.md`).

## Parte 3: montar e renderizar (depois de ter o áudio)
1. **Voz:** a narração vem de `python elevenlabs/eleven.py narracao <projeto> --voz <v>` (ou, no modo manual, do mp3 que o usuário mandou, copiado) em `comum/audio/voz_eleven.mp3`. Rode `python ferramentas/fazer.py <v> fotos`. Ele:
   - trata a voz (corta o silêncio do começo, normaliza para -16 LUFS);
   - transcreve em pt;
   - encaixa os começos de frase no áudio real (o Whisper atrasa de 0,1 a 0,3 s depois de pausas);
   - insere a pausa de suspense, se houver `audio.pausa`.

   Nomes que o Whisper erra vão em `audio.corrige` (ex. "monarque" → "Monark").
2. **Tempos:** preencha `T` no `comum/config.js` a partir de `comum/audio/palavras.json`. Cada cena entra de 0,05 a 0,1 s antes da palavra que ela ilustra. `T.fim` fica ~1,5 s depois da última palavra. Comente cada tempo com a palavra e o tempo dela, como no caso de referência.
3. **Template:** escreva `template/index.html` reproduzindo cada cena da tabela, com a mesma transição e animação.
   - Tudo o que é texto vem de `CFG.textos`, cor de `CFG.cores` e tempo de `CFG.T`. Nada fixo no HTML.
   - Use o placeholder `{{DURACAO}}`.
   - Use o template do caso de referência como modelo de estrutura: timeline GSAP, legendas, cartões de foto, gráfico desenhado, relógio, giro 3D e dissolve.
4. **Fotos:** coloque-as em `variantes/<v>/media/`. No padrão Qoves, o enquadramento é rosto e ombros, com o topo do cabelo a ~13% da altura do cartão e o queixo a ~78%, sobre fundo liso (recorte com `rembg`).
5. **Conferir:** rode `python ferramentas/fazer.py <v> fotos t1,t2,...`, com um tempo no meio de cada cena. Olhe as imagens em `build/<v>/stills/` com Read, ao lado dos frames do original nos mesmos momentos. Corrija e repita.
   O que mais deu problema no Monark:
   - recorte cortando o queixo ou o ombro;
   - braço ou objeto atrás da cabeça;
   - fotos do par desalinhadas.
6. **Final:** rode `python ferramentas/fazer.py <v>`. Ele renderiza, mixa a voz com os efeitos, junta o áudio depois do render e roda o `verificar.py`. Se a verificação falhar, corrija antes de mostrar. Olhe `out/<v>_conferencia.jpg`.
7. **Documentar:** atualize o `LEIA-ME.md` do projeto (versão final, variantes, o que muda deste short em relação ao template).

## Problemas conhecidos
- yt-dlp velho dá 403: `pip install -U yt-dlp`.
- Se o faster-whisper foi instalado com `pip install --user`, ele não aparece com `python -I`.
- Forçar `language="pt"` pode traduzir trechos em inglês da transcrição. Na dúvida, transcreva de novo com `"en"`.
- Narração nova muda todos os tempos: refaça `T`, `sfx` e qualquer lista de palavras cronometradas.
