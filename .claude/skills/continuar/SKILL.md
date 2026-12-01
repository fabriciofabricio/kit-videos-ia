---
name: continuar
description: Retoma um vídeo do ponto em que parou (depois de /clear, de o limite acabar ou num outro dia) ou diz o que fazer agora. Use em "/continuar", "continua", "retoma o ia3", "onde paramos?", "e agora?", "o que eu faço?", "me ajuda".
---

# Continuar (ou: o que fazer agora)

1. Sem pasta dita: `python proximo.py`. Um vídeo em andamento → siga com ele (avise em 1 linha). Vários → pergunte qual
   (AskUserQuestion, o mais recente primeiro). Nenhum → diga o "Próximo passo" que o script mostrou e pare.
2. Com a pasta: `python kit/estado.py ver <pasta>`. Ele mostra o modo do vídeo, a última etapa feita, as decisões e **as
   linhas da receita da etapa seguinte**. Leia **só** esse trecho (Read com offset/limit) e a skill do formato, se ainda não
   estiver nesta conversa. Não releia a conversa antiga nem as receitas inteiras.
3. **Modelo da etapa:** se o `ver` mostrar "Modelo desta etapa: X" e esta sessão estiver em outro modelo, diga em 1 linha
   "esta etapa rende melhor no X: digite `/model x` e depois `continua`" e espere. Não comece a etapa no modelo errado.
4. Siga as regras do modo do vídeo (`python kit/modo.py --projeto <pasta>` imprime as regras completas, se precisar).
   No modo guiado, comece com "Etapa N de M: <nome>" e o que vai acontecer, e espere o ok.
5. No fim de cada etapa: `python kit/estado.py feita <pasta> <N> "<resumo de 1 linha>"`; decisões novas:
   `python kit/estado.py nota <pasta> "<texto>"`. Com economia ligada (e fora do automático), sugira `/clear` + `/continuar` e diga o modelo da próxima etapa (o `feita` mostra).
   No automático, quando a próxima etapa pedir outro modelo, pare só para isso: "troque para o X (`/model x`) e diga continua".
6. Pasta sem `ESTADO.md` (vídeo antigo): crie com `python kit/estado.py criar <pasta> --formato <formato>`, marque como feitas
   as etapas cujos arquivos já existem (olhe só os nomes das pastas: `imagens/`, `audio/`, `saida/`, `render/`) e siga.
