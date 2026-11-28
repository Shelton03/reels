"""Render a 1080x1920 Reel from a JSON spec.

Two styles: "hook" (default) puts one big relatable line under a scoreboard banner;
"stats" is the older stat-list card. Hook-style fields: hook (a sentence), score
(optional, may include left_record / right_record), tag (used when there is no score),
fact (one short grounding fact), punch.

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


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def render_hook(spec, out):
    """Hook-first card: scoreboard banner, one big relatable line, an optional fact, a punch."""
    accent = hex2rgb(spec.get("accent", "#e4472b"))
    bg = (10, 11, 15)
    sc = spec.get("score")
    tag = (spec.get("tag") or "").upper()
    hook = spec["hook"].replace("\n", " ").upper()
    fact = spec.get("fact") or (spec.get("lines") or [None])[0]
    punch = (spec.get("punch") or "").upper()
    items = [x.upper() for x in (spec.get("list") or [])][:4]
    if items and not spec.get("fact"):
        fact = None

    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    # biggest hook size that fits inside the middle area
    max_lines, top_size = (3, 112) if items else (4, 150)
    for size in range(top_size, 60, -6):
        hf = font(ANTON, size)
        hl = wrap(probe, hook, hf, W - 140)
        if len(hl) <= max_lines:
            break
    item_f = None
    if items:
        for size in range(92, 40, -4):
            item_f = font(ANTON, size)
            if all(probe.textlength(x, font=item_f) <= W - 240 for x in items):
                break
    abbr_f, num_f = font(ANTON, 78), font(ANTON, 120)
    small_f, tag_f = font(INTER, 30, 600), font(INTER, 34, 700)
    fact_f = font(INTER, 46, 600)
    punch_f = fit(probe, punch, ANTON, W - 180, 110) if punch else None
    handle_f = font(INTER, 36, 600)

    t_hook = 0.35
    t_items = t_hook + 0.18 * len(hl) + 0.7
    t_fact = t_items + 0.9 * len(items) + (0.2 if items else -0.1)
    t_punch = t_fact + (1.4 if fact else 0.2)
    dur = t_punch + 2.8
    n = int(dur * FPS)
    tmp = os.path.join(os.path.dirname(os.path.abspath(out)) or ".", "_frames")
    os.makedirs(tmp, exist_ok=True)
    for old in os.listdir(tmp):
        os.remove(os.path.join(tmp, old))

    banner_h = 250
    for i in range(n):
        t = i / FPS
        img = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(img)

        # banner slides down
        p = ease_out(t / 0.4)
        by = int(-banner_h + (banner_h + 110) * p)
        d.rectangle([0, by, W, by + banner_h], fill=(22, 24, 31))
        d.rectangle([0, by + banner_h - 10, W, by + banner_h], fill=accent)
        if sc:
            (la, lv), (ra, rv) = sc["left"], sc["right"]
            lrec, rrec = sc.get("left_record", ""), sc.get("right_record", "")
            d.text((70, by + 40), la, font=abbr_f, fill=(255, 255, 255))
            if lrec:
                d.text((72, by + 140), lrec, font=small_f, fill=(150, 154, 166))
            rw = d.textlength(ra, font=abbr_f)
            d.text((W - 70 - rw, by + 40), ra, font=abbr_f, fill=(255, 255, 255))
            if rrec:
                rr = d.textlength(rrec, font=small_f)
                d.text((W - 72 - rr, by + 140), rrec, font=small_f, fill=(150, 154, 166))
            score = f"{lv}  -  {rv}"
            sw = d.textlength(score, font=num_f)
            d.text(((W - sw) / 2, by + 30), score, font=num_f, fill=(255, 255, 255))
            st = (sc.get("status") or "FINAL").upper()
            stw = d.textlength(st, font=small_f)
            d.text(((W - stw) / 2, by + 170), st, font=small_f, fill=(150, 154, 166))
        else:
            label = tag or spec.get("league", "")
            lw = d.textlength(label, font=num_f)
            lf = num_f if lw <= W - 140 else fit(d, label, ANTON, W - 140, 120, 50)
            lw = d.textlength(label, font=lf)
            if tag:
                d.rectangle([(W - lw) / 2 - 30, by + 40, (W + lw) / 2 + 30, by + 44 + int(lf.size * 1.22)], fill=accent)
            d.text(((W - lw) / 2, by + 44), label, font=lf, fill=(255, 255, 255))

        # hook, line by line
        block_h = int(hf.size * 1.08) * len(hl)
        items_h = int(item_f.size * 1.35) * len(items) + 40 if items else 0
        top = 450 + max(0, (800 - block_h - items_h) // 2) - 40
        for k, line in enumerate(hl):
            q = ease_back((t - (t_hook + 0.18 * k)) / 0.45)
            if q <= 0:
                continue
            lw = d.textlength(line, font=hf)
            y = top + k * int(hf.size * 1.08) + int((1 - min(q, 1)) * 60)
            d.text(((W - lw) / 2, y), line, font=hf, fill=(255, 255, 255))
        hook_bottom = top + block_h

        # list items, one at a time
        if items:
            y0 = hook_bottom + 40
            for k, x in enumerate(items):
                q = ease_back((t - (t_items + 0.9 * k)) / 0.4)
                if q <= 0:
                    continue
                yy = y0 + k * int(item_f.size * 1.35)
                xw = d.textlength(x, font=item_f)
                xx = (W - xw) / 2 + int((1 - min(q, 1)) * 80)
                d.rectangle([xx - 44, yy + item_f.size * 0.35, xx - 20, yy + item_f.size * 0.35 + 24], fill=accent)
                d.text((xx, yy), x, font=item_f, fill=(235, 236, 240))
            hook_bottom = y0 + items_h - 40

        # one grounding fact
        if fact:
            q = ease_out((t - t_fact) / 0.4)
            if q > 0:
                fl = wrap(d, fact, fact_f, W - 200)[:2]
                for k, line in enumerate(fl):
                    lw = d.textlength(line, font=fact_f)
                    col = tuple(int(c * q + bg[j] * (1 - q)) for j, c in enumerate((200, 202, 210)))
                    d.text(((W - lw) / 2, hook_bottom + 50 + k * 62), line, font=fact_f, fill=col)

        # punch
        if punch_f:
            q = ease_back((t - t_punch) / 0.5)
            if q > 0:
                ph = punch_f.size + 60
                py = H - 360
                half = int((W - 120) / 2 * min(q, 1.0))
                d.rectangle([W // 2 - half, py, W // 2 + half, py + ph], fill=accent)
                if q >= 0.6:
                    tw = d.textlength(punch, font=punch_f)
                    d.text(((W - tw) / 2, py + 22), punch, font=punch_f, fill=(255, 255, 255))

        hw = d.textlength(spec["handle"], font=handle_f)
        d.text(((W - hw) / 2, H - 140), spec["handle"], font=handle_f, fill=(120, 124, 136))
        img.save(os.path.join(tmp, f"{i:05d}.png"))

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"),
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", "-movflags", "+faststart", out,
    ], check=True)
    Image.open(os.path.join(tmp, f"{n - 1:05d}.png")).save(out.rsplit(".", 1)[0] + "_cover.png")
    return dur


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    d = (render if spec.get("style") == "stats" else render_hook)(spec, sys.argv[2])
    print(f"rendered {sys.argv[2]} ({d:.1f}s)")
