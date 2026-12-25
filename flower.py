
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio
import math

W, H = 600, 600
FRAMES = 45
FONT_SIZE = 9
TEXT = "я тебя люблю "

def load_font(size):
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()

def norm(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    n[n == 0] = 1
    return v / n

def dot(a, b):
    return np.sum(a * b, axis=-1)

def shade(normal, light=(-0.45, -0.70, 0.55)):
    light = np.array(light, dtype=np.float32)
    diff = np.maximum(0.0, dot(normal, light))
    rim = (1 - np.abs(normal[..., 1])) ** 2 * 0.35
    return 0.10 + 0.78 * diff + rim

def build_flower_points():
    pts, norms = [], []
    n_petals = 7

    # Широкие, пышные лепестки (чаши)
    for p in range(n_petals):
        ang = 2 * math.pi * p / n_petals
        ca, sa = math.cos(ang), math.sin(ang)
        for u in np.linspace(0.05, 1.0, 26):
            # ширина лепестка: максимальная в середине, сужается к концу
            width = math.sin(u * math.pi) * 0.65 + 0.05
            for v in np.linspace(-1, 1, 13):
                lx = v * width
                ly = -u * 1.0
                # сильный изгиб лепестка (чаша + волна)
                lz = 0.45 * math.sin(u * math.pi) - 0.25 * (v ** 2) + 0.20 * u
                # наклон вниз и разворот
                tilt = 0.65
                y2 = ly * math.cos(tilt) + lz * math.sin(tilt)
                z2 = -ly * math.sin(tilt) + lz * math.cos(tilt)
                # поворот по кругу
                X = lx * ca - z2 * sa
                Z = lx * sa + z2 * ca
                Y = y2
                pts.append((X, Y, Z))
                norms.append([X, Y, Z + 0.3])

    # Пышный центр (бутон)
    for u in np.linspace(0.0, 0.35, 8):
        for a in np.linspace(0, 2 * math.pi, 14):
            X = math.cos(a) * u
            Z = math.sin(a) * u
            Y = 0.25 + u * 0.8
            pts.append((X, Y, Z))
            norms.append([X, Y, Z + 0.2])

    return np.array(pts, dtype=np.float32), norm(np.array(norms, dtype=np.float32))

def make_gif(name, path):
    text = TEXT if not name.strip() else f"{TEXT}{name.strip()[:12]} "
    pts, norms = build_flower_points()
    font = load_font(FONT_SIZE)

    frames = []
    for f in range(FRAMES):
        t = f / FRAMES
        grow = min(1.0, t / 0.6)
        grow = grow * grow * (3 - 2 * grow)
        rot_y = t * 2 * math.pi * 0.4
        rot_x = 0.65 + 0.05 * math.sin(t * 2 * math.pi)

        img = Image.new("RGB", (W, H), (8, 2, 12))
        draw = ImageDraw.Draw(img)
        cx, cy = W / 2, H / 2
        scale = 250 * (0.25 + 0.75 * grow)

        # Поворот
        ca, sa = math.cos(rot_y), math.sin(rot_y)
        x = pts[:, 0] * ca + pts[:, 2] * sa
        z = -pts[:, 0] * sa + pts[:, 2] * ca
        y = pts[:, 1]
        cb, sb = math.cos(rot_x), math.sin(rot_x)
        y2 = y * cb - z * sb
        z2 = y * sb + z * cb

        # Перспектива (чуть сильнее для объёма)
        persp = 1.0 / (1.0 + z2 * 0.45)
        sx = cx + x * persp * scale
        sy = cy + y2 * persp * scale

        sh = shade(norms)
        order = np.argsort(z2)[::-1]

        # Рисуем слова в каждой точке
        for i in order:
            if z2[i] < -0.8:
                continue
            b = float(sh[i])
            # Градиент от тёмно-пурпурного к ярко-розовому
            r = int(120 + 135 * b)
            g = int(10 + 70 * b)
            bl = int(30 + 110 * b)
            # Небольшая случайная прозрачность/яркость для «текстуры»
            draw.text((sx[i], sy[i]), text, font=font,
                      fill=(min(r, 255), min(g, 255), min(bl, 255)), anchor="mm")

        # Свечение
        glow = img.filter(ImageFilter.GaussianBlur(10))
        glow = Image.eval(glow, lambda v: min(255, int(v * 0.75)))
        img = Image.blend(img, glow, 0.3)

        frames.append(np.array(img))

    imageio.mimsave(path, frames, fps=14, loop=0)
    return path
