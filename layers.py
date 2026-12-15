"""Capas para reels de stock / motivacionales: fondo (animado por codigo, video de stock o imagen) + frase animada
+ animacion stickman opcional encima.

Fondos animados por codigo (no necesitan internet ni claves): waves (olas), brain (cerebro con neuronas), stars (cielo
nocturno), sunrise (amanecer entre montanas), particles (energia), city (ciudad de noche), rain (lluvia).
Se usan con {"bg": {"proc": "waves"}}, un video de stock con {"bg": {"video": "ruta.mp4"}} o una foto con {"bg": {"image": "a.jpg"}}.
"""
import math
import subprocess

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import animations as A

W, H, FPS = 1080, 1920, 30
PW, PH = 540, 960  # los fondos procedurales se calculan a media resolucion y se escalan (suave y rapido)

PROC = ("waves", "brain", "stars", "sunrise", "particles", "city", "rain")
# palabras (es/en) -> fondo animado, para cuando no hay video de stock
ALIAS = {
    "waves": ("ola", "olas", "mar", "oceano", "playa", "wave", "waves", "ocean", "sea", "beach", "water", "agua"),
    "brain": ("cerebro", "mente", "brain", "mind", "neurona", "ideas", "pensar", "think", "memoria", "inteligencia"),
    "stars": ("estrella", "estrellas", "espacio", "galaxia", "universo", "cielo", "star", "stars", "space", "galaxy", "night", "noche"),
    "sunrise": ("amanecer", "montana", "montaña", "sol", "sunrise", "sunset", "mountain", "cima", "meta", "goal", "exito", "éxito", "success", "ganar"),
    "particles": ("energia", "energía", "energy", "fuego", "poder", "fuerza", "power", "abstract", "luz", "light", "disciplina"),
    "city": ("ciudad", "city", "negocio", "business", "emprender", "oficina", "urbano", "dinero", "money"),
    "rain": ("lluvia", "rain", "tormenta", "storm", "tristeza", "caida", "caída", "fracaso"),
}


def pick_proc(query, default="particles"):
    q = (query or "").lower()
    for name, words in ALIAS.items():
        if any(w in q for w in words):
            return name
    return default


def _up(arr):
    im = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))
    return im.resize((W, H), Image.BICUBIC)


def _grad(top, bot, h=PH, w=PW):
    g = np.linspace(0, 1, h)[:, None, None]
    return (np.array(top, dtype="float32")[None, None, :] * (1 - g) + np.array(bot, dtype="float32")[None, None, :] * g) * np.ones((1, w, 1), "float32")


# ---------------------------------------------------------------- fondos procedurales
def _waves():
    x = np.linspace(0, 1, PW, dtype="float32")[None, :]
    y = np.arange(PH, dtype="float32")[:, None]
    sky = _grad((255, 176, 120), (24, 40, 92))
    sun_c = (PW * 0.5, PH * 0.34)

    def fn(t):
        im = sky.copy()
        dx, dy = x * PW - sun_c[0], y - sun_c[1]
        d = np.sqrt(dx * dx + dy * dy)
        im += (np.exp(-(d / 90) ** 2) * 255)[..., None] * np.array([1.0, 0.9, 0.7], "float32") * 0.9
        im += (np.exp(-(d / 260) ** 2) * 90)[..., None] * np.array([1.0, 0.6, 0.4], "float32")
        layers = [(0.46, 22, (36, 110, 150), 0.55), (0.55, 30, (28, 92, 140), 0.8), (0.65, 38, (22, 74, 128), 1.1),
                  (0.76, 46, (16, 56, 112), 1.5), (0.88, 58, (10, 38, 90), 1.9)]
        for k, (base, amp, col, sp) in enumerate(layers):
            yy = PH * base + amp * np.sin(x * (7 + k * 2.3) * math.pi + t * sp * 1.6 + k) + amp * 0.45 * np.sin(x * (15 + k) * math.pi - t * sp * 2.2)
            mask = (y >= yy).astype("float32")
            shade = np.clip((y - yy) / (PH * 0.18), 0, 1)[..., None]
            c = np.array(col, "float32")[None, None, :] * (1 - 0.35 * shade) + np.array([8, 18, 50], "float32") * 0.35 * shade
            foam = np.exp(-((y - yy) / 3.2) ** 2)[..., None] * np.array([230, 245, 255], "float32") * 0.28 * (k > 0)
            im = im * (1 - mask[..., None]) + (c + foam) * mask[..., None]
        glit = np.exp(-(((x * PW - sun_c[0]) / 40) ** 2)) * (np.sin(y * 0.5 - t * 6) * 0.5 + 0.5) * (y > PH * 0.46) * (y < PH * 0.62)
        im += glit[..., None] * np.array([255, 220, 160], "float32") * 0.5
        return _up(im)
    return fn


def _brain():
    """Cerebro de perfil: cerebro + cerebelo + tronco, con circunvoluciones brillantes y pulsos de neuronas."""
    cx, cy, S = PW / 2, PH * 0.42, PW * 0.46
    sil = Image.new("L", (PW, PH), 0)
    sd = ImageDraw.Draw(sil)

    def E(x, y, rx, ry):
        sd.ellipse([cx + (x - rx) * S, cy + (y - ry) * S, cx + (x + rx) * S, cy + (y + ry) * S], fill=255)

    E(0, -0.05, 0.98, 0.68)      # cerebro
    E(-0.55, 0.38, 0.5, 0.28)    # lobulo temporal
    E(0.58, 0.55, 0.34, 0.2)     # cerebelo
    sd.polygon([(cx + 0.18 * S, cy + 0.55 * S), (cx + 0.42 * S, cy + 0.55 * S), (cx + 0.34 * S, cy + 1.2 * S), (cx + 0.2 * S, cy + 1.2 * S)], fill=255)  # tronco
    sil = sil.filter(ImageFilter.GaussianBlur(2)).point(lambda v: 255 if v > 110 else 0)
    edge = ImageChops.subtract(sil, sil.filter(ImageFilter.MinFilter(9)))
    rs = np.random.RandomState(7)
    curves = []
    for k in range(17):  # circunvoluciones (lineas onduladas) recortadas por la silueta
        y0 = -0.78 + k * 0.1
        a, b, c = rs.uniform(5, 11), rs.uniform(14, 26), rs.uniform(0, 6)
        pts = [(cx + x * S * 1.02, cy + (y0 + 0.055 * math.sin(x * a + c + k) + 0.03 * math.sin(x * b + k * 2)) * S) for x in np.linspace(-1, 1, 70)]
        curves.append(pts)
    sil_np = np.asarray(sil) > 0

    def inside(x, y):
        xi, yi = int(x), int(y)
        return 0 <= xi < PW and 0 <= yi < PH and sil_np[yi, xi]

    nodes = []
    while len(nodes) < 120:
        x, y = rs.uniform(cx - S, cx + S), rs.uniform(cy - 0.7 * S, cy + 0.7 * S)
        if inside(x, y):
            nodes.append((x, y, rs.uniform(0, 6.28)))
    bgc = _grad((8, 10, 38), (34, 12, 74))
    fill = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    gr = np.linspace(0, 1, PH)[:, None, None]
    body = (np.array([150, 70, 190], "float32") * (1 - gr) + np.array([70, 90, 220], "float32") * gr) * np.ones((1, PW, 1), "float32")
    fill.paste(Image.fromarray(body.astype("uint8")).convert("RGBA"), (0, 0), sil.point(lambda v: 70 if v else 0))

    def fn(t):
        im = Image.fromarray(bgc.astype("uint8")).convert("RGBA")
        im.alpha_composite(fill)
        lay = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
        g = ImageDraw.Draw(lay)
        wob = 3 * math.sin(t * 1.5)
        for k, pts in enumerate(curves):
            g.line([(x, y + wob * math.sin(x * 0.03 + t)) for x, y in pts], fill=(130, 190, 255, 150), width=2)
        for k, pts in enumerate(curves[::2]):  # pulsos viajando por las circunvoluciones
            u = (t * 0.35 + k * 0.137) % 1.0
            x, y = pts[int(u * (len(pts) - 1))]
            g.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 245, 200, 255))
        for x, y, ph in nodes:
            f = 0.5 + 0.5 * math.sin(t * 2.6 + ph)
            r = 1.6 + 2.6 * f
            g.ellipse([x - r, y - r, x + r, y + r], fill=(255, 190 + int(60 * f), 130, 220))
        mask = sil.copy()
        lay2 = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
        lay2.paste(lay, (0, 0), mask)
        halo = lay2.filter(ImageFilter.GaussianBlur(6))
        im.alpha_composite(halo)
        im.alpha_composite(lay2)
        ed = Image.new("RGBA", (PW, PH), (170, 200, 255, 0))
        ed.putalpha(edge.point(lambda v: min(255, v)))
        im.alpha_composite(ed.filter(ImageFilter.GaussianBlur(1)))
        im.alpha_composite(ed)
        return im.convert("RGB").resize((W, H), Image.BICUBIC)
    return fn


def _stars():
    rs = np.random.RandomState(5)
    stars = [(rs.uniform(0, PW), rs.uniform(0, PH * 0.8), rs.uniform(0.6, 2.4), rs.uniform(0, 6.28), rs.uniform(0.3, 1.0)) for _ in range(190)]
    sky = _grad((6, 8, 30), (52, 30, 100))
    xs = np.linspace(0, 1, PW)

    def fn(t):
        im = Image.fromarray(sky.astype("uint8")).convert("RGBA")
        d = ImageDraw.Draw(im)
        for (x, y, r, ph, sp) in stars:
            a = int(110 + 145 * (0.5 + 0.5 * math.sin(t * 2.2 * sp + ph)))
            yy = (y + t * 3 * sp) % (PH * 0.8)
            d.ellipse([x - r, yy - r, x + r, yy + r], fill=(255, 255, 255, a))
        u = (t * 0.33) % 1.0  # estrella fugaz
        if u < 0.4:
            k = u / 0.4
            sx0, sy0 = PW * 0.9 - k * PW * 0.7, PH * 0.1 + k * PH * 0.28
            d.line([(sx0, sy0), (sx0 + 90 * (1 - k * 0.3), sy0 - 40 * (1 - k * 0.3))], fill=(255, 255, 255, int(255 * (1 - k))), width=3)
        ridge = PH * 0.84 + 30 * np.sin(xs * 9 + 1) + 18 * np.sin(xs * 21)
        poly = [(i, ridge[i]) for i in range(PW)] + [(PW, PH), (0, PH)]
        d.polygon(poly, fill=(6, 6, 20, 255))
        return im.convert("RGB").resize((W, H), Image.BICUBIC)
    return fn


def _sunrise():
    xs = np.linspace(0, 1, PW, dtype="float32")
    y = np.arange(PH, dtype="float32")[:, None]

    def fn(t):
        u = min(t / 9.0, 1.0)
        top = np.array([30 + 90 * u, 20 + 40 * u, 80 + 20 * u])
        bot = np.array([255, 120 + 90 * u, 90 + 40 * u])
        im = _grad(top, bot)
        sy = PH * (0.78 - 0.32 * u)
        d = np.sqrt((np.arange(PW)[None, :] - PW / 2) ** 2 + (y - sy) ** 2)
        im += (np.exp(-(d / 70) ** 2) * 255)[..., None] * np.array([1, 0.95, 0.8], "float32")
        im += (np.exp(-(d / 280) ** 2) * 120)[..., None] * np.array([1, 0.6, 0.3], "float32")
        for k, (base, amp, col) in enumerate([(0.72, 60, (120, 70, 120)), (0.8, 70, (70, 40, 100)), (0.9, 70, (26, 18, 56))]):
            ridge = PH * base + amp * np.sin(xs * (4 + k * 3) + k * 2) + amp * 0.4 * np.sin(xs * (13 + k * 4) + k)
            mask = (y >= ridge[None, :]).astype("float32")[..., None]
            im = im * (1 - mask) + np.array(col, "float32") * mask
        return _up(im)
    return fn


def _particles():
    rs = np.random.RandomState(9)
    ps = [(rs.uniform(0, PW), rs.uniform(0, PH), rs.uniform(3, 14), rs.uniform(8, 40), rs.uniform(0, 1)) for _ in range(46)]

    def fn(t):
        hue = 0.5 + 0.5 * math.sin(t * 0.2)
        top = (20 + 40 * hue, 10, 70 + 60 * (1 - hue))
        bot = (10, 20 + 60 * hue, 60)
        im = Image.fromarray(_grad(top, bot).astype("uint8")).convert("RGBA")
        ov = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for x, y, r, sp, c in ps:
            yy = (y - t * sp) % (PH + 40) - 20
            xx = x + 14 * math.sin(t * 0.7 + y)
            col = (int(255 * (0.6 + 0.4 * c)), int(180 + 70 * c), int(255 - 120 * c), 120)
            d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=col)
        im.alpha_composite(ov.filter(ImageFilter.GaussianBlur(3)))
        return im.convert("RGB").resize((W, H), Image.BICUBIC)
    return fn


def _city():
    rs = np.random.RandomState(21)
    layers = []
    for k, (h0, col, n) in enumerate([(0.55, (28, 24, 64), 14), (0.65, (14, 12, 40), 18)]):
        bl = []
        x = 0
        while x < PW + 40:
            w = rs.randint(26, 60)
            bl.append((x, w, PH * (h0 + rs.uniform(0, 0.16)), [(rs.randint(4, w - 8), rs.randint(8, 80), rs.uniform(0, 6)) for _ in range(n)]))
            x += w + rs.randint(0, 6)
        layers.append((col, bl))
    sky = _grad((14, 10, 44), (200, 80, 120))

    def fn(t):
        im = Image.fromarray(sky.astype("uint8")).convert("RGBA")
        d = ImageDraw.Draw(im)
        for col, bl in layers:
            for x, w, top, wins in bl:
                d.rectangle([x, top, x + w, PH], fill=col + (255,))
                for wx, wy, ph in wins:
                    if top + wy < PH:
                        on = math.sin(t * 0.5 + ph) > -0.4
                        d.rectangle([x + wx, top + wy, x + wx + 4, top + wy + 6], fill=(255, 220, 130, 255) if on else (50, 40, 80, 255))
        return im.convert("RGB").resize((W, H), Image.BICUBIC)
    return fn


def _rain():
    rs = np.random.RandomState(13)
    drops = [(rs.uniform(0, PW), rs.uniform(0, PH), rs.uniform(260, 520), rs.uniform(14, 34)) for _ in range(160)]
    sky = _grad((30, 40, 62), (12, 16, 30))

    def fn(t):
        im = Image.fromarray(sky.astype("uint8")).convert("RGBA")
        d = ImageDraw.Draw(im)
        for x, y, sp, ln in drops:
            yy = (y + t * sp) % (PH + 40) - 20
            d.line([(x, yy), (x - 4, yy + ln)], fill=(190, 210, 255, 150), width=1)
        if math.sin(t * 0.9) > 0.985:
            im = Image.blend(im, Image.new("RGBA", (PW, PH), (255, 255, 255, 255)), 0.35)
        return im.convert("RGB").resize((W, H), Image.BICUBIC)
    return fn


_MAKERS = {"waves": _waves, "brain": _brain, "stars": _stars, "sunrise": _sunrise, "particles": _particles, "city": _city, "rain": _rain}


def proc_fn(name):
    return _MAKERS.get(name, _particles)()


# ---------------------------------------------------------------- video de stock (lectura secuencial por ffmpeg)
class VideoBg:
    """Lee un video como fondo 1080x1920 (recorte tipo 'cover'), en bucle. Pide los fotogramas en orden (como render_scene)."""

    def __init__(self, path, start=0.0):
        self.path, self.start, self.proc, self.k, self.last = path, start, None, 0, None

    def _open(self):
        if self.proc:
            self.proc.kill()
        self.proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-stream_loop", "-1", "-ss", str(self.start), "-i", self.path, "-an", "-r", str(FPS),
             "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=W * H * 3 * 2)
        self.k = 0

    def __call__(self, t):
        k = int(round(t * FPS))
        if self.proc is None or k < self.k:
            self._open()
        while self.k <= k:
            buf = self.proc.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                self._open()
                continue
            self.last = buf
            self.k += 1
        return Image.frombytes("RGB", (W, H), self.last)


def image_fn(path, dur):
    """Foto con zoom lento (Ken Burns)."""
    im = Image.open(path).convert("RGB")
    k = max(W * 1.25 / im.width, H * 1.25 / im.height)
    big = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)

    def fn(t):
        u = min(t / max(dur, 0.1), 1.0)
        cw, ch = W * (1.2 - 0.18 * u), H * (1.2 - 0.18 * u)
        cx, cy = big.width / 2, big.height / 2
        return big.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((W, H), Image.BILINEAR)
    return fn


# ---------------------------------------------------------------- texto animado (frases)
def _wrap(words, font, maxw):
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        if font.getbbox(trial)[2] > maxw and cur:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def text_layer(text, size=96, pos="center", color=(255, 255, 255), hl=(), hl_color=(255, 214, 0), t0=0.3, per_word=0.28,
               author="", maxw=900):
    """Devuelve fn(t) -> RGBA con la frase que aparece palabra por palabra (fundido + escala)."""
    words = text.split()
    f = A.font(size)
    lines = _wrap(words, f, maxw)
    while len(lines) > 6 and size > 60:  # frases largas: letra mas chica
        size -= 6
        f = A.font(size)
        lines = _wrap(words, f, maxw)
    lh = int(size * 1.22)
    total_h = lh * len(lines)
    y0 = {"center": H * 0.46 - total_h / 2, "upper": H * 0.22, "lower": H * 0.60}.get(pos, H * 0.46 - total_h / 2)
    hl = {h.lower().strip(".,;:!?¡¿") for h in hl}
    layout = []
    idx = 0
    for li, ln in enumerate(lines):
        lw = f.getbbox(" ".join(ln))[2]
        x = (W - lw) / 2
        for w in ln:
            ww = f.getbbox(w)[2]
            layout.append((idx, w, x, y0 + li * lh))
            x += ww + f.getbbox(" ")[2]
            idx += 1
    fa = A.font(int(size * 0.42))

    def fn(t):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for i, w, x, y in layout:
            u = (t - t0 - i * per_word) / 0.35
            if u <= 0:
                continue
            u = min(u, 1.0)
            a = int(255 * u)
            col = hl_color if w.lower().strip(".,;:!?¡¿") in hl else color
            dy = (1 - u) * 26
            d.text((x + 4, y + 6 + dy), w, font=f, fill=(0, 0, 0, int(a * 0.55)))
            d.text((x, y + dy), w, font=f, fill=col + (a,), stroke_width=max(size // 22, 2), stroke_fill=(0, 0, 0, int(a * 0.85)))
        if author:
            u = min(max((t - t0 - len(layout) * per_word) / 0.4, 0), 1)
            if u > 0:
                d.text((W / 2, y0 + total_h + 56), author, font=fa, fill=(255, 255, 255, int(220 * u)), anchor="mm")
        return lay
    return fn


# ---------------------------------------------------------------- escena completa
def layers_fn(beat, idx, dur):
    """beat: {"bg": {"proc"|"video"|"image": ...}, "text": "frase", "text_pos", "hl": [...], "text_size", "author",
              "dark": 0.35, "stick": {"actors": [...], "props": [...]}}"""
    bg = beat.get("bg") or {"proc": "particles"}
    if isinstance(bg, str):
        bg = {"proc": bg}
    if "video" in bg:
        src = VideoBg(bg["video"], float(bg.get("start", 0)))
        dark = float(beat.get("dark", 0.38))
    elif "image" in bg:
        src = image_fn(bg["image"], dur)
        dark = float(beat.get("dark", 0.38))
    else:
        src = proc_fn(bg.get("proc", "particles"))
        dark = float(beat.get("dark", 0.12 if beat.get("text") else 0.0))
    tl = text_layer(beat["text"], size=int(beat.get("text_size", 96)), pos=beat.get("text_pos", "center"),
                    hl=beat.get("hl", []), author=beat.get("author", ""), t0=float(beat.get("text_t0", 0.35)),
                    per_word=float(beat.get("per_word", 0.28))) if beat.get("text") else None
    st = None
    if beat.get("stick"):
        import stickman
        st = stickman.scene_fn({**beat["stick"], "bg": "transparent"}, idx, dur)
    vig = None
    if dark > 0:
        yy = np.linspace(-1, 1, H)[:, None]
        xx = np.linspace(-1, 1, W)[None, :]
        vig = (1 - dark - 0.22 * (xx ** 2 + yy ** 2) ** 0.8).clip(0.25, 1.0)[..., None].astype("float32")

    def fn(t):
        im = src(t)
        if vig is not None:
            im = Image.fromarray((np.asarray(im, dtype="float32") * vig).astype("uint8"))
        im = im.convert("RGBA")
        z = 1.0 + 0.03 * min(t / max(dur, 0.1), 1.0)
        if st is not None:
            im.alpha_composite(st(t))
        if tl is not None:
            im.alpha_composite(tl(t))
        rgb = im.convert("RGB")
        if idx > 0 and t < 0.12:
            rgb = Image.blend(rgb, Image.new("RGB", (W, H), (255, 255, 255)), 0.25 * (1 - t / 0.12))
        return rgb
    return fn
