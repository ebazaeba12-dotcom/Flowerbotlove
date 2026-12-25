import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio
import math

W, H = 600, 600
FRAMES = 60
SIZE = 560          # размер области рендера
SS = 2              # суперсэмплинг (сглаживание)

TEXT = "я тебя люблю"
COLORS = {
    "pink":   (255, 110, 160),
    "red":    (230, 40, 80),
    "dark":   (120, 10, 40),
    "glow":   (255, 60, 120),
    "bg":     (5, 2, 8),
}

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

def norm(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    n[n == 0] = 1
    return v / n

def dot(a, b):
    return np.sum(a * b, axis=-1)

def shade(normal, light=(-0.45, -0.70, 0.55)):
    """То самое затенение, что видно на скриншоте."""
    light = np.array(light, dtype=np.float32)
    diff = np.maximum(0.0, dot(normal, light))
    rim = (1 - np.abs(normal[..., 1])) ** 2 * 0.35
    return 0.10 + 0.78 * diff + rim

def build_points():
    """Генерируем точки 3D-цветка: лепестки + центр."""
    pts = []
    norms = []
    n_petals = 6

    # Лепестки
    for p in range(n_petals):
        ang = 2 * math.pi * p / n_petals
        ca, sa = math.cos(ang), math.sin(ang)
        for u in np.linspace(0.08, 1.0, 26):
            # профиль лепестка: ширина -> 0 на кончике
            width = math.sin(u * math.pi) ** 0.7 * 0.55
            for v in np.linspace(-1, 1, 9):
                # локальные координаты
                lx = v * width
                ly = -u * 1.0
                lz = 0.28 * math.sin(u * math.pi) - 0.15 * (v ** 2) + 0.15 * u
                # поворот вокруг оси Z (наклон вниз) и вокруг Y (по кругу)
                x1 = lx
                y1 = ly
                z1 = lz
                # наклон
                tilt = 0.55
                y2 = y1 * math.cos(tilt) + z1 * math.sin(tilt)
                z2 = -y1 * math.sin(tilt) + z1 * math.cos(tilt)
                x2 = x1
                # поворот по кругу
                X = x2 * ca - z2 * sa
                Z = x2 * sa + z2 * ca
                Y = y2
                pts.append((X, Y, Z))
                # нормаль (приблизительно наружу)
                N = np.array([X, Y, Z + 0.3])
                norms.append(N)

    # Центр (бутон)
    for u in np.linspace(0.0, 0.35, 6):
        for a in np.linspace(0, 2 * math.pi, 12):
            X = math.cos(a) * u
            Z = math.sin(a) * u
            Y = 0.15 + u * 0.6
            pts.append((X, Y, Z))
            norms.append(np.array([X, Y, Z + 0.2]))

    return np.array(pts, dtype=np.float32), norm(norms)

def project(pts, scale, rot_y, rot_x, cx, cy):
    """Проекция 3D -> 2D с поворотом."""
    # поворот вокруг Y
    ca, sa = math.cos(rot_y), math.sin(rot_y)
    x = pts[:, 0] * ca + pts[:, 2] * sa
    z = -pts[:, 0] * sa + pts[:, 2] * ca
    y = pts[:, 1]
    # поворот вокруг X (наклон)
    cb, sb = math.cos(rot_x), math.sin(rot_x)
    y2 = y * cb - z * sb
    z2 = y * sb + z * cb
    # перспектива
    persp = 1.0 / (1.0 + z2 * 0.45)
    sx = cx + x * persp * scale
    sy = cy + y2 * persp * scale
    return sx, sy, z2

def make_gif(name, path):
    text = TEXT + (f", {name.strip()[:18]}" if name.strip() else "")
    pts, norms = build_points()

    frames = []
    for f in range(FRAMES):
        t = f / FRAMES
        grow = min(1.0, t / 0.65)
        grow = grow * grow * (3 - 2 * grow)  # smoothstep
        rot_y = t * 2 * math.pi * 0.6
        rot_x = 0.45 + 0.08 * math.sin(t * 2 * math.pi)

        # рендер в увеличенном размере
        img = Image.new("RGB", (SIZE * SS, SIZE * SS), COLORS["bg"])
        draw = ImageDraw.Draw(img)
        cx = cy = SIZE * SS / 2
        scale = SIZE * SS * 0.35 * (0.3 + 0.7 * grow)

        sx, sy, sz = project(pts, scale, rot_y, rot_x, cx, cy)
        # тень от нормалей
        sh = shade(norms)

        # сортировка по глубине (дальние - раньше)
        order = np.argsort(sz)[::-1]

        # подбираем шрифт
        font = load_font(int(10 * SS))

        # рисуем текст в точках
        for i in order:
            if sz[i] < -0.6:
                continue
            b = float(sh[i])
            # цвет от тёмно-красного к розовому
            col = (
                int(120 + 135 * b),
                int(10 + 90 * b),
                int(40 + 110 * b),
            )
            # яркость центра выше
            alpha = 0.55 + 0.45 * b
            col = tuple(int(c * alpha) for c in col)
            draw.text((sx[i], sy[i]), text, font=font, fill=col, anchor="mm")

        # уменьшаем
        img = img.resize((SIZE, SIZE), Image.LANCZOS)

        # свечение
        glow = img.filter(ImageFilter.GaussianBlur(14))
        glow = Image.eval(glow, lambda x: min(255, int(x * 0.6)))
        img = Image.blend(img, glow, 0.35)

        # вписываем в 600x600
        canvas = Image.new("RGB", (W, H), COLORS["bg"])
        canvas.paste(img, ((W - SIZE) // 2, (H - SIZE) // 2))
        frames.append(np.array(canvas))

    imageio.mimsave(path, frames, fps=18, loop=0)
    return path
