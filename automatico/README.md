# Módulo "vídeo automático"

Pipeline de shorts que copiam a **estrutura** de um short que já performou num canal de referência, com um personagem
(pessoa real ou de jogo) e a marca ativa. Montagem em HTML + GSAP, renderizada com o HyperFrames (via `npx`, precisa do
Node.js). A skill que conduz tudo é a `/video-automatico`.

| O quê | Onde |
|---|---|
| Guia completo do processo (análise, roteiro, voz, template, render) | `guia/RECRIAR-SHORT.md` + `guia/*.md` |
| Caso aprovado que serve de base para todo projeto novo | `caso-modelo/` (ferramentas, template, `LEIA-ME.md`, `ROTEIRO.md`) |
| Conferir o ambiente deste módulo | `python automatico/verificar_ambiente.py` |
| Projetos novos | `automatico/<pessoa>-<tema>/` (cópia do `caso-modelo/`; fora do git) |

Origem: este módulo veio de um projeto em que a marca **era dona** do canal de referência e adaptava os próprios shorts 1:1.
Para outra marca, a regra é copiar a estrutura e reescrever o conteúdo (ver o §0 da skill).

As vozes, a chave e os efeitos vêm da raiz do kit: `elevenlabs/` (`eleven.py`, `config.json`), `.env` e `sfx-biblioteca/`.
A pronúncia e o site da marca vêm de `marcas/<marca>/marca.json`.

Na primeira execução, o pipeline baixa sozinho o modelo do Whisper (~1,5 GB), o modelo de recorte de fundo do `rembg` e o
HyperFrames (via `npx`).
