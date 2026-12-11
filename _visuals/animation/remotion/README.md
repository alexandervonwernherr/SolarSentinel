# Storm animation (Remotion)

Two 15 s clips for the slides, 1920×1080, 30 fps: `../storm_part1.mp4` (Sun → L1) and `../storm_part2.mp4` (on Earth).
Storyboard: scenes 1–3 in `src/Part1.tsx`, 4–6 in `src/Part2.tsx`; colours and helpers in `src/common.tsx`.

```powershell
npm install          # once, needs Node.js
npm run studio       # live preview in the browser
npm run render       # writes both MP4s
```

Scene 3 shows the real Bz at L1 of the 10 May 2024 storm (OMNI, 10-min means). Rebuild it with
`uv run python _visuals/animation/remotion/make_bz.py`.

## Four short loop clips (12 s each)

Storyboard and physics background: `Karl/shadow/STORYBOARD_animationen_videos.md`.
Each clip is written as 90 "story frames" in four beats and played `SLOW` (= 2) times slower, so the caption of
each beat (what happens + why, bottom left) can be read: 180 frames at 15 fps = 12 s, loops.

| Clip | File | Story |
|---|---|---|
| 1 | `src/Knot.tsx` → `clip1_knot_snaps` | the Sun's field twists into a knot and snaps: flare + CME |
| 2 | `src/BzDoor.tsx` → `clip2_bz_door` | Bz north bounces off; Bz south connects, drags the tail, the tail snaps: storm + aurora |
| 3 | `src/GroundCurrent.tsx` → `clip3_ground_current` | ground currents take the power line, a transformer fails; with a warning the switch opens first |
| 4 | `src/History.tsx` → `clip4_history` | 1859 · 1972 · 1989 · 2024 · now: L1 warns about an hour ahead |

```powershell
npm run render:clips   # ../clipN_*.mp4, ../clipN_*.gif (960×540), ../keyframes/clipN_*.png
```

Slower or faster: change `SLOW` in `src/common.tsx`.
