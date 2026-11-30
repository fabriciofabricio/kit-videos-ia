# Processo: recriar um vídeo de referência (só imagem + música), trocando personagem, cenário e marca

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

Receita do **ia2** ("glow-up do Caramelo" para a Faciality, aprovado pelo usuário em 2026-11-20, "ficou perfeito").
Ela recria um short de referência (no ia2, um anúncio da Qoves de 22,5 s: cachorro feio → notebook com a marca →
montagem de cuidados → glow-up com a turma + site) sem narração, sem apresentador e sem legenda. Só tem cenas
animadas por IA, a tela da marca montada por código, uma trilha e o texto final.

Este arquivo complementa o `docs/PROCESSO-VIDEO-IA.md` (formato ia1, com narração e apresentador). Onde os dois discordarem,
**vale este arquivo para o formato "recriação só com música"**. Exemplo completo de cada arquivo: a pasta `ia2/`.

> **Antes de tudo:** `docs/ACERTAR-DE-PRIMEIRA.md`. Se a recriação for de um vídeo **narrado** e a ideia for o personagem
> **cantar** a história, use `docs/PROCESSO-VIDEO-CANTADO.md` (ia3). Do ia3 valem aqui: download automático do Colab
> (`drive_sync.py`), `empacotar.py --so`, tela verde encaixada em perspectiva e quadro a quadro (`tela.py`, substitui o
> `tela_c03.py`), áudio normalizado antes no `montar.py`, e o Veo com 1º/último quadro só quando o usuário pedir.

---

## 0. Regras combinadas com o usuário (leia antes de tudo)

| Assunto | Regra |
|---|---|
| Motor | **Antes de cada rodada, pergunte**: imagens pelo Gemini ou pelo ChatGPT; vídeos pelo Colab, Gemini (Veo) ou ChatGPT (Sora). Ver `docs/ACERTAR-DE-PRIMEIRA.md`, seção 0. |
| Imagens | Pelo chat (conta, sem API) do motor escolhido: `gemini/gemini.py` ou `chatgpt/chatgpt.py` (automático). Não usar a API de imagem do ElevenLabs (`eleven_imagem.py` existe, mas só com pedido explícito). |
| Vídeo (animação) | Padrão: **o usuário gera** no Colab (Wan 2.2); o Claude prepara o pacote e a célula. Se o usuário escolher Gemini (Veo) ou ChatGPT (Sora) pela conta, o Claude gera. API paga de vídeo (Veo/ElevenLabs): **nunca** sem pedido explícito. |
| Imagens-base dos personagens | Gerar **só as fichas** (R1 "antes", R2 "depois"…) e **parar** para o usuário validar. As cenas só são geradas depois do ok. |
| Análise visual | Perguntar "quer avaliar sozinho ou quer que eu analise?" antes de abrir imagens ou takes. No ia2 ele pediu a análise do Claude. |
| Interrupções | Se o usuário interromper uma ação, **pare e pergunte**. Não refaça uma imagem que ele não pediu para refazer (no ia2 ele interrompeu duas vezes: C02 e a R2). |
| Jargão | Não peça "prompt de movimento" ao usuário: o movimento vai dentro do `cenas.json`, no pacote do Colab. Explique em linguagem simples. |
| Cookies | Nunca peça cookies no chat. Conta nova do Gemini = `conta login NOME` (perfil do Chrome). |
| Custos | Imagens no Gemini custam só limite do chat. Trilha no ElevenLabs Music: crédito desprezível. Colab: unidades do usuário. |

---

## 1. Analisar a referência  *(Claude)*
1. `ffprobe` (duração, resolução, fps).
2. **Folhas de quadros** de 0,5 em 0,5 s, com o tempo escrito, para ver o vídeo inteiro de uma vez:
   `ffmpeg -i ref.mp4 -vf "fps=2,scale=240:-1,drawtext=text='%{pts\:hms}':...,tile=6x4" -frames:v 2 folha_%d.jpg`
3. **Cortes:** `select='gt(scene,0.15)',metadata=print`. Uma **fusão (dissolve) não é detectada**: confira na folha (no ia2, o corte escova → final não apareceu).
4. **Fala:** faster-whisper. Se o vídeo só tem música, o Whisper **inventa** uma frase ("Subscribe to the channel!"). Uma frase só, cobrindo o vídeo inteiro, quer dizer que não há narração.
5. Monte a lista de cenas com os tempos do original, o que aparece na tela e onde a marca aparece (logo, site, texto final).
6. Copie a referência e as folhas para `iaN/referencia/`.

## 2. Perguntas iniciais  *(1 chamada do AskUserQuestion)*
O que perguntamos no ia2, e as respostas:
- **Paisagem/cenário brasileiro** (Rio/Pão de Açúcar, SP/Ibirapuera, praça de interior) → **Rio, Aterro do Flamengo + Pão de Açúcar**.
- **Animação:** Colab (Wan 2.2) × outra → **Colab**. Desde 2026-11-20, o vídeo é sempre do usuário.
- **Trilha:** gerar no ElevenLabs Music × áudio do original (risco de direitos) × o usuário manda → **gerar**.

**O que faltou perguntar logo de cara e custou retrabalho:**
- **A raça ou o tipo exato do personagem.** O usuário disse "cachorro caramelo", mas o primeiro prompt fez um "vira-lata feio genérico". Pergunte, ou descreva já em detalhe, o personagem icônico (ver o item 5).
- **Como deve ser o "depois":** fofo, sorridente, bonito. O usuário achou "feio" o primeiro "depois" (sério, magro, pose de modelo).

## 3. Criar o projeto  *(Claude)*
```
python modelos/video-ia/novo_projeto.py ia3 "Nome" --formato recriacao
```
O kit `modelos/video-ia/` tem as ferramentas mais novas (as do ia2) e já cria o `cenas.json` no formato deste processo (modelo: `modelos/video-ia/cenas-recriacao.json`; exemplo completo: `ia2/cenas.json`). Campos:
- `estilo` = sufixo de estilo do prompt de movimento (o pipeline do Colab lê daqui; o padrão do ia1 era "3D animado", e aqui é **fotorrealista**);
- `apresentador: null`, `legenda: null`;
- `trilha`, `trilha_inicio`, `fim_video`, `fade_audio`;
- `texto_final` {`linhas`, `inicio`, `y`, `tamanho`};
- `marca` {`nome`, `site`, `arroba`, `logo`};
- cenas com `inicio`/`fim` **fixos** (os cortes do original; aqui não existe o `alinhar.py`);
- `tipo`: `i2v` (Colab anima), `still` (zoom na montagem) ou `tela` (montada por `ferramentas/tela_<id>.py`).

## 4. Marca  *(Claude)*
- **Peça o logo em PNG transparente.** No ia2 eu recortei o logo de um PNG com fundo branco, e o usuário mandou o transparente depois; a borda ficou mais limpa.
  Logos prontos ficam em `marcas/<marca>/` na raiz (Faciality: `marcas/<sua-marca>/`); copie para `iaN/marca/`.
  Guardar em `marca/logo-faciality.png` e gerar `logo-escuro.png` (as cores do arquivo, recortado rente) e `logo-branco.png` (mesma forma em branco).
- **Tela de computador ou celular com a marca: nunca peça à IA.** Ela embaralha o texto. Peça na imagem a **tela verde chapada (#00FF00)**, de frente, e monte o conteúdo por código (`ferramentas/tela_c03.py`):
  - chroma key **com despill** e a máscara levemente dilatada; sem isso, sobra um **contorno verde fininho** em volta da tela;
  - conteúdo: tela preta + logo branco → tela branca + logo escuro → relatório ("Protocolo do Caramelo" com as fotos R1 "ANTES" e R2 "POTENCIAL");
  - as trocas de tela vêm do `cenas.json` (`trocas` da cena, em segundos) e devem cair nas batidas da trilha;
  - confira se as linhas do relatório não invadem o rodapé (aconteceu na 1ª versão).

## 5. Personagem: fichas R1 ("antes") e R2 ("depois")  *(Claude gera, o USUÁRIO valida)*
1. Escreva `PROMPTS-GEMINI.md` + `lote-gemini.json` (formato no `gemini/LEIA-ME.md`; 1 chat por ambiente; cada chat anexa as fichas).
2. Gere **só** `--so R1,R2` e **pare**. Mostre uma folha comparativa (`revisao/R2_opcoes.jpg`) e pergunte.
3. Só depois do ok, gere as cenas.

**O que aprendemos com o caramelo:**
- **Descreva o tipo exato em TODOS os prompts.** O "vira-lata caramelo" icônico: porte médio, esguio, **pelo curto e liso** caramelo-dourado, focinho, garganta e peito mais claros, nariz preto, olhos âmbar, orelhas triangulares semi-eretas com as pontas dobradas, "not a purebred, not long-haired, not fluffy". Sem isso, o "depois" virou um cachorro peludo de juba.
- **"Depois" = fofo e agradável, não "imponente".** O que agradou: sorriso de boca aberta com a língua de fora, olhos brilhantes, corpo saudável e cheinho, pelo cheio e bem cuidado. "Proud dignified model" saiu sério e magro, e o usuário achou feio.
- **O "depois" herda os defeitos do "antes"** (pele rosada, barriga rala) quando é gerado como edição da R1. Pedir "editar só a barriga" **não resolve**: o Gemini preserva a área. Funcionou: **gerar de novo anexando só o recorte do ROSTO** escolhido (até o começo do peito), descrevendo o corpo perfeito do zero. No fim, o usuário escolheu uma das edições (a "Melhorada B"), então mostre sempre as opções lado a lado e deixe ele escolher.
- **Gere 3 opções da ficha** com `--takes 3` e monte a folha comparativa; ele escolhe ou combina ("a opção 1, mas com pelo melhor no corpo todo").
- **Arquivo valendo = nome exato do código** (`imagens/R1.png`, `R2.jpg`, `C05.jpg`). O que está em `_substituidas/` **nunca** é usado. Houve confusão: o usuário achou que a R1 que ele preferia estava sendo usada, mas ela estava em `_substituidas/`. Ao mostrar opções, diga sempre **qual arquivo está valendo** e, quando ele escolher, mova a escolhida para o nome do código.
- Guarde as candidatas em `_substituidas/r2-candidatas/` com nomes claros (`R2-opcao1.jpg`, `R2-melhorada-B.jpg`).

## 6. Cenas no Gemini  *(Claude)*
```
python gemini/gemini.py lote iaN/lote-gemini.json --so C01,...,C09 [--takes 2] [--refazer]
```
- **Cachorro macho sentado de frente mostra a genitália** (C08 e C09, várias vezes). O Gemini **ignora** "framed from the chest up", "tail covering". O que funcionou:
  - **recortar localmente** em 9:16 (do peito para cima), já que o Colab gera em 480×864 e sobra resolução: C08 1536×2752 → 1041×1850;
  - **pose deitada (esfinge)** na cena final: fofa e resolve sozinha;
  - o usuário aceita deixar se for difícil. Pergunte antes de gastar várias rodadas.
- **Anexo de cena antiga contamina o personagem.** Anexar a C07 (pet shop com o caramelo antigo) como referência do ambiente da C08 trouxe os lacinhos e o rosto antigo. Para manter o ambiente, descreva-o em texto; anexe só fichas validadas.
- **Ao trocar a ficha R2, refaça todas as cenas que mostram o "depois"** (C08, C09) e a tela do relatório (C03, que usa R1/R2).
- **Estética fotográfica** (para não parecer "IA HDR"): "shot on a full-frame camera, 50mm f/2, natural true-to-life colors, subtle film grain, NOT oversaturated, NOT HDR, no glowing outlines".
- **Cena com texto por cima:** "keep the top quarter of the frame calm sky".
- **Imagem que não bate com o movimento** (C02: o notebook veio entreaberto em vez de fechado): pergunte antes de refazer. O usuário preferiu manter, e o Wan acabou "fechando" o notebook no 1º quadro e abrindo, como no original. Ajuste o `movimento` à imagem que ficou.

## 7. Trilha  *(Claude)*
```
cd iaN && python ferramentas/trilha.py --versoes 2      # audio/trilha_v1.mp3, trilha_v2.mp3
```
- `composition_plan` com **seções na duração das partes do vídeo**: início curioso (até a montagem) → montagem animada com chocalho → virada triunfal no glow-up. O usuário escolhe a versão, que é copiada para `audio/trilha.mp3`.
- **A trilha começa com ~0,7 s de silêncio.** O usuário percebe ("alguns segundinhos de mudo"). Corte com `trilha_inicio` no `cenas.json`.
- **Sincronizar os cortes com a música** (pedido do usuário; ficou "perfeito"):
  ```
  python ferramentas/batidas.py              # início do som, ataques (tempo:força), sugestão de trilha_inicio
  ```
  1. Ache o pulso (no ia2: 0,689 s = 87 bpm), a entrada do chocalho (11,73 s) e a **virada** (16,91 s; o volume e os graves sobem e ficam).
  2. Ponha **cada corte num ataque forte** (tempo do vídeo = tempo na trilha − `trilha_inicio`). Montagem: uma cena por pancada. Cena final: na virada.
  3. Mantenha as durações perto das do original e respeite o que cada clipe aguenta (desacelerar até ~1,2×; com `_vel_max`, o resto da cena fica no último quadro).
  4. `fim_video` = fim natural da trilha (acorde final), com `fade_audio` curto (0,15 s), para não cortar a música.
  5. Confira: `python ferramentas/batidas.py --conferir` → todos os cortes a ≤ 1 quadro (33 ms) de um ataque.

## 8. Colab  *(Claude prepara; o USUÁRIO roda)*
```
cd iaN && python ferramentas/empacotar.py      # colab/ia1_entrada.zip (só cenas i2v) + ia1_colab.ipynb
```
- **O usuário costuma subir a pasta inteira** para o Drive, e os arquivos ficam em `Meu Drive/iaN/colab/`, não em `Meu Drive/iaN/`. Erro típico: `can't open file .../ia1_pipeline.py`.
- **Depois de `runtime.unassign()` a sessão some**, inclusive a conexão com o Drive. Na próxima vez, o Drive precisa ser montado de novo.
- **Mande sempre esta célula única**, que monta o Drive, acha o script, confere o zip, roda e desliga:
  ```
  from google.colab import drive
  drive.mount('/content/drive')
  import glob, os
  achados = glob.glob('/content/drive/MyDrive/iaN/**/ia1_pipeline.py', recursive=True)
  print("script:", achados); P = achados[0]; pasta = os.path.dirname(P)
  print("na pasta:", sorted(os.listdir(pasta)))
  assert os.path.exists(os.path.join(pasta, "ia1_entrada.zip")), "o zip precisa se chamar exatamente ia1_entrada.zip, na mesma pasta do script"
  !python "{P}" setup --grupo cenas && python "{P}" cenas
  from google.colab import runtime
  runtime.unassign()
  ```
  - Para refazer só algumas cenas: `cenas --so C08,C09 --refazer`. Antes, refaça o zip e peça ao usuário que substitua **só o zip** no Drive.
  - A saída fica em `<pasta do script>/saida/cenas/`. O usuário baixa só os arquivos novos para `iaN/saida/cenas/`.
- As outras células do notebook gerado apontam para `Meu Drive/iaN/`. Diga para ignorá-las se a pasta for outra.

## 9. Escolher os takes  *(Claude analisa, se pedido)*
```
cd iaN && python ferramentas/revisao.py        # revisao/comparar_cenas.mp4 (v1 | v2 + trilha)
```
- Analise **só o trecho que entra no vídeo** (as cenas da montagem usam ~1 s de um clipe de 2,1 s), com 4 a 6 quadros por take em `revisao/folhas/`.
- Grave `escolhas.json`: o take de cada cena, `_cortes` (usar até N s), `_vel_max` (desacelerar no máximo N×) e `_motivos`.
- **Defeitos do Wan vistos no ia2:**
  - personagens que **reaparecem "por mágica"** no fundo depois de saírem (C09: doberman e husky duplicados a partir de ~4,0 s) → corte antes (3,9 s) + câmera lenta 1,45× + último quadro parado;
  - o gramado esvaziando no fim (C01) → corte em 3,8 s;
  - o reflexo do espelho mudando de forma (C07) → ficar com o take mais estável.
- **O usuário julga o conjunto.** "A C09 ficou muito feia" era o **cachorro** (o "depois" sério e magro), não a qualidade do vídeo. Antes de refazer, pergunte o que incomodou: personagem, cenário ou movimento.

## 10. Montagem  *(Claude)*
```
cd iaN
python ferramentas/montar.py cenas [--refazer C08,C09]   # render/seg/ (tipo "tela" chama ferramentas/tela_<id>.py)
python ferramentas/montar.py legenda                     # sem legenda no cenas.json -> só o texto_final
python ferramentas/montar.py video                       # render/final.mp4 + render/sem_legenda.mp4
```
- **Sem narração:** a duração vem de `fim_video` (ou da trilha) e o áudio vem da trilha, cortada em `trilha_inicio`, com loudnorm −14 LUFS.
- **Texto final** (no lugar do texto da marca do original): Segoe UI 52, branco, sem caixa, **halo escuro suave** (outline 3 `&H50000000` + `\blur5`). Sem o halo, o texto some num céu claro de pôr do sol. Posicione no céu, acima do elemento principal (no ia2, y=290, acima do Pão de Açúcar). Ele entra em fade ~0,5 s depois do corte para a cena final.
- Abra o vídeo para o usuário: `cmd //c start "" "render\\final.mp4"`.

## 11. Entrega
- `render/final.mp4` (ia2: 1080×1920, 30 fps, 22,4 s).
- Atualize o `PROGRESSO.md`. Pode apagar `render/seg/`, `revisao/folhas/` e os `_q*.png` temporários.

---

## Checklist rápido
- [ ] 1. Referência analisada: folhas, cortes (atenção às fusões), sem fala?
- [ ] 2. Perguntas: cenário, animação (Colab), trilha, **tipo exato do personagem e como deve ser o "depois"**.
- [ ] 3. `python modelos/video-ia/novo_projeto.py iaN "Nome" --formato recriacao`.
- [ ] 4. Logo PNG transparente → `marca/`; tela da marca = tela verde + `tela_<id>.py`.
- [ ] 5. Fichas R1/R2 (3 opções cada) → **PARAR, usuário valida**; arquivo valendo = nome do código.
- [ ] 6. Cenas no Gemini (anexar só fichas validadas; recorte ou pose deitada contra a genitália; estética fotográfica).
- [ ] 7. Trilha (2 versões) → usuário escolhe → `batidas.py` → cortes nas batidas, `trilha_inicio`, `fim_video` no acorde final.
- [ ] 8. `empacotar.py` → usuário roda a célula única no Colab → baixa a `saida/cenas/`.
- [ ] 9. `revisao.py` → perguntar quem avalia → `escolhas.json` (`_cortes`, `_vel_max`).
- [ ] 10. `montar.py cenas/legenda/video` → `batidas.py --conferir` → abrir o vídeo.
- [ ] 11. Notas do usuário → entrega → `PROGRESSO.md`.
