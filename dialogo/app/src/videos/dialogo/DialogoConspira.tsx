// Vídeo-diálogo no molde "Conspira": ganchos em tela cheia -> chicote -> parkour; personagem com contorno brilhante,
// boca mexendo nas palavras, legenda de 1-3 palavras acima da cabeça, cartelas no topo. Props geradas por
// dialogo/ferramentas/montar.py (render/props.json); arquivos em render/public (publicDir do bundle).
import React from "react";
import {
  AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
// @remotion/media decodifica no navegador (WebCodecs): o OffthreadVideo falhava com "No frame found at position"
// na 1ª vez que várias abas pediam o mesmo clipe ao mesmo tempo.
import { Video as Clip } from "@remotion/media";

type Palavra = { t: string; ini: number; fim: number };
type Fala = { papel: string; pose: string; ini: number; fim: number; palavras: Palavra[] };
type Cartela = { tipo: "video" | "logo" | "comente"; src?: string; ini: number; fim: number };
export type DialogoProps = {
  fps: number; total: number; transicao: number | null;
  fundos: { src: string; ini: number; fim: number }[]; parkour: string;
  falas: Fala[]; cartelas: Cartela[];
  papeis: Record<string, { cor: string; nome: string; escala: number }>;
  sfx: { src: string; t: number; vol: number }[];
  imgs: string[]; cta: string;
  marca?: { nome: string; site: string; comente?: string };
};

const W = 1080, H = 1920;
const BASE_ALT = 760;          // altura do personagem (escala 1)
const CHAO = H - 70;           // pé do personagem
const WHIP = 10;               // quadros da transição chicote

const falaAtual = (falas: Fala[], t: number) => {
  let k = 0;
  for (let i = 0; i < falas.length; i++) if (falas[i].ini <= t + 1e-6) k = i;
  return k;
};

// ---------- fundo: ganchos e parkour ----------
const Fundo: React.FC<{ p: DialogoProps }> = ({ p }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const tf = p.transicao === null ? -1 : Math.round(p.transicao * fps);
  const prog = tf < 0 ? 1 : interpolate(f, [tf - WHIP / 2, tf + WHIP / 2], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const borrao = tf < 0 ? 0 : 40 * Math.sin(Math.PI * prog);
  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      {prog < 1 && (
        <AbsoluteFill style={{ transform: `translateX(${-prog * W}px)`, filter: `blur(${borrao}px)` }}>
          {p.fundos.map((g, i) => {
            const de = Math.round(g.ini * fps);
            const dur = Math.max(1, Math.round(g.fim * fps) - de + WHIP);
            return (
              <Sequence key={i} from={de} durationInFrames={dur}>
                <Clip src={staticFile(g.src)} muted objectFit="cover" style={{ width: W, height: H }} />
              </Sequence>
            );
          })}
        </AbsoluteFill>
      )}
      {prog > 0 && (
        <Sequence from={Math.max(0, tf - WHIP)}>
          <AbsoluteFill style={{ transform: `translateX(${(1 - prog) * W}px)`, filter: `blur(${borrao}px)` }}>
            <Clip src={staticFile(p.parkour)} muted objectFit="cover" style={{ width: W, height: H }} />
          </AbsoluteFill>
        </Sequence>
      )}
    </AbsoluteFill>
  );
};

// ---------- personagem ----------
const contorno = (c: string) =>
  [`drop-shadow(5px 0 0 ${c})`, `drop-shadow(-5px 0 0 ${c})`, `drop-shadow(0 5px 0 ${c})`, `drop-shadow(0 -5px 0 ${c})`,
   `drop-shadow(0 0 14px ${c})`, `drop-shadow(0 0 30px ${c})`].join(" ");

const Personagem: React.FC<{ p: DialogoProps }> = ({ p }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const k = falaAtual(p.falas, t);
  const fala = p.falas[k];
  const papel = p.papeis[fala.papel];
  const f0 = Math.round(fala.ini * fps);
  const trocou = k === 0 || p.falas[k - 1].papel !== fala.papel;
  const mudouPose = !trocou && p.falas[k - 1].pose !== fala.pose;
  // boca: abre e fecha (3 quadros cada) enquanto uma palavra está sendo dita
  let aberta = false;
  for (const w of fala.palavras) {
    if (t >= w.ini && t < w.fim - 0.03) {
      aberta = Math.floor((f - Math.round(w.ini * fps)) / 3) % 2 === 0;
      break;
    }
  }
  const nome = (b: string) => `elenco/${fala.papel}/${fala.pose}-${b}.png`;
  const src = aberta && p.imgs.includes(nome("aberta")) ? nome("aberta") : nome("fechada");
  const alt = BASE_ALT * (papel.escala || 1);
  const ent = trocou ? interpolate(f - f0, [0, 7], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
  const pop = mudouPose ? interpolate(f - f0, [0, 5], [1.05, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
  const rot = 2 * Math.sin(t * Math.PI * 2 * 0.55);
  const esc = (1 + 0.02 * Math.sin(t * Math.PI * 2 * 0.43 + 1)) * pop;
  return (
    <AbsoluteFill>
      <div style={{
        position: "absolute", left: 0, width: W, top: CHAO - alt, height: alt, display: "flex", justifyContent: "center",
        transformOrigin: "50% 100%",
        transform: `translateY(${(1 - ent) * -260}px) rotate(${rot}deg) scale(${esc})`,
        filter: `blur(${(1 - ent) * 16}px)`, opacity: 0.25 + 0.75 * ent,
      }}>
        <Img src={staticFile(src)} style={{ height: alt, width: "auto", filter: contorno(papel.cor) }} />
      </div>
    </AbsoluteFill>
  );
};

// ---------- legenda ----------
type Bloco = { palavras: Palavra[]; ini: number; fim: number };
const blocos = (falas: Fala[]): Bloco[] => {
  const out: Bloco[] = [];
  for (const fa of falas) {
    let cur: Palavra[] = [];
    const fecha = () => { if (cur.length) out.push({ palavras: cur, ini: cur[0].ini, fim: 0 }); cur = []; };
    for (const w of fa.palavras) {
      cur.push(w);
      const letras = cur.reduce((s, x) => s + x.t.length + 1, 0);
      if (cur.length >= 3 || /[.,!?:;]$/.test(w.t) || letras > 15) fecha();
    }
    fecha();
    out[out.length - 1].fim = fa.fim + 0.12;
  }
  for (let i = 0; i < out.length; i++) if (!out[i].fim) out[i].fim = out[i + 1].ini;
  return out;
};

const Legenda: React.FC<{ p: DialogoProps; bl: Bloco[] }> = ({ p, bl }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const b = bl.find((x) => t >= x.ini && t < x.fim);
  if (!b) return null;
  const fala = p.falas[falaAtual(p.falas, t)];
  const alt = BASE_ALT * (p.papeis[fala.papel].escala || 1);
  const pop = interpolate(f - Math.round(b.ini * fps), [0, 3], [0.82, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const fundoTopo = CHAO - alt - 30;
  return (
    <div style={{
      position: "absolute", left: 40, width: W - 80, top: fundoTopo - 190, height: 190, display: "flex", alignItems: "flex-end",
      justifyContent: "center", textAlign: "center", transform: `scale(${pop})`, transformOrigin: "50% 100%",
    }}>
      <div style={{ fontFamily: "'Arial Black', 'Segoe UI Black', Arial, sans-serif", fontWeight: 900, fontStyle: "italic",
        fontSize: 88, lineHeight: 1.02, letterSpacing: -1, maxWidth: W - 80, minWidth: 0 }}>
        {b.palavras.map((w, i) => {
          const ativa = t >= w.ini && (i === b.palavras.length - 1 || t < b.palavras[i + 1].ini);
          return (
            <span key={i} style={{
              color: ativa ? "#FFE600" : "white", WebkitTextStroke: "14px black", paintOrder: "stroke fill",
              textShadow: "0 6px 0 rgba(0,0,0,0.85)", marginRight: i < b.palavras.length - 1 ? 22 : 0,
            }}>{w.t}</span>
          );
        })}
      </div>
    </div>
  );
};

// ---------- cartelas ----------
const CART_W = 640, CART_H = 720, CART_TOP = 110;
const CartelaBox: React.FC<{ c: Cartela; children: React.ReactNode; fundo?: string }> = ({ c, children, fundo }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const dur = Math.round((c.fim - c.ini) * fps);
  const ent = interpolate(f, [0, 4, 7], [0.55, 1.06, 1], { extrapolateRight: "clamp" });
  const sai = interpolate(f, [dur - 4, dur], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{
      position: "absolute", left: (W - CART_W) / 2, top: CART_TOP, width: CART_W, height: CART_H, borderRadius: 34,
      overflow: "hidden", border: "8px solid white", boxShadow: "0 18px 50px rgba(0,0,0,0.55)", background: fundo || "black",
      transform: `scale(${ent * (0.9 + 0.1 * sai)})`, opacity: sai,
    }}>{children}</div>
  );
};

const Cartelas: React.FC<{ p: DialogoProps }> = ({ p }) => {
  const { fps } = useVideoConfig();
  return (
    <>
      {p.cartelas.map((c, i) => (
        <Sequence key={i} from={Math.round(c.ini * fps)} durationInFrames={Math.max(1, Math.round((c.fim - c.ini) * fps))}>
          {c.tipo === "video" && c.src && (
            <CartelaBox c={c}><Clip src={staticFile(c.src)} muted objectFit="cover" style={{ width: CART_W, height: CART_H }} /></CartelaBox>
          )}
          {c.tipo === "logo" && (
            <CartelaBox c={c} fundo="white">
              <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", gap: 26, fontFamily: "'Arial Black', Arial, sans-serif" }}>
                <Img src={staticFile("logo.png")} style={{ width: 330, height: "auto" }} />
                <div style={{ fontSize: 92, fontWeight: 900, color: "#111", letterSpacing: 3 }}>{(p.marca?.nome ?? "").toUpperCase()}</div>
                <div style={{ fontSize: 40, fontWeight: 700, color: "#444", fontFamily: "Arial, sans-serif" }}>{p.marca?.site ?? ""}</div>
              </AbsoluteFill>
            </CartelaBox>
          )}
          {c.tipo === "comente" && (
            <CartelaBox c={c} fundo="white">
              <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", gap: 18, fontFamily: "'Arial Black', Arial, sans-serif" }}>
                <Img src={staticFile("logo.png")} style={{ width: 250, height: "auto" }} />
                <div style={{ fontSize: 78, fontWeight: 900, color: "#111", letterSpacing: 2 }}>COMENTE</div>
                <div style={{ fontSize: 96, fontWeight: 900, fontStyle: "italic", color: "#FFE600", WebkitTextStroke: "12px #111",
                  paintOrder: "stroke fill" }}>{(p.marca?.nome ?? "").toUpperCase()}</div>
                <div style={{ fontSize: 36, fontWeight: 700, color: "#333", fontFamily: "Arial, sans-serif" }}>{p.marca?.comente ?? "e receba uma oferta exclusiva"}</div>
              </AbsoluteFill>
            </CartelaBox>
          )}
        </Sequence>
      ))}
    </>
  );
};

// ---------- composição ----------
export const DialogoConspira: React.FC<DialogoProps> = (p) => {
  const { fps } = useVideoConfig();
  const bl = React.useMemo(() => blocos(p.falas), [p.falas]);
  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      <Fundo p={p} />
      <Cartelas p={p} />
      <Personagem p={p} />
      <Legenda p={p} bl={bl} />
      <Audio src={staticFile("voz.wav")} />
      {p.sfx.map((s, i) => (
        <Sequence key={i} from={Math.max(0, Math.round(s.t * fps))}>
          <Audio src={staticFile(s.src)} volume={s.vol} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
