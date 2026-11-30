# Achar fotos públicas da pessoa

Use quando o usuário pedir para você procurar. Comece pelo que o short exige. Ex.: no "com ou sem barba", era o mesmo rosto de frente com barba e sem barba.

## Onde procurar (do que mais funcionou para o que menos funcionou)
1. **YouTube.** É a fonte mais rica: anos de vídeos, podcasts e cortes.
   - Busque cortes pelo estado procurado: `python -m yt_dlp --flat-playlist --print "%(id)s|%(title)s" "ytsearch15:<pessoa> sem barba"`. Repita com variações (nome real, nome do canal, ano, programa).
   - Cortes curtos baixam inteiros. Episódios longos costumam dar 403: nesse caso use a thumb em alta (`https://i.ytimg.com/vi/<id>/maxresdefault.jpg`).
   - Tire frames dos cortes (`ffmpeg -i corte.mp4 -vf fps=4 f_%03d.png`), monte um painel e escolha os melhores.
2. **Wikimedia Commons.** Anote licença e autor (ex. CC BY 3.0).
3. **Busca de imagens por texto.** Quase não trouxe nada no caso do Monark. Use só como complemento.

## O que serve
De frente, expressão neutra, cabelo, queixo e ombros à mostra, sem microfone ou mão na frente, com boa resolução. O rosto de uma thumb 1280x720 tem só de 330 a 460 px: dá para usar, mas precisa de recorte de fundo (`rembg`) e, se ficar mole, de um upscale.
Num par (antes e depois, com e sem), as duas fotos precisam ter pose e enquadramento parecidos. O `enquadrar.py` alinha fotos de tamanhos diferentes (veja "Nova variante com outra pessoa" no `LEIA-ME.md` do caso de referência).

## Nunca
- Gerar ou editar o rosto da pessoa por IA sem o usuário pedir.
- Usar uma foto que zombe da aparência da pessoa.

## Registrar
- Salve os originais em `fotos-<pessoa>/originais/`, com a fonte no nome (ex. `thumb_<canal>_<id>.jpg`).
- No `ROTEIRO.md`, faça a tabela "Cena | Arquivo | Fonte (link, licença)".
- Lembre o usuário de que anúncio pago precisa de autorização de imagem.
