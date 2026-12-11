import React from "react";
import { AbsoluteFill, Easing, random } from "remotion";
import { C, Caption, ClipHeader, Defs, lerp, ramp, Stars, useStoryFrame } from "./common";

// Clip 3 of STORYBOARD_animationen_videos.md: ground currents take the power line, a transformer fails;
// with a warning the operator opens the switch first.
const GROUND = 640;
const AURORA = "#7dffb2";
const T1 = { x: 420 }, T2 = { x: 1400 };                  // transformers (left, right)
const TOP1 = [540, 420] as const, TOP2 = [1280, 420] as const;   // tower tops
const SAG = [910, 480] as const;                          // line sag control point
const SWITCH_X = 1190;

/** Current path: left earthing → transformer → tower → line → tower → transformer → right earthing. */
const PATH: [number, number][] = (() => {
  const pts: [number, number][] = [[T1.x, 720], [T1.x, 600], [TOP1[0], TOP1[1]]];
  for (let i = 1; i <= 30; i++) {
    const t = i / 30, u = 1 - t;
    pts.push([u * u * TOP1[0] + 2 * u * t * SAG[0] + t * t * TOP2[0], u * u * TOP1[1] + 2 * u * t * SAG[1] + t * t * TOP2[1]]);
  }
  pts.push([T2.x, 600], [T2.x, 720]);
  return pts;
})();
const LENS = PATH.map((p, i) => (i ? Math.hypot(p[0] - PATH[i - 1][0], p[1] - PATH[i - 1][1]) : 0));
const TOTAL = LENS.reduce((a, b) => a + b, 0);
const along = (t: number): [number, number] => {
  let d = t * TOTAL;
  for (let i = 1; i < PATH.length; i++) {
    if (d <= LENS[i]) { const k = d / LENS[i]; return [lerp(PATH[i - 1][0], PATH[i][0], k), lerp(PATH[i - 1][1], PATH[i][1], k)]; }
    d -= LENS[i];
  }
  return PATH[PATH.length - 1];
};
const lineAt = (x: number) => { // y of the sagging line at x (between the towers)
  const t = (x - TOP1[0]) / (TOP2[0] - TOP1[0]), u = 1 - t;
  return u * u * TOP1[1] + 2 * u * t * SAG[1] + t * t * TOP2[1];
};

const Tower: React.FC<{ x: number }> = ({ x }) => (
  <g stroke={C.muted} strokeWidth={5} fill="none">
    <path d={`M${x - 50},${GROUND} L${x},${TOP1[1]} L${x + 50},${GROUND}`} />
    <path d={`M${x - 60},${TOP1[1] + 30} L${x + 60},${TOP1[1] + 30} M${x - 32},${GROUND - 70} L${x + 32},${GROUND - 70}`} />
  </g>
);

const WINDOWS = Array.from({ length: 4 }, (_, b) => Array.from({ length: 12 }, (_, w) => ({
  x: 1520 + b * 90 + (w % 3) * 24, y: GROUND - 60 - Math.floor(w / 3) * 50 - (b % 2) * 40, k: random(`w${b}${w}`),
})).filter((w) => w.y > GROUND - 260)).flat();

export const GroundCurrent: React.FC = () => {
  const f = useStoryFrame();
  // Beat 1 (0–22) ground currents · 2 (22–45) they take the line · 3 (45–67) transformer fails · 4 (67–90) warned: switch open
  const swirl = ramp(f, 2, 12);
  const flowing = f >= 22 && f < 68;
  const hot = ramp(f, 46, 58) * (1 - ramp(f, 68, 78));
  const open = ramp(f, 67, 71, Easing.out(Easing.back(2))) * (1 - ramp(f, 85, 89));
  const auroraO = 0.55 + 0.25 * Math.sin(f * 1.3);
  const sx = SWITCH_X, sy = lineAt(SWITCH_X);

  return (
    <AbsoluteFill style={{ background: C.bg }}>
      <Stars still />
      <svg width={1920} height={1080} style={{ position: "absolute" }}>
        <Defs />
        {/* aurora curtain: the storm overhead */}
        {[0, 1, 2].map((i) => (
          <path key={i} d={`M260,${230 + i * 18} ${Array.from({ length: 15 }, (_, k) =>
            `Q${300 + k * 100},${200 + i * 18 + 40 * Math.sin(k + f / 6 + i)} ${350 + k * 100},${230 + i * 18}`).join(" ")}`}
            fill="none" stroke={AURORA} strokeWidth={i === 1 ? 26 : 10} opacity={auroraO * (i === 1 ? 0.35 : 0.6)}
            filter={i === 1 ? "url(#blur8)" : undefined} />
        ))}
        {/* ground */}
        <rect x={0} y={GROUND} width={1920} height={220} fill="#1b1612" />
        <line x1={0} y1={GROUND} x2={1920} y2={GROUND} stroke="#4a3f35" strokeWidth={4} />
        {/* changing field → current loops in the ground */}
        {Array.from({ length: 7 }, (_, i) => (
          <ellipse key={i} cx={300 + i * 200} cy={760} rx={70} ry={26} fill="none" stroke={C.amber}
            strokeWidth={4} strokeDasharray="18 12" strokeDashoffset={-f * 4} opacity={swirl * (flowing ? 0.35 : 0.8)} />
        ))}
        {/* grid: earthing, transformers, towers, line */}
        {[T1.x, T2.x].map((x) => <line key={x} x1={x} y1={600} x2={x} y2={730} stroke={C.muted} strokeWidth={4} />)}
        <Tower x={TOP1[0]} />
        <Tower x={TOP2[0]} />
        <line x1={T1.x} y1={570} x2={TOP1[0]} y2={TOP1[1]} stroke={C.muted} strokeWidth={4} />
        <line x1={T2.x} y1={570} x2={TOP2[0]} y2={TOP2[1]} stroke={C.muted} strokeWidth={4} />
        <path d={`M${TOP1[0]},${TOP1[1]} Q${SAG[0]},${SAG[1]} ${TOP2[0]},${TOP2[1]}`} fill="none" stroke={C.ink2} strokeWidth={5} />
        {/* switch: the blade lifts open */}
        <rect x={sx - 26} y={sy - 8} width={52} height={16} fill={C.bg} />
        <line x1={sx - 26} y1={sy} x2={sx + 26} y2={sy} stroke={C.ink2} strokeWidth={6} strokeLinecap="round"
          transform={`rotate(${-50 * open} ${sx - 26} ${sy})`} />
        <circle cx={sx - 26} cy={sy} r={7} fill={C.ink2} />
        <circle cx={sx + 26} cy={sy} r={7} fill={C.ink2} />
        {/* transformers */}
        <rect x={T1.x - 45} y={570} width={90} height={70} rx={8} fill="#2a3346" stroke={C.north} strokeWidth={4} />
        <rect x={T2.x - 45} y={570} width={90} height={70} rx={8} fill={hot > 0.3 ? "#5a1d18" : "#2a3346"}
          stroke={hot > 0.3 ? C.red : C.north} strokeWidth={4} />
        <circle cx={T2.x} cy={605} r={70} fill={C.red} opacity={0.6 * hot} filter="url(#blur8)" />
        {hot > 0.5 && f < 68 && Array.from({ length: 6 }, (_, i) => {
          const a = random(`s${i}${Math.floor(f)}`) * Math.PI * 2, l = 40 + random(`l${i}${Math.floor(f)}`) * 50;
          return <line key={i} x1={T2.x} y1={600} x2={T2.x + Math.cos(a) * l} y2={600 + Math.sin(a) * l}
            stroke={C.sunCore} strokeWidth={4} strokeLinecap="round" />;
        })}
        {/* the current: dots running the path */}
        {flowing && Array.from({ length: 14 }, (_, i) => {
          const [x, y] = along(((f - 22) / 30 + i / 14) % 1);
          return <circle key={i} cx={x} cy={y} r={9} fill={C.amber} opacity={ramp(f, 22, 26)} />;
        })}
        {/* city: windows go dark one by one, come back after the switch */}
        {[0, 1, 2, 3].map((b) => (
          <rect key={b} x={1500 + b * 90} y={GROUND - 260 + (b % 2) * 40} width={80} height={260 - (b % 2) * 40} fill="#232a38" />
        ))}
        {WINDOWS.map((w, i) => {
          const dark = ramp(f, 54 + w.k * 10, 55 + w.k * 10) * (1 - ramp(f, 74 + w.k * 10, 75 + w.k * 10));
          return <rect key={i} x={w.x} y={w.y} width={14} height={20} fill={C.amber} opacity={0.9 * (1 - dark) + 0.08} />;
        })}
      </svg>
      <ClipHeader kicker="Why warnings help" title="The path of least resistance" />
      <Caption from={1} to={23} color={C.amber} title="Changing field → ground current"
        sub="A storm shakes Earth's magnetic field; that drives currents in the ground." />
      <Caption from={23} to={46} color={C.amber} title="Long wires = easy path"
        sub="The current jumps into the power line: hundreds of km, little resistance." />
      <Caption from={46} to={67} color={C.red} title="Transformer overheats → blackout"
        sub="Québec, March 1989: millions of people without power for hours." />
      <Caption from={67} to={88} color={C.land} title="Warned → switched off → safe"
        sub="With an hour of warning, operators can protect the grid in time." />
    </AbsoluteFill>
  );
};
