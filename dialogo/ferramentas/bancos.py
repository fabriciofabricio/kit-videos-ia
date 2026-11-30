"""Bancos de mídia do formato Conspira (~1,4 GB: poses do elenco, ganchos virais, fundos de parkour, áudios e vídeo do
exemplo-v1). Não cabem no git: vão como anexo de uma "release" do GitHub do kit (ou num zip pelo Drive).

Quem recebe o kit:
  python dialogo/ferramentas/bancos.py baixar              # baixa a release do repositório (precisa do gh logado) e extrai
  python dialogo/ferramentas/bancos.py extrair <zip>       # já baixou o zip pelo navegador/Drive: só extrai

Quem mantém o kit (depois de mudar os bancos):
  python dialogo/ferramentas/bancos.py empacotar           # gera bancos-conspira.zip na raiz com tudo que o git ignora em dialogo/
  python dialogo/ferramentas/bancos.py publicar            # empacota e sobe como release "bancos-conspira" (substitui o anexo)
"""
import shutil, subprocess, sys, zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ZIP = RAIZ / "bancos-conspira.zip"
TAG = "bancos-conspira"
FORA = ("node_modules", "__pycache__", "/render/public/", "dialogo/_candidatos/")


def git(*a):
    return subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True, text=True).stdout


def arquivos():
    lista = git("ls-files", "--others", "--ignored", "--exclude-standard", "dialogo").splitlines()
    # só os bancos que vêm com o kit (projetos da pessoa em dialogo/<projeto>/ ficam de fora)
    base = ("dialogo/elenco/", "dialogo/ganchos/", "dialogo/fundos/", "dialogo/exemplo-v1/")
    return [f for f in lista if f.startswith(base) and not any(x in f for x in FORA)]


def empacotar():
    fs = arquivos()
    if not fs:
        sys.exit("nenhum arquivo de banco encontrado em dialogo/")
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_STORED) as z:   # vídeo e PNG já são comprimidos
        for f in fs:
            z.write(RAIZ / f, f)
    print(f"{ZIP.name}: {len(fs)} arquivos, {ZIP.stat().st_size / 1e9:.2f} GB")


def extrair(zp):
    zp = Path(zp)
    with zipfile.ZipFile(zp) as z:
        nomes = [n for n in z.namelist() if n.startswith("dialogo/") and ".." not in n]
        for n in nomes:
            z.extract(n, RAIZ)
    print(f"extraídos {len(nomes)} arquivos em dialogo/. Confira com: python doutor.py")


def repo():
    url = git("remote", "get-url", "origin").strip()
    if not url:
        sys.exit("este kit não tem repositório remoto (origin). Peça o bancos-conspira.zip e rode: bancos.py extrair <zip>")
    return url.removesuffix(".git").split("github.com")[-1].lstrip("/:")


def baixar():
    r = repo()
    if not shutil.which("gh"):
        sys.exit(f"instale o GitHub CLI (winget install GitHub.cli) e rode 'gh auth login', ou baixe pelo navegador:\n"
                 f"  https://github.com/{r}/releases/tag/{TAG}\n  e depois: python dialogo/ferramentas/bancos.py extrair <zip>")
    print(f"baixando {ZIP.name} da release {TAG} de {r} (~1,4 GB)...")
    p = subprocess.run(["gh", "release", "download", TAG, "-R", r, "-p", ZIP.name, "-D", str(RAIZ), "--clobber"])
    if p.returncode:
        sys.exit(f"não consegui baixar (gh logado? tem acesso ao repositório?). Pelo navegador: https://github.com/{r}/releases/tag/{TAG}")
    extrair(ZIP)
    ZIP.unlink()


def publicar():
    empacotar()
    r = repo()
    existe = subprocess.run(["gh", "release", "view", TAG, "-R", r], capture_output=True).returncode == 0
    if not existe:
        subprocess.run(["gh", "release", "create", TAG, "-R", r, "--title", "Bancos de mídia do formato Conspira",
                        "--notes", "Poses do elenco, ganchos virais, fundos de parkour e o exemplo-v1. "
                                   "Instale com: python dialogo/ferramentas/bancos.py baixar"], check=True)
    subprocess.run(["gh", "release", "upload", TAG, str(ZIP), "-R", r, "--clobber"], check=True)
    ZIP.unlink()
    print("release publicada:", f"https://github.com/{r}/releases/tag/{TAG}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "empacotar":
        empacotar()
    elif cmd == "extrair" and len(sys.argv) > 2:
        extrair(sys.argv[2])
    elif cmd == "baixar":
        baixar()
    elif cmd == "publicar":
        publicar()
    else:
        print(__doc__)
