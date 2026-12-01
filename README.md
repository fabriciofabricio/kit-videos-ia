# Kit de vídeos com IA para marcas

Anúncios e shorts verticais (1080×1920) feitos com IA, para **qualquer marca**, nos formatos que já foram testados e
aprovados em vídeos reais. Quem conduz é o **Claude Code**: ele escreve o roteiro, gera as imagens pelas suas contas do
ChatGPT/Gemini, as vozes no ElevenLabs, prepara e roda a animação no Google Colab (ou no Google Flow) e monta o vídeo.

**Primeira vez? Leia [COMECE-AQUI.md](COMECE-AQUI.md)** e, no Claude Code, digite `/configurar`.
Perdido? Digite `/continuar` (ou rode `python proximo.py`): ele diz o próximo passo.

**Três modos de trabalho** (`/modo`): **guiado** (explica cada etapa e espera o seu ok), **pede** (trabalha sozinho e para
só nas decisões) e **automático** (vai até o vídeo pronto). E a **economia de limite** para quem usa o plano **Pro** do
Claude: menos leitura, nada de o Claude abrir imagens, uma etapa por conversa. Veja [docs/MODOS.md](docs/MODOS.md).

## Skills (digite no Claude Code)
| Comando | O que faz |
|---|---|
| `/modo` | escolhe como o Claude trabalha (guiado, pede, automático) e liga a economia de limite (plano Pro) |
| `/continuar` | retoma um vídeo de onde parou (depois de `/clear` ou de o limite acabar) ou diz o que fazer agora |
| `/configurar` | instala tudo e conecta as contas (ElevenLabs, Gemini, ChatGPT, Colab, Flow, Hugging Face) |
| `/nova-marca` | lê a landing page de cada produto e salva o briefing (promessa, provas, oferta, o que pode ser dito), logo, cores, pronúncia e cartela |
| `/novo-video` | começa um vídeo: abre a galeria com os exemplos, escolhe o formato e chama a skill dele |
| `/novo-formato` | cria um formato novo do zero (referência ou ideia → receita + teste + card na galeria) |
| `/video-narracao` | narrador + mascote 3D + apresentador com lip-sync |
| `/video-recriacao` | refaz um vídeo de referência só com imagem e música, trocando personagem, cenário e marca |
| `/video-cantado` | o personagem canta a própria história (Suno) |
| `/video-ps2` | diálogo de personagens em cutscene de PS2, com lip-sync |
| `/video-realista` | diálogo de pessoas fotorrealistas com lip-sync open source (LTX-2.5) |
| `/video-conspira` | 3 personagens de desenho (pack próprio ou South Park) + ganchos virais + parkour, render no Remotion |
| `/lote-criativos` | vários criativos de estilos diferentes de uma vez |
| `/video-automatico` | personagem ou ideia → copia a estrutura de um short que já performou |

## Como o kit é organizado
```
kit-videos-ia/
  COMECE-AQUI.md        guia do zero (para pessoas)
  galeria/              galeria de formatos com os vídeos de exemplo (index.html; formatos.json + gerar_galeria.py)
  CLAUDE.md             instruções para o Claude
  doutor.py             confere a instalação: python doutor.py [--rede] [--contas] [--instalar]
  .env.example          modelo das chaves (o .env de verdade nunca vai para o git)
  kit/config.py         lê o .env e a marca ativa (todos os scripts usam)
  marcas/_modelo/       modelo de marca (marca.json); cada marca vira marcas/<slug>/
  .claude/skills/       as skills acima
  docs/                 receitas de cada formato, checklist "acertar de primeira", regras de trabalho, segurança
  gemini/ chatgpt/ flow/  geração pela conta, no navegador (perfis próprios do Chrome)
  elevenlabs/           vozes, amostras e efeitos (eleven.py)   ·   sfx-biblioteca/  efeitos prontos
  modelos/video-ia/     kits dos formatos + novo_projeto.py (cria a pasta de cada vídeo na raiz: ia1/, ia2/...)
  dialogo/              vozes por fala (vozes.py), packs de elenco, formato Conspira: ganchos, fundos, app Remotion, exemplo-v1
  lote/                 vários criativos: lib.py, Colab multi-projeto, supervisor, conferência, entrega
  automatico/           pipeline do vídeo automático (HTML + GSAP + HyperFrames) e o caso-modelo
  referencias/          leitor de landing page, coleta de métricas/roteiros de um canal, busca de moldes e de fotos
```

## Documentos
| Documento | Para quê |
|---|---|
| [docs/MODOS.md](docs/MODOS.md) | os modos guiado, pede e automático, a economia de limite e dicas para o plano Pro |
| [docs/ACERTAR-DE-PRIMEIRA.md](docs/ACERTAR-DE-PRIMEIRA.md) | todo defeito que já deu retrabalho e a regra de prompt que o evita (leia antes de qualquer vídeo) |
| [docs/REGRAS-DE-TRABALHO.md](docs/REGRAS-DE-TRABALHO.md) | como trabalhar com quem pede o vídeo: motor, fichas, triagem, gasto, o que já foi reprovado |
| [docs/CONTAS-E-SEGURANCA.md](docs/CONTAS-E-SEGURANCA.md) | onde mora cada segredo, cookies, riscos e licenças |
| [docs/MODELOS-POR-CENA.md](docs/MODELOS-POR-CENA.md) | qual modelo open source anima melhor cada cena (Wan 2.2, Wan HQ, LTX-2.5) |
| [docs/COLAB-CLI.md](docs/COLAB-CLI.md) | Colab pela linha de comando |
| [gpu/LEIA-ME.md](gpu/LEIA-ME.md) | Colab sem GPU? O mesmo lote numa GPU alugada no RunPod (o Colab vem sempre primeiro) |
| `docs/PROCESSO-VIDEO-*.md` | a receita completa de cada formato, com custos medidos e armadilhas |
| [docs/exemplos/LOTE-10-CRIATIVOS.md](docs/exemplos/LOTE-10-CRIATIVOS.md) | diário real de um lote de 10 criativos (plano, gastos, correções) |

## Requisitos
Windows 10/11, Python 3.11+, FFmpeg, Git (Git Bash), Google Chrome, Node.js (só para o automático), Claude Code.
Contas: ElevenLabs (API) + ChatGPT e/ou Gemini + (recomendado) Colab Pro. Detalhes e custos em [COMECE-AQUI.md](COMECE-AQUI.md).

## Avisos
- A geração de imagens/vídeo pela conta (ChatGPT, Gemini, Flow) automatiza sites e **vai contra os termos de uso** desses
  serviços: use contas dedicadas. Ver [docs/CONTAS-E-SEGURANCA.md](docs/CONTAS-E-SEGURANCA.md).
- As receitas citam os vídeos reais que as validaram (ia1…ia6, cr01…cr10). Esses projetos não vêm no kit.
- O `tela_app.py` (tela do app no celular dos vídeos) é o exemplo de um app de análise facial: para outra marca, o Claude
  reescreve a partir de prints reais do produto.
