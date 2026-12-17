"""Clip 3 (grid): Omni clip + captions, the blackout held 1.5 s, and a version that ends on the 'with warning' frame.

    python clip3.py <omni.mp4> <F5b.jpg> <out_dir>
Times are seconds in the Omni clip (8 s). Captions use the same look as cut.py.
"""
import sys
import av
from PIL import Image, ImageFont
from cut import overlay

LINES = [(1.5, "Aurora: currents in long power lines"), (3.5, "Transformer overheats"), (6.8, "Blackout without warning")]
END = [(0.0, "With a 1-hour warning: the grid is prepared, lights stay on")]
HOLD, XFADE, TAIL = 1.5, 0.5, 3.5  # seconds: blackout freeze, dissolve to F5b, F5b on screen


def write(path, frames, fps, w, h):
    out = av.open(path, "w")
    st = out.add_stream("libx264", rate=fps)
    st.width, st.height, st.pix_fmt = w, h, "yuv420p"
    st.options = {"crf": "16"}
    n = 0
    for img in frames:
        for p in st.encode(av.VideoFrame.from_image(img)):
            out.mux(p)
        n += 1
    for p in st.encode():
        out.mux(p)
    out.close()
    print(f"{path}: {n} frames, {n / float(fps):.2f} s (audio dropped)")


def main(src, f5b, out_dir):
    inp = av.open(src)
    vs = inp.streams.video[0]
    fps, w, h = vs.average_rate, vs.width, vs.height
    src_frames = [(float(f.pts * vs.time_base), f.to_image()) for f in inp.decode(video=0)]
    inp.close()
    font = ImageFont.truetype("segoeuib.ttf", int(20 * h / 480))
    t_end = src_frames[-1][0]
    body = [overlay(img, LINES, t, font) for t, img in src_frames]
    hold = [body[-1]] * round(HOLD * float(fps))
    write(f"{out_dir}/clip3.mp4", body + hold, fps, w, h)

    calm = Image.open(f5b).convert("RGB").resize((w, h))
    last_raw = src_frames[-1][1]
    k = round(XFADE * float(fps))
    fade = [Image.blend(last_raw, calm, (i + 1) / (k + 1)) for i in range(k)]
    tail = [overlay(calm, END, i / float(fps) + 0.01, font) for i in range(round(TAIL * float(fps)))]
    write(f"{out_dir}/clip3_with_warning.mp4", body + hold + fade + tail, fps, w, h)
    assert t_end > 7, "unexpected source length"


if __name__ == "__main__":
    main(*sys.argv[1:4])
