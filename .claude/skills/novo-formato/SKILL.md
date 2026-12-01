---
name: novo-formato
description: Cria um formato de vídeo NOVO do zero, quando nenhum formato pronto da galeria serve — a partir de um vídeo de referência ou de uma ideia. Estuda a referência com a pessoa, monta a receita reaproveitando as peças do kit (imagens, vozes, lip-sync, animação, montagem), estima o custo, faz um vídeo curto de teste, registra a receita em docs/ e coloca o formato na galeria com o vídeo de exemplo. Use quando a pessoa pedir "formato novo", "criar um formato do zero", "quero um estilo diferente", "nenhum desses serve", mandar uma referência que não se parece com nenhum formato, ou "/novo-formato".
---

# Formato novo, do zero

Objetivo: no fim existe uma **receita repetível** (não só um vídeo), uma skill curta para ela e um card na galeria.

## 0. Antes
- Pré-requisitos do `/novo-video` §1 (doutor, marca ativa, produto lido há ≤ 14 dias).
- Confira se não é um formato pronto disfarçado: compare com `galeria/formatos.json`. Se 80% bate, proponha o formato pronto
  com a variação (ex.: "é o realista com um narrador por cima") e só siga aqui se a pessoa quiser mesmo um novo.
- Leia `docs/ACERTAR-DE-PRIMEIRA.md` e `docs/MODELOS-POR-CENA.md`.

## 1. Entender a referência (uma rodada de perguntas)
Com vídeo de referência (link ou arquivo):
- Baixe para `referencias/<nome>/` (`yt-dlp` para link). **Pergunte se a pessoa quer analisar os quadros ela mesma ou se
  você analisa** (regra do kit: não abrir imagens sem perguntar).
- Para analisar: `ffprobe` (duração, fps), cortes (`ffmpeg -vf "select='gt(scene,0.3)',showinfo"`), folha de quadros a cada
  ~1 s, transcrição (Whisper, se tiver fala), volume da música x voz.
- Escreva `referencias/<nome>/ANALISE.md`: duração; nº de planos e tempo médio; quem fala (narrador, diálogo, ninguém,
  canto); estilo visual (fotorrealista, 3D, desenho, low-poly, tela de app); câmera (parada, movimento); legenda (estilo,
  posição); onde a marca aparece; o que prende nos primeiros 3 s; por que deve funcionar.
Sem referência (ideia): faça a mesma ficha a partir da descrição e mostre 2-3 caminhos visuais.

Perguntas da rodada (AskUserQuestion, uma vez): o que manter igual / o que muda; duração-alvo; para anúncio pago ou
orgânico; estilo visual; teto de gasto do teste.

## 2. Montar a receita com as peças do kit
Escolha uma peça por etapa (quase tudo já existe; diga qual formato pronto é o "parente" mais próximo e copie dele):

| Etapa | Peças disponíveis |
|---|---|
| Roteiro | bloco do produto em `marca.json > produtos[]`; arcos dos formatos prontos |
| Personagens | fichas no ChatGPT/Gemini (`chatgpt/chatgpt.py`, `gemini/gemini.py`), sempre aprovadas antes das cenas |
| Imagens das cenas | mesmos motores; `lote_imagens.py` dos kits `modelos/video-ia/*` |
| Voz | ElevenLabs (`elevenlabs/eleven.py`, `dialogo/ferramentas/vozes.py` para diálogo), pronúncia da marca automática |
| Música | ElevenLabs (trilha/efeitos) ou Suno (canto) |
| Animação sem fala | Wan 2.2 / LTX-2.5 no Colab (`ferramentas/escolher_modelo.py`), Omni 1.2 Flash no Flow (`flow/flow.py`) |
| Fala com boca | LTX-2.5 A2V (realista), InfiniteTalk (desenho/PS2), Omni 1.2 Flash no Flow |
| Montagem | FFmpeg (`montar.py` dos kits ps2/realista/video-ia) ou Remotion (`dialogo/app`) |
| Legenda e cartela | `montar.py` (legenda por frase, cartela da marca por código) |

Escreva o plano em 1 tela: etapas, peça de cada uma, **custo estimado** (imagens, unidades do Colab, créditos do Flow,
caracteres do ElevenLabs) e o tempo. Mostre e espere o ok antes de gastar.

## 3. Projeto de teste
- Pasta: próximo `iaN` livre. Use `python modelos/video-ia/novo_projeto.py iaN "Título" --formato <parente>` e adapte, ou
  crie a pasta à mão copiando do kit do parente.
- **Teste curto** (15-25 s, 3-6 planos) antes do vídeo inteiro: valida estilo, voz e montagem com pouco gasto.
- Siga as regras de sempre: perguntar o motor e mostrar o limite; fichas aprovadas antes das cenas; conferir o fim de cada
  plano animado; relatar o gasto real.
- Máximo de 2 rodadas de correção no teste. Depois disso, ajuste a receita, não o vídeo.

## 4. Registrar o formato (só depois que a pessoa aprovar o teste ou o vídeo)
1. **Receita:** `docs/PROCESSO-VIDEO-<NOME>.md` no padrão das outras: por que funciona, estrutura (planos, tempos, quem
   fala), pipeline passo a passo com os comandos reais, custo real do teste, armadilhas encontradas.
2. **Skill:** `.claude/skills/video-<nome>/SKILL.md` curta (frontmatter `name` + `description` com as frases que a pessoa
   usaria), apontando para a receita. Copie a estrutura de `.claude/skills/video-realista/SKILL.md`.
3. **Galeria:** acrescente o formato em `galeria/formatos.json` com `"meu": true` (mesmos campos dos outros: id, nome,
   skill, receita, video, frase, como_e, bom_para, voce_faz, precisa, custo, custo_exemplo, tempo, exemplo) e rode
   `python galeria/gerar_galeria.py --previa <id> <projeto>/render/final.mp4 --abrir`.
4. **`/novo-video`:** acrescente uma linha na tabela do §2 da skill `novo-video`.
5. Conte para a pessoa: o comando novo (`/video-<nome>`) e onde ver o card.
