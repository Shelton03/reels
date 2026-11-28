"""Render a 1080x1920 score-story Reel from a JSON spec.

Usage: python3 render.py spec.json out.mp4

Spec fields:
  handle   "@nbyayyy"
  league   "NBA" (small tag above the score)
  accent   "#98002E" (winner colour)
  hook     big opening line, 1-3 short lines separated by \n
  score    optional {"left": ["MIA", 108], "right": ["NYK", 105], "status": "FINAL"}
           leave it out for news, previews and stat posts
  tag      optional small label above the hook, e.g. "BREAKING", "TONIGHT", "STAT OF THE NIGHT"
  lines    up to 4 short stat lines
  punch    closing line
"""
import json, math, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
ANTON = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
INTER = os.path.join(HERE, "fonts", "Inter.ttf")


def font(path, size, weight=None):
    f = ImageFont.truetype(path, size)
    if weight is not None:
        try:
            f.set_variation_by_axes([14 if size < 40 else 32, weight])
        except Exception:
            try:
                f.set_variation_by_axes([weight])
            except Exception:
                pass
    return f


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = max(0.0, min(1.0, x))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def fit(draw, text, fpath, max_w, start, minimum=40):
    s = start
    while s > minimum:
        f = font(fpath, s)
        if draw.textlength(text, font=f) <= max_w:
            return f
        s -= 4
    return font(fpath, minimum)


def render(spec, out):
    accent = hex2rgb(spec.get("accent", "#e4472b"))
    bg = (10, 11, 15)
    hook = spec["hook"].upper().split("\n")
    lines = spec.get("lines", [])[:4]
    punch = spec.get("punch", "").upper()
    sc = spec.get("score")
    tag = (spec.get("tag") or "").upper()

    # timeline (seconds)
    t_hook = 0.0
    t_score = 1.6
    t_lines = 2.8 if sc else 1.6
    step = 1.1
    t_punch = t_lines + step * len(lines) + 0.3
    dur = t_punch + 2.6
    n = int(dur * FPS)

    tmp = os.path.join(os.path.dirname(os.path.abspath(out)) or ".", "_frames")
    os.makedirs(tmp, exist_ok=True)
    for old in os.listdir(tmp):
        os.remove(os.path.join(tmp, old))

    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    hook_fonts = [fit(probe, l, ANTON, W - 140, 190) for l in hook]
    hook_size = min(f.size for f in hook_fonts)
    hook_font = font(ANTON, hook_size)
    score_font = font(ANTON, 200)
    abbr_font = font(ANTON, 86)
    tag_font = font(INTER, 34, 700)
    line_font = font(INTER, 54, 700)
    punch_font = fit(probe, punch, ANTON, W - 140, 120) if punch else None
    handle_font = font(INTER, 36, 600)

    for i in range(n):
        t = i / FPS
        img = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(img)

        # accent band that sweeps in from the left behind the hook
        band = ease_out((t - t_hook) / 0.45)
        d.rectangle([0, 150, int(W * band), 150 + 18], fill=accent)
        if tag and band > 0.5:
            tw = d.textlength(tag, font=tag_font)
            d.rectangle([70, 92, 70 + tw + 36, 92 + 52], fill=accent)
            d.text((88, 99), tag, font=tag_font, fill=(255, 255, 255))

        # hook
        y = 230
        for k, l in enumerate(hook):
            p = ease_back((t - (t_hook + 0.12 * k)) / 0.5)
            if p <= 0:
                y += int(hook_size * 1.08)
                continue
            x = 70 - int((1 - min(p, 1)) * 120)
            d.text((x, y), l, font=hook_font, fill=(255, 255, 255))
            y += int(hook_size * 1.08)
        hook_bottom = y

        # score block
        sp = ease_out((t - t_score) / 0.6) if sc else 0
        if sp > 0:
            top = max(hook_bottom + 60, 760)
            box_h = 440
            d.rectangle([60, top, W - 60, top + box_h], fill=(22, 24, 31))
            d.rectangle([60, top, 60 + 12, top + box_h], fill=accent)
            d.text((100, top + 24), (spec.get("league", "") + "  ·  " + sc.get("status", "FINAL")).strip(" ·"),
                   font=tag_font, fill=(150, 154, 166))
            count = ease_out((t - t_score) / 0.9)
            (la, lv), (ra, rv) = sc["left"], sc["right"]
            lnum, rnum = str(int(round(lv * count))), str(int(round(rv * count)))
            for cx, ab, num, win in ((W * 0.3, la, lnum, lv > rv), (W * 0.7, ra, rnum, rv > lv)):
                aw = d.textlength(ab, font=abbr_font)
                d.text((cx - aw / 2, top + 80), ab, font=abbr_font, fill=(200, 202, 210))
                nw = d.textlength(num, font=score_font)
                d.text((cx - nw / 2, top + 170), num, font=score_font,
                       fill=accent if win else (235, 235, 235))
            dw = d.textlength("–", font=abbr_font)
            d.text((W / 2 - dw / 2, top + 250), "–", font=abbr_font, fill=(110, 114, 126))
            lines_top = top + box_h + 70
        elif sc:
            lines_top = 1160
        else:
            lines_top = max(hook_bottom + 90, 820)

        # stat lines
        for k, l in enumerate(lines):
            p = ease_out((t - (t_lines + step * k)) / 0.4)
            if p <= 0:
                continue
            yy = lines_top + k * 100 + int((1 - p) * 30)
            d.rectangle([70, yy + 14, 70 + 14, yy + 14 + 40], fill=accent)
            col = tuple(int(c * p + bg[j] * (1 - p)) for j, c in enumerate((240, 240, 240)))
            lf = line_font if d.textlength(l, font=line_font) <= W - 190 else fit(d, l, INTER, W - 190, 54, 34)
            d.text((112, yy), l, font=lf, fill=col)

        # punchline
        if punch_font:
            p = ease_back((t - t_punch) / 0.5)
            if p > 0:
                ph = punch_font.size + 60
                py = H - 330
                scale_w = int((W - 120) * min(p, 1.0))
                d.rectangle([60, py, 60 + scale_w, py + ph], fill=accent)
                if p >= 0.6:
                    tw = d.textlength(punch, font=punch_font)
                    d.text(((W - tw) / 2, py + 22), punch, font=punch_font, fill=(255, 255, 255))

        # handle
        hw = d.textlength(spec["handle"], font=handle_font)
        d.text(((W - hw) / 2, H - 120), spec["handle"], font=handle_font, fill=(120, 124, 136))

        img.save(os.path.join(tmp, f"{i:05d}.png"))

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"),
        "-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate=44100",
        "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", "-movflags", "+faststart", out,
    ], check=True)
    # cover frame for checking
    Image.open(os.path.join(tmp, f"{n - 1:05d}.png")).save(out.rsplit(".", 1)[0] + "_cover.png")
    return dur


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    d = render(spec, sys.argv[2])
    print(f"rendered {sys.argv[2]} ({d:.1f}s)")
