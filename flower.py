import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio
import math

W, H = 600, 600
FRAMES = 45

DARK_RED = (110, 0, 25)
MID_RED = (210, 25, 55)
BRIGHT_RED = (255, 70, 100)
PINK = (255, 150, 170)
GREEN = (45, 120, 55)

def load_font(size):
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()

def make_petal(length, width, color, text, font):
    """Рисует один красивый лепесток с текстом внутри."""
    s = int(max(length, width) * 1.4)
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = s // 2, s // 2

    # Форма лепестка (капля, остриём вверх)
    pts = []
    for i in range(100):
        t = i / 100 * 2 * math.pi
        # каплевидная форма
        r_x = width / 2 * math.sin(t) * (0.85 + 0.15 * math.cos(t))
        r_y = length / 2 * math.cos(t)
        # сужение к кончику
        if r_y < 0:
            r_x *= (1 + r_y / (length / 2)) ** 0.6
        pts.append((cx + r_x, cy + r_y))

    # тень
    shadow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).polygon([(x+3, y+4) for x, y in pts], fill=(0, 0, 0, 100))
    shadow = shadow.filter(ImageFilter.GaussianBlur(4))
    img.alpha_composite(shadow)

    # сам лепесток
    draw.polygon(pts, fill=color + (255,))
    # светлый блик слева-сверху
    highlight = [(x - width*0.1, y - length*0.05) for x, y in pts]
    hl_layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(hl_layer).polygon(highlight, fill=PINK + (80,))
    img.alpha_composite(hl_layer.filter(ImageFilter.GaussianBlur(6)))

    # контур
    draw.line(pts + [pts[0]], fill=PINK + (180,), width=2)

    # текст внутри лепестка (по центру, вертикально)
    txt_layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_layer)
    words = text.split()
    lines, cur = [], ""
    for word in words:
        test = (cur + " " + word).strip()
        w = td.textbbox((0, 0), test, font=font)[2]
        if w <= width * 0.72:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)

    line_h = font.size + 4
    total_h = len(lines) * line_h
    y0 = cy - total_h / 2
    for i, ln in enumerate(lines):
        w = td.textbbox((0, 0), ln, font=font)[2]
        td.text((cx - w/2, y0 + i * line_h), ln, font=font, fill=(255, 235, 240, 235))

    # маска по форме лепестка
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    img.paste(txt_layer, (0, 0), mask)

    return img

def draw_frame(frame_idx, total_frames, text):
    img = Image.new("RGBA", (W, H), (8, 3, 10, 255))
    cx, cy = W // 2, H // 2 - 20

    progress = min(1.0, frame_idx / (total_frames * 0.75))
    progress = progress * progress * (3 - 2 * progress)  # smoothstep
    pulse = 0.5 + 0.5 * math.sin(frame_idx / total_frames * 4 * math.pi)

    draw = ImageDraw.Draw(img)

    # Стебель и листья
    stem_bottom = H - 30
    draw.line([(cx, cy + 50), (cx, stem_bottom)], fill=GREEN, width=8)
    ly = cy + 180
    draw.ellipse([cx - 65, ly - 18, cx - 5, ly + 18], fill=GREEN)
    draw.ellipse([cx + 5, ly + 15, cx + 65, ly + 55], fill=GREEN)

    # Свечение фона
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gr = int(170 * progress + 20 * pulse)
    ImageDraw.Draw(glow).ellipse([cx - gr, cy - gr, cx + gr, cy + gr], fill=(130, 0, 35, 90))
    glow = glow.filter(ImageFilter.GaussianBlur(35))
    img = Image.alpha_composite(glow, img)
    draw = ImageDraw.Draw(img)

    # Лепестки
    n_petals = 6
    base_len = 180 * progress + 20
    base_wid = 95 * progress + 10
    font_small = load_font(11)

    # задние лепестки (тёмнее и чуть больше)
    for i in range(n_petals):
        ang_deg = 360 / n_petals * i + 30
        petal = make_petal(base_len * 1.05, base_wid * 1.05, DARK_RED, text, font_small)
        petal = petal.rotate(-ang_deg, expand=True, resample=Image.BICUBIC)
        offset = 45 * progress
        rad = math.radians(ang_deg - 90)
        px = cx + offset * math.cos(rad)
        py = cy + offset * math.sin(rad)
        img.alpha_composite(petal, (int(px - petal.width/2), int(py - petal.height/2)))

    # передние лепестки (ярче)
    for i in range(n_petals):
        ang_deg = 360 / n_petals * i
        petal = make_petal(base_len, base_wid, MID_RED, text, font_small)
        petal = petal.rotate(-ang_deg, expand=True, resample=Image.BICUBIC)
        offset = 35 * progress
        rad = math.radians(ang_deg - 90)
        px = cx + offset * math.cos(rad)
        py = cy + offset * math.sin(rad)
        img.alpha_composite(petal, (int(px - petal.width/2), int(py - petal.height/2)))

    # Центр цветка
    cr = int(42 * progress + 4 * pulse)
    if cr > 5:
        core = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(core).ellipse([cx-cr, cy-cr, cx+cr, cy+cr],
                                      fill=BRIGHT_RED + (255,), outline=PINK + (255,), width=3)
        img.alpha_composite(core)

        f_core = load_font(12)
        bb = draw.textbbox((0, 0), text, font=f_core)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        draw.text((cx - tw/2, cy - th/2 - 2), text, font=f_core, fill=(255, 255, 255, 255))

    return img.convert("RGB")

def make_gif(name, path):
    name = name.strip()[:18]
    text = f"я тебя люблю, {name}" if name else "я тебя люблю"
    frames = [np.array(draw_frame(i, FRAMES, text)) for i in range(FRAMES)]
    imageio.mimsave(path, frames, fps=15, loop=0)
    return path
