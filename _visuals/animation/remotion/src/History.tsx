import React from "react";
import { AbsoluteFill, Easing, spring, useVideoConfig } from "remotion";
import { C, Caption, ClipHeader, Defs, FONT, lerp, ramp, SLOW, Stars, useStoryFrame } from "./common";

// Clip 4 of STORYBOARD_animationen_videos.md: storms in history, then today's warning from L1.
const LINE_Y = 640;
const AURORA = "#7dffb2";
const STOPS = [
  { year: "1859", x: 300, at: 2 },
  { year: "1972", x: 700, at: 24 },
  { year: "1989", x: 1040, at: 47 },
  { year: "2024", x: 1300, at: 55 },
  { year: "NOW", x: 1660, at: 69 },
];

/** Year stamp that lands with a spring (big → normal). */
const Stamp: React.FC<{ x: number; at: number; year: string; now?: boolean }> = ({ x, at, year, now }) => {
  const f = useStoryFrame();
  const { fps } = useVideoConfig();
  if (f < at) return null;
  const s = spring({ frame: (f - at) * SLOW, fps, config: { damping: 10, mass: 0.7 } });
  return (
    <g transform={`translate(${x},${LINE_Y}) scale(${lerp(2.2, 1, s)})`} opacity={Math.min(1, s * 1.5)}>
      <circle r={14} fill={now ? C.land : C.accent} />
      <text y={64} textAnchor="middle" fill={now ? C.land : C.ink} fontFamily={FONT} fontSize={40} fontWeight={700}>{year}</text>
    </g>
  );
};

/** Card above a stop: fades in at `at`. */
const Card: React.FC<{ x: number; at: number; w?: number; children: React.ReactNode }> = ({ x, at, w = 300, children }) => {
  const f = useStoryFrame();
  const o = ramp(f, at + 2, at + 7);
  if (o <= 0) return null;
  return (
    <g opacity={o} transform={`translate(${x - w / 2},${LINE_Y - 340 + (1 - o) * 20})`}>
      <rect width={w} height={270} rx={18} fill={C.card} stroke="#3a4152" strokeWidth={2} />
      {children}
    </g>
  );
};

export const History: React.FC = () => {
  const f = useStoryFrame();
  const count = lerp(72, 14.6, ramp(f, 30, 42, Easing.inOut(Easing.cubic)));   // hours: expected 3 days → real 14.6 h
  const fade = 1 - ramp(f, 86, 90);                                          // fade out so the loop restarts clean
  const blink = 0.5 + 0.5 * Math.sin(f * 1.6);
  const warn = Math.round(lerp(0, 60, ramp(f, 70, 77)));   // counts up to the warning time

  return (
    <AbsoluteFill style={{ background: C.bg }}>
      <Stars still />
      <svg width={1920} height={1080} style={{ position: "absolute", opacity: fade }}>
        <Defs />
        <line x1={160} y1={LINE_Y} x2={lerp(160, 1780, ramp(f, 0, 8))} y2={LINE_Y} stroke={C.muted} strokeWidth={4} />
        {/* 1859: aurora over houses, telegraph sparks */}
        <Card x={300} at={2}>
          {[0, 1].map((i) => <path key={i} d={`M30,${70 + i * 16} Q90,${40 + i * 16} 150,${70 + i * 16} T270,${70 + i * 16}`}
            fill="none" stroke={AURORA} strokeWidth={i ? 6 : 14} opacity={i ? 0.8 : 0.35} />)}
          {[40, 100, 160].map((x) => <rect key={x} x={x} y={160} width={46} height={60} fill="#3a4152" />)}
          <path d="M220,220 L220,150 L260,150" stroke={C.muted} strokeWidth={5} fill="none" />
          {f > 6 && <path d={`M262,150 l12,-14 l-6,14 l14,-10`} stroke={C.sunCore} strokeWidth={4} fill="none"
            opacity={0.4 + 0.6 * Math.abs(Math.sin(f * 2))} />}
          <text x={150} y={252} textAnchor="middle" fill={C.ink2} fontFamily={FONT} fontSize={24}>Carrington</text>
        </Card>
        {/* 1972: expected 3 days, came in 14.6 h */}
        <Card x={700} at={24}>
          <text x={150} y={60} textAnchor="middle" fill={C.muted} fontFamily={FONT} fontSize={26}>expected: 3 days</text>
          <line x1={50} y1={52} x2={250} y2={52} stroke={C.red} strokeWidth={4} opacity={ramp(f, 40, 42)} />
          <text x={150} y={150} textAnchor="middle" fill={f > 41 ? C.red : C.ink} fontFamily={FONT} fontSize={72}
            fontWeight={700}>{count.toFixed(1)} h</text>
          {f > 42 && [80, 150, 220].map((x, i) => (
            <circle key={x} cx={x} cy={215} r={8 + 20 * ramp(f, 42 + i * 1.5, 47 + i * 1.5)} fill="none" stroke={C.amber}
              strokeWidth={4} opacity={1 - ramp(f, 44 + i * 1.5, 50 + i * 1.5)} />
          ))}
          <text x={150} y={252} textAnchor="middle" fill={C.ink2} fontFamily={FONT} fontSize={24}>sea mines exploded</text>
        </Card>
        {/* 1989 and 2024 share one card each, small */}
        <Card x={1040} at={47} w={240}>
          {[0, 1, 2].map((i) => <rect key={i} x={50 + i * 50} y={110} width={36} height={90}
            fill={f > 52 ? "#2a2f3a" : C.amber} opacity={0.9} />)}
          <text x={120} y={252} textAnchor="middle" fill={C.ink2} fontFamily={FONT} fontSize={24}>Québec blackout</text>
        </Card>
        <Card x={1300} at={55} w={240}>
          {[0, 1].map((i) => <path key={i} d={`M20,${90 + i * 16} Q80,${50 + i * 16} 120,${90 + i * 16} T220,${90 + i * 16}`}
            fill="none" stroke={AURORA} strokeWidth={i ? 6 : 14} opacity={i ? 0.8 : 0.35} />)}
          <text x={120} y={252} textAnchor="middle" fill={C.ink2} fontFamily={FONT} fontSize={24}>aurora over Germany</text>
        </Card>
        {/* NOW: the buoy at L1 and the warning countdown */}
        <Card x={1660} at={69}>
          <g transform="translate(150,90)">
            <circle r={60} fill={C.land} opacity={0.25 * blink} />
            <rect x={-22} y={-16} width={44} height={32} rx={4} fill={C.ink2} />
            <rect x={-74} y={-10} width={44} height={20} fill={C.north} />
            <rect x={30} y={-10} width={44} height={20} fill={C.north} />
          </g>
          <text x={150} y={200} textAnchor="middle" fill={C.land} fontFamily={FONT} fontSize={56} fontWeight={700}>~{warn} min</text>
          <text x={150} y={252} textAnchor="middle" fill={C.ink2} fontFamily={FONT} fontSize={24}>warning from L1</text>
        </Card>
        {STOPS.map((s) => <Stamp key={s.year} {...s} now={s.year === "NOW"} />)}
      </svg>
      <ClipHeader kicker="It has happened before" title="Faster than expected" />
      <Caption from={1} to={23} color={C.ink} title="1859: telegraphs spark"
        sub="The Carrington storm: auroras so bright people thought it was dawn." />
      <Caption from={23} to={46} color={C.red} title="1972: 14.6 hours, not 3 days"
        sub="A CME arrived so fast that sea mines off Vietnam exploded." />
      <Caption from={46} to={67} color={C.amber} title="1989 · 2024: it keeps happening"
        sub="Québec lost power; in May 2024 the aurora was seen over Germany." />
      <Caption from={67} to={88} color={C.land} title="Today: L1 warns about an hour ahead"
        sub="That last hour is what SolarSentinel forecasts." />
    </AbsoluteFill>
  );
};
