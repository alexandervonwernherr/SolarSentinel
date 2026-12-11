import React from "react";
import { Easing, interpolate, random, spring, useCurrentFrame, useVideoConfig } from "remotion";

// deck colors (presentation.html, make_visuals.py)
export const C = {
  bg: "#07080c", ink: "#fbfaf8", ink2: "#e9e6e2", muted: "#a39d97", beige: "#d8c7bb", accent: "#c8382c",
  sun: "#ff9f43", sunCore: "#ffd27a", amber: "#f6c453", rose: "#f28482", red: "#ef5b4c",
  sea: "#2f7fc1", land: "#6fbf73", north: "#5aa9ff", violet: "#b5a7d6", card: "rgba(20,24,34,0.82)",
};
export const FONT = "'Fira Sans', 'Segoe UI', sans-serif";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
/** 0 before a, 1 after b, eased in between. */
export const ramp = (f: number, a: number, b: number, easing = Easing.inOut(Easing.cubic)) =>
  interpolate(f, [a, b], [0, 1], { ...clamp, easing });
/** Arrive with a spring (slight overshoot). */
export const useSpring = (start: number, damping = 11) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - start, fps, config: { damping, mass: 0.8 } });
};
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Star field that drifts with the camera (parallax 4%). */
export const Stars: React.FC<{ camX?: number; still?: boolean }> = ({ camX = 0, still = false }) => {
  const now = useCurrentFrame();
  const frame = still ? 0 : now;   // still: no drift or twinkle, keeps GIFs small
  return (
    <svg width={1920} height={1080} style={{ position: "absolute" }}>
      {Array.from({ length: 220 }, (_, i) => {
        const x = (((random(`x${i}`) * 2100 - camX * 0.04 - frame * 0.15) % 2100) + 2100) % 2100 - 90;
        const tw = 0.6 + 0.4 * Math.sin(frame / 9 + i);
        return <circle key={i} cx={x} cy={random(`y${i}`) * 1080} r={0.5 + random(`r${i}`) * 1.4}
          fill="#fff" opacity={(0.15 + random(`a${i}`) * 0.45) * tw} />;
      })}
    </svg>
  );
};

/** Scene header: kicker + title + sub, lines arrive 80 ms apart, leave fast. */
export const Header: React.FC<{ from: number; to: number; n: number; kicker: string; title: string; sub?: string }> =
  ({ from, to, n, kicker, title, sub }) => {
    const frame = useCurrentFrame();
    const { fps } = useVideoConfig();
    if (frame < from || frame >= to) return null;
    const out = ramp(frame, to - 8, to, Easing.in(Easing.cubic));
    const line = (k: number) => {
      const s = spring({ frame: frame - from - 3 - k * 3, fps, config: { damping: 14 } });
      return { opacity: s * (1 - out), transform: `translateY(${(1 - s) * 24 - out * 16}px)` };
    };
    return (
      <div style={{ position: "absolute", left: 80, top: 64, fontFamily: FONT }}>
        <div style={{ ...line(0), color: C.beige, fontSize: 22, fontWeight: 700, letterSpacing: 6 }}>
          {n} · {kicker.toUpperCase()}
        </div>
        <div style={{ ...line(1), color: C.ink, fontSize: 58, fontWeight: 700, marginTop: 8 }}>{title}</div>
        {sub && <div style={{ ...line(2), color: C.ink2, fontSize: 30, marginTop: 6 }}>{sub}</div>}
      </div>
    );
  };

/** Six scene dots top right; the active one grows. */
export const Dots: React.FC<{ active: number; since: number }> = ({ active, since }) => {
  const s = useSpring(since, 13);
  return (
    <div style={{ position: "absolute", right: 80, top: 78, display: "flex", gap: 14, alignItems: "center" }}>
      {Array.from({ length: 6 }, (_, i) => {
        const r = i === active ? 8 + 6 * s : 8;
        return <div key={i} style={{ width: r * 2, height: r * 2, borderRadius: r,
          background: i === active ? C.beige : i < active ? C.muted : "transparent", border: `2px solid ${C.muted}` }} />;
      })}
    </div>
  );
};

/** Text label in screen space that springs in at `at`. */
export const Label: React.FC<{ at: number; x: number; y: number; color?: string; size?: number; bold?: boolean;
  children: React.ReactNode; until?: number }> = ({ at, x, y, color = C.ink2, size = 30, bold, children, until = 1e9 }) => {
  const frame = useCurrentFrame();
  const s = useSpring(at, 13);
  const out = ramp(frame, until - 8, until);
  if (frame < at) return null;
  return (
    <div style={{ position: "absolute", left: x, top: y, fontFamily: FONT, fontSize: size, color,
      fontWeight: bold ? 700 : 400, opacity: s * (1 - out), transform: `translateY(${(1 - s) * 18}px)`, whiteSpace: "nowrap" }}>
      {children}
    </div>
  );
};

export const Earth: React.FC<{ x: number; y: number; r: number }> = ({ x, y, r }) => (
  <g>
    <circle cx={x} cy={y} r={r * 1.14} fill={C.north} opacity={0.16} />
    <circle cx={x} cy={y} r={r} fill={C.sea} stroke={C.north} strokeWidth={r * 0.03} />
    <ellipse cx={x - r * 0.25} cy={y - r * 0.2} rx={r * 0.45} ry={r * 0.3} fill={C.land} />
    <ellipse cx={x + r * 0.35} cy={y + r * 0.35} rx={r * 0.3} ry={r * 0.25} fill={C.land} />
    <circle cx={x} cy={y} r={r} fill="url(#earthShade)" />
  </g>
);

export const Defs: React.FC = () => (
  <defs>
    <radialGradient id="earthShade" cx="35%" cy="35%" r="75%">
      <stop offset="55%" stopColor="#000" stopOpacity={0} />
      <stop offset="100%" stopColor="#000" stopOpacity={0.55} />
    </radialGradient>
    <radialGradient id="sunGlow">
      <stop offset="40%" stopColor={C.sun} stopOpacity={0.55} />
      <stop offset="100%" stopColor={C.sun} stopOpacity={0} />
    </radialGradient>
    <radialGradient id="sunBody" cx="40%" cy="40%">
      <stop offset="0%" stopColor={C.sunCore} />
      <stop offset="70%" stopColor={C.sun} />
      <stop offset="100%" stopColor="#e0702a" />
    </radialGradient>
    <radialGradient id="cme">
      <stop offset="0%" stopColor={C.rose} stopOpacity={0.75} />
      <stop offset="70%" stopColor={C.rose} stopOpacity={0.35} />
      <stop offset="100%" stopColor={C.red} stopOpacity={0} />
    </radialGradient>
    <filter id="blur8"><feGaussianBlur stdDeviation="8" /></filter>
  </defs>
);

// --- short loop clips (clip 1–4 of STORYBOARD_animationen_videos.md) ---
/** Clips are written in "story frames" (90 = 6 s at 15 fps) and played SLOW times slower so captions can be read. */
export const SLOW = 2;
export const LOOP_FRAMES = 90 * SLOW;
export const useStoryFrame = () => useCurrentFrame() / SLOW;

/** Fixed kicker + title top left. */
export const ClipHeader: React.FC<{ kicker: string; title: string }> = ({ kicker, title }) => (
  <div style={{ position: "absolute", left: 80, top: 64, fontFamily: FONT }}>
    <div style={{ color: C.beige, fontSize: 22, fontWeight: 700, letterSpacing: 6 }}>{kicker.toUpperCase()}</div>
    <div style={{ color: C.ink, fontSize: 52, fontWeight: 700, marginTop: 8 }}>{title}</div>
  </div>
);

/** Caption bottom left for one beat: what happens (bold) + why (one line). from/to in story frames. */
export const Caption: React.FC<{ from: number; to: number; title: string; sub?: string; color?: string }> =
  ({ from, to, title, sub, color = C.ink }) => {
    const f = useStoryFrame();
    if (f < from || f >= to) return null;
    const ins = ramp(f, from, from + 4, Easing.out(Easing.cubic));
    return (
      <div style={{ position: "absolute", left: 56, top: 846, padding: "18px 26px", borderRadius: 14, fontFamily: FONT,
        background: "rgba(7,8,12,0.78)", opacity: ins * (1 - ramp(f, to - 4, to)), transform: `translateY(${(1 - ins) * 16}px)` }}>
        <div style={{ color, fontSize: 46, fontWeight: 700 }}>{title}</div>
        {sub && <div style={{ color: C.ink2, fontSize: 30, marginTop: 10 }}>{sub}</div>}
      </div>
    );
  };
