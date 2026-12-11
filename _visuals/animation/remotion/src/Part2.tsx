import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig, spring } from "remotion";
import { C, Defs, Dots, Earth, FONT, Header, Label, lerp, ramp, Stars, useSpring } from "./common";

const R = 150; // Earth radius in scene 4

/** Earth: match cut from the end of part 1 (screen 1285,520, r 78), then to the bottom in scene 5. */
const useEarth = () => {
  const f = useCurrentFrame();
  const a = useSpring(0, 14), b = ramp(f, 150, 175);
  return {
    x: lerp(lerp(1285, 960, a), 960, b), y: lerp(lerp(520, 600, a), 900, b), r: lerp(lerp(78, R, a), 60, b),
    opacity: 1 - ramp(f, 300, 310),
  };
};

/** Scene 4: magnetosphere, ionosphere, atmosphere; X-rays stop, particles go to the poles, CME gets in. */
const Shields: React.FC<{ x: number; y: number }> = ({ x, y }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const out = 1 - ramp(f, 150, 162);
  if (out <= 0) return null;
  const draw = (at: number) => ramp(f, at, at + 18, Easing.out(Easing.cubic));
  const nose = -380 + 80 * ramp(f, 92, 108), gap = 58 * ramp(f, 104, 116);
  const xray = ramp(f, 48, 60, Easing.in(Easing.quad));
  const xHit = spring({ frame: f - 60, fps, config: { damping: 9 } });
  const cme = ramp(f, 108, 132, Easing.out(Easing.cubic));
  const ion = R * 1.3;
  const pole = (sign: number, t: number) => { // particles along a bezier to a pole
    const [x0, y0, cx, cy, x1, y1] = [-760, sign * -150, -120, sign * -480, 0, sign * -R * 0.98];
    const u = 1 - t;
    return [u * u * x0 + 2 * u * t * cx + t * t * x1, u * u * y0 + 2 * u * t * cy + t * t * y1];
  };
  return (
    <g transform={`translate(${x},${y})`} opacity={out}>
      <path d={`M900,-270 C300,-340 -200,-370 ${nose},${-gap}`} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw(22)}
        fill="none" stroke={C.north} strokeWidth={4} opacity={0.8} />
      <path d={`M${nose},${gap} C-200,370 300,340 900,270`} pathLength={1} strokeDasharray={1} strokeDashoffset={-(1 - draw(22))}
        fill="none" stroke={C.north} strokeWidth={4} opacity={0.8} />
      <circle r={ion} fill="none" stroke={C.violet} strokeWidth={4} strokeDasharray="14 10" opacity={draw(30)} />
      <circle r={R * 1.1} fill={C.north} opacity={0.18 * draw(38)} />
      {/* X-rays: wavy beam to the ionosphere, stopped */}
      {f >= 48 && (
        <path d={`M-1000,-90 ${Array.from({ length: 20 }, (_, i) => `L${-1000 + i * 42},${-90 + (i % 2 ? 14 : -14)}`).join(" ")}`}
          fill="none" stroke={C.amber} strokeWidth={4} pathLength={1} strokeDasharray={1}
          strokeDashoffset={1 - xray * ((1000 - Math.sqrt(ion * ion - 90 * 90)) / 840)} />
      )}
      {f >= 60 && (
        <text x={-Math.sqrt(ion * ion - 90 * 90)} y={-78} textAnchor="middle" fill={C.amber} fontSize={64} fontWeight={700}
          fontFamily={FONT} transform={`scale(${xHit})`} style={{ transformBox: "fill-box", transformOrigin: "center" }}>✕</text>
      )}
      {/* particles stream to both poles */}
      {[1, -1].map((sign) => Array.from({ length: 10 }, (_, i) => {
        const t = (f - 66 - i * 3) / 22;
        if (t < 0 || t > 1.6) return null;
        const [px, py] = pole(sign, Math.min(t, 1));
        return <circle key={`${sign}${i}`} cx={px} cy={py} r={6} fill={C.rose} opacity={t > 1 ? 1.6 - t : 1} />;
      }))}
      {/* CME arrow slips through the gap */}
      {f >= 108 && (
        <g transform={`translate(${lerp(-900, -168, cme)},0)`}>
          <line x1={-260} y1={0} x2={-20} y2={0} stroke={C.red} strokeWidth={10} strokeLinecap="round" />
          <path d="M0,0 L-34,-22 L-34,22 Z" fill={C.red} />
        </g>
      )}
    </g>
  );
};

const CARDS = [
  { icon: "⚡", name: "Power grid", scale: "G" },
  { icon: "📍", name: "GPS", scale: "G" },
  { icon: "🛰️", name: "Satellites", scale: "G" },
  { icon: "📻", name: "Radio (HF)", scale: "R" },
  { icon: "✈️", name: "Aircraft", scale: "S" },
];
const SCALE_COLOR: Record<string, string> = { R: C.amber, S: C.rose, G: C.violet };

/** Scene 5: five cards fly out of Earth; the three G cards step forward. */
const Cards: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (f < 155 || f > 312) return null;
  const out = ramp(f, 300, 310, Easing.in(Easing.cubic));
  const focus = ramp(f, 238, 252);
  return (
    <>
      {CARDS.map((c, i) => {
        const s = spring({ frame: f - 158 - i * 7, fps, config: { damping: 12, mass: 0.8 } });
        const tx = 150 + i * 330, ty = 390;
        const x = lerp(960 - 150, tx, s), y = lerp(860, ty, s);
        const g = c.scale === "G";
        const pulse = 1 + 0.3 * Math.sin(Math.PI * ramp(f, 200 + i * 6, 214 + i * 6));
        return (
          <div key={i} style={{
            position: "absolute", left: x, top: y - (g ? 24 : 0) * focus, width: 300, height: 230, borderRadius: 22,
            background: C.card, border: `2px solid ${g ? `rgba(181,167,214,${0.25 + 0.6 * focus})` : "rgba(216,199,187,0.22)"}`,
            transform: `scale(${s * (g ? 1 + 0.08 * focus : 1)})`, opacity: (g ? 1 : 1 - 0.65 * focus) * (1 - out),
            fontFamily: FONT, color: C.ink, padding: 26, boxSizing: "border-box",
          }}>
            <div style={{ fontSize: 64 }}>{c.icon}</div>
            <div style={{ fontSize: 34, fontWeight: 700, marginTop: 14 }}>{c.name}</div>
            <div style={{ position: "absolute", right: 22, top: 22, width: 52, height: 52, borderRadius: 26,
              background: SCALE_COLOR[c.scale], color: C.bg, fontSize: 30, fontWeight: 700, display: "flex",
              alignItems: "center", justifyContent: "center", transform: `scale(${pulse})` }}>{c.scale}</div>
          </div>
        );
      })}
    </>
  );
};

/** Scene 6: dominoes storm → grid → blackout knock out your PC. */
const Dominoes: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (f < 305) return null;
  const GROUND = 760, W = 90, H = 240;
  const tiles = [
    { x: 520, color: C.red, label: "Solar storm" },
    { x: 740, color: C.amber, label: "Power grid" },
    { x: 960, color: C.muted, label: "Blackout" },
  ];
  const hit = 324 + 3 * 11 + 10; // last domino lands on the PC
  const dark = ramp(f, hit, hit + 6);
  const shake = f > hit && f < hit + 10 ? Math.sin(f * 3) * 6 * (1 - (f - hit) / 10) : 0;
  return (
    <svg width={1920} height={1080} style={{ position: "absolute" }}>
      <line x1={380} x2={1600} y1={GROUND} y2={GROUND} stroke="rgba(216,199,187,0.3)" strokeWidth={2} />
      {tiles.map((t, i) => {
        const s = spring({ frame: f - 306 - i * 4, fps, config: { damping: 13 } });
        const ang = 78 * ramp(f, 324 + i * 11, 336 + i * 11, Easing.in(Easing.quad));
        return (
          <g key={i}>
            <g transform={`rotate(${ang} ${t.x + W} ${GROUND})`} opacity={s}>
              <rect x={t.x} y={GROUND - H * s} width={W} height={H * s} rx={12} fill={t.color} />
            </g>
            <text x={t.x + W / 2} y={GROUND + 46} textAnchor="middle" fill={C.ink2} fontFamily={FONT} fontSize={28} opacity={s}>{t.label}</text>
          </g>
        );
      })}
      <g transform={`translate(${1260 + shake},${GROUND})`} opacity={spring({ frame: f - 318, fps, config: { damping: 13 } })}>
        <rect x={0} y={-230} width={300} height={190} rx={14} fill="#2a2f3a" stroke={C.muted} strokeWidth={3} />
        <rect x={14} y={-216} width={272} height={162} rx={6} fill={C.north} opacity={0.85 * (1 - dark)} />
        <rect x={14} y={-216} width={272} height={162} rx={6} fill="#000" opacity={dark} />
        <rect x={130} y={-40} width={40} height={40} fill="#2a2f3a" />
        <text x={150} y={46} textAnchor="middle" fill={dark > 0.5 ? C.red : C.ink2} fontFamily={FONT} fontSize={28}
          fontWeight={dark > 0.5 ? 700 : 400}>{dark > 0.5 ? "Your PC is off" : "Your PC"}</text>
      </g>
    </svg>
  );
};

const Outro: React.FC = () => {
  const f = useCurrentFrame();
  const s = useSpring(424, 12);
  if (f < 418) return null;
  return (
    <AbsoluteFill style={{ background: `rgba(7,8,12,${ramp(f, 418, 428)})`, alignItems: "center", justifyContent: "center", fontFamily: FONT }}>
      <div style={{ opacity: s, transform: `scale(${0.9 + 0.1 * s})`, textAlign: "center" }}>
        <div style={{ color: C.ink, fontSize: 96, fontWeight: 700 }}>SolarSentinel</div>
        <div style={{ color: C.beige, fontSize: 36, marginTop: 8 }}>Kp forecast, one hour ahead</div>
      </div>
    </AbsoluteFill>
  );
};

export const Part2: React.FC = () => {
  const f = useCurrentFrame();
  const e = useEarth();
  const scene = f < 150 ? 3 : f < 300 ? 4 : 5;
  return (
    <AbsoluteFill style={{ background: C.bg }}>
      <Stars camX={3550} />
      <svg width={1920} height={1080} style={{ position: "absolute" }}>
        <Defs />
        <Shields x={e.x} y={e.y} />
        <g opacity={e.opacity}><Earth x={e.x} y={e.y} r={e.r} /></g>
      </svg>
      <Label at={56} x={110} y={770} color={C.amber} size={30} until={152}><b>X-rays</b> · stopped</Label>
      <Label at={74} x={110} y={820} color={C.rose} size={30} until={152}><b>Particles</b> · to the poles</Label>
      <Label at={112} x={110} y={870} color={C.red} size={30} until={152}><b>CME + Bz south</b> · gets in</Label>
      <Cards />
      <Label at={246} x={560} y={700} color={C.ink} size={36} until={302}>
        <b style={{ color: C.violet }}>G-scale = Kp</b> · that is what we forecast
      </Label>
      <Dominoes />
      <Header from={0} to={150} n={4} kicker="Earth's shields" title="Three shields, one gap" sub="People on the ground are safe, technology less so" />
      <Header from={150} to={300} n={5} kicker="What gets hit" title="Each messenger has its own scale" sub="R = radio, S = particles, G = geomagnetic storm" />
      <Header from={300} to={418} n={6} kicker="Down to you" title="Your PC fails, but indirectly" sub="Through the power grid, not through magnetic waves" />
      <Dots active={scene} since={[0, 150, 300][scene - 3]} />
      <Outro />
    </AbsoluteFill>
  );
};
