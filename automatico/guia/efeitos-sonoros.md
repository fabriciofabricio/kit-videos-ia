# Efeitos sonoros

Vale só quando o usuário escolheu **Com efeitos sonoros** na Parada 1. Com **Sem efeitos sonoros**, o `sfx` fica só com os efeitos que o original já tem (parte 1, passo 5 de `producao.md`), ou vazio se ele não tiver nenhum.

O objetivo é **retenção**: cada efeito marca uma virada do vídeo (corte, revelação, número, conclusão) para prender o olho de quem assiste. Efeito em excesso cansa, abafa a voz e deixa o vídeo com cara de amador. Na dúvida, tire.

## Quais efeitos usar
Use os sons que estão em alta em TikTok, Shorts e Reels de conteúdo educativo e de análise, cada um no seu papel:

| Efeito | Arquivo | Quando usar |
|---|---|---|
| Whoosh / swoosh curto | `whoosh` | troca de cena com movimento (empurrão, giro, deslize) |
| Pop / bolha | `pop` | texto, número, seta ou cartão aparecendo na tela |
| Clique de mouse | `clique` | destaque desenhado (círculo, marcação) ou botão do CTA |
| Digitação de teclado | `digitacao` | texto digitado letra por letra (só durante a digitação) |
| Riser curto (subida) | `riser` | os 0,5 a 1,5 s antes de uma revelação (resultado do estudo, antes/depois) |
| Impacto grave / boom | `impacto` | a revelação em si, no frame em que ela aparece (no máximo 1 ou 2 por vídeo) |
| Ding / sino | `ding` | dado positivo, conclusão favorável, "acerto" |
| Obturador de câmera | `obturador` | foto da pessoa entrando ou trocando |
| Glitch digital curto | `glitch` | texto embaralhado, efeito de scanner/análise facial |
| Swipe de celular | `swipe` | troca entre duas fotos (com/sem, antes/depois) |
| Tique-taque | `tique` | contagem ou suspense, se o original já usa |

Não use sons de meme de zoeira (vine boom de deboche, buzina, risada, "fail") em cima do rosto de uma pessoa real. Vai contra o tom elogioso ou neutro do vídeo.

## Quantos e onde
- **Densidade:** em média 1 efeito a cada 2 a 4 s. Um short de 30 a 45 s fica com uns 8 a 14 efeitos. Nunca dois efeitos fortes (riser, impacto, whoosh) a menos de 1 s um do outro.
- **Gancho (0 a 2 s):** um efeito forte logo no primeiro segundo (whoosh ou impacto na primeira imagem) para segurar o scroll.
- **Miolo:** só nas viradas de cena e nos elementos que entram na tela. Frase sem mudança visual fica sem efeito.
- **Revelação:** riser terminando exatamente no frame da revelação + impacto nesse frame. Se houver pausa de suspense (`audio.pausa`), o riser ocupa a pausa.
- **CTA:** um pop ou clique no botão "Análise facial completa" e mais nada até o fim.
- **Variedade:** não repita o mesmo arquivo mais de 3 vezes seguidas. Se precisar de muitos pops, alterne `pop` e `pop_b`.

## Sincronia
Os efeitos batem com a imagem, quadro a quadro. Use os tempos de `CFG.T` (as cenas), não os tempos das palavras.
- O tempo no `sfx` é onde o arquivo **começa**. Se o pico do som não está no começo do arquivo, desconte. Ex.: um whoosh com pico a 0,15 s entra em `T.cena - 0.15`, para o pico cair no corte.
- Pop, clique, obturador e ding entram no mesmo frame em que o elemento aparece (o primeiro frame visível da animação).
- Riser: `T.revelacao - duração do riser`.
- Digitação: começa com a primeira letra e o arquivo é cortado para durar o mesmo que a animação.
- Nada em cima de palavra importante da voz (nome da pessoa, número, conclusão). Se coincidir, use um efeito mais leve ou mova para a pausa mais próxima.

## Volume
O `volume` do `sfx` é o pico do efeito na mixagem (a voz tem pico perto de 1,0 depois da normalização).
- Pop, clique, obturador, ding, tique: 0,10 a 0,18.
- Whoosh, swipe, glitch: 0,15 a 0,22.
- Riser: 0,12 a 0,18. Impacto: 0,25 a 0,35, só fora da fala.
- Digitação: 0,06 a 0,10.

A voz precisa continuar clara do começo ao fim. Ouça (ou meça o pico em janelas de 0,05 s) os trechos com efeito sobre a fala; se o efeito competir com a voz, baixe.

## De onde vêm os arquivos
Há uma biblioteca compartilhada em `sfx-biblioteca/` na raiz do workspace. Cada arquivo é um `.wav` 16-bit, mono, 44,1 kHz, sem silêncio no começo, com o nome da tabela acima.

1. Rode `python elevenlabs/eleven.py efeitos <projeto> <nomes do plano>` (veja `elevenlabs.md`). Ele reusa o que já está na biblioteca, gera no **ElevenLabs Sound Effects** só o que falta, guarda na biblioteca para os próximos vídeos e copia para `comum/audio/sfx/` do projeto.
2. Os prompts padrão de cada nome da tabela estão em `elevenlabs/config.json` (`efeitos`). Para um som fora da tabela, ou para trocar o prompt só neste projeto, escreva no `<projeto>/EFEITOS.txt` uma linha `nome | duração em s | prompt em inglês`.
3. Confira cada efeito novo antes de usar: duração, pico no lugar certo (para descontar no tempo do `sfx`) e se o som é o que o prompt pediu. Se ficou ruim, ajuste o prompt e rode com `--refazer` só aquele nome.
4. Sem API (falta chave ou crédito), gere os que faltam em Python (numpy): whoosh = ruído filtrado com varredura de frequência e envelope em sino; pop = seno curto com queda rápida de tom; clique = transiente de 5 a 10 ms; riser = ruído + seno subindo de tom; impacto = seno de 50 a 60 Hz caindo de tom, com ataque rápido; ding = dois senos harmônicos com decaimento longo. Ouça o resultado (ou olhe a forma de onda) antes de usar.

## Registro
- No `ROTEIRO.md`, a coluna "efeito sonoro" da tabela pt-BR diz qual efeito entra em cada cena e por quê.
- No `comum/config.js`, cada linha do `sfx` leva um comentário com a cena e o tempo de `T` que ela acompanha, como os outros tempos.
- Narração nova muda os tempos: refaça o `sfx` junto com o `T`.
