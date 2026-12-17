# AI animation – prompts to copy

Order: **NB3 → NB3 frames → Omni** (Veo 3.1 Fast/Quality left Flow on 5 Dec 2026; use Omni Flash 1.2 in Flow, start + end frame, 3–10 s).
Every prompt is in English (the models work better that way). Never ask for text in the picture: labels go on top in PowerPoint.

## How to make one 8-second clip

1. **Storyline:** one message per clip, exactly one action. Write down the start state, the end state and the one change between them.
2. **Style frame (once per film):** NB3 makes F0, the master look. Every later frame references F0, so all clips share one style.
3. **Start and end frame:** NB3, same style as F0, 16:9, no text. The end frame of clip N is the start frame of clip N+1, so the clips join seamlessly.
4. **Check the frames:** physics correct? Same style and camera? Fix in NB3 ("same image, change only …"), never in the video tool.
5. **Omni Flash 1.2 in Flow:** frames to video, upload start and end frame, set the length to 8 s (10 s max with an end frame). The prompt has three parts: the action (what moves), the camera (static / slow pull-back), and a style lock ("keep exactly the style of the start and end frame, not smoke, no text").
6. **Generate 3–5 attempts:** look at the beginning, middle and end of each and pick the clearest one.
7. **Save and label:** `clipN.mp4` in this folder; labels and arrows go on top in PowerPoint.

## Frames overview

| Frame | What it shows | Used as |
|---|---|---|
| F0 | Overall scene: Sun – L1 – Earth | Style for everything |
| F1 | Sun close-up, calm | Start clip 1 |
| F2 | Overall scene, CME just leaving the Sun | End clip 1 = start clip 2 |
| F3 | Earth close-up, CME cloud arriving | End clip 2 = start clip 3 |
| F4 | Earth with aurora, ground stations glowing | End clip 3 = start clip 4 |
| F5a / F5b | Town under aurora: dark / lit | End clip 4 (two versions) |

---

## Step 1 · NB3: style image F0 (make this one first, it decides the look)

```
Wide cinematic side view of space, 16:9. On the far left the Sun, large and glowing, with fine magnetic loops on its surface. On the far right the Earth, small, half in night, its magnetic field shown as faint glowing field lines around it. In between, slightly closer to Earth, a small spacecraft with solar panels. Deep navy night sky with faint stars. Warm amber and gold light from the Sun, soft glow, painterly semi-realistic illustration, calm and clear composition with a lot of empty space. No text, no labels, no logos.
```

If the picture is good: save it as `F0.png`. Every following step uploads **F0 as the reference**.

## Step 2 · NB3: frames F1–F5 (upload F0 as reference each time)

**F1 – Sun close-up, calm**
```
Same style, light and colours as the reference image. Close-up of the Sun from the reference, filling most of the frame. Large twisted magnetic loops arch over the surface, glowing amber, tense but still calm. Deep navy space at the right edge. No text.
```

**F2 – CME leaving the Sun (overall scene)**
```
Exactly the reference image, same composition. Change only this: a bright flash on the Sun and a large glowing cloud of plasma (coronal mass ejection) bursting out of the Sun towards the right, towards the Earth. No text.
```

**F3 – Earth close-up, cloud arriving**
```
Same style as the reference image. Close-up of the Earth from the reference, its glowing magnetic field like a bubble around it. From the left a large, glowing amber plasma cloud is about to hit the magnetic bubble. Night side of Earth with city lights. No text.
```

**F4 – Earth with aurora, ground stations**
```
Same image as the previous frame (upload F3), same camera. Change: the Earth's magnetic field lines on the front side have snapped together with the cloud's field lines like two magnets locking, and are dragged back into a long tail behind the Earth that glows brightly, charged and overloaded. From the tail, energy discharges along the field lines to both poles: soft green and red aurora ovals lie directly on the atmosphere around the north and south poles. About a dozen small glowing points spread over the northern continents, like measuring stations lighting up. No text.
```

**F5a – town under aurora, blackout**
```
Same style and colours as the reference image. Night landscape seen from slightly above: long high-voltage power lines run across hills to a small town, a large transformer station in front glows hot orange and sparks. The sky is full of bright green aurora. The town is dark, the lights are out. No text.
```

**F5b – the same town, warned and safe**
```
Exactly the same image as F5a (upload it), same camera. Change only this: the transformer is calm and not glowing, the town lights are on, the aurora is still in the sky. Peaceful mood. No text.
```

## Step 3 · Omni: one run per clip ("Frames to Video": start frame + end frame)

**Clip 1 · birth of a storm** · start F1, end F2 · 8 s
```
The magnetic loops on the Sun twist tighter and tighter, then snap. A bright flash, and a huge glowing plasma cloud bursts out towards the right. The camera slowly pulls back to the wide view of Sun, spacecraft and Earth. Keep exactly the illustrated style and colors of the start and end frame. The plasma cloud is a glowing, translucent bubble laced with fine magnetic field lines, not smoke, not fire, not an explosion. Slow, cinematic, no text.
```

**Clip 1 · NEW camera version (Karl, 15 Dec)** · start F1n, end F2n (= title image without text) · 8–10 s

F1n (NB3, upload the title image as reference):
```
Same style, lighting and colors as the uploaded image, but a different camera position: close to the Sun. The Sun is large on the left, with bright plasma arcs (prominences) rising from its surface. Far away on the right, the Earth is small with its blue magnetic field lines, and a tiny spacecraft sits between them, close to the Earth. Dark space, wide 16:9. No text, no numbers, no labels.
```

F2n (NB3, upload the title image):
```
Exactly the same image, but remove all text, the title, the subtitle, the number bar at the bottom and the thin lines. Keep everything else unchanged.
```

Omni (start F1n, end F2n):
```
The camera starts near the Sun: a bright plasma arc on the surface rises, twists and slowly lifts off as a translucent, glowing cloud of plasma laced with fine field lines. Then the camera makes one smooth, sweeping panorama move towards the Earth, ending just behind and above the Earth as if looking over its shoulder back towards the Sun. During the move the Sun becomes small and far away, while the Earth and the spacecraft become large. The plasma cloud travels towards the viewer, past the spacecraft and towards the Earth; it stays clearly visible but does not fill the frame. The spacecraft stays in place and does not move with the cloud. No fire, no explosion, no flash, no text.
```

Lessons from the first Omni run (15 Dec, AI Studio, ~0.14 $, 6 s, 640×360): the flux-rope cloud looks great, but the Sun jumps from a textured orange disc (F1n) to a white glare star (title image) within half a second, and the cloud fades out at the spacecraft. Fixes:

F2n v2 (NB3, upload the title image and F1n):
```
Exactly the same composition as the first image (title image), but remove all text, the title, the subtitle, the number bar and the thin lines. Change the Sun: no white glare and no lens flare; it is a smaller but clearly visible orange disc with the same textured surface and plasma arcs as in the second image. Replace the satellite dishes in the bottom right with a small plain white measuring hut with a short mast. Keep everything else unchanged.
```

Omni v2 (start F1n, end F2n v2, 10 s, highest resolution offered, at least 720p):
```
One single continuous shot, no cuts. 0–3 s: a bright plasma arc on the Sun's edge rises, twists and lifts off as a translucent cloud laced with fine glowing field lines. 3–10 s: the camera slowly and smoothly sweeps towards the Earth, ending just behind and above the Earth, looking back at the Sun. The Sun shrinks gradually and keeps its orange textured look the whole time. The cloud keeps travelling the whole way: it passes the spacecraft, which stays in place, and reaches the Earth's blue magnetic field at the very end. Same photorealistic style throughout. No fire, no explosion, no flash, no text.
```

**Clip 1–3 in one · Kling 4.5 on Higgsfield** (Frames mode, start F1n, end F4 in the photoreal F1n style, 15 s, 480p draft first, then 1080p)
```
One continuous shot in the photorealistic style of the start frame, no cuts. Smooth, slow camera with gentle easing.
0–4 s: Wide view as in the start frame. A bright plasma arc on the Sun's right edge rises, twists and slowly lifts off as a translucent cloud laced with fine glowing orange magnetic field lines. Camera holds still.
4–9 s: The camera slowly glides towards the Earth. The Sun shrinks into the distance and stays orange. The cloud expands and travels towards the Earth; it passes the small spacecraft near the Earth, which stays in place and briefly glows as it measures.
9–13 s: The cloud reaches the Earth's blue magnetic field and pushes it in on the sunward side. The orange and blue field lines lock together like magnets. They are dragged into the long tail behind the Earth, which glows brighter and brighter as it charges up.
13–15 s: The tail overloads and releases its energy along the field lines to both poles. Green and red aurora ovals light up around the poles, and small measuring huts on the continents glow one after another. The camera eases to a stop on the end frame.
No fire, no explosion, no flash, no text.
```

**Clip 1–3 in one · Kling 4.5 v2 with captions** (16 Dec, physics checked by a reviewer) · start F1n, end F4 new, 20 s, 1080p

Prompt:
```
One continuous cinematic shot in the photorealistic style of the start frame, no cuts. Slow, smooth camera with gentle easing. Short on-screen captions in a clean white sans-serif font, bottom center, one at a time; each fades in and out. Spell every caption exactly as written. No other text, no arrow symbols. No text on screen after 18 s.

0–3 s: Wide view as in the start frame. On the right edge of the Sun a bright plasma arc rises, twists and lifts off as a pale orange, translucent mist bubble, smooth like a soap bubble, slowly swelling, laced with fine glowing orange field lines. At the same moment a thin stream of tiny bright particles shoots ahead towards the Earth. Caption: "Particles: minutes"

3–7 s: The camera glides slowly towards the Earth; the Sun shrinks and leaves the frame on the left. The bubble travels much more slowly than the particles. Caption: "CME: 1–3 days". The bubble is thin and see-through; it washes over the small silver spacecraft with solar panels, which stays sharp in front of the haze, a light on it blinks once. Caption: "L1: 15–60 min warning". The spacecraft drifts out of frame before 7 s.

7–10 s: The front of the bubble reaches the Earth's blue magnetic field. Bright beads of light travel along the blue lines on the Earth's sunward side from the bottom to the top of the frame (north), and along the orange lines in the front of the bubble also from bottom to top. Same direction: the lines do not join, the bubble flows around the Earth's field. Caption: "Bz north: no connection"

10–14 s: The rear of the bubble arrives. Its beads of light travel along the orange lines from the top to the bottom of the frame (south), opposite to the blue lines. Where they touch, orange and blue lines snap together and join into one line. The joined lines are carried over the north and south poles into the long tail behind the Earth, which glows brighter and brighter. Caption: "Bz south: fields connect"

14–20 s: The tail overloads and releases its energy along the field lines to both poles. Bright green aurora ovals with a red glow above them light up around both poles. Small white measuring huts at mid-latitudes, away from the aurora, glow one after another. Caption: "Storm: Kp rises", gone by 18 s. The camera eases to a stop exactly on the end frame.
```

Negative prompt (if Higgsfield offers the field):
```
fire, flames, flamethrower, explosion, sparks, smoke, arrows, garbled text, extra text, logos
```

If the captions come out garbled: remove the caption sentences and the caption line at the top, add "no text, no letters" and put the same captions on top in PowerPoint.

**Clip 1+2 master · Kling 4.5 v3 · LAST ATTEMPT** (16 Dec, reviewed) · start F1n, end F4 new, duration exactly 22 s (not auto), 1080p, no text in the video (captions are added in editing with `edit/cut.py`). Events are written ~2 s early on purpose: Kling ran 2–3 s late last time, and the last 4 s are a buffer.
```
One continuous cinematic shot, 22 seconds, in the photorealistic style of the start frame, no cuts. Smooth, slow camera with gentle easing. No text, no letters, no numbers, no captions anywhere in the video.

0–2 s: Wide view exactly as in the start frame, camera still. Immediately, in the first second, a bright plasma arc tears off the right edge of the Sun and becomes a pale orange, translucent mist bubble, smooth like a soap bubble, laced with fine glowing orange field lines. At the same moment a broad, dense spray of hundreds of brilliant white points of light crosses the whole frame in one second and flashes past the spacecraft and the Earth while the bubble is still at the Sun.

2–9 s: The camera glides slowly towards the Earth; the Sun shrinks and leaves the frame on the left. The bubble expands and travels slowly towards the Earth.

9–12 s: At 9 s the camera stops completely, locked off. The small silver spacecraft with solar panels is in the center of the frame, sharp, with the Earth and its blue magnetic field clearly visible behind it on the right. Only the spacecraft's light moves: as the front edge of the bubble reaches it, the light blinks once brightly at 10 s. The camera starts moving again at 12 s.

12–14 s: The camera moves on towards the Earth; the spacecraft drifts out of frame on the left. The bubble reaches the Earth's blue magnetic field. Bright beads of light run along the blue lines on the Earth's sunward side from the bottom to the top of the frame, and along the orange lines in the bubble also from bottom to top: the same direction. The orange lines flow around the outside of the blue boundary like water around a stone and stream away behind the Earth. A clear dark gap always separates orange and blue. The only line in front of the Earth is the blue boundary.

14–16 s: Then the lines inside the cloud flip: their beads run from top to bottom, opposite to the blue lines. In front of the Earth the orange and blue lines snap together into an X and join. The joined half-orange, half-blue lines are dragged over both poles into the long tail behind the Earth, which glows brighter and brighter.

16–18 s: The tail releases its energy: one bright white flash runs from the tail along the field lines to both poles. Thick, bright green aurora rings, wide enough to cover the top and bottom quarter of the globe, light up with a red glow above them. Bright white dots light up one after another across Europe, halfway between the aurora and the equator. A soft, wide twilight gradient separates day and night, no sharp edge.

18–22 s: Nothing new happens; the aurora stays bright while the camera eases to a stop exactly on the end frame.
```
Negative prompt (only if Higgsfield shows the field): `fire, flames, flamethrower, explosion, smoke, arrows, text, letters, captions, logos, watermark`

Settings: duration 22 (never auto), 1080p, 480p draft first if offered, extra L1 keyframe at ~10 s if Frames mode offers mid keyframes. Sound is always generated: mute in editing. If the 2 s hold at L1 does not happen, the blink frame is frozen for 2 s in editing.

**Clip 3 · the grid without warning · Omni Flash 1.2** (17 Dec) · start F5b (calm, lights on), end F5a (sparks, town dark), 8 s, highest resolution, no text (captions in editing)
```
One continuous shot, 8 seconds, static camera, locked off, in exactly the illustrated style, colors and lighting of the start frame. No text.
0–3 s: The green aurora in the sky grows brighter and ripples faster. Faint green-white pulses of electric current run along the power lines from the hills towards the substation in the foreground.
3–6 s: The large transformer in the substation starts to glow orange from inside and vibrates; then bright sparks and small electric arcs jump from its insulators on top, as in the end frame.
6–8 s: The lights of the town in the distance go out, from the nearest houses to the church, within one second. The aurora keeps waving. End exactly on the end frame.
Towers, power lines, houses and hills stay unchanged. No fire, no smoke, no explosion, no people, no text.
```
Captions for editing: "Aurora: currents in long power lines" · "Transformer overheats" · "Blackout without warning". Optional ending: hold F5b for 3 s with "With a 1-hour warning: the grid is prepared, lights stay on".

If Omni turns it into an explosion that fills the screen, use this calmer version (start F1, end F1, 5 s, no camera move; the pull-back to F2 is done in PowerPoint as a zoom/crossfade):
```
Static camera, close-up of the Sun. Very slowly, one magnetic loop above a sunspot stretches and twists, then gently detaches. A small, faint, translucent bubble of glowing plasma drifts slowly to the right and stays small, about one tenth of the frame. Everything else stays calm and unchanged. Keep exactly the illustrated style and colors of the start frame. No explosion, no flash, no fire, no smoke, no text.
```

**Clip 2 · the journey past L1** · start F2, end F3 · 8 s
```
Three things travel from the Sun to the Earth in three clearly separated lanes. Top lane: a thin bright golden beam of light races across in a moment. Middle lane: a stream of small sparkling reddish particles, fast but slower than the light. Bottom lane: a large, slow, glowing plasma cloud. When the cloud passes the small spacecraft, the spacecraft glows briefly as if it measures something. The camera follows the cloud and moves in on the Earth. Smooth, cinematic, no text.
```

Labels for clip 2 (in PowerPoint, on top of the video): **Light · 8 min** (top) · **Particles · 10 min – hours** (middle) · **CME cloud · 1–3 days** (bottom).

**Clip 3 · the magnetic field overloads** · start F3, end F4 · 8 s
```
The plasma cloud hits the Earth's magnetic bubble. Like two magnets with opposite poles, the cloud's field lines and the Earth's field lines snap together and lock. The locked lines are dragged back into the tail behind the Earth, which glows brighter and brighter as it charges up like a stretched rubber band. Then it overloads and discharges: energy rushes along the field lines to both poles, green and red aurora light up, and small measuring stations on the continents start glowing one after another. Steady camera, slow, no text.
```

Labels for clip 3 (PowerPoint): **Bz south: fields lock together** → **Field overloads** → **13 stations measure Kp**.

**Clip 4a · the grid without warning** · start F4, end F5a · 8 s
```
The camera dives from space down through the aurora to a night landscape with high-voltage lines and a town. The aurora flickers, the transformer station glows hotter and sparks, then the town lights go out. Cinematic, no text.
```

**Clip 4b · the grid with warning** · start F4, end F5b · 8 s
```
The camera dives from space down through the aurora to a night landscape with high-voltage lines and a town. The aurora flickers, but the transformer stays calm and the town lights stay on. Calm, cinematic, no text.
```

## Tips

- 3–5 attempts per clip are normal. Stop when the message is clear.
- If a frame looks wrong, fix it in NB3 ("same image, change only …"), not in Omni.
- Labels (Bz north / south, L1, Kp, "13 stations") are added afterwards in PowerPoint.
- Save the results as `clip1.mp4` … `clip4b.mp4` in this folder.
