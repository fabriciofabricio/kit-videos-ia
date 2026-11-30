"""Galeria de formatos: gera galeria/index.html a partir de galeria/formatos.json (abre no navegador, sem servidor).

Uso (da raiz do kit):
  python galeria/gerar_galeria.py                 # regrava index.html
  python galeria/gerar_galeria.py --abrir         # regrava e abre no navegador
  python galeria/gerar_galeria.py --previa <id> <video.mp4>   # cria galeria/videos/<id>.mp4 + .jpg (540p, leve)

Formato novo: acrescente um item em formatos.json (com "meu": true), faça a prévia do vídeo de exemplo e rode de novo.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

G = Path(__file__).resolve().parent
V = G / "videos"


def previa(id_, src):
    V.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", "scale=540:-2,fps=30", "-c:v", "libx264",
                    "-preset", "veryfast", "-crf", "31", "-maxrate", "800k", "-bufsize", "1600k", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "64k", "-ac", "2", "-movflags", "+faststart", str(V / f"{id_}.mp4")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2.5", "-i", str(src), "-frames:v", "1", "-vf", "scale=360:-2",
                    "-q:v", "5", str(V / f"{id_}.jpg")], check=True)
    print("prévia:", V / f"{id_}.mp4")


def duracao(video):
    p = V / f"{video}.mp4"
    if not video or not p.exists():
        return ""
    try:
        s = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                 capture_output=True, text=True).stdout.strip())
    except (ValueError, FileNotFoundError):
        return ""
    s = round(s)
    return f"{s // 60}:{s % 60:02d}"


def gerar():
    d = json.loads((G / "formatos.json").read_text(encoding="utf-8"))
    for f in d["formatos"] + d["lote"]["estilos"]:
        f["dur"] = duracao(f.get("video"))
        f["tem_video"] = bool(f.get("video")) and (V / f"{f['video']}.mp4").exists()
    dados = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    html = MODELO.replace("__DADOS__", dados)
    (G / "index.html").write_text(html, encoding="utf-8")
    sem = [f["id"] for f in d["formatos"] + d["lote"]["estilos"] if not f["tem_video"]]
    print("galeria:", G / "index.html", f"({len(d['formatos'])} formatos + {len(d['lote']['estilos'])} estilos do lote)")
    if sem:
        print("sem vídeo de exemplo:", ", ".join(sem))


MODELO = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Galeria de formatos — kit de vídeos com IA</title>
<style>
:root{--bg:#0e0f13;--card:#181a21;--card2:#1f222b;--txt:#eceef3;--sub:#9aa0ad;--linha:#2a2e39;--acento:#ffcf3f;--verde:#5fd38d;--azul:#7fb2ff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.5 "Segoe UI",system-ui,sans-serif}
header{max-width:1240px;margin:0 auto;padding:40px 24px 8px}
h1{font-size:30px;margin:0 0 6px;letter-spacing:-.01em}
header p{color:var(--sub);margin:0;max-width:760px}
.passos{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0 0}
.passos span{background:var(--card);border:1px solid var(--linha);border-radius:999px;padding:6px 12px;font-size:13px;color:var(--sub)}
.passos b{color:var(--acento);margin-right:4px}
main{max-width:1240px;margin:0 auto;padding:8px 24px 60px}
h2{font-size:19px;margin:34px 0 4px}
.h2sub{color:var(--sub);margin:0 0 14px;font-size:14px}
.filtros{display:flex;gap:8px;flex-wrap:wrap;margin:22px 0 4px}
.filtros button{background:var(--card);color:var(--txt);border:1px solid var(--linha);border-radius:999px;padding:7px 14px;font:inherit;font-size:13px;cursor:pointer}
.filtros button.on{background:var(--acento);color:#111;border-color:var(--acento);font-weight:600}
.grade{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:18px}
.grade.peq{grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--linha);border-radius:14px;overflow:hidden;cursor:pointer;transition:transform .15s,border-color .15s;display:flex;flex-direction:column}
.card:hover{transform:translateY(-3px);border-color:#3b4150}
.capa{position:relative;aspect-ratio:9/16;background:#000 center/cover no-repeat}
.capa video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity .2s}
.card:hover .capa video.pronto{opacity:1}
.play{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:54px;height:54px;border-radius:50%;background:rgba(0,0,0,.55);display:grid;place-items:center;backdrop-filter:blur(4px)}
.play:after{content:"";border-left:17px solid #fff;border-top:11px solid transparent;border-bottom:11px solid transparent;margin-left:5px}
.card:hover .play{opacity:0}
.dur{position:absolute;right:8px;bottom:8px;background:rgba(0,0,0,.7);border-radius:6px;padding:1px 7px;font-size:12px}
.info{padding:12px 14px 14px;display:flex;flex-direction:column;gap:6px;flex:1}
.info h3{margin:0;font-size:16px}
.peq .info h3{font-size:14px}
.info p{margin:0;color:var(--sub);font-size:13px}
.tags{display:flex;gap:6px;flex-wrap:wrap;margin-top:auto;padding-top:6px}
.tag{font-size:11.5px;border-radius:6px;padding:2px 7px;background:var(--card2);color:var(--sub)}
.tag.baixo{color:var(--verde)}.tag.médio{color:var(--acento)}.tag.alto{color:#ff8a7a}
.zero{border:2px dashed #3b4150;background:transparent;justify-content:center;align-items:center;text-align:center;padding:26px;min-height:300px}
.zero .mais{font-size:44px;color:var(--acento);line-height:1}
.zero h3{margin:10px 0 6px}
.zero p{color:var(--sub);font-size:13px;margin:0}
.semvideo{position:absolute;inset:0;display:grid;place-items:center;color:var(--sub);font-size:13px;padding:20px;text-align:center}
/* janela */
.fundo{position:fixed;inset:0;background:rgba(5,6,9,.82);display:none;align-items:center;justify-content:center;padding:24px;z-index:10}
.fundo.on{display:flex}
.janela{background:var(--card);border:1px solid var(--linha);border-radius:16px;display:grid;grid-template-columns:auto 1fr;max-width:1000px;width:100%;max-height:92vh;overflow:hidden}
.janela video{height:min(86vh,760px);aspect-ratio:9/16;background:#000;display:block}
.det{padding:24px 26px;overflow:auto}
.det h3{margin:0 0 4px;font-size:22px}
.det .frase{color:var(--sub);margin:0 0 16px}
.det h4{margin:16px 0 6px;font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--sub)}
.det ul{margin:0;padding-left:18px}
.det .linha{display:grid;grid-template-columns:120px 1fr;gap:4px 12px;font-size:14px}
.det .linha b{color:var(--sub);font-weight:500}
.aviso{margin-top:16px;border-left:3px solid #ff8a7a;background:#2a1d1d;padding:10px 12px;border-radius:6px;font-size:13px}
.acoes{display:flex;gap:10px;flex-wrap:wrap;margin-top:20px}
.btn{background:var(--acento);color:#111;border:0;border-radius:10px;padding:11px 18px;font:inherit;font-weight:700;cursor:pointer}
.btn2{background:transparent;color:var(--txt);border:1px solid var(--linha);border-radius:10px;padding:11px 16px;font:inherit;cursor:pointer;text-decoration:none}
.fechar{position:absolute;top:18px;right:22px;background:none;border:0;color:#fff;font-size:30px;cursor:pointer}
.cmd{font-family:Consolas,monospace;background:var(--card2);border-radius:6px;padding:1px 6px;color:var(--acento)}
.toast{position:fixed;left:50%;bottom:28px;transform:translateX(-50%) translateY(20px);background:var(--verde);color:#08200f;font-weight:600;padding:11px 18px;border-radius:10px;opacity:0;transition:.25s;z-index:20}
.toast.on{opacity:1;transform:translateX(-50%)}
footer{max-width:1240px;margin:0 auto;padding:0 24px 40px;color:var(--sub);font-size:13px}
@media (max-width:760px){.janela{grid-template-columns:1fr}.janela video{height:auto;width:100%;max-height:55vh}}
</style>
</head>
<body>
<header>
  <h1>Escolha o formato do seu vídeo</h1>
  <p>Todos os exemplos abaixo foram feitos com este kit, num projeto real (a marca que aparece neles é a do projeto de origem; no seu vídeo entra a sua). Passe o mouse para ver, clique para assistir com som e ler como funciona.</p>
  <div class="passos"><span><b>1</b>assista aos exemplos</span><span><b>2</b>clique em "Quero este formato"</span><span><b>3</b>cole no Claude Code (Ctrl+V) e envie</span></div>
</header>
<main>
  <div class="filtros" id="filtros"></div>
  <h2>Formatos prontos</h2>
  <p class="h2sub">Cada um tem uma receita testada e uma skill que guia o Claude do roteiro ao vídeo final.</p>
  <div class="grade" id="formatos"></div>
  <h2 id="loteTit"></h2>
  <p class="h2sub" id="loteSub"></p>
  <div class="grade peq" id="lote"></div>
</main>
<footer>Para atualizar esta página depois de criar um formato novo: <span class="cmd">python galeria/gerar_galeria.py</span></footer>

<div class="fundo" id="fundo"><button class="fechar" id="fechar" aria-label="Fechar">×</button><div class="janela" id="janela"></div></div>
<div class="toast" id="toast"></div>
<script id="dados" type="application/json">__DADOS__</script>
<script>
const D = JSON.parse(document.getElementById('dados').textContent);
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const FILTROS = [['todos','Todos'],['anúncio pago','Para anúncio pago'],['orgânico','Para orgânico'],['baixo','Mais baratos'],['meus','Criados por mim']];
let filtro = 'todos';

function capa(f){
  if(!f.tem_video) return `<div class="capa"><div class="semvideo">ainda sem vídeo de exemplo</div></div>`;
  return `<div class="capa" style="background-image:url('videos/${f.video}.jpg')">
    <video muted loop playsinline preload="none" data-src="videos/${f.video}.mp4"></video>
    <div class="play"></div>${f.dur?`<span class="dur">${f.dur}</span>`:''}</div>`;
}
function cardFormato(f){
  return `<div class="card" data-id="${f.id}">${capa(f)}<div class="info">
    <h3>${esc(f.nome)}</h3><p>${esc(f.frase)}</p>
    <div class="tags"><span class="tag ${esc(f.custo)}">custo ${esc(f.custo)}</span><span class="tag">${esc(f.tempo)}</span>${f.meu?'<span class="tag">meu formato</span>':''}</div>
  </div></div>`;
}
function cardEstilo(e){
  return `<div class="card" data-estilo="${e.id}">${capa(e)}<div class="info"><h3>${esc(e.nome)}</h3><p>${esc(e.frase)}</p>
    <div class="tags"><span class="tag">${esc(e.motor)}</span></div></div></div>`;
}
const cardZero = `<div class="card zero" id="zero"><div class="mais">+</div><h3>Criar um formato do zero</h3>
  <p>Tem uma ideia ou um vídeo de referência que não se parece com nenhum destes? O Claude estuda a referência com você, monta a receita, testa num vídeo curto e o formato novo entra nesta galeria.</p>
  <div class="tags" style="justify-content:center"><span class="tag">/novo-formato</span></div></div>`;

function passa(f){
  if(filtro==='todos') return true;
  if(filtro==='meus') return !!f.meu;
  if(filtro==='baixo') return f.custo==='baixo';
  return (f.bom_para||[]).includes(filtro);
}
function desenhar(){
  $('#filtros').innerHTML = FILTROS.filter(([k])=>k!=='meus'||D.formatos.some(f=>f.meu))
    .map(([k,t])=>`<button class="${k===filtro?'on':''}" data-f="${k}">${t}</button>`).join('');
  $('#formatos').innerHTML = D.formatos.filter(passa).map(cardFormato).join('') + cardZero;
  const L = D.lote;
  $('#loteTit').textContent = L.nome; $('#loteSub').innerHTML = esc(L.frase)+' Comando: <span class="cmd">'+esc(L.skill)+'</span>';
  $('#lote').innerHTML = L.estilos.map(cardEstilo).join('');
  ligar();
}
function ligar(){
  document.querySelectorAll('.filtros button').forEach(b=>b.onclick=()=>{filtro=b.dataset.f;desenhar();});
  document.querySelectorAll('.card').forEach(c=>{
    const v = c.querySelector('video');
    if(v){
      c.onmouseenter=()=>{ if(!v.src){v.src=v.dataset.src; v.oncanplay=()=>v.classList.add('pronto');} v.currentTime=0; v.play().catch(()=>{}); };
      c.onmouseleave=()=>v.pause();
    }
    c.onclick=()=>{
      if(c.id==='zero') return abrirZero();
      if(c.dataset.id) return abrir(D.formatos.find(f=>f.id===c.dataset.id));
      const e = D.lote.estilos.find(x=>x.id===c.dataset.estilo);
      abrir({nome:e.nome, frase:e.frase, video:e.video, tem_video:e.tem_video, skill:D.lote.skill, receita:D.lote.receita,
             como_e:`Um dos 10 estilos do lote de criativos. Motor de vídeo neste exemplo: ${e.motor}. No lote, você escolhe quais estilos quer e o Claude faz todos em sequência.`,
             custo_exemplo:D.lote.custo_exemplo});
    };
  });
}
function lista(t,a){ return a&&a.length?`<h4>${t}</h4><ul>${a.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:''; }
function abrir(f){
  const vid = f.tem_video ? `<video src="videos/${f.video}.mp4" poster="videos/${f.video}.jpg" controls autoplay playsinline></video>` : '';
  $('#janela').style.gridTemplateColumns = f.tem_video ? '' : '1fr';
  $('#janela').innerHTML = vid + `<div class="det">
    <h3>${esc(f.nome)}</h3><p class="frase">${esc(f.frase)}</p>
    <h4>Como é</h4><p style="margin:0">${esc(f.como_e)}</p>
    ${lista('O que você faz',f.voce_faz)}${lista('Contas e programas',f.precisa)}
    <h4>Números do exemplo</h4><div class="linha">
      ${f.exemplo?`<b>Exemplo</b><span>${esc(f.exemplo)}${f.dur?' · '+f.dur:''}</span>`:''}
      ${f.custo?`<b>Custo</b><span>${esc(f.custo)}</span>`:''}
      ${f.custo_exemplo?`<b>Gasto</b><span>${esc(f.custo_exemplo)}</span>`:''}
      ${f.tempo?`<b>Tempo</b><span>${esc(f.tempo)}</span>`:''}
    </div>
    ${f.aviso?`<div class="aviso">${esc(f.aviso)}</div>`:''}
    <div class="acoes"><button class="btn" data-copiar="${esc(f.skill)}">Quero este formato</button>
      <a class="btn2" href="../${esc(f.receita)}" target="_blank">Ver a receita completa</a></div>
    <p class="frase" style="margin-top:12px;font-size:13px">O botão copia <span class="cmd">${esc(f.skill)}</span>. Cole no Claude Code e envie.</p>
  </div>`;
  mostrar();
}
function abrirZero(){
  $('#janela').style.gridTemplateColumns='1fr';
  $('#janela').innerHTML = `<div class="det" style="max-width:640px">
    <h3>Criar um formato do zero</h3>
    <p class="frase">Para quando você tem uma ideia ou um vídeo de referência que nenhum formato pronto cobre.</p>
    <h4>Como funciona</h4><ul>
      <li>Você manda a referência (link ou arquivo) ou descreve a ideia.</li>
      <li>O Claude estuda o vídeo com você: ritmo, cortes, quem fala, estilo visual, onde entra a marca.</li>
      <li>Ele monta a receita reaproveitando as peças do kit (imagens, vozes, lip-sync, animação, montagem) e mostra o custo estimado.</li>
      <li>Faz um vídeo curto de teste, ajusta com você e registra o que deu certo.</li>
      <li>O formato novo ganha receita própria, entra nesta galeria com o seu vídeo de exemplo e pode ser repetido quando quiser.</li>
    </ul>
    <div class="acoes"><button class="btn" data-copiar="/novo-formato">Quero criar um formato</button></div>
    <p class="frase" style="margin-top:12px;font-size:13px">O botão copia <span class="cmd">/novo-formato</span>. Cole no Claude Code e envie.</p></div>`;
  mostrar();
}
function mostrar(){
  $('#fundo').classList.add('on');
  document.querySelectorAll('[data-copiar]').forEach(b=>b.onclick=()=>copiar(b.dataset.copiar));
}
function fechar(){ $('#fundo').classList.remove('on'); $('#janela').innerHTML=''; }
$('#fechar').onclick=fechar;
$('#fundo').onclick=e=>{ if(e.target.id==='fundo') fechar(); };
document.addEventListener('keydown',e=>{ if(e.key==='Escape') fechar(); });
function copiar(t){
  const ok=()=>{ const el=$('#toast'); el.textContent=`Copiado: ${t} — cole no Claude Code e envie`; el.classList.add('on'); setTimeout(()=>el.classList.remove('on'),2600); };
  if(navigator.clipboard && window.isSecureContext!==false) navigator.clipboard.writeText(t).then(ok,()=>reserva(t,ok)); else reserva(t,ok);
}
function reserva(t,ok){ const a=document.createElement('textarea'); a.value=t; document.body.appendChild(a); a.select(); try{document.execCommand('copy');}catch(e){} a.remove(); ok(); }
desenhar();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--abrir", action="store_true")
    ap.add_argument("--previa", nargs=2, metavar=("ID", "VIDEO"))
    a = ap.parse_args()
    if a.previa:
        previa(a.previa[0], Path(a.previa[1]))
    gerar()
    if a.abrir:
        if sys.platform == "win32":
            os.startfile(G / "index.html")
        else:
            subprocess.run(["xdg-open", str(G / "index.html")])
