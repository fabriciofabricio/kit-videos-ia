# Kit de vídeos com IA — instruções para o Claude

Este repositório faz anúncios e shorts verticais com IA para **qualquer marca**: imagens pelo ChatGPT/Gemini (conta, no
navegador), vozes/trilha/efeitos pelo ElevenLabs (API), animação open source no Google Colab (Wan 2.2, LTX-2.5,
InfiniteTalk) ou pelo Google Flow, e montagem em FFmpeg. Responda em **português do Brasil**, em linguagem simples:
quem usa pode não ser programador.

## Em toda sessão
1. Se não existir `.env` ou o `doutor.py` acusar ❌, ofereça a skill **`/configurar`** antes de qualquer outra coisa.
2. Se não houver marca ativa (`MARCA=` no `.env`), ofereça **`/nova-marca`**.
3. Pedido de vídeo → skill **`/novo-video`** (abre a galeria `galeria/index.html` com os exemplos, escolhe o formato e chama a skill dele). Formato que não existe → **`/novo-formato`** (no fim, o formato entra em `galeria/formatos.json`).
4. Antes do primeiro prompt de qualquer vídeo: leia `docs/ACERTAR-DE-PRIMEIRA.md` e `docs/REGRAS-DE-TRABALHO.md`.

## Mapa
| Pasta | O que é |
|---|---|
| `kit/config.py` | lê `.env` e a marca ativa; **todo script novo** pega marca, chave e pronúncia daqui |
| `marcas/<slug>/marca.json` | tudo que é da marca: nome, site, logos, cores, pronúncia, cartela e **`produtos`** (briefing de cada produto lido da landing page: promessa, dor, provas, oferta, objeções, o que pode e não pode ser dito); `PRODUTOS.md` = o mesmo em texto para a pessoa |
| `referencias/ler_pagina.py` | lê uma landing page no Chrome sem janela: texto, preços, provas, FAQ, cores, fontes e prints |
| `gemini/`, `chatgpt/`, `flow/` | geração pela conta, no navegador (guias `LEIA-ME.md` em cada pasta) |
| `elevenlabs/` | vozes, amostras, efeitos (`eleven.py`); `sfx-biblioteca/` = efeitos prontos |
| `modelos/video-ia/` | kits de cada formato; `novo_projeto.py` cria a pasta do vídeo na raiz (`iaN/`) |
| `dialogo/` | vozes por fala com tempos (`ferramentas/vozes.py`), packs de elenco, e o formato **Conspira**: `ganchos/`, `fundos/`, `app/` (Remotion), `exemplo-v1/`; bancos de mídia ficam fora do git (release `bancos-conspira`: `dialogo/ferramentas/bancos.py`) |
| `lote/` | vários criativos de uma vez (`lib.py` + `definir.py` por projeto, Colab multi-projeto) |
| `automatico/` | vídeo automático a partir de um short que já performou (pipeline HTML + GSAP + HyperFrames) |
| `referencias/` | coleta de métricas/roteiros de um canal, busca de moldes e fotos |
| `docs/` | receitas de cada formato (`PROCESSO-*.md`), checklists e regras |

Os projetos ficam **na raiz** (`ia1/`, `cr01/`...): os scripts de cada projeto acham a raiz por `Path(__file__).parents[2]`.

## Regras que não mudam
- **Segredos:** nunca leia, mostre ou peça no chat o `.env`, `contas.json`, cookies ou perfis do Chrome. Conta nova =
  `conta login NOME` (janela do Chrome; a pessoa entra sozinha). Nunca feche à força um Chrome de perfil.
- **Gasto:** antes de cada rodada de geração, pergunte o motor e mostre o limite (`docs/ACERTAR-DE-PRIMEIRA.md` §0).
  Créditos pagos (Flow, Suno download, API de vídeo do ElevenLabs, Colab além do combinado) só com o ok da pessoa, e
  relate o gasto real depois (saldo antes/depois).
- **Fichas antes das cenas**, com o ok da pessoa. **Triagem:** pergunte se ela quer avaliar sozinha antes de você abrir imagens.
- **Marca:** nada fixo no código. Nome, site, logos, cartela e pronúncia vêm do `marca.json` (via `kit/config.py`).
  Promessas: só as de `promessas_permitidas` da marca e do produto (página lida há ≤ 14 dias; senão releia com
  `ler_pagina.py`). O roteiro parte do bloco do produto (`kit.config.produto()`).
- **Telas do app/site** dentro dos vídeos: nunca peça à IA de imagem (ela embaralha texto). Tela verde #00FF00 na imagem
  e conteúdo por código (`tela_app.py`, `tela.py`). O `tela_app.py` do kit é o **exemplo** de um app de análise facial:
  reescreva para o produto da marca a partir de prints reais (`marcas/<slug>/prints/`).
- **Comandos longos** (lotes de imagem, Colab, render): rode em segundo plano e acompanhe. Use Git Bash para os `.sh`
  (`export MSYS_NO_PATHCONV=1` antes de comandos do Colab).
- **Aprendeu algo novo** (defeito, correção, preferência da pessoa)? Registre na receita do formato ou em
  `docs/ACERTAR-DE-PRIMEIRA.md`, e preferências da marca em `marca.json > notas`.
- Pessoa real em anúncio pago precisa de autorização; personagem de terceiros = fan art sem logos; não disfarce prompt para
  driblar filtro.

## Exemplos históricos nas receitas
As receitas citam os vídeos reais que as validaram (ia1…ia6, cr01…cr10, marca Faciality, "Alma da Roça" etc.). Esses projetos
**não vêm no kit**; os nomes mostram de onde veio cada regra. Os JSONs de modelo em `modelos/video-ia/` trazem o conteúdo
desses exemplos: troque pelo roteiro novo. Onde a receita diz "o usuário", leia "quem pede o vídeo".
