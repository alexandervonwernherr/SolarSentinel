"""Cut the Kling master clip into clip 1 and clip 2 and add captions that stay on screen.

Run with an interpreter that has PyAV + Pillow (e.g. ComfyUI's python_embeded):
    python cut.py <source.mp4> <out_dir>
Times are seconds in the source clip (Kling v3 master, 22 s). The satellite blinks at 10.5 s,
so both clips contain it. The particle burst at 2.5-3.6 s looked wrong and is replaced by a dissolve.
"""
import sys
import av
from PIL import Image, ImageDraw, ImageFont

FADE = 0.4      # seconds for a caption to fade in
SKIP = (2.42, 3.67)  # source span replaced by a dissolve between its two edge frames
DISSOLVE = 10   # frames of that dissolve

CLIPS = {
    # name: (start, end, [(source time the line appears, text), ...])
    "clip1": (0.0, 11.0, [(2.4, "Particles: minutes–hours"), (4.0, "CME: 1–3 days"), (9.5, "L1: 15–60 min warning")]),
    "clip2": (10.0, 22.05, [(10.0, "L1: 15–60 min warning"), (13.0, "Bz north: no connection"),
                            (16.0, "Bz south: fields connect"), (18.5, "Storm: Kp rises")]),
}


def overlay(img, lines, t, font):
    """Draw every line whose time has come, top left, fading in; earlier lines stay."""
    base = img.convert("RGBA")
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    s = base.height / 480  # scale with resolution
    x, y, step = int(24 * s), int(20 * s), int(30 * s)
    shown = [(t0, text) for t0, text in lines if t > t0]
    if shown:  # dark box behind the list so it stays readable over the bright Sun
        wmax = max(d.textlength(text, font=font) for _, text in shown)
        pad = int(10 * s)
        d.rounded_rectangle((x - pad, y - pad, x + wmax + pad, y + len(shown) * step), radius=pad, fill=(0, 0, 0, 120))
    for k, (t0, text) in enumerate(lines):
        a = min(1.0, max(0.0, (t - t0) / FADE))
        if a == 0:
            continue
        yy = y + k * step
        sh = max(1, int(s))
        d.text((x + sh, yy + sh), text, font=font, fill=(0, 0, 0, int(200 * a)))  # shadow for contrast
        d.text((x, yy), text, font=font, fill=(255, 255, 255, int(255 * a)))
    return Image.alpha_composite(base, layer).convert("RGB")


def frames(src):
    """Yield (source time, image) with the SKIP span replaced by a short dissolve."""
    inp = av.open(src)
    vs = inp.streams.video[0]
    tb = vs.time_base
    a = None
    for f in inp.decode(video=0):
        t = float(f.pts * tb)
        img = f.to_image()
        if t < SKIP[0]:
            a = (t, img)
            yield t, img
        elif t < SKIP[1]:
            continue
        else:
            if a is not None:  # first frame after the skip: dissolve from the last frame before it
                t0, im0 = a
                for k in range(1, DISSOLVE + 1):
                    yield t0 + (t - t0) * k / (DISSOLVE + 1), Image.blend(im0, img, k / (DISSOLVE + 1))
                a = None
            yield t, img
    inp.close()


def cut(src, out_dir):
    probe = av.open(src)
    vs = probe.streams.video[0]
    fps, w, h = vs.average_rate, vs.width, vs.height
    probe.close()
    font = ImageFont.truetype("segoeuib.ttf", int(20 * h / 480))
    for name, (start, end, lines) in CLIPS.items():
        out = av.open(f"{out_dir}/{name}.mp4", "w")
        st = out.add_stream("libx264", rate=fps)
        st.width, st.height, st.pix_fmt = w, h, "yuv420p"
        st.options = {"crf": "16"}
        n = 0
        for t, img in frames(src):
            if t < start - 1e-6 or t >= end:
                continue
            for p in st.encode(av.VideoFrame.from_image(overlay(img, lines, t, font))):
                out.mux(p)
            n += 1
        for p in st.encode():
            out.mux(p)
        out.close()
        assert n > 0, f"{name}: no frames in {start}-{end}"
        print(f"{name}: {n} frames, {n / float(fps):.2f} s (audio dropped)")


if __name__ == "__main__":
    cut(sys.argv[1], sys.argv[2])
