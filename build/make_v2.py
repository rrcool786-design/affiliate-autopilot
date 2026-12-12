#!/usr/bin/env python3
"""Build gelatine_high_trust_v2.mp4: editorial 9:16 reel, calm voice, clean typography."""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = os.path.join(ROOT, "bin", "ffmpeg")
FP = os.path.join(ROOT, "bin", "ffprobe")
BUILD = os.path.join(ROOT, "build")
WORK = os.path.join(BUILD, "v2")
VOICE = os.path.join(WORK, "voice")
IMG = os.path.join(BUILD, "v2img")
F_SERIF = os.path.join(BUILD, "fonts2", "Fraunces-700.ttf")
F_SANS = os.path.join(BUILD, "fonts2", "Inter-600.ttf")
F_SANS_B = os.path.join(BUILD, "fonts2", "Inter-700.ttf")
OUT = os.path.join(ROOT, "gelatine_high_trust_v2.mp4")

W, H = 1080, 1920
FPS = 30
XF = 0.40
PAD = 0.78
RATE = os.environ.get("RATE", "-2%")
VOICE_NAME = "en-US-AvaNeural"

CREAM = (246, 241, 232)
FOREST = (31, 75, 58)
AMBER = (232, 195, 154)

SCENES = [
    dict(img="p1.jpg", zoom="in", seed=11,
         voice="I spent three years buying metabolism pills that I stopped taking in nine days.",
         kicker="The problem",
         cap="Three years of pills\nI stopped taking\nin nine days."),
    dict(img="p2.jpg", zoom="out", seed=23,
         voice="The problem was never willpower. It was the first ten minutes of my morning.",
         kicker="What changed",
         cap="It was never\nwillpower. It was\nthe first ten minutes."),
    dict(img="p4.jpg", zoom="in", seed=31,
         voice="Now I start with warm water, one spoon of plain gelatin, and a squeeze of lemon.",
         kicker="The routine",
         cap="Warm water.\nOne spoon of gelatin.\nA squeeze of lemon."),
    dict(img="p3.jpg", zoom="out", seed=43,
         voice="I drink it before the coffee. That order, not the ingredient, is the whole trick.",
         kicker="The order",
         cap="Before the coffee.\nThat order is\nthe whole trick."),
    dict(img="p5.jpg", zoom="in", seed=57,
         voice="Gelatin is mostly protein, so the mid morning crash is quieter and the snacking stops.",
         kicker="Why it helps",
         cap="Mostly protein.\nThe mid-morning\ncrash is quieter."),
    dict(endcard=True, zoom="still", seed=71,
         voice="The full two minute breakdown is in my bio. It is not a cure, just a calmer start.",
         kicker="Next step",
         cap=""),
]


def run(args):
    p = subprocess.run(args, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(p.stderr[-3000:])
        raise SystemExit("command failed: " + " ".join(args[:6]))


def dur(path):
    p = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(p.stdout.strip())


def wrap(draw, text, font, maxw):
    lines = []
    for para in text.split("\n"):
        words, line = para.split(), ""
        for w in words:
            t = (line + " " + w).strip()
            if draw.textbbox((0, 0), t, font=font)[2] <= maxw or not line:
                line = t
            else:
                lines.append(line)
                line = w
        lines.append(line)
    return lines


def soft_shadow(img, layer, dy=6, blur=12, amount=0.30):
    """Put a soft dark shadow under an RGBA text layer, then the text itself."""
    sh = layer.filter(ImageFilter.GaussianBlur(blur))
    sh.putalpha(sh.split()[3].point(lambda v: int(v * amount)))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, dy))
    out.alpha_composite(layer, (0, 0))
    img.alpha_composite(out)


def text_layer(size, lines, font, x, y, lh, fill=(255, 255, 255, 255)):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    yy = y
    for ln in lines:
        d.text((x, yy), ln, font=font, fill=fill)
        yy += lh
    return layer


def track_layer(size, text, font, x, y, fill, spacing=4):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    xx = x
    for ch in text:
        d.text((xx, y), ch, font=font, fill=fill)
        xx += d.textbbox((0, 0), ch, font=font)[2] + spacing
    return layer


def build_overlay(idx, scene, total):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = 84
    inner = W - 2 * m

    # segmented progress bar
    n = total
    gap = 9
    sw = (inner - gap * (n - 1)) / n
    y0 = 92
    for i in range(n):
        x = m + i * (sw + gap)
        col = (255, 255, 255, 235) if i < idx else (255, 255, 255, 70)
        d.rounded_rectangle([x, y0, x + sw, y0 + 5], radius=3, fill=col)

    # brand row
    font_brand = ImageFont.truetype(F_SANS_B, 25)
    d.text((m, y0 + 26), "MORNING HABITS REVIEW", font=font_brand, fill=(255, 255, 255, 190))
    lab = f"{idx:02d} / {total:02d}"
    bw = d.textbbox((0, 0), lab, font=font_brand)[2]
    d.text((W - m - bw, y0 + 26), lab, font=font_brand, fill=(255, 255, 255, 120))

    # kicker + caption
    font_k = ImageFont.truetype(F_SANS_B, 30)
    size = 86
    while size > 56:
        font_c = ImageFont.truetype(F_SERIF, size)
        lines = wrap(d, scene["cap"], font_c, inner)
        if max(d.textbbox((0, 0), l, font=font_c)[2] for l in lines) <= inner:
            break
        size -= 2
    lh = int(size * 1.14)
    block_h = lh * len(lines) + 84
    base_y = 1470 - block_h

    # kicker with accent rule
    d.rounded_rectangle([m, base_y + 6, m + 44, base_y + 10], radius=2, fill=AMBER + (255,))
    kx = m + 58
    k_layer = track_layer(img.size, scene["kicker"].upper(), font_k, kx, base_y - 8, AMBER + (255,))
    soft_shadow(img, k_layer, dy=3, blur=8, amount=0.45)

    c_layer = text_layer(img.size, lines, font_c, m, base_y + 76, lh)
    soft_shadow(img, c_layer, dy=7, blur=14, amount=0.35)

    # bottom micro line
    font_m = ImageFont.truetype(F_SANS, 24)
    d.text((m, H - 190), "Not medical advice  ·  personal experience only", font=font_m,
           fill=(255, 255, 255, 150))
    return img


def build_endcard():
    img = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(img)
    m = 96
    font_sm = ImageFont.truetype(F_SANS_B, 26)
    font_md = ImageFont.truetype(F_SANS, 30)
    font_big = ImageFont.truetype(F_SERIF, 108)
    font_bigger = ImageFont.truetype(F_SERIF, 118)

    # mark
    d.rounded_rectangle([m, 150, m + 74, 150 + 74], radius=22, fill=FOREST + (255,))
    fmark = ImageFont.truetype(F_SERIF, 44)
    d.text((m + 26, 162), "M", font=fmark, fill=CREAM + (255,))
    d.text((m + 98, 158), "MORNING HABITS REVIEW", font=font_sm, fill=(90, 95, 92, 255))
    d.text((m + 98, 192), "Editorial desk  ·  2026", font=font_md, fill=(140, 143, 138, 255))

    d.line([m, 300, W - m, 300], fill=(214, 205, 190, 255), width=2)

    # headline
    y = 470
    for ln in ["The full", "two-minute", "breakdown"]:
        d.text((m, y), ln, font=font_big, fill=(24, 28, 27, 255))
        y += 118
    d.text((m, y + 10), "in my bio", font=ImageFont.truetype(F_SERIF, 92), fill=FOREST + (255,))

    # small card
    cy = 1180
    d.rounded_rectangle([m, cy, W - m, cy + 250], radius=26, fill=(255, 255, 255, 235),
                        outline=(219, 209, 193, 255), width=2)
    d.text((m + 34, cy + 34), "THE ROUTINE, IN FOUR LINES", font=font_sm, fill=(160, 110, 70, 255))
    fbody = ImageFont.truetype(F_SANS, 36)
    lines = ["Warm water, not boiling.", "One spoon of plain gelatin.", "A squeeze of lemon.",
             "Before the coffee."]
    yy = cy + 88
    for ln in lines:
        d.ellipse([m + 36, yy + 12, m + 46, yy + 22], fill=FOREST + (255,))
        d.text((m + 62, yy), ln, font=fbody, fill=(40, 46, 44, 255))
        yy += 38

    d.text((m, H - 232), "Educational content only. No weight-loss promise.",
           font=font_md, fill=(140, 143, 138, 255))
    return img


def main():
    only_voices = "--voices-only" in sys.argv
    os.makedirs(VOICE, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)

    for i, s in enumerate(SCENES, 1):
        mp3 = os.path.join(VOICE, f"v{i}.mp3")
        if not os.path.exists(mp3):
            run([os.path.join(ROOT, ".venv", "bin", "edge-tts"),
                 "--voice", VOICE_NAME, "--rate=" + RATE, "--pitch=-1Hz",
                 "--text", s["voice"], "--write-media", mp3])
        s["adur"] = dur(mp3)

    for s in SCENES:
        s["vdur"] = round(s["adur"] + PAD, 3)
    t = 0.0
    for s in SCENES:
        s["start"] = round(t, 3)
        t += s["vdur"] - XF
    total = round(sum(s["vdur"] for s in SCENES) - XF * (len(SCENES) - 1), 3)
    print(f"rate={RATE} total={total}s  " + " ".join(f"{s['adur']:.2f}" for s in SCENES))
    if only_voices:
        return
    if not (35 <= total <= 40):
        print(f"WARNING: total {total}s is outside 35-40s")

    # gradient scrim for legibility
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(H):
        p = y / H
        if p > 0.34:
            a = int(min(1.0, (p - 0.34) / 0.66) ** 1.15 * 232)
        else:
            a = 0
        if p < 0.16:
            a = max(a, int((1 - p / 0.16) * 120))
        gd.line([(0, y), (W, y)], fill=(10, 12, 11, a))
    grad_path = os.path.join(WORK, "scrim.png")
    grad.save(grad_path)

    endcard_path = os.path.join(WORK, "endcard.png")
    build_endcard().convert("RGB").save(endcard_path)

    overlays = []
    os.makedirs(WORK, exist_ok=True)
    for i, s in enumerate(SCENES, 1):
        if s.get("endcard"):
            p = os.path.join(WORK, "cap_end.png")
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            font_m = ImageFont.truetype(F_SANS, 24)
            d.text((96, H - 176), "Not medical advice  ·  affiliate link", font=font_m,
                   fill=(140, 143, 138, 255))
            ov.save(p)
        else:
            p = os.path.join(WORK, f"cap{i}.png")
            if not os.path.exists(p):
                build_overlay(i, s, len(SCENES)).save(p)
        overlays.append(p)

    clips = []
    for i, s in enumerate(SCENES, 1):
        clip = os.path.join(WORK, f"clip{i}.mp4")
        if os.path.exists(clip):
            clips.append(clip)
            continue
        if s.get("endcard"):
            fc = (
                "[0:v]scale=1080:1920,format=yuv420p,"
                f"noise=alls=5:allf=t+u[bg];"
                f"[bg][1:v]overlay=0:0,format=yuv420p[v]"
            )
            run([FF, "-y", "-loop", "1", "-i", endcard_path, "-loop", "1", "-i", overlays[i - 1],
                 "-t", str(s["vdur"]), "-filter_complex", fc, "-map", "[v]", "-r", str(FPS),
                 "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", clip])
        else:
            z = "1.0+0.00110*on" if s["zoom"] == "in" else "1.13-0.00110*on"
            fc = (
                "[0:v]scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
                f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},"
                "eq=contrast=1.06:saturation=0.95:brightness=0.005,"
                "colorbalance=rs=.02:gs=.01:bs=-.02,"
                "noise=alls=4:allf=t+u,"
                "format=yuv420p[bg];"
                f"[bg][1:v]overlay=0:0[g];"
                f"[2:v]format=rgba,fade=t=in:st=0.08:d=0.40:alpha=1[cap];"
                f"[g][cap]overlay=0:0,format=yuv420p[v]"
            )
            run([FF, "-y", "-loop", "1", "-i", os.path.join(IMG, s["img"]),
                 "-loop", "1", "-i", grad_path, "-loop", "1", "-i", overlays[i - 1],
                 "-t", str(s["vdur"]), "-filter_complex", fc, "-map", "[v]", "-r", str(FPS),
                 "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", clip])
        clips.append(clip)

    inputs = []
    for c in clips:
        inputs += ["-i", c]
    fc, prev = [], "[0:v]"
    for i in range(1, len(clips)):
        out = "[vout]" if i == len(clips) - 1 else f"[vx{i}]"
        fc.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XF}:offset={SCENES[i]['start']}{out}")
        prev = out
    fc.append(f"[vout]fade=t=in:st=0:d=0.35,fade=t=out:st={total-0.5:.2f}:d=0.5,format=yuv420p[vf]")
    silent = os.path.join(WORK, "silent.mp4")
    if not os.path.exists(silent):
        run([FF, "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[vf]",
                                   "-t", str(total), "-c:v", "libx264", "-preset", "medium",
                                   "-crf", "22", "-pix_fmt", "yuv420p", silent])

    ainputs = []
    for i in range(1, len(SCENES) + 1):
        ainputs += ["-i", os.path.join(VOICE, f"v{i}.mp3")]
    af, mix = [], []
    for i, s in enumerate(SCENES, 1):
        d = int(round((s["start"] + 0.12) * 1000))
        af.append(f"[{i-1}:a]adelay={d}|{d},volume=1.0[a{i}]")
        mix.append(f"[a{i}]")
    af.append("".join(mix) + f"amix=inputs={len(SCENES)}:normalize=0:duration=longest,"
              "highpass=f=80,loudnorm=I=-15:TP=-1.5:LRA=11,"
              f"apad=whole_dur={total},atrim=0:{total},asetpts=N/SR/TB[aout]")
    voice = os.path.join(WORK, "voice.wav")
    if not os.path.exists(voice):
        run([FF, "-y"] + ainputs + ["-filter_complex", ";".join(af), "-map", "[aout]",
                                    "-ar", "48000", "-ac", "2", voice])

    run([FF, "-y", "-i", silent, "-i", voice, "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
         "-movflags", "+faststart", OUT])

    with open(os.path.join(WORK, "timeline.json"), "w") as f:
        json.dump({"total": total, "rate": RATE, "scenes": SCENES}, f, indent=2)
    print(f"OK {OUT} total={total}s file={dur(OUT):.2f}s")


if __name__ == "__main__":
    main()
