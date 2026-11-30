"""Gera UM vídeo (Veo) pelo chat do Gemini com a gemini-webapi e as contas do gemini.py (teste de 2026-11-21).
Uso (na raiz do kit):
  python gemini/video_teste.py CAMINHO_IMAGEM PASTA_SAIDA NOME_CONTA ["prompt de movimento em inglês"]
  python gemini/video_teste.py --cota NOME_CONTA        # mostra o uso da janela de 5 h e da semanal (créditos internos)
Saída: um .mp4 (10 s, 720x1280, 24 fps, com som) + a miniatura .jpg na pasta indicada.
Achados e números: docs/VEO-PELO-GEMINI.md. Ainda não é o modo em lote (seria um "gemini.py video").
"""
import asyncio, importlib.util, json, sys, time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARGS = sys.argv[1:]
spec = importlib.util.spec_from_file_location("g", RAIZ / "gemini" / "gemini.py")
g = importlib.util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(g)

PADRAO = ("the scene comes to life with one simple natural action, the characters keep exactly the same look, "
          "slow camera push-in")


def conta(nome):
    return next(c for c in g.contas_ativas() if c["nome"] == nome)


async def cota(nome):
    cli = await g.abrir(conta(nome))
    try:
        ui = cli.usage_info or {}
        for k in ("current_5h", "weekly"):
            j = ui.get(k) or {}
            print(f"{k}: {j.get('usage_percentage')}% usado, restam {j.get('remaining_credits')} créditos, volta {j.get('reset_at')}")
    finally:
        await cli.close()


async def video(img, saida, nome, movimento):
    prompt = ("Create a short video from this image (animate it, keep the same scene, the same characters and the "
              f"3D animated style): {movimento}. Vertical 9:16.")
    cli = await g.abrir(conta(nome))
    try:
        cli.timeout = 600
        t0 = time.time()
        out = await cli.start_chat().send_message(prompt, files=[str(img)])
        print(f"resposta em {time.time() - t0:.0f}s: {(out.text or '').strip()[:200]!r}")
        if not out.videos:
            print("sem vídeo na resposta (limite diário, filtro de conteúdo ou plano sem vídeo)")
            return
        r = await out.videos[0].save(path=str(saida), filename=Path(img).stem + "_veo")
        print("salvo:", json.dumps(r, ensure_ascii=False))
    finally:
        await cli.close()


if __name__ == "__main__":
    if ARGS[:1] == ["--cota"]:
        asyncio.run(cota(ARGS[1]))
    else:
        img, saida, nome = Path(ARGS[0]), Path(ARGS[1]), ARGS[2]
        asyncio.run(video(img, saida, nome, ARGS[3] if len(ARGS) > 3 else PADRAO))
