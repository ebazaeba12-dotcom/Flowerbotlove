import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio
import math

W, H = 600, 600
FRAMES = 45
FONT_SIZE = 10
TEXT = "я тебя люблю"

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
    n_petals = 5

    # --- ЛЕПЕСТКИ (широкие, в форме ложки/капли) ---
    for p in range(n_petals):
        ang = 2 * math.pi * p / n_petals
        ca, sa = math.cos(ang), math.sin(ang)
        for u in np.linspace(0.15, 1.0, 22):
            # ширина лепестка: плавно расширяется и сужается к кончику
            width = math.sin(u * math.pi) * 0.55 + 0.08
            for v in np.linspace(-1, 1, 9):
                lx = v * width
                ly = -u * 1.1
                # объём: выпуклость вверх и изгиб
                lz = 0.35 * math.sin(u * math.pi) - 0.20 * (v ** 2) + 0.25 * u
                # наклон лепестка вниз
                tilt = 0.75
                y2 = ly * math.cos(tilt) + lz * math.sin(tilt)
                z2 = -ly * math.sin(tilt) + lz * math.cos(tilt)
                # поворот по кругу
                X = lx * ca - z2 * sa
                Z = lx * sa + z2 * ca
                Y = y2
                pts.append((X, Y, Z))
                norms.append([X, Y, Z + 0.25])

    # --- ЦЕНТР (бутон) ---
    for u in np.linspace(0.0, 0.30, 5):
        for a in np.linspace(0, 2 * math.pi, 10):
            X, Z = math.cos(a) * u, math.sin(a) * u
            Y = 0.20 + u * 0.6
            pts.append((X, Y, Z))
            norms.append([X, Y, Z + 0.15])

    return np.array(pts, dtype=np.float32), norm(np.array(norms, dtype=np.float32))

def make_gif(name, path):
    text = TEXT if not name.strip() else f"{TEXT}, {name.strip()[:15]}"
    pts, norms = build_flower_points()
    font = load_font(FONT_SIZE)

    frames = []
    for f in range(FRAMES):
        t = f / FRAMES
        grow = min(1.0, t / 0.65)
        grow = grow * grow * (3 - 2 * grow)
        rot_y = t * 2 * math.pi * 0.5
        rot_x = 0.55 + 0.06 * math.sin(t * 2 * math.pi)

        img = Image.new("RGB", (W, H), (6, 2, 9))
        draw = ImageDraw.Draw(img)
        cx, cy = W / 2, H / 2 - 20
        scale = 220 * (0.25 + 0.75 * grow)

        # Поворот
        ca, sa = math.cos(rot_y), math.sin(rot_y)
        x = pts[:, 0] * ca + pts[:, 2] * sa
        z = -pts[:, 0] * sa + pts[:, 2] * ca
        y = pts[:, 1]
        cb, sb = math.cos(rot_x), math.sin(rot_x)
        y2 = y * cb - z * sb
        z2 = y * sb + z * cb

        persp = 1.0 / (1.0 + z2 * 0.4)
        sx = cx + x * persp * scale
        sy = cy + y2 * persp * scale

        sh = shade(norms)
        order = np.argsort(z2)[::-1]

        for i in order:
            if z2[i] < -0.7:
                continue
            b = float(sh[i])
            r = int(140 + 115 * b)
            g = int(15 + 75 * b)
            bl = int(45 + 95 * b)
            draw.text((sx[i], sy[i]), text, font=font,
                      fill=(min(r, 255), min(g, 255), min(bl, 255)), anchor="mm")

        # Свечение
        glow = img.filter(ImageFilter.GaussianBlur(12))
        glow = Image.eval(glow, lambda v: min(255, int(v * 0.7)))
        img = Image.blend(img, glow, 0.35)

        # Стебель и листья
        draw = ImageDraw.Draw(img)
        draw.line([(cx, cy + 40), (cx, H - 40)], fill=(40, 110, 50), width=6)
        draw.ellipse([cx - 50, cy + 140, cx - 5, cy + 170], fill=(40, 110, 50))
        draw.ellipse([cx + 5, cy + 175, cx + 50, cy + 205], fill=(40, 110, 50))

        frames.append(np.array(img))

    imageio.mimsave(path, frames, fps=14, loop=0)
    return path
