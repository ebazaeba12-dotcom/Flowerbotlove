import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio
import math

W, H = 600, 600
FRAMES = 40

REDS = [
    (255, 0, 0), (220, 20, 60), (200, 0, 50),
    (255, 80, 80), (180, 0, 0), (255, 99, 71),
]

def load_font(size):
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()

def make_text(name):
    name = name.strip()[:20] or "тебя"
    return f"я тебя люблю, {name} "

def draw_flower(frame_idx, total_frames, text):
    img = Image.new("RGB", (W, H), (10, 0, 10))
    draw = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2 - 40

    progress = frame_idx / total_frames
    pulse = 0.5 + 0.5 * math.sin(frame_idx / total_frames * 2 * math.pi * 2)

    stem_font = load_font(13)
    for i in range(18):
        y = cy + 40 + i * 18
        if y > H - 20:
            break
        x = cx + int(10 * math.sin(i / 3))
        color = REDS[i % len(REDS)]
        draw.text((x - 60, y), text.strip(), font=stem_font, fill=color)

    petal_font = load_font(14)
    n_petals = 8
    radius = int(60 + 80 * progress)
    for p in range(n_petals):
        angle = 2 * math.pi * p / n_petals + frame_idx * 0.02
        for k in range(3):
            r2 = radius * (0.6 + 0.2 * k)
            x = cx + r2 * math.cos(angle)
            y = cy + r2 * math.sin(angle)
            color = REDS[(p + k) % len(REDS)]
            color = tuple(int(c * (0.7 + 0.3 * pulse)) for c in color)
            draw.text((x - 55, y - 8), text.strip(), font=petal_font, fill=color)

    center_font = load_font(18)
    color = REDS[int(pulse * (len(REDS) - 1))]
    draw.text((cx - 90, cy - 10), text.strip(), font=center_font, fill=color)

    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - 120, cy - 120, cx + 120, cy + 120],
               outline=(60, 0, 0), width=2)
    img = Image.blend(img, glow, 0.15)
    return img

def make_gif(name, path):
    text = make_text(name)
    frames = [np.array(draw_flower(i, FRAMES, text)) for i in range(FRAMES)]
    imageio.mimsave(path, frames, fps=15, loop=0)
    return path
