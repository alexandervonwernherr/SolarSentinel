import React from "react";
import { AbsoluteFill, Easing, interpolate, random, useCurrentFrame } from "remotion";
import { C, Defs, Dots, Earth, FONT, Header, lerp, ramp, Stars, useSpring } from "./common";
import BZ from "./bz_may2024.json";

// world coordinates (px); the camera moves over them
const SUN = { x: 400, y: 540, r: 230 };
const L1 = { x: 3300, y: 560 };
export const EARTH = { x: 3800, y: 560, r: 60 };
const LANE = { light: 330, protons: 450 };
const BURST = 72; // the loops snap
const ARRIVE = 290; // the cloud reaches L1

export const cmeX = (f: number) =>
  f < 120 ? lerp(640, 700, ramp(f, BURST, 120)) :
  f < ARRIVE ? lerp(700, 3260, ramp(f, 120, ARRIVE)) : 3260 + (f - ARRIVE) * 1.6;

export const camera = (f: number) => {
  const cx = f < ARRIVE ? Math.max(960, cmeX(f) + 250) : lerp(3510, 3550, ramp(f, ARRIVE, 330));
  return { cx, cy: 560, z: 1 + 0.3 * ramp(f, 365, 410) };
};

const Sun: React.FC = () => {
  const f = useCurrentFrame();
  const pulse = 1 + 0.03 * Math.sin(f / 7);
  return (
    <g>
      <circle cx={SUN.x} cy={SUN.y} r={SUN.r * 1.7 * pulse} fill="url(#sunGlow)" />
      <circle cx={SUN.x} cy={SUN.y} r={SUN.r} fill="url(#sunBody)" />
      {Array.from({ length: 9 }, (_, i) => (
        <circle key={i} cx={SUN.x + (random(`sx${i}`) - 0.5) * 260} cy={SUN.y + (random(`sy${i}`) - 0.5) * 260}
          r={10 + random(`sr${i}`) * 22} fill="#e0702a" opacity={0.25 + 0.15 * Math.sin(f / 5 + i * 2)} />
      ))}
    </g>
  );
};

/** Magnetic loops over the right limb: they tighten, then snap at BURST. */
const Loops: React.FC = () => {
  const f = useCurrentFrame();
  const t = ramp(f, 10, BURST - 2, Easing.in(Easing.quad));
  const gone = ramp(f, BURST, BURST + 4);
  return (
    <g opacity={1 - gone} filter="drop-shadow(0 0 8px #f6c453)">
      {[0.7, 1, 1.3].map((k, i) => {
        const spread = ((32 - 20 * t) * k * Math.PI) / 180;
        const h = (70 + 170 * t) * k;
        const p = (a: number) => [SUN.x + SUN.r * Math.cos(a), SUN.y + SUN.r * Math.sin(a)];
        const [x1, y1] = p(-spread), [x2, y2] = p(spread);
        const wob = 6 * t * Math.sin(f * 1.3 + i);
        return <path key={i} d={`M${x1},${y1} C${SUN.x + SUN.r + h},${y1 - h * 0.4 + wob} ${SUN.x + SUN.r + h},${y2 + h * 0.4 - wob} ${x2},${y2}`}
          fill="none" stroke={C.amber} strokeWidth={4 + 2 * t} strokeLinecap="round" />;
      })}
    </g>
  );
};

const Cme: React.FC = () => {
  const f = useCurrentFrame();
  const s = useSpring(BURST, 9);
  if (f < BURST) return null;
  const x = cmeX(f), grow = 0.6 + 0.4 * ramp(f, 120, ARRIVE) - 0.15 * ramp(f, ARRIVE, 340);
  return (
    <g transform={`translate(${x},${L1.y}) scale(${s * grow})`}>
      <ellipse rx={150} ry={190} fill="url(#cme)" filter="url(#blur8)" />
      <ellipse rx={110} ry={150} fill={C.rose} opacity={0.35} stroke={C.red} strokeWidth={4} />
      <path d="M-40,-80 C30,-40 -30,40 40,80" stroke={C.red} strokeWidth={3} fill="none" opacity={0.7} />
    </g>
  );
};

const Lanes: React.FC = () => {
  const f = useCurrentFrame();
  if (f < 125) return null;
  const lightEnd = lerp(560, 4600, ramp(f, 125, 140, Easing.out(Easing.cubic)));
  return (
    <g>
      <line x1={560} y1={LANE.light} x2={lightEnd} y2={LANE.light} stroke={C.amber} strokeWidth={5}
        filter="drop-shadow(0 0 10px #f6c453)" opacity={1 - ramp(f, 280, 300)} />
      {Array.from({ length: 46 }, (_, i) => {
        const x = 620 + Math.max(0, f - 135 - i * 0.8) * (38 + random(`pv${i}`) * 30);
        const y = LANE.protons + (random(`py${i}`) - 0.5) * 60 + 6 * Math.sin(f / 4 + i);
        return f > 135 + i * 0.8 && <circle key={i} cx={x} cy={y} r={5} fill={C.rose} />;
      })}
    </g>
  );
};

/** Signs on the lanes, in world space, so the camera drives past them. */
const Signs: React.FC = () => {
  const f = useCurrentFrame();
  const sign = (at: number, x: number, y: number, color: string, a: string, b: string) => {
    const s = Math.min(1, Math.max(0, (f - at) / 8));
    return (
      <g opacity={s} transform={`translate(${x},${y + (1 - s) * 12})`} fontFamily={FONT}>
        <text fill={color} fontSize={30} fontWeight={700}>{a}</text>
        <text x={a.length * 17 + 16} fill={C.ink2} fontSize={30}>{b}</text>
      </g>
    );
  };
  return (
    <g>
      {sign(128, 700, LANE.light - 22, C.amber, "Light", "8 min")}
      {sign(140, 700, LANE.protons - 50, C.rose, "Particles", "10 min – hours")}
      {f > 150 && f < ARRIVE && sign(150, cmeX(f) - 120, L1.y + 220, C.red, "CME cloud", "1 – 3 days")}
    </g>
  );
};

const Satellite: React.FC = () => {
  const f = useCurrentFrame();
  const pulse = (k: number) => ((f - ARRIVE - k * 16) % 32) / 32;
  return (
    <g transform={`translate(${L1.x},${L1.y})`}>
      {f > ARRIVE && f < ARRIVE + 64 && [0, 1].map((k) => f - ARRIVE - k * 16 > 0 && (
        <circle key={k} r={30 + 110 * pulse(k)} fill="none" stroke={C.north} strokeWidth={4} opacity={1 - pulse(k)} />
      ))}
      <rect x={-24} y={-24} width={48} height={48} fill="#d9d4cf" stroke="#6b6660" strokeWidth={2} />
      <rect x={-104} y={-12} width={72} height={24} fill="#3b6ea8" stroke="#8fb8e8" strokeWidth={2} />
      <rect x={32} y={-12} width={72} height={24} fill="#3b6ea8" stroke="#8fb8e8" strokeWidth={2} />
      <text y={-50} textAnchor="middle" fill={C.ink2} fontFamily={FONT} fontSize={28} fontWeight={700}>L1 · DSCOVR</text>
    </g>
  );
};

/** 60-min bracket from L1 to Earth with a counter rolling up to 60. */
const Warning: React.FC = () => {
  const f = useCurrentFrame();
  const s = useSpring(365, 12);
  if (f < 365) return null;
  const n = Math.round(60 * ramp(f, 372, 420, Easing.out(Easing.cubic)));
  const y = L1.y + 170;
  return (
    <g opacity={s} fontFamily={FONT}>
      <path d={`M${L1.x},${y - 16} V${y} H${EARTH.x} V${y - 16}`} fill="none" stroke={C.accent} strokeWidth={4} />
      <text x={(L1.x + EARTH.x) / 2} y={y + 56} textAnchor="middle" fill={C.ink} fontSize={46} fontWeight={700}>{n} min warning</text>
      <text x={(L1.x + EARTH.x) / 2} y={y + 88} textAnchor="middle" fill={C.muted} fontSize={20}>15 – 90 min, depending on speed</text>
      <text x={(L1.x + EARTH.x) / 2} y={y + 132} textAnchor="middle" fill={C.beige} fontSize={26} fontWeight={700}
        opacity={ramp(f, 410, 420)}>SolarSentinel forecasts Kp here</text>
    </g>
  );
};

/** Real Bz at L1, 10 May 2024, drawn live (screen space). */
const BzPanel: React.FC = () => {
  const f = useCurrentFrame();
  const s = useSpring(292, 14) * (1 - ramp(f, 358, 368, Easing.in(Easing.cubic)));
  if (f < 292 || f > 370) return null;
  const W = 760, H = 180, X0 = 80, Y0 = 790, lo = -40, hi = 20;
  const shown = Math.floor(BZ.length * ramp(f, 298, 350, Easing.inOut(Easing.quad)));
  const px = (i: number) => X0 + (i / (BZ.length - 1)) * W;
  const py = (v: number) => Y0 + ((hi - v) / (hi - lo)) * H;
  return (
    <svg width={1920} height={1080} style={{ position: "absolute", opacity: s }}>
      <rect x={X0 - 20} y={Y0 - 50} width={W + 40} height={H + 80} rx={18} fill={C.card} stroke="rgba(216,199,187,0.22)" />
      <text x={X0} y={Y0 - 16} fill={C.ink2} fontFamily={FONT} fontSize={24}>
        <tspan fontWeight={700}>Bz at L1</tspan>  ·  real data, 10 May 2024 storm
      </text>
      <line x1={X0} x2={X0 + W} y1={py(0)} y2={py(0)} stroke={C.muted} strokeDasharray="4 6" />
      <text x={X0 + W - 4} y={py(0) - 8} textAnchor="end" fill={C.north} fontFamily={FONT} fontSize={20}>north</text>
      <text x={X0 + W - 4} y={py(0) + 26} textAnchor="end" fill={C.red} fontFamily={FONT} fontSize={20}>south</text>
      {BZ.slice(1, shown).map((v, k) => (
        <line key={k} x1={px(k)} y1={py(BZ[k])} x2={px(k + 1)} y2={py(v)} strokeWidth={4} strokeLinecap="round"
          stroke={(v + BZ[k]) / 2 < 0 ? C.red : C.north} />
      ))}
      {shown > 1 && <circle cx={px(shown - 1)} cy={py(BZ[shown - 1])} r={7} fill={C.ink} />}
    </svg>
  );
};

/** Travel clock that speeds up so the cloud can arrive (screen space). */
const Clock: React.FC = () => {
  const f = useCurrentFrame();
  if (f < 125 || f > ARRIVE + 10) return null;
  const m = 2880 * ramp(f, 125, ARRIVE, Easing.in(Easing.cubic));
  const txt = m < 60 ? `${Math.round(m)} min` : m < 2880 ? `${Math.round(m / 60)} h` : "2 days";
  const o = interpolate(f, [125, 132, ARRIVE, ARRIVE + 10], [0, 1, 1, 0]);
  return (
    <div style={{ position: "absolute", right: 80, bottom: 70, textAlign: "right", fontFamily: FONT, opacity: o }}>
      <div style={{ color: C.muted, fontSize: 24, letterSpacing: 4 }}>TRAVEL TIME</div>
      <div style={{ color: C.ink, fontSize: 64, fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>{txt}</div>
    </div>
  );
};

export const Part1: React.FC = () => {
  const f = useCurrentFrame();
  const { cx, cy, z } = camera(f);
  const flash = interpolate(f, [BURST, BURST + 2, BURST + 20], [0, 0.85, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const scene = f < 120 ? 0 : f < 285 ? 1 : 2;
  return (
    <AbsoluteFill style={{ background: C.bg }}>
      <Stars camX={cx} />
      <svg width={1920} height={1080} style={{ position: "absolute" }}>
        <Defs />
        <g transform={`translate(960,520) scale(${z}) translate(${-cx},${-cy})`}>
          <Sun />
          <Lanes />
          <Loops />
          <Signs />
          <Earth {...EARTH} />
          <Cme />
          <Satellite />
          <Warning />
        </g>
      </svg>
      <BzPanel />
      <Clock />
      <AbsoluteFill style={{ background: "#fff", opacity: flash }} />
      <Header from={0} to={120} n={1} kicker="Eruption" title="Magnetic fields snap" sub="and throw out a cloud of plasma (CME)" />
      <Header from={120} to={285} n={2} kicker="Three messengers" title="One eruption, three speeds" sub="Only the slowest one can be seen coming" />
      <Header from={285} to={9999} n={3} kicker="L1" title="1.5 million km before Earth" sub="A satellite measures the cloud: Bz turns south" />
      <Dots active={scene} since={[0, 120, 285][scene]} />
    </AbsoluteFill>
  );
};
