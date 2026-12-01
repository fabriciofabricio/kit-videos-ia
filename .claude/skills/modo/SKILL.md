---
name: modo
description: Escolhe como o Claude trabalha (guiado, pede ou automático) e se economiza limite (plano Pro). Use em "/modo", "modo automático", "faz tudo sozinho", "me guia", "quero gastar menos", "meu limite acaba rápido", "plano Pro".
---

# Modo de trabalho

1. `python kit/modo.py --curto` → mostre o modo atual em 1 linha.
2. Se a pessoa já disse o que quer ("automático", "economizar", "me guia"), aplique direto (passo 4). Senão, **uma** chamada
   do AskUserQuestion com duas perguntas:
   - **Como devo trabalhar?** Guiado (explico cada etapa e espero o ok; bom na 1ª vez) · Pede (trabalho sozinho e paro só nas
     decisões: motor, fichas, folhas, gastos, entrega) · Automático (uma rodada de perguntas, inclusive o teto de gasto, e
     entrego o vídeo pronto).
   - **Qual o seu plano do Claude?** Pro (economia ligada, Recomendado se o limite acaba) · Max 5x · Max 20x.
3. Se houver vídeo em andamento (`python kit/estado.py lista`), pergunte junto: vale para o padrão ou só para aquele vídeo?
4. Aplique:
   - padrão: `python kit/modo.py <guiado|pede|automatico> --plano <pro|max5|max20>` (ou `--economia sim|nao`);
   - só um vídeo: `python kit/estado.py modo <pasta> <modo> [--economia sim|nao]`.
5. Explique em até 4 linhas o que muda. Com economia ligada, dê as 3 ajudas da pessoa: trocar o modelo quando eu avisar (Sonnet na maioria das etapas, Opus no
   roteiro e, no automático, quando eu julgo as imagens); `/clear` quando eu
   sugerir no fim de cada etapa; `/continuar` para retomar. Detalhes para ela ler: `docs/MODOS.md`.
