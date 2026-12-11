import React from "react";
import { AbsoluteFill, Easing } from "remotion";
import { C, Caption, ClipHeader, Defs, lerp, ramp, Stars, useStoryFrame } from "./common";

// Clip 1 of STORYBOARD_animationen_videos.md: the Sun's field twists into a knot and snaps (flare + CME).
const SX = 960, SY = 1620, SR = 1000;      // Sun limb: a big circle rising from the bottom
const LIMB = SY - SR;                      // y of the limb top (620)
const X1 = 760, X2 = 1160;                 // footpoints of the main loop

/** Point on the main loop at s ∈ [0,1], height h above the limb. */
const arc = (s: number, h: number) => [lerp(X1, X2, s), LIMB + 8 - h * Math.sin(Math.PI * s)] as const;

/** One strand of the loop, wound `twist` times around the loop's centre line. */
const strand = (h: number, twist: number, phase: number, width: number, cut = 1) => {
  const pts: string[] = [];
  for (let i = 0; i <= 60 * cut; i++) {
    const s = i / 60;
    const [x, y] = arc(s, h);
    const [x2, y2] = arc(Math.min(s + 0.01, 1), h), [x0, y0] = arc(Math.max(s - 0.01, 0), h);
    const len = Math.hypot(x2 - x0, y2 - y0) || 1;
    const off = width * Math.sin(2 * Math.PI * twist * s + phase) * Math.sin(Math.PI * s);
    pts.push(`${(x - ((y2 - y0) / len) * off).toFixed(1)},${(y + ((x2 - x0) / len) * off).toFixed(1)}`);
  }
  return `M${pts.join(" L")}`;
};

const Quiet: React.FC<{ x1: number; x2: number; h: number; o: number }> = ({ x1, x2, h, o }) => (
  <path d={`M${x1},${LIMB + 40} Q${(x1 + x2) / 2},${LIMB + 40 - h * 2} ${x2},${LIMB + 40}`} fill="none"
    stroke={C.sun} strokeWidth={5} opacity={o} />
);

export const Knot: React.FC = () => {
  const f = useStoryFrame();
  // Beat 1 (0–22) calm loop · beat 2 (22–45) it twists · beat 3 (45–67) snap · beat 4 (67–90) back to calm.
  const twist = 3 * ramp(f, 22, 44, Easing.inOut(Easing.quad)) * (1 - ramp(f, 46, 50));
  // loop height: swells while twisting, drops to a small loop after the snap, grows back for the loop
  const h = f < 46 ? lerp(220, 300, ramp(f, 22, 44)) : lerp(lerp(300, 120, ramp(f, 46, 52)), 220, ramp(f, 70, 88));
  const heat = ramp(f, 26, 44);                                  // orange → yellow-white as energy builds
  const jitter = f > 34 && f < 46 ? Math.sin(f * 9) * 4 * ramp(f, 34, 44) : 0;
  const flash = ramp(f, 45, 46.5) * (1 - ramp(f, 47, 54));
  const cme = ramp(f, 46, 84, Easing.inOut(Easing.quad));          // slow enough to follow the cloud
  const cmeO = ramp(f, 46, 48) * (1 - ramp(f, 80, 86));
  const color = heat > 0.5 ? C.sunCore : C.sun;
  const top = arc(0.5, h);

  return (
    <AbsoluteFill style={{ background: C.bg }}>
      <Stars still />
      <svg width={1920} height={1080} style={{ position: "absolute" }}>
        <Defs />
        <circle cx={SX} cy={SY} r={SR * 1.06} fill="url(#sunGlow)" />
        <circle cx={SX} cy={SY} r={SR} fill="url(#sunBody)" />
        <Quiet x1={380} x2={560} h={70} o={0.7} />
        <Quiet x1={1380} x2={1580} h={80} o={0.7} />
        {/* main loop: three strands, twisting up, then one calm loop after the snap */}
        <g transform={`translate(${jitter},0)`}>
          {[0, 2.1, 4.2].map((ph, i) => (
            <path key={i} d={strand(h, twist, ph, 18 + 22 * heat)} fill="none" stroke={color}
              strokeWidth={6 + 3 * heat} strokeLinecap="round" opacity={0.85} />
          ))}
          <path d={strand(h, 0, 0, 0)} fill="none" stroke={C.sunCore} strokeWidth={22} opacity={0.25 * heat}
            filter="url(#blur8)" />
        </g>
        {/* CME: the cut-off top of the knot leaves as a cloud */}
        {cmeO > 0 && (
          <g opacity={cmeO} transform={`translate(${lerp(top[0], top[0] + 380, cme)},${lerp(top[1] - 40, -200, cme)}) scale(${lerp(0.5, 1.6, cme)})`}>
            <circle r={130} fill="url(#cme)" filter="url(#blur8)" />
            <circle r={100} fill="url(#cme)" />
            {[0, 2.1, 4.2].map((ph, i) => (
              <ellipse key={i} rx={70} ry={30} fill="none" stroke={C.rose} strokeWidth={4}
                transform={`rotate(${ph * 40})`} opacity={0.8} />
            ))}
          </g>
        )}
      </svg>
      {/* the flare: the whole picture flashes */}
      <AbsoluteFill style={{ background: "#fff8e6", opacity: 0.85 * flash }} />
      <ClipHeader kicker="Where storms start" title="The knot snaps" />
      <Caption from={1} to={23} color={C.sun} title="Plasma + magnetic field"
        sub="Moving charged plasma makes the field, the field steers the plasma." />
      <Caption from={23} to={46} color={C.sunCore} title="Twisted = stored energy"
        sub="The churning Sun winds the field up like a spring." />
      <Caption from={46} to={88} color={C.rose} title="Snap → flare + CME"
        sub="Flash of light: Earth in 8 min. The cloud (CME): 1 to 3 days." />
    </AbsoluteFill>
  );
};
