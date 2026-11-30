# Render do formato Conspira (Remotion)

Uma vez: `npm install` nesta pasta (precisa do Node.js). Depois, para cada vídeo (da raiz do kit, passos 1-3 da receita):

```
cd dialogo/app
node scripts/render-dialogo.mjs ../<projeto>/render ../<projeto>/entrega/bruto.mp4            # vídeo
node scripts/render-dialogo.mjs ../<projeto>/render ../<projeto>/entrega/teste --stills 30,400   # só quadros de teste
```

Arquivos temporários do Remotion vão para `C:\remotion-tmp` (mude com `REMOTION_TMP`); apague depois dos renders.
Chrome: acha sozinho; se estiver em outro lugar, `CHROME_EXE=<caminho>`.
Licença do Remotion: grátis para pessoas e empresas de até 3 pessoas; acima disso, precisa de licença (remotion.dev/license).
Receita completa: `docs/PROCESSO-VIDEO-DIALOGO.md`.
