# Qoves BR: "Monark com ou sem barba?"

Base: short da Qoves "Why Growing A Beard Doesn't Necessarily Make You More Attractive"
https://www.youtube.com/shorts/W5rgy66LMj8 (2,8 mi views, 40 s), cópia em `referencia/`.

## Como o vídeo foi escolhido
Processo completo (para repetir com outra pessoa): skill `qoves-recriar-short` (`.claude/skills/qoves-recriar-short/`).
1. Traços do Monark: barba cheia (marca registrada), rosto mais cheio, cabelo cacheado, cenário de podcast. Tema da busca: barba.
2. Foram listados os 559 shorts de @QOVESStudio com views (`yt-dlp --flat-playlist`).
3. Pelo título, ficaram 12 candidatos:

| ID | Título | Duração | Views |
|---|---|---|---|
| W5rgy66LMj8 | Why Growing A Beard Doesn't Necessarily Make You More Attractive | 40 s | 2,8 mi |
| VQOCRbJ5yKs | This is How You NEED to Pick Your Hairstyle | 120 s | 7,3 mi |
| Z633_ZWnd0A | Matt Rife's Glow Up Explained | 60 s | 1,3 mi |
| mwawOJ9BY2Y | This Is The Most Attractive Beard Length | 22 s | 640 mil |
| acsfiREYQ-8 | Lens Distortion VISUALIZED | 58 s | 578 mil |
| pttPHhCBAqE | Mark Zuckerberg's Glow Up Isn't About The Beard | 60 s | 499 mil |
| 6DX5aiGxFDw | This is The Best Beard Style for Attractiveness Right Now | 57 s | 295 mil |
| jBF1uIotr5k | Sexiest Beard Styles Ranked by Women | 26 s | 251 mil |
| DLolGXCGN4w | Beards Aren't Cool Anymore | 59 s | 209 mil |
| aMbDChTmoSA | EVERY facial hair style has a FUNCTION | 11 s | 209 mil |
| 5p82vv7imvE | Beard Mistakes Men Make | 30 s | 138 mil |
| KqPbsrBdsds | Does Jacob Elordi Look Worse With a Beard? | 88 s | 121 mil |

4. Dez deles foram baixados em 480p e transcritos com o Whisper (as legendas do YouTube não baixaram). Seis ganharam folha de 12 frames: W5rgy66LMj8, 5p82vv7imvE, KqPbsrBdsds, jBF1uIotr5k, mwawOJ9BY2Y e pttPHhCBAqE.
5. Critérios: a pessoa só aparece no gancho e no fechamento; o tema é o traço dela; o tom é elogioso; muitas views; curto; fotos possíveis.
6. Descarte registrado na época: "Beard Mistakes Men Make" usa o exemplo (Jonah Hill) como barba que "pesa" o rosto, o que seria ofensivo com o Monark. Os demais não tiveram o descarte justificado por escrito. Reconstituído depois: os de "frequência" (6DX5aiGxFDw, DLolGXCGN4w) não têm um exemplo de rosto para trocar, e os de glow up (Zuckerberg, Matt Rife, Elordi) dependem do rosto da pessoa do início ao fim.

## Por que este short
- O exemplo (um homem com e sem barba) só aparece no gancho e no fechamento. O miolo (citação do Dixon 2017, as 4 fotos do estudo, o gráfico "Attractiveness ratings") é reaproveitado como está, só com os textos traduzidos.
- A barba é a marca registrada do Monark, então "com ou sem barba?" vira curiosidade na hora.
- A conclusão do estudo é a favor da barba (ela ajuda quem tem a mandíbula menos marcada). No caso do Monark a resposta vira "com barba", um tom elogioso e não uma zoeira com o rosto dele.

## Roteiro pt-BR (sincronizado com o original)

| Tempo | Locução | Tela |
|---|---|---|
| 0,0–3,0 | Você prefere o Monark com ou sem barba? | Título "Com ou Sem". Foto do Monark com barba em cima, foto real dele sem barba embaixo |
| 3,0–5,4 | Provavelmente com barba. E isso tem explicação científica. | Fica só a foto com barba |
| 5,4–11,6 | Dixon e colegas estudaram se o tamanho da mandíbula muda o efeito da barba na atratividade. | Citação do paper + 4 fotos do estudo (original) |
| 11,6–15,8 | Eles fotografaram 37 homens: primeiro barbeados, depois com barba cheia. | 3 rostos barbeados → 3 com barba (original) |
| 15,8–24,1 | Mediram o quanto os traços eram masculinos e o tamanho da mandíbula, e pediram pra outras pessoas darem nota de atratividade. | Close masculino (original), legenda "masculino" |
| 24,1–28,0 | Resultado: pra quem tem a mandíbula menor, a barba aumenta muito a atratividade. | Gráfico, setas "Barba cheia / Barbeado" (traduzir rótulos) |
| 28,0–33,5 | Já com uma mandíbula forte e bem desenhada, a barba quase não faz diferença. | Gráfico, círculo no lado "Grande" |
| 33,5–40,0 | Por isso dizem que barba é a maquiagem do homem. E o contrário também vale: mandíbula forte, raspa e mostra. | Citação "A barba é a maquiagem do homem" + Monark com barba / sem barba lado a lado |
| 40,0–43,0 | (CTA) Quer saber se a barba te favorece? Análise facial completa no link da bio. | Card Qoves + URL |

Rótulos do gráfico: Attractiveness ratings → Notas de atratividade · Jaw size → Tamanho da mandíbula · Large/Small → Grande/Pequena · Full Beard → Barba cheia · Clean Shaven → Barbeado.

## Fotos (reais, sem IA): pasta `fotos-monark/` (não incluída no repositório)
| Cena | Arquivo | Fonte |
|---|---|---|
| Gancho e fechamento: COM barba | `recortes/01_com-barba-cheia_frontal.png` | thumb Barbacast https://youtu.be/s30U5LaOXeE |
| Gancho e fechamento: SEM barba | `recortes/02_sem-barba_frontal.png` | thumb Barbacast (Texas) https://youtu.be/DRhrMLVlXi0 |
| "pra quem tem mandíbula menor…" | `recortes/06_sem-barba_mandibula_flow2021.png` | corte "monark sem barba" (Flow, jan/2021) https://youtu.be/y6vKh1hGRFo |
| Cena extra (ele mesmo mostra o queixo) | `recortes/07_…apontando-queixo.png`, `08_…maos-no-queixo.png` | mesmo corte; o clipe inteiro está em `originais/` |
| Linha do tempo da barba | `03_barba-curta_era-flow`, `04_…wikimedia`, `05_barba-cheia_sorrindo_2026` | s30U5LaOXeE; Wikimedia (CC BY 3.0, autor Kim Kataguiri); Inteligência Ltda https://youtu.be/3QDzxlFHGR0 |

Recortes saem de thumbs 1280×720, então o rosto tem uns 330 a 460 px. Para tela cheia em 1080, passar um upscale e recortar o fundo (estilo Qoves: fundo azul-acinzentado liso).

Locução: a voz ElevenLabs "Lucas – Deep & Profound Narrator" já usada no projeto.

## Plano B (sem locução, mais simples)
- `plano-b_comprimento-barba` (640 mil views, 22 s): um rosto em 4 estados (barba por fazer cheia, barba cheia, barba por fazer leve, barbeado), com o ranking de 8.520 mulheres.
- `plano-b_estilos-barba` (251 mil views, 26 s): um rosto passando por 8 estilos de barba/bigode, "Comente seu favorito".
Ambos só precisam de variações de barba do Monark feitas por IA, mais texto e música.
