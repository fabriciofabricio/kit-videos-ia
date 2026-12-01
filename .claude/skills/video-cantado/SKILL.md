---
name: video-cantado
description: História CANTADA: o personagem canta a própria história (Suno), uma cena 3D por linha da letra, legenda TikTok. Use no formato cantado, "clipe", "música contando a história", "jingle com história".
---

# História cantada (Suno)

> **Modo e estado:** `python kit/estado.py ver <pasta>` mostra o modo do vídeo, a etapa e as linhas da receita dela.
> Economia ligada: leia só esse trecho (a lista abaixo já é o resumo da receita); desligada: a receita inteira antes.
> Fim de etapa: `python kit/estado.py feita <pasta> <N> "<resumo>"`. Guiado: explique cada etapa e espere o ok;
> pede: pare só nas decisões; automático: siga até o fim dentro do teto de gasto.

**Receita completa:** `docs/PROCESSO-VIDEO-CANTADO.md`. Exemplo que validou: história de 3min29s aprovada
"perfeita" depois de 4 rodadas, e todas as notas viraram regra em `docs/ACERTAR-DE-PRIMEIRA.md`.

## Antes de começar
- Música: conector do Suno no claude.ai (ferramentas `mcp__..._suno_...`: `account-usage`, `audio-create`, `audio-wait`...).
  Carregue com ToolSearch. Sem o conector: a pessoa gera no suno.com, baixa o mp3 e cola a letra. Siga do alinhamento.
- **Downloads do Suno gastam crédito: peça ok** e mostre o saldo (`account-usage`).
- `python modelos/video-ia/novo_projeto.py iaN "Nome" --formato cantado`.

## Fluxo resumido
1. Referência (se houver): estrutura e duração (encurtar é normal: 8 min → ~3min30).
2. Adaptar a história ao produto (pessoa aprova): cada seção da letra = um ato. A marca aparece ~3 vezes (mecanismo,
   pós-refrão, final). Site escrito de forma cantável.
3. Suno: modelo mais recente, voz e estilo definidos (sofrência → piseiro na virada funcionou). Gere 2 versões, mande os links
   `suno.com/song/<id>`, a pessoa escolhe. Grave os tempos de palavra em `audio/palavras_suno.txt` (formato na receita).
4. Uma cena por linha da letra; corte a introdução instrumental (comece já no canto, em número inteiro de quadros).
5. Fichas (parar, ok) → cenas (3D Pixar) → Colab com o modelo certo por cena.
6. Telas do app: copie o frontend real da marca (prints em `marcas/<slug>/prints/`), rostos inteiros nas fotos das telas,
   entrada animada. `tela.py` + `tela_app.py` (reescreva o `tela_app.py` para o produto).
7. Montagem com legenda TikTok (amarela e maior na palavra cantada) a partir dos tempos do Suno; áudio normalizado antes.
