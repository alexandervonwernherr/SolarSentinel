import React from "react";
import { AbsoluteFill, Easing } from "remotion";
import { C, Caption, ClipHeader, Defs, Earth, FONT, lerp, ramp, Stars, useStoryFrame } from "./common";

// Clip 2 of STORYBOARD_animationen_videos.md: 90 story frames, 4 beats, loops (played SLOW× slower).
// Sun on the left as in part 1 and 2, so CMEs come from the left and the tail points right.
const EX = 720, EY = 560, R = 96;          // Earth
const LS = [1.7, 2.4, 3.2, 4.2];          // dipole field lines (L-shells, Earth radii)
const DAY = 0.8;                          // dayside compressed by the solar wind
const NOSE = EX - LS[3] * R * DAY;        // outermost dayside point
const CR = 105;                           // CME cloud radius
const AURORA = "#7dffb2";
const TAIL = 1.7;                         // how far the tail stretches (× its size)

/** One dipole field line r = L·sin²θ; `night` stretches the nightside into the tail. */
const fieldLine = (L: number, side: 1 | -1, night: number) => {
  const t0 = Math.asin(Math.sqrt(1 / L));
  const pts = Array.from({ length: 41 }, (_, i) => {
    const th = t0 + (Math.PI - 2 * t0) * (i / 40);
    const r = L * R * Math.sin(th) ** 2;
    const k = (L / LS[3]) ** 2;
    const sx = side < 0 ? DAY : 1 + night * k * TAIL;        // dayside left, nightside right
    const sy = side < 0 ? 1 : 1 - night * k * 0.45;         // the tail also gets thinner
    return `${(EX + side * r * Math.sin(th) * sx).toFixed(1)},${(EY - r * Math.cos(th) * sy).toFixed(1)}`;
  });
  return `M${pts.join(" L")}`;
};

/** CME cloud with its Bz arrow. */
const Cloud: React.FC<{ x: number; y: number; south: boolean; opacity: number; scale?: number }> =
  ({ x, y, south, opacity, scale = 1 }) => {
    const col = south ? C.red : C.north;
    const d = south ? 1 : -1;
    return (
      <g transform={`translate(${x},${y}) scale(${scale})`} opacity={opacity}>
        <circle r={CR * 1.25} fill="url(#cme)" filter="url(#blur8)" />
        <circle r={CR} fill="url(#cme)" />
        <line x1={0} y1={-d * 62} x2={0} y2={d * 40} stroke={col} strokeWidth={14} strokeLinecap="round" />
        <path d={`M-30,${d * 34} L0,${d * 72} L30,${d * 34} Z`} fill={col} />
        <text x={0} y={-d * 0 + (south ? -82 : 100)} textAnchor="middle" fill={col} fontFamily={FONT}
          fontSize={30} fontWeight={700}>{south ? "Bz south" : "Bz north"}</text>
      </g>
    );
  };

export const BzDoor: React.FC = () => {
  const f = useStoryFrame();
  const contact = NOSE - CR;

  // Beat 1 (0–22): north cloud arrives, bounces off over the top.
  const n1 = ramp(f, 0, 12, Easing.out(Easing.cubic)), n2 = ramp(f, 12, 24, Easing.in(Easing.cubic));
  const north = { x: lerp(lerp(-140, contact, n1), contact + 260, n2), y: lerp(EY, EY - 330, n2),
    o: ramp(f, 0, 4) * (1 - ramp(f, 18, 24)) };
  const bounce = Math.sin(Math.PI * ramp(f, 9, 19)) * 42;             // dayside dents, then springs back

  // Beat 2 (22–45): south cloud arrives and connects (spark at the nose).
  const s1 = ramp(f, 22, 34, Easing.out(Easing.cubic));
  const linked = ramp(f, 33, 40);
  const spark = Math.sin(Math.PI * ramp(f, 33, 43));
  // Beat 3 (45–67): cloud slides past, drags the tail out; the tail snaps at 60.
  const pass = ramp(f, 45, 62, Easing.in(Easing.quad));
  const south = { x: lerp(lerp(-140, contact, s1), EX + 520, pass), y: lerp(EY, EY - 300, pass),
    o: ramp(f, 22, 26) * (1 - ramp(f, 56, 63)), scale: 1 - 0.35 * pass };
  const stretch = ramp(f, 44, 59, Easing.in(Easing.quad)) * (1 - ramp(f, 60, 67, Easing.out(Easing.cubic)));
  const snap = Math.sin(Math.PI * ramp(f, 59, 67));
  // Beat 4 (67–90): aurora fades, everything back to beat 1.
  const aurora = ramp(f, 62, 66) * (1 - ramp(f, 74, 88));
  const tailX = EX + LS[3] * R * (1 + TAIL * stretch);   // tail tip; the flash rides it back to Earth

  const opened = linked * (1 - ramp(f, 58, 62));
  const lineColor = (i: number) => (i === 3 && linked > 0 && f < 66 ? C.red : C.north);
  return (
    <AbsoluteFill style={{ background: C.bg }}>
      <Stars still />
      <svg width={1920} height={1080} style={{ position: "absolute" }}>
        <Defs />
        <text x={40} y={EY + 8} fill={C.muted} fontFamily={FONT} fontSize={26}>← Sun</text>
        {/* Earth's field lines, both sides */}
        {LS.map((L, i) => ([-1, 1] as const).map((side) => (
          <path key={`${i}${side}`} d={fieldLine(L, side, side > 0 ? stretch : 0)} fill="none"
            stroke={lineColor(i)} strokeWidth={i === 3 ? 4 + 3 * stretch : 3}
            opacity={side < 0 && i === 3 ? 0.9 - 0.75 * opened                // the door: outer dayside line opens
              : 0.55 + 0.35 * (i === 3 ? Math.max(linked * (f < 66 ? 1 : 0), stretch) : 0)}
            transform={side < 0 ? `translate(${bounce * L / LS[3]},0)` : undefined} />
        )))}
        {/* open field lines: Earth's poles tied to the cloud, dragged along as it passes */}
        {opened > 0 && [-1, 1].map((s) => (
          <path key={`o${s}`} fill="none" stroke={C.red} strokeWidth={5} opacity={opened}
            d={`M${EX - R * 0.35},${EY + s * R * 0.94} Q${lerp(NOSE - 60, EX + 260, pass)},${EY + s * LS[3] * R * lerp(0.95, 0.75, pass)} ${lerp(south.x, EX + 760, pass)},${EY + s * lerp(55, 110, pass)}`} />
        ))}
        {/* tail snaps: flash at the tail end, energy runs back to Earth */}
        {snap > 0 && <>
          <circle cx={tailX} cy={EY} r={20 + 50 * snap} fill={C.sunCore} opacity={0.8 * snap} filter="url(#blur8)" />
          <line x1={tailX} y1={EY} x2={EX + R} y2={EY} stroke={C.amber} strokeWidth={10} strokeLinecap="round" opacity={snap} />
        </>}
        <Earth x={EX} y={EY} r={R} />
        {/* aurora rings at both poles */}
        {[-1, 1].map((s) => (
          <ellipse key={s} cx={EX} cy={EY + s * R * 0.86} rx={R * 0.6} ry={R * 0.18} fill="none"
            stroke={AURORA} strokeWidth={16} opacity={aurora} filter="url(#blur8)" />
        ))}
        {[-1, 1].map((s) => (
          <ellipse key={`c${s}`} cx={EX} cy={EY + s * R * 0.86} rx={R * 0.6} ry={R * 0.18} fill="none"
            stroke={AURORA} strokeWidth={5} opacity={aurora} />
        ))}
        {f < 25 && <Cloud x={north.x} y={north.y} south={false} opacity={north.o} />}
        {f >= 22 && f < 64 && <Cloud x={south.x} y={south.y} south opacity={south.o} scale={south.scale} />}
        {/* reconnection spark at the nose */}
        {spark > 0 && <g transform={`translate(${NOSE},${EY})`} opacity={spark}>
          <circle r={30 + 50 * spark} fill={C.amber} opacity={0.45} filter="url(#blur8)" />
          {Array.from({ length: 8 }, (_, i) => {
            const a = (i / 8) * Math.PI * 2, l = 30 + 40 * spark;
            return <line key={i} x1={0} y1={0} x2={Math.cos(a) * l} y2={Math.sin(a) * l}
              stroke={C.sunCore} strokeWidth={5} strokeLinecap="round" />;
          })}
        </g>}
      </svg>
      <ClipHeader kicker="Why Bz matters" title="Bz south opens the door" />
      <Caption from={1} to={23} color={C.north} title="Bz north: bounces off"
        sub="The cloud's field points north, like Earth's: they slide past." />
      <Caption from={23} to={46} color={C.red} title="Bz south: fields connect"
        sub="Opposite directions: field lines join (reconnection)." />
      <Caption from={46} to={88} color={C.amber} title="Tail snaps → storm + aurora"
        sub="The field is dragged into a long tail, snaps, and the energy rushes back." />
    </AbsoluteFill>
  );
};
