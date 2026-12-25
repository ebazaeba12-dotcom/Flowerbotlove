import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio
import math

W, H = 600, 600
FRAMES = 60

# Палитра красных оттенков (от тёмного к яркому)
DARK_RED = (120, 0, 20)
MID_RED = (200, 20, 40)
BRIGHT_RED = (255, 50, 70)
PINK = (255, 130, 150)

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

def make_text(name):
    name = name.strip()[:20] or "тебя"
    return f"я тебя люблю, {name}"

def draw_petal(size, color, text, font):
    """Рисует один лепесток в форме капли с текстом внутри."""
    w, h = size, size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Форма лепестка (капля): широкая внизу, острая вверху
    points = []
    for i in range(100):
        t = i / 100 * 2 * math.pi
        # параметрическая капля
        x = w/2 + (w*0.42) * math.sin(t) * (0.8 + 0.2*math.cos(t))
        y = h/2 - (h*0.45) * math.cos(t) * (0.8 + 0.2*math.sin(t))
        points.append((x, y))

    # тень
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.polygon([(x+3, y+5) for x, y in points], fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(4))
    img.alpha_composite(shadow)

    # лепесток с градиентом (рисуем в 2 слоя)
    draw.polygon(points, fill=color + (255,))
    # блик сверху
    highlight = [(x, y) for x, y in points if y < h*0.5]
    if highlight:
        draw.polygon(highlight, fill=PINK + (90,))

    # текст внутри лепестка (вдоль вертикали)
    txt_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_layer)
    # разбиваем текст на короткие строки
    words = text.split()
    line = ""
    lines = []
    for word in words:
        test = (line + " " + word).strip()
        bbox = td.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= w * 0.7:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)

    total_h = len(lines) * (font.size + 4)
    y0 = h/2 - total_h/2
    for i, ln in enumerate(lines):
        bbox = td.textbbox((0, 0), ln, font=font)
        tw = bbox[2] - bbox[0]
        td.text((w/2 - tw/2, y0 + i*(font.size+4)), ln,
                font=font, fill=(255, 220, 220, 230))

    # накладываем текст только внутри лепестка (маска)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.polygon(points, fill=255)
    img.paste(txt_layer, (0, 0), mask)

    return img

def draw_flower(frame_idx, total_frames, text):
    img = Image.new("RGBA", (W, H), (15, 5, 10, 255))
    draw = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2 - 20

    progress = min(1.0, frame_idx / (total_frames * 0.7))
    pulse = 0.5 + 0.5 * math.sin(frame_idx / total_frames * 2 * math.pi * 2)

    # --- СТЕБЕЛЬ ---
    stem_top = cy + 40
    stem_bottom = H - 40
    draw.line([(cx, stem_top), (cx, stem_bottom)], fill=(60, 110, 60), width=8)
    # листья
    leaf_y = cy + 160
    draw.ellipse([cx - 60, leaf_y - 15, cx, leaf_y + 15], fill=(50, 120, 50))
    draw.ellipse([cx, leaf_y + 20, cx + 60, leaf_y + 50], fill=(50, 120, 50))

    # --- ЛЕПЕСТКИ (2 слоя: задний и передний) ---
    n_petals = 6
    base_size = int(150 + 70 * progress)
    font_small = load_font(13)
    font_big = load_font(16)

    # задний слой (темнее, больше)
    for i in range(n_petals):
        angle = 2 * math.pi * i / n_petals + math.pi / n_petals
        r = 70 * progress
        px = cx + r * math.cos(angle)
        py = cy + r * math.sin(angle)
        petal = draw_petal(int(base_size * 1.1), DARK_RED, text, font_small)
        petal = petal.rotate(-math.degrees(angle) - 90, expand=True,
                             resample=Image.BICUBIC)
        img.alpha_composite(petal, (int(px - petal.width/2),
                                    int(py - petal.height/2)))

    # передний слой (ярче, меньше)
    for i in range(n_petals):
        angle = 2 * math.pi * i / n_petals
        r = 55 * progress
        px = cx + r * math.cos(angle)
        py = cy + r * math.sin(angle)
        petal = draw_petal(base_size, MID_RED, text, font_small)
        petal = petal.rotate(-math.degrees(angle) - 90, expand=True,
                             resample=Image.BICUBIC)
        img.alpha_composite(petal, (int(px - petal.width/2),
                                    int(py - petal.height/2)))

    # --- СЕРДЦЕВИНА (с главным текстом) ---
    core_r = int(45 + 10 * pulse)
    core_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(core_layer)
    cd.ellipse([cx - core_r, cy - core_r, cx + core_r, cy + core_r],
               fill=BRIGHT_RED + (255,), outline=PINK + (255,), width=3)
    img.alpha_composite(core_layer)

    main_font = load_font(14)
    bbox = draw.textbbox((0, 0), text, font=main_font)
    tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
    draw.text((cx - tw/2, cy - th/2 - 4), text, font=main_font,
              fill=(255, 255, 255, 255))

    # --- СВЕЧЕНИЕ ---
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gr = int(180 + 30 * pulse)
    gd.ellipse([cx - gr, cy - gr, cx + gr, cy + gr],
               fill=(120, 0, 30, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(30))
    img = Image.alpha_composite(glow, img)

    return img.convert("RGB")

def make_gif(name, path):
    text = make_text(name)
    frames = [np.array(draw_flower(i, FRAMES, text)) for i in range(FRAMES)]
    # плавный зацикленный цикл: дублируем первые кадры в конец для сглаживания
    imageio.mimsave(path, frames, fps=20, loop=0)
    return path
