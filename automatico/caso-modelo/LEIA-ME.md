# Criativo "Com ou Sem Barba?" (Qoves BR)

Recriação em pt-BR do short da Qoves https://youtube.com/shorts/W5rgy66LMj8 (original em `referencia/`), com a mesma dinâmica e o mesmo efeito sonoro.
Versão aprovada no projeto original: variante `camiseta` (fotos de estúdio de um modelo). **As fotos de pessoas não vêm neste repositório**: aqui só existe a variante `exemplo`, com fotos provisórias desenhadas, para testar o pipeline. Para um vídeo de verdade, crie uma variante com as suas fotos (veja "Nova variante com outra pessoa").

## Fazer um vídeo (um comando)
Todos os comandos rodam de dentro desta pasta.

```
python ferramentas/fazer.py exemplo            # vídeo final + verificação + folha de conferência
python ferramentas/fazer.py exemplo fotos      # só fotos de conferência (rápido, para ajustar)
python ferramentas/fazer.py exemplo rascunho   # vídeo rápido em baixa qualidade
python ferramentas/fazer.py --todas             # todas as variantes
```

O `fazer.py` refaz só o que mudou: voz, legendas e fotos. Depois renderiza e confere sozinho:
- formato e duração;
- última palavra audível;
- efeitos presentes;
- nenhum quadro preto.

Ele também gera `out/<variante>_conferencia.jpg`, com um quadro do meio de cada cena.

## Estrutura
```
template/index.html      as 7 cenas e a dinâmica do original (não muda por variante)
comum/                   tudo o que as variantes compartilham
  config.js              tempos (T), efeitos (sfx), textos da tela, cores, nome do fechamento, áudio, gráfico
  audio/                 narração (voz_eleven.mp3), voz.wav, palavras.json, legendas.js, sfx/ (tique-taque do original)
  media/                 rostos do estudo (Dixson 2017)
variantes/<nome>/        só o que muda
  config.js              window.CFG = variante({ ... })   ex.: { comEmCima: true }
  fotos.json             de onde vêm as fotos e como enquadrar
  media/                 pessoa_com.png, pessoa_sem.png (geradas pelo enquadrar.py)
  audio/                 (opcional) narração própria; se não houver, usa comum/audio
  trocas/                (opcional) trocas de imagem só desta variante
  media_trocas/          (gerada) as trocas prontas, por cima de todas as mídias
fotos-<nome>/originais/  fotos originais de cada variante
trocas/                  ponha aqui uma foto com o nome de uma imagem do vídeo para trocá-la (veja MAPA.jpg)
ferramentas/             fazer.py (tudo), montar.py, verificar.py, enquadrar.py, trocar.py, mapa_trocas.py,
                         gerar_voz.py, ajustar_tempos.py, gerar_legendas.py, mixar.py
out/                     vídeos finais (versoes-anteriores/ guarda as antigas)
```

Variantes atuais:

| Variante | Fotos |
|---|---|
| `exemplo` | Fotos provisórias (silhueta desenhada), já prontas em `media/`. Não tem `fotos.json`, então o enquadramento é pulado. No gancho, a com barba fica em cima. |

No projeto original também existiam `camiseta` (a aprovada), `terno` e `monark`. Elas ficaram de fora por terem fotos de pessoas reais.

## Nova variante com outra pessoa
1. Coloque as duas fotos (com e sem barba) em `fotos-<nome>/originais/`. O ideal é ter a mesma pose, de frente, com cabelo e ombros aparecendo.
2. Crie `variantes/<nome>/config.js` com `window.CFG = variante({});`.
3. Crie `variantes/<nome>/fotos.json`. Exemplo com fotos de tamanhos diferentes:
   ```json
   { "com": "fotos-<nome>/originais/com_barba.jpg", "sem": "fotos-<nome>/originais/sem_barba.jpg",
     "alinhar": true, "olhos_com": [[400, 318], [541, 318]], "olhos_sem": [[824, 621], [1086, 621]],
     "regiao_alinhamento": [560, 80, 1340, 760], "centro_x": 935, "fim_barba_y": 1100 }
   ```
   Os campos são:
   - `com`, `sem`: caminhos das fotos;
   - `centro_x`: centro do rosto, em px na foto "sem";
   - `fim_barba_y`: onde termina a barba, em px na foto "sem";
   - `alinhar: true` se as fotos tiverem tamanhos diferentes. Nesse caso informe também `olhos_com` e `olhos_sem` (dois pontos dos olhos em cada foto) e a `regiao_alinhamento` (cabelo, testa e olhos).
4. `python ferramentas/fazer.py <nome> fotos` para conferir. Depois, `python ferramentas/fazer.py <nome>`.

Para medir os pontos: `python ferramentas/grade_rosto.py <foto> grade.jpg 0 0 100 100` desenha uma grade em % por cima da foto.

## Trocar uma imagem do vídeo por outra
1. Abra `trocas/MAPA.jpg`: ele mostra todas as imagens que podem ser trocadas, com o nome de cada uma.
2. Ponha a sua foto em `trocas/` com esse nome (ex. `est_com1.jpg` troca o rosto `est_com1`).
3. Rode `python ferramentas/fazer.py <variante>`. O rosto da foto nova vai para o mesmo lugar e tamanho do rosto original, e o fundo é recortado quando a original não tinha fundo.

Para desfazer, tire a foto da pasta. Ajustes finos (zoom, tipo, fundo) vão no `trocas/trocas.json`; veja o começo de `ferramentas/trocar.py`.

## Vídeos com a mesma pessoa em variações (formato do rosto, penteado, barba...)
`ferramentas/variacoes.py` cuida das imagens geradas no chat do Gemini:
- `python ferramentas/variacoes.py guia`: lê `variacoes/variacoes.json` e escreve o `variacoes/GUIA.md` com a foto base pedida e um prompt pronto por variação (também em `variacoes/prompts/`).
- `python ferramentas/variacoes.py alinhar <variante>`: alinha cada imagem gerada à foto base (`base.jpg`), recorta todas igual e grava `media/var_<nome>.png` e `variacoes/CONFERENCIA.jpg`.
- `python ferramentas/variacoes.py morph <variante> [quadros]`: quadros de transição entre variações seguidas em `media/morph/`.

O `fazer.py` roda `alinhar` + `morph` sozinho quando uma imagem da pasta muda. Receitas de prompt por atributo: `.claude/skills/qoves-recriar-short/references/variacoes.md`.

## Trocar textos, cores, nome ou o lado das fotos
Edite `comum/config.js` (vale para todas as variantes) ou só o `config.js` de uma variante. Exemplos:

```js
window.CFG = variante({
  marca: { nome: 'Outro Nome' },
  textos: { titulo: 'Barba ou Não?', botao: 'Agende sua análise' },
  cores: { destaque: '#8A5A44' },
  comEmCima: true,
});
```

## Nova narração
1. Troque `comum/audio/voz_eleven.mp3` (ou ponha uma em `variantes/<v>/audio/` para só aquela variante).
2. Rode `python ferramentas/fazer.py <v> fotos`. Ele trata a voz, transcreve com o Whisper, encaixa os começos de frase no áudio real (o Whisper atrasa 0,1 a 0,3 s depois de pausas) e insere a pausa de suspense (`audio.pausa`).
3. Ajuste `T`, `sfx` e `citacaoPalavras` no `comum/config.js` pelos tempos de `audio/palavras.json`. Cada cena entra cerca de 0,05 a 0,1 s antes da palavra que ela ilustra.
4. Grafias que o Whisper erra (ex.: "monarque" → Monark) vão em `audio.corrige`.

## Dinâmica (igual ao original)
| Momento | Como é |
|---|---|
| Gancho | Fotos paradas desde o primeiro quadro. Título digitado letra a letra. Relógio cheio que esvazia, com tique-taque. |
| "Provavelmente…" | A resposta errada sai e a certa vai ao centro, deslizando. |
| Estudo | A foto sobe e sai, e a grade entra pelas laterais. A citação aparece embaralhada e se decifra. |
| "Eles fotografaram…" | Empurrão lateral para a fileira de 3. |
| "…com a barba cheia" | Giro 3D de cada cartão. |
| "Mediram…" | Empurrão para o rosto grande, com zoom lento. |
| Gráfico | Construído no lugar. Título e anotações digitados, e linhas que se desenham. |
| "Por isso…" | O gráfico encolhe e o retrato sobe de baixo. A citação é digitada no ritmo da fala. |
| "raspa" | Dissolve de barba para barbeado. |

**Efeitos sonoros:** o original só tem o tique-taque do relógio. Aqui são 6 tiques a cada 0,2 s, na pausa depois de "barba?", a ~20% do pico da voz.

## Requisitos
- Python com `rembg`, `faster-whisper`, `opencv`, `numpy`, `scipy` e `Pillow`.
- `ffmpeg`.
- Node, com `npx hyperframes@0.8.181`.
- O render precisa de internet: as fontes e o GSAP vêm de CDN.
- Para baixar vídeos do YouTube, o `yt-dlp` precisa estar atualizado (`pip install -U yt-dlp`). Versão velha dá erro 403.

Para anúncio pago, é preciso autorização de imagem das pessoas e dos canais de onde vieram as fotos (ver `fotos-*/`).
