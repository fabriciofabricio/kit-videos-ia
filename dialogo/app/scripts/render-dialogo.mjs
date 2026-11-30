// Render do vídeo-diálogo.
//   node scripts/render-dialogo.mjs <pasta render do projeto> <saida.mp4> [--stills 30,400,900]
// A pasta render tem props.json e public/ (de dialogo/ferramentas/montar.py). Com --stills, grava só esses quadros (jpg).
import fs from "node:fs";
import path from "node:path";
const REMOTION_TMP = process.env.REMOTION_TMP || "C:/remotion-tmp";
fs.mkdirSync(REMOTION_TMP, { recursive: true });
process.env.TEMP = process.env.TMP = REMOTION_TMP;
const { bundle } = await import("@remotion/bundler");
const { renderMedia, renderStill, selectComposition } = await import("@remotion/renderer");

const [dir, saida, flag, lista] = process.argv.slice(2);
const props = JSON.parse(fs.readFileSync(path.join(dir, "props.json"), "utf8"));
const pub = path.resolve(dir, "public");
props.imgs = [];
for (const papel of fs.readdirSync(path.join(pub, "elenco")))
  for (const f of fs.readdirSync(path.join(pub, "elenco", papel))) props.imgs.push(`elenco/${papel}/${f}`);

const browserExecutable = process.env.CHROME_EXE || ["C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  path.join(process.env.LOCALAPPDATA || "", "Google/Chrome/Application/chrome.exe")].find(p => fs.existsSync(p)) || null;
const serveUrl = await bundle({ entryPoint: path.resolve("src/dialogo.tsx"), publicDir: pub });
const composition = await selectComposition({ serveUrl, id: "DialogoConspira", inputProps: props, browserExecutable });
const t0 = Date.now();
if (flag === "--stills") {
  for (const fr of lista.split(",").map(Number)) {
    await renderStill({ composition, serveUrl, inputProps: props, frame: fr, output: `${saida}_${fr}.jpg`, imageFormat: "jpeg",
      jpegQuality: 85, scale: 0.5, browserExecutable });
    console.log("still", fr);
  }
} else {
  let ultimo = -1;
  await renderMedia({
    composition, serveUrl, inputProps: props, codec: "h264", crf: 20, audioCodec: "aac", outputLocation: saida,
    browserExecutable, concurrency: Number(process.env.CONC || 4), timeoutInMilliseconds: 240000,
    onProgress: ({ progress }) => { const p = Math.floor(progress * 10); if (p !== ultimo) { ultimo = p; console.log(`${p * 10}% ${((Date.now() - t0) / 1000).toFixed(0)}s`); } },
  });
}
console.log("ok", ((Date.now() - t0) / 1000).toFixed(0) + "s");
