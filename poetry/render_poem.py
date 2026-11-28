"""Render a poetry Reel with Poem Press in headless Chromium, then mix audio with ffmpeg.

Usage:
  python3 poetry/render_poem.py --poem poem.txt --look type --out out.mp4 \
      [--photo bg.jpg | --photo clip.mp4] [--voice voice.ogg] [--music track.mp3] [--handle @k.arm_ainc]

--photo takes a photo or a video. A video is converted to a muted, vertical 720x1280
VP9 clip first (headless Chromium can't play H.264), then loops behind the poem.

poem.txt: an optional first line "# Title", then the poem. Blank lines are stanza breaks.
look: book | type | night
"""
import argparse, asyncio, base64, json, os, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_CSS = """
@font-face{font-family:"EB Garamond";src:url("fonts/EBGaramond.ttf");font-style:normal;font-weight:400 800}
@font-face{font-family:"EB Garamond";src:url("fonts/EBGaramond-Italic.ttf");font-style:italic;font-weight:400 800}
@font-face{font-family:"Special Elite";src:url("fonts/SpecialElite.ttf");font-style:normal;font-weight:400}
@font-face{font-family:"Cormorant Garamond";src:url("fonts/Cormorant.ttf");font-style:normal;font-weight:300 700}
@font-face{font-family:"Cormorant Garamond";src:url("fonts/Cormorant-Italic.ttf");font-style:italic;font-weight:300 700}
"""


VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".3gp"}


def is_video(path):
    if os.path.splitext(path)[1].lower() in VIDEO_EXT:
        return True
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=codec_name:format=format_name", "-of", "json", path],
                         capture_output=True, text=True).stdout
    return "mjpeg" not in out and "png" not in out and "image2" not in out and '"codec_name"' in out


def prepare_video(src, dst, max_seconds=90):
    """Fill a 9:16 frame (centre crop), drop audio, re-encode as VP9 so Chromium can play it."""
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", src, "-t", str(max_seconds), "-an",
        "-vf", "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=30",
        "-c:v", "libvpx-vp9", "-b:v", "2M", "-deadline", "realtime", "-cpu-used", "8", dst,
    ], check=True)
    return dst


def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)["format"]["duration"])


async def record(poem_text, look, photo, spl, handle):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto("file://" + os.path.join(HERE, "index.html"))
        await page.add_style_tag(content=FONT_CSS)
        await page.evaluate("""async () => {
            for (const f of ['400 40px "EB Garamond"','italic 400 40px "EB Garamond"','40px "Special Elite"',
                             'italic 500 40px "Cormorant Garamond"','500 40px "Cormorant Garamond"'])
                await document.fonts.load(f);
        }""")
        await page.fill("#poems", poem_text)
        await page.dispatch_event("#poems", "input")
        await page.fill("#handle", handle)
        await page.dispatch_event("#handle", "input")
        await page.evaluate("v => { const s = document.querySelector('#spl'); s.value = v; s.dispatchEvent(new Event('input')); }", str(spl))
        await page.click("#fmt button[data-v=reel]")
        await page.click(f"#look button[data-v={look}]")
        if photo:
            await page.set_input_files("#media", photo)
            if photo.endswith(".webm"):
                await page.wait_for_function("document.querySelector('#clipv').readyState >= 2", timeout=60000)
            await page.wait_for_timeout(1200)
        await page.click("#recBtn")
        await page.wait_for_selector("#out video", timeout=300000)
        b64 = await page.evaluate("""async () => {
            const v = document.querySelector('#out video');
            const blob = await (await fetch(v.src)).blob();
            return await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(fr.result.split(',')[1]); fr.readAsDataURL(blob); });
        }""")
        await browser.close()
        if errors:
            raise RuntimeError("page errors: " + "; ".join(errors))
        return base64.b64decode(b64)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--poem", required=True)
    ap.add_argument("--look", default="type", choices=["book", "type", "night"])
    ap.add_argument("--photo")
    ap.add_argument("--voice")
    ap.add_argument("--music")
    ap.add_argument("--handle", default="@k.arm_ainc")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    poem = open(a.poem, encoding="utf-8").read().strip()
    n_lines = sum(1 for l in poem.splitlines() if l.strip() and not l.lstrip().startswith("#"))
    spl = 2.6
    if a.voice:
        # Let the lines appear at the pace of the reading.
        spl = max(1.2, min(6.0, (probe_duration(a.voice) - 2.5) / max(1, n_lines)))

    with tempfile.TemporaryDirectory() as td:
        bg = a.photo
        if bg and is_video(bg):
            bg = prepare_video(bg, os.path.join(td, "bg.webm"))
        raw = asyncio.run(record(poem, a.look, bg, round(spl, 1), a.handle))
        src = os.path.join(td, "raw.webm")
        open(src, "wb").write(raw)
        dur = probe_duration(src) if raw else 0
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", src]
        if a.voice and a.music:
            cmd += ["-i", a.voice, "-stream_loop", "-1", "-i", a.music, "-filter_complex",
                    "[1:a]volume=1.0,adelay=300|300[v];[2:a]volume=0.12,afade=t=in:d=1.5[m];"
                    f"[v][m]amix=inputs=2:duration=longest:normalize=0,afade=t=out:st={max(0, dur - 2):.2f}:d=2[a]",
                    "-map", "0:v", "-map", "[a]"]
        elif a.voice:
            cmd += ["-i", a.voice, "-filter_complex", "[1:a]adelay=300|300[a]", "-map", "0:v", "-map", "[a]"]
        elif a.music:
            cmd += ["-stream_loop", "-1", "-i", a.music, "-filter_complex",
                    f"[1:a]volume=0.35,afade=t=in:d=1.5,afade=t=out:st={max(0, dur - 2.5):.2f}:d=2.5[a]",
                    "-map", "0:v", "-map", "[a]"]
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100", "-map", "0:v", "-map", "1:a"]
        cmd += ["-t", f"{dur:.2f}", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", a.out]
        subprocess.run(cmd, check=True)
    print(f"rendered {a.out} ({probe_duration(a.out):.1f}s, pace {spl:.1f}s/line)")


if __name__ == "__main__":
    main()
