# Trocar imagens do vídeo pelas do usuário

Todo projeto tem uma pasta `trocas/`. O usuário coloca ali uma foto com o nome de uma imagem do vídeo, e ela entra no lugar da original, já enquadrada. Serve para qualquer imagem: a pessoa principal, um rosto do estudo, um exemplo do original.

## Arquivos
```
trocas/
  trocas.json    uma entrada por imagem trocável (descrição, tipo, fundo)
  LEIA-ME.txt    instruções para o usuário (copie do caso de referência)
  MAPA.jpg       todas as imagens trocáveis com o nome de cada uma (gerado)
  <nome>.jpg     fotos do usuário (não vão para o git)
variantes/<v>/trocas/        trocas só desta variante (vencem as do projeto)
variantes/<v>/media_trocas/  resultado (gerado; apagado e refeito a cada vez)
```
Ferramentas: `ferramentas/trocar.py <v>` prepara as fotos e `ferramentas/mapa_trocas.py <v>` desenha o mapa. O `fazer.py` roda os dois sozinho quando uma foto entra, sai ou muda, e o `montar.py` põe o `media_trocas/` por cima de todas as mídias.

## Ao montar um projeto novo
1. Toda imagem que aparece no vídeo vira um `.png` próprio em `comum/media/` (ou `variantes/<v>/media/` para a pessoa da variante), com nome curto e claro: `exemplo_antes`, `rosto_estudo1`, `pessoa_com`. O template só usa essas imagens pelo nome. Nada de imagem embutida no HTML ou recortada por CSS de um frame inteiro.
2. Escreva o `trocas/trocas.json` com uma entrada por imagem, na ordem em que aparecem no vídeo:
   ```json
   "rosto_estudo1": {"descricao": "Estudo: rosto 1 da fileira", "tipo": "rosto", "fundo": "manter"}
   ```
   - `tipo`: `rosto` (o rosto da foto nova vai para o lugar e o tamanho do rosto da original) ou `inteiro` (preenche o quadro, cortando as sobras; para objetos, gráficos, cenários).
   - `fundo`: `transparente` (recorta com rembg; para pessoa recortada sobre cartão) ou `manter`. Se faltar, segue a imagem original.
   - Opcionais: `zoom` (1.1 = rosto 10% maior), `rosto` ([x, y, largura, altura] em fração da foto nova, quando a detecção errar).
   - Diga na `descricao` se há linhas ou pontos desenhados por cima (medidas): com rosto trocado, esses pontos podem precisar de ajuste no config.
3. Copie o `LEIA-ME.txt` do caso de referência e rode `python ferramentas/mapa_trocas.py <v>`.

## Quando o usuário coloca fotos
1. Liste `trocas/` (e `variantes/<v>/trocas/`). Se uma foto veio com nome que não é de imagem do vídeo, mas ele disse onde ela entra, renomeie para o nome certo. Se não disse, pergunte qual quadro do MAPA ela substitui.
2. Rode `python ferramentas/fazer.py <v> fotos <tempos das cenas com as imagens trocadas>` e olhe os stills.
3. Confira cada troca: rosto no mesmo tamanho e altura do original, sem corte no queixo ou no cabelo, sem borda esticada, fundo recortado limpo. Os avisos do `trocar.py` dizem quando não achou o rosto ou quando teve de aumentar o zoom.
4. Ajuste o `trocas.json` (`zoom`, `rosto`, `tipo`, `fundo`) e repita até ficar certo. Se a foto não serve (rosto de lado, coberto, resolução muito baixa), diga o porquê e peça outra.
5. Para desfazer uma troca, basta tirar a foto da pasta.

A pessoa principal com um par que precisa ficar alinhado (com e sem barba, antes e depois) continua no caminho de `fotos-<pessoa>/` + `fotos.json` + `enquadrar.py`, que alinha as duas fotos entre si. As trocas servem para imagens soltas.
