"""Arte ilustrado (estilo plano / editorial) dibujado por codigo, en la paleta de Kuramente.
Cada escena es una funcion fn(t) -> imagen RGB 1080x1920 con animacion suave (parallax, flotar, parpadeo).
Se usa como fondo en make_short / compose_video: beat {"layout": "art", "art": "noche"} o {"layout": "phone", "art": "paisaje", ...}.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import animations as A

W, H = 1080, 1920
NAVY, NAVY2, CORAL, CREAM = (47, 74, 124), (14, 22, 46), (224, 96, 68), (246, 240, 228)
SAGE, SKY, SUN, WOOD = (140, 170, 150), (120, 150, 200), (245, 196, 90), (96, 62, 56)
ARTS = ("noche", "papeles", "paisaje", "importar", "vista_previa", "deshacer", "chat", "fuga", "reloj", "recepcion", "espera")


def _gradient(top, bottom, h=H, w=W):
    y = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, dtype=float)[None, None, :]
    b = np.array(bottom, dtype=float)[None, None, :]
    return Image.fromarray(np.broadcast_to(a + (b - a) * y, (h, w, 3)).astype("uint8"), "RGB").convert("RGBA")


def _glow(size, color, alpha=255, blur=60):
    im = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([size, size, size * 2, size * 2], fill=color + (alpha,))
    return im.filter(ImageFilter.GaussianBlur(blur))


def _put(base, im, cx, cy):
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def _rot_put(base, im, cx, cy, ang):
    r = im.rotate(ang, Image.BICUBIC, expand=True)
    _put(base, r, cx, cy)


def _ss(draw, size=(W, H), s=2):
    """Capa RGBA dibujada a doble resolucion y reducida (bordes limpios)."""
    im = Image.new("RGBA", (size[0] * s, size[1] * s), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), s)
    return im.resize(size, Image.LANCZOS)


def _hills(seed, y0, amp, color, freq=(0.004, 0.011), ph=(0, 1.3)):
    xs = np.arange(-60, W + 61, 6)  # mas ancho que el cuadro: asi el parallax no deja costuras
    ys = y0 + amp * (np.sin(xs * freq[0] + seed + ph[0]) * 0.6 + np.sin(xs * freq[1] + seed * 2 + ph[1]) * 0.4)
    pts = [(x + 60, y) for x, y in zip(xs.tolist(), ys.tolist())] + [(W + 120, H + 20), (0, H + 20)]

    def d(dr, s):
        dr.polygon([(x * s, y * s) for x, y in pts], fill=color + (255,))
    return _ss(d, (W + 120, H))


# ------------------------------------------------------------------ NOCHE: consultorio de madrugada
def _noche():
    rs = np.random.RandomState(7)
    stars = [(rs.randint(150, 930), rs.randint(230, 760), rs.uniform(0, 6.3), rs.randint(2, 5)) for _ in range(46)]
    wall = _gradient((26, 38, 76), (40, 56, 100))
    sky_win = _gradient((10, 16, 40), (44, 60, 112), h=640, w=800)

    def skyline(dr, s):
        x = 0
        r2 = np.random.RandomState(3)
        while x < 800:
            w_ = r2.randint(50, 110)
            h_ = r2.randint(90, 300)
            dr.rectangle([x * s, (640 - h_) * s, (x + w_) * s, 640 * s], fill=(18, 26, 56, 255))
            for wy in range(640 - h_ + 20, 620, 34):
                for wx in range(x + 10, x + w_ - 14, 24):
                    if r2.rand() < 0.35:
                        dr.rectangle([wx * s, wy * s, (wx + 10) * s, (wy + 16) * s], fill=(255, 214, 120, 255))
            x += w_ + r2.randint(4, 18)
    sky_win.alpha_composite(_ss(skyline, (800, 640)))
    moon_glow = _glow(150, (255, 240, 200), 120, 50)

    def frame_d(dr, s):
        dr.rounded_rectangle([110 * s, 190 * s, 970 * s, 890 * s], 28 * s, outline=(20, 28, 60, 255), width=30 * s)
        dr.line([540 * s, 200 * s, 540 * s, 880 * s], fill=(20, 28, 60, 255), width=14 * s)
        dr.line([120 * s, 540 * s, 960 * s, 540 * s], fill=(20, 28, 60, 255), width=14 * s)
    frame = _ss(frame_d)

    def desk_d(dr, s):
        dr.rectangle([0, 1380 * s, W * s, H * s], fill=WOOD + (255,))
        dr.rectangle([0, 1380 * s, W * s, 1400 * s], fill=(130, 88, 78, 255))
        for k in range(7):  # vetas
            dr.line([(60 + k * 170) * s, 1420 * s, (140 + k * 170) * s, 1900 * s], fill=(84, 54, 48, 255), width=3 * s)
        # laptop
        dr.polygon([(300 * s, 1385 * s), (760 * s, 1385 * s), (730 * s, 1240 * s), (330 * s, 1240 * s)], fill=(54, 66, 100, 255))
        dr.polygon([(330 * s, 1250 * s), (730 * s, 1250 * s), (708 * s, 1370 * s), (350 * s, 1370 * s)], fill=(236, 230, 214, 255))
        dr.rectangle([270 * s, 1385 * s, 790 * s, 1405 * s], fill=(40, 50, 80, 255))
        # calendario caotico en la pantalla
        for r_ in range(3):
            for c_ in range(5):
                col = [(224, 96, 68), (245, 196, 90), (140, 170, 150), (200, 200, 210)][(r_ * 5 + c_) % 4]
                dr.rounded_rectangle([(360 + c_ * 64) * s, (1268 + r_ * 34) * s, (408 + c_ * 64) * s, (1292 + r_ * 34) * s], 5 * s, fill=col + (255,))
        # taza
        dr.rounded_rectangle([820 * s, 1290 * s, 910 * s, 1390 * s], 14 * s, fill=(246, 240, 228, 255))
        dr.arc([890 * s, 1310 * s, 950 * s, 1370 * s], -90, 90, fill=(246, 240, 228, 255), width=10 * s)
        # lampara
        dr.rectangle([140 * s, 1376 * s, 240 * s, 1392 * s], fill=(40, 50, 80, 255))
        dr.line([190 * s, 1380 * s, 150 * s, 1180 * s], fill=(60, 72, 108, 255), width=12 * s)
        dr.line([150 * s, 1180 * s, 270 * s, 1090 * s], fill=(60, 72, 108, 255), width=12 * s)
        dr.polygon([(215 * s, 1060 * s), (350 * s, 1130 * s), (300 * s, 1190 * s), (190 * s, 1110 * s)], fill=(245, 196, 90, 255))
        # planta
        dr.polygon([(900 * s, 1100 * s), (990 * s, 1100 * s), (975 * s, 1190 * s), (915 * s, 1190 * s)], fill=(224, 96, 68, 255))
        for ang, ln in ((-60, 150), (-30, 190), (0, 210), (30, 190), (60, 150)):
            x2 = 945 + math.sin(math.radians(ang)) * ln
            y2 = 1100 - math.cos(math.radians(ang)) * ln
            dr.line([945 * s, 1100 * s, x2 * s, y2 * s], fill=(110, 150, 120, 255), width=10 * s)
            dr.ellipse([(x2 - 34) * s, (y2 - 52) * s, (x2 + 34) * s, (y2 + 20) * s], fill=(140, 176, 150, 255))
        # celular sobre el escritorio
        dr.rounded_rectangle([560 * s, 1430 * s, 700 * s, 1560 * s], 18 * s, fill=(20, 26, 48, 255))
        dr.rounded_rectangle([568 * s, 1438 * s, 692 * s, 1552 * s], 12 * s, fill=(60, 90, 150, 255))
    desk = _ss(desk_d)
    lamp_light = _glow(260, (255, 214, 120), 110, 90)
    msgs = [("¿Tienes horario?", (255, 255, 255), (30, 40, 70)), ("Confirmo mañana", (37, 211, 102), (255, 255, 255)),
            ("¿Cuánto cuesta?", (255, 255, 255), (30, 40, 70)), ("¿Ya pagué el Yape?", (37, 211, 102), (255, 255, 255))]
    f = A.font(40)
    bubbles = []
    for txt, bg, fg in msgs:
        tw = int(f.getlength(txt)) + 60
        b = Image.new("RGBA", (tw + 30, 150), (0, 0, 0, 0))
        d = ImageDraw.Draw(b)
        d.rounded_rectangle([10, 14, tw + 10, 100], 36, fill=(0, 0, 0, 70))
        d.rounded_rectangle([10, 8, tw + 10, 94], 36, fill=bg + (255,))
        d.polygon([(40, 90), (70, 90), (40, 120)], fill=bg + (255,))
        d.text((tw // 2 + 10, 52), txt, font=f, fill=fg + (255,), anchor="mm")
        bubbles.append(b)

    def fn(t):
        im = wall.copy()
        win = sky_win.copy()
        for (x, y, ph, r) in stars:
            a = 150 + 105 * math.sin(t * 2.2 + ph)
            ImageDraw.Draw(win).ellipse([x - 150 - r / 2, y - 250 - r / 2, x - 150 + r / 2, y - 250 + r / 2], fill=(255, 250, 230, int(a)))
        im.alpha_composite(win, (140, 220))
        _put(im, moon_glow, 790, 380)
        d = ImageDraw.Draw(im)
        d.ellipse([715, 305, 865, 455], fill=(252, 246, 226, 255))
        d.ellipse([745, 295, 885, 435], fill=(34, 46, 92, 255))  # cuarto creciente
        im.alpha_composite(frame)
        im.alpha_composite(desk)
        fl = 0.85 + 0.15 * math.sin(t * 5.1) * math.sin(t * 1.3)
        lg = lamp_light.copy()
        lg.putalpha(lg.getchannel("A").point(lambda v: int(v * fl)))
        _put(im, lg, 290, 1250)
        # vapor
        for k in range(3):
            sx = 865 + 8 * math.sin(t * 2 + k)
            ImageDraw.Draw(im).arc([sx - 18, 1210 - k * 34, sx + 18, 1260 - k * 34], 90, 270 + 40 * math.sin(t * 2 + k), fill=(255, 255, 255, 120), width=5)
        # notificaciones que suben del celular
        for k, b in enumerate(bubbles):
            u = ((t * 0.55 + k * 0.25) % 1.0)
            y = 1420 - u * 760
            a = min(1.0, u * 6) * min(1.0, (1 - u) * 4)
            bb = b.copy()
            bb.putalpha(bb.getchannel("A").point(lambda v, a=a: int(v * a)))
            _put(im, bb, 540 + (k % 2) * 90 - 60 + 14 * math.sin(t * 1.6 + k), y)
        return im.convert("RGB")
    return fn


# ------------------------------------------------------------------ PAPELES: el caos de notas sueltas
def _papeles():
    bg = _gradient((247, 240, 228), (236, 220, 196))
    rs = np.random.RandomState(11)
    notes = []
    data = [("Lunes 5pm ¿?", (245, 196, 90)), ("¿Pagó?", (224, 96, 68)), ("Excel", (150, 190, 160)), ("Llamar", (160, 190, 235)),
            ("¡Cancela!", (224, 96, 68)), ("WhatsApp", (150, 190, 160)), ("Cobrar", (245, 196, 90)), ("Dobles", (160, 190, 235)),
            ("¿Horario?", (245, 196, 90)), ("Recibo", (224, 96, 68))]
    f = A.font(54)
    for i, (txt, col) in enumerate(data):
        n = Image.new("RGBA", (380, 380), (0, 0, 0, 0))
        d = ImageDraw.Draw(n)
        d.rounded_rectangle([22, 34, 360, 372], 14, fill=(60, 40, 30, 60))
        d.rounded_rectangle([14, 20, 350, 356], 14, fill=col + (255,))
        d.rectangle([14, 20, 350, 64], fill=tuple(max(0, c - 22) for c in col) + (255,))
        d.text((182, 210), txt, font=f, fill=(46, 36, 34, 255), anchor="mm")
        for k in range(2):
            d.line([50, 270 + k * 26, 120 + rs.randint(60, 160), 270 + k * 26 + rs.randint(-4, 4)], fill=(46, 36, 34, 120), width=5)
        notes.append((n, rs.randint(120, 960), rs.randint(380, 1500), rs.uniform(-22, 22), rs.uniform(0, 6.3), rs.uniform(0.9, 1.4), i * 0.18))

    def card_d(dr, s):
        dr.rounded_rectangle([0, 0, 520 * s, 640 * s], 26 * s, fill=(255, 255, 255, 255))
        dr.rounded_rectangle([0, 0, 520 * s, 110 * s], 26 * s, fill=(224, 96, 68, 255))
        dr.rectangle([0, 60 * s, 520 * s, 110 * s], fill=(224, 96, 68, 255))
        for r_ in range(5):
            for c_ in range(6):
                dr.rectangle([(26 + c_ * 80) * s, (140 + r_ * 90) * s, (82 + c_ * 80) * s, (200 + r_ * 90) * s], outline=(210, 205, 195, 255), width=3 * s)
        for a_, b_ in ((2, 1), (4, 3), (1, 2), (3, 0)):  # tachones
            x0, y0 = 26 + a_ * 80, 140 + b_ * 90
            dr.line([x0 * s, y0 * s, (x0 + 56) * s, (y0 + 60) * s], fill=(224, 96, 68, 255), width=7 * s)
            dr.line([(x0 + 56) * s, y0 * s, x0 * s, (y0 + 60) * s], fill=(224, 96, 68, 255), width=7 * s)
    card = _ss(card_d, (520, 640))

    def fn(t):
        im = bg.copy()
        _rot_put(im, card, 540 + 10 * math.sin(t * 0.9), 960 + 14 * math.sin(t * 1.3), 4 * math.sin(t * 0.8) - 6)
        for n, x, y, ang, ph, sc, d0 in notes:
            u = A.clamp((t - d0) / 0.45)
            if u <= 0:
                continue
            k = (A.ease_out(u)) * sc * 0.82
            im2 = n.resize((max(int(380 * k), 4), max(int(380 * k), 4)), Image.LANCZOS)
            _rot_put(im, im2, x + 22 * math.sin(t * 1.1 + ph), y + 26 * math.sin(t * 1.5 + ph) + (1 - u) * -80, ang + 7 * math.sin(t * 1.3 + ph))
        return im.convert("RGB")
    return fn


# ------------------------------------------------------------------ PAISAJE: la mente despejada
def _paisaje():
    sky = _gradient((250, 206, 168), (253, 238, 216))
    sun_glow = _glow(220, (255, 232, 180), 230, 70)
    back = _hills(1.0, 1100, 70, (150, 178, 214))
    mid = _hills(2.4, 1300, 90, (128, 162, 140))
    front = _hills(4.1, 1560, 60, (47, 74, 124))
    # persona sentada (silueta amable) sobre la colina del frente
    def person_d(dr, s):
        dr.ellipse([(250 - 38) * s, 60 * s, (250 + 38) * s, 136 * s], fill=(244, 206, 178, 255))
        dr.pieslice([(250 - 42) * s, 52 * s, (250 + 42) * s, 130 * s], 180, 360, fill=(80, 54, 40, 255))
        dr.rounded_rectangle([(250 - 62) * s, 136 * s, (250 + 62) * s, 290 * s], 40 * s, fill=(224, 96, 68, 255))
        dr.ellipse([(250 - 150) * s, 262 * s, (250 + 150) * s, 340 * s], fill=(245, 196, 90, 255))
        dr.ellipse([(250 - 130) * s, 262 * s, (250 + 130) * s, 300 * s], fill=(252, 220, 140, 255))
        dr.arc([(250 - 30) * s, 96 * s, (250 + 30) * s, 126 * s], 20, 160, fill=(120, 60, 50, 255), width=4 * s)
        dr.arc([(250 - 24) * s, 84 * s, (250 - 8) * s, 94 * s], 200, 340, fill=(60, 40, 30, 255), width=4 * s)
        dr.arc([(250 + 8) * s, 84 * s, (250 + 24) * s, 94 * s], 200, 340, fill=(60, 40, 30, 255), width=4 * s)
    person = _ss(person_d, (500, 360))
    cloud = Image.new("RGBA", (520, 200), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cloud)
    for cx, cy, r in ((120, 120, 70), (230, 90, 90), (350, 120, 70), (240, 140, 80)):
        cd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 235))
    halo = _glow(120, (255, 236, 190), 120, 40)

    def fn(t):
        im = sky.copy()
        sy = 900 - 80 * A.ease_out(t / 3.0) + 10 * math.sin(t * 0.6)
        _put(im, sun_glow, 760, sy)
        ImageDraw.Draw(im).ellipse([760 - 120, sy - 120, 760 + 120, sy + 120], fill=(255, 238, 190, 255))
        for k, (cy, sp, sc) in enumerate(((330, 22, 0.9), (560, 14, 0.7), (200, 30, 0.6))):
            x = (t * sp + k * 400) % (W + 700) - 350
            c2 = cloud.resize((int(520 * sc), int(200 * sc)), Image.LANCZOS)
            _put(im, c2, x, cy)
        im.alpha_composite(back, (int(-60 - 8 * math.sin(t * 0.3)), 0))
        im.alpha_composite(mid, (int(-60 + 14 * math.sin(t * 0.3 + 1)), 0))
        for k in range(3):  # pajaros
            bx = (t * 70 + k * 360) % (W + 300) - 150
            by = 470 + k * 90 + 18 * math.sin(t * 2 + k)
            w_ = 26 + 8 * math.sin(t * 7 + k)
            ImageDraw.Draw(im).line([bx - 36, by - w_ / 1.2, bx, by, bx + 36, by - w_ / 1.2], fill=(60, 70, 110, 255), width=6, joint="curve")
        im.alpha_composite(front, (-60, 0))
        _put(im, halo, 540, 1430)
        _put(im, person, 540, 1540 + 6 * math.sin(t * 1.1))
        return im.convert("RGB")
    return fn


# ------------------------------------------------------------------ MIGRACION: lo que dice la voz, mostrado
# Mockups sencillos (sin nombres ni cifras inventadas) para explicar la importacion de datos.
INK = (31, 41, 55)


def _card(dr, box, fill=(255, 255, 255, 255), r=34, outline=(229, 224, 216, 255), shadow=True):
    x0, y0, x1, y1 = box
    if shadow:
        dr.rounded_rectangle([x0, y0 + 10, x1, y1 + 10], r, fill=(31, 41, 55, 28))
    dr.rounded_rectangle(box, r, fill=fill, outline=outline, width=3)


def _text(im, xy, txt, size, fill=INK, anchor="la"):
    ImageDraw.Draw(im).text(xy, txt, font=A.font(size), fill=fill, anchor=anchor)


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _cream_bg():
    return _gradient((250, 246, 238), (240, 232, 216))


def _kura_badge(im, cx, cy, size=170):
    def d(dr, s):
        dr.rounded_rectangle([0, 0, size * s, size * s], 44 * s, fill=NAVY + (255,))
        dr.rounded_rectangle([size * s * .28, size * s * .2, size * s * .4, size * s * .8], 8 * s, fill=(255, 255, 255, 255))
        dr.polygon([(size * s * .42, size * s * .5), (size * s * .74, size * s * .2), (size * s * .8, size * s * .3), (size * s * .56, size * s * .52),
                    (size * s * .8, size * s * .72), (size * s * .72, size * s * .8)], fill=(255, 255, 255, 255))
    _put(im, _ss(d, (size, size)), cx, cy)


SOURCES = (("Excel", (33, 115, 70)), ("Google Sheets", (15, 157, 88)), ("Google Calendar", (66, 133, 244)), ("Calendly", (0, 107, 255)))


def _importar():
    bg = _cream_bg()
    oy = 140  # baja todo el dibujo para centrarlo
    stat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i, (name, col) in enumerate(SOURCES):
        y = 330 + oy + i * 150

        def card(dr, s, y=y, col=col):
            _card(dr, (50 * s, y * s, 560 * s, (y + 118) * s), r=30 * s)
            dr.rounded_rectangle([76 * s, (y + 26) * s, 142 * s, (y + 92) * s], 16 * s, fill=col + (255,))
        stat.alpha_composite(_ss(card))
        _text(stat, (170, y + 59), name, 40, INK, "lm")

    def dest(dr, s):
        _card(dr, (650 * s, (430 + oy) * s, 1030 * s, (930 + oy) * s), fill=(255, 255, 255, 255), r=44 * s)
        for k in range(3):
            dr.rounded_rectangle([685 * s, (690 + oy + k * 70) * s, 995 * s, (744 + oy + k * 70) * s], 22 * s, fill=(237, 232, 248, 255))
    stat.alpha_composite(_ss(dest))
    for k, lab in enumerate(("Pacientes", "Agenda", "Ingresos")):
        _text(stat, (840, 717 + oy + k * 70), lab, 32, NAVY, "mm")
    _text(stat, (540, 1040 + oy), "Todo lo que ya tienes,", 46, NAVY, "mm")
    _text(stat, (540, 1100 + oy), "en un solo lugar", 46, CORAL, "mm")
    ty = 600 + oy  # punto de llegada

    def fn(t):
        im = bg.copy()
        im.alpha_composite(stat)
        dr = ImageDraw.Draw(im)
        _kura_badge(im, 840, 520 + oy, 130)
        _text(im, (840, 625 + oy), "Kuramente", 36, NAVY, "mm")
        for i in range(4):
            y = 330 + oy + i * 150 + 59
            dr.line([(560, y), (650, ty)], fill=(205, 198, 184, 255), width=4)
            for k in range(3):
                u = ((t * 0.55 + i * 0.21 + k / 3) % 1.0)
                x = 560 + 90 * u
                yy = y + (ty - y) * u
                r = 10 if 0.1 < u < 0.9 else 4
                dr.ellipse([x - r, yy - r, x + r, yy + r], fill=CORAL + (255,))
        return im.convert("RGB")
    return fn


def _vista_previa():
    bg = _cream_bg()
    rows = 6

    def card(dr, s):
        _card(dr, (70 * s, 330 * s, 1010 * s, 1230 * s), r=44 * s)
        dr.rounded_rectangle([70 * s, 330 * s, 1010 * s, 450 * s], 44 * s, fill=NAVY + (255,))
        dr.rectangle([70 * s, 400 * s, 1010 * s, 450 * s], fill=NAVY + (255,))
        for i in range(rows):
            y = 490 + i * 100
            dr.rounded_rectangle([110 * s, y * s, 970 * s, (y + 78) * s], 18 * s, fill=(247, 244, 238, 255))
        dr.rounded_rectangle([110 * s, 1130 * s, 970 * s, 1210 * s], 26 * s, fill=CORAL + (255,))
    stat = _ss(card)
    _text(stat, (110, 390), "Vista previa", 44, (255, 255, 255), "lm")
    _text(stat, (970, 390), "antes de guardar", 30, (200, 210, 235), "rm")
    _text(stat, (540, 1170), "Confirmar importación", 38, (255, 255, 255), "mm")
    widths = (360, 300, 420, 330, 390, 280)

    def fn(t):
        im = bg.copy()
        im.alpha_composite(stat)
        dr = ImageDraw.Draw(im)
        for i in range(rows):
            y = 490 + i * 100
            dr.rounded_rectangle([140, y + 26, 140 + widths[i], y + 52], 12, fill=(205, 198, 184, 255))
            dr.rounded_rectangle([140 + widths[i] + 24, y + 26, 140 + widths[i] + 24 + 120, y + 52], 12, fill=(225, 219, 207, 255))
            u = _ease((t - 0.5 - i * 0.35) / 0.35)
            if u > 0:
                r = 26 * u
                cx, cy = 925, y + 39
                dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(61, 131, 97, 255))
                if u > 0.7:
                    dr.line([(cx - 11, cy), (cx - 3, cy + 9), (cx + 12, cy - 9)], fill=(255, 255, 255, 255), width=6, joint="curve")
        return im.convert("RGB")
    return fn


def _deshacer():
    bg = _cream_bg()

    def card(dr, s):
        _card(dr, (90 * s, 360 * s, 990 * s, 1180 * s), r=48 * s)
        dr.rounded_rectangle([150 * s, 940 * s, 930 * s, 1070 * s], 40 * s, fill=NAVY + (255,))
    stat = _ss(card)
    _text(stat, (540, 560), "Importación lista", 56, NAVY, "mm")
    _text(stat, (540, 1005), "↩  Deshacer", 54, (255, 255, 255), "mm")
    _text(stat, (540, 1124), "disponible por 7 días", 36, (92, 87, 72), "mm")

    def fn(t):
        im = bg.copy()
        im.alpha_composite(stat)
        dr = ImageDraw.Draw(im)
        u = _ease(t / 0.6)
        r = 58 * u
        dr.ellipse([540 - r, 440 - r, 540 + r, 440 + r], fill=(61, 131, 97, 255))
        if u > 0.8:
            dr.line([(540 - 22, 440), (540 - 6, 458), (540 + 28, 420)], fill=(255, 255, 255, 255), width=12, joint="curve")
        for i in range(7):  # 7 casillas de dias que se van llenando
            x = 540 + (i - 3) * 118
            on = ((t * 1.3) % 8.4) > i + 0.6
            dr.rounded_rectangle([x - 46, 700, x + 46, 800], 22, fill=(CORAL if on else (237, 232, 248)) + (255,))
            _text(im, (x, 750), str(i + 1), 42, (255, 255, 255) if on else NAVY, "mm")
        return im.convert("RGB")
    return fn


# ------------------------------------------------------------------ ARTES DEL PROBLEMA (cada uno con su propia paleta)
SKINS = ((241, 194, 160), (205, 150, 112), (158, 108, 78), (224, 172, 135))
CLOTH = ((224, 96, 68), (47, 74, 124), (90, 150, 130), (245, 196, 90), (150, 110, 190), (60, 60, 80))


def _persona(h, cloth, skin, hair=(50, 38, 34), pose="stand", s=2):
    """Figura plana de cuerpo entero (alto h px). pose: stand | sit"""
    w = int(h * 0.55)
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w * s // 2
    hr = int(h * 0.09 * s)
    top = int(h * 0.02 * s)
    d.rounded_rectangle([cx - int(h * .17 * s), int(h * .22 * s), cx + int(h * .17 * s), int(h * .60 * s)], int(h * .08 * s), fill=cloth + (255,))
    leg = (45, 52, 75, 255)
    if pose == "sit":
        d.rounded_rectangle([cx - int(h * .17 * s), int(h * .55 * s), cx + int(h * .30 * s), int(h * .66 * s)], int(h * .04 * s), fill=leg)
        d.rounded_rectangle([cx + int(h * .22 * s), int(h * .55 * s), cx + int(h * .30 * s), int(h * .98 * s)], int(h * .03 * s), fill=leg)
    else:
        d.rounded_rectangle([cx - int(h * .15 * s), int(h * .56 * s), cx - int(h * .02 * s), int(h * .98 * s)], int(h * .03 * s), fill=leg)
        d.rounded_rectangle([cx + int(h * .02 * s), int(h * .56 * s), cx + int(h * .15 * s), int(h * .98 * s)], int(h * .03 * s), fill=leg)
    d.rounded_rectangle([cx - int(h * .26 * s), int(h * .24 * s), cx - int(h * .17 * s), int(h * .52 * s)], int(h * .04 * s), fill=cloth + (255,))
    d.rounded_rectangle([cx + int(h * .17 * s), int(h * .24 * s), cx + int(h * .26 * s), int(h * .52 * s)], int(h * .04 * s), fill=cloth + (255,))
    d.rectangle([cx - int(h * .03 * s), int(h * .17 * s), cx + int(h * .03 * s), int(h * .24 * s)], fill=skin + (255,))
    d.ellipse([cx - hr, top + int(h * .06 * s), cx + hr, top + int(h * .06 * s) + 2 * hr], fill=skin + (255,))
    d.pieslice([cx - hr - 3, top + int(h * .06 * s) - 6, cx + hr + 3, top + int(h * .06 * s) + 2 * hr], 180, 360, fill=hair + (255,))
    return im.resize((w, h), Image.LANCZOS)


def _chat():
    """Chat oscuro tipo mensajeria: llegan mensajes, queda un 'visto' sin respuesta."""
    bg = _gradient((11, 31, 29), (6, 18, 20))
    msgs = ((0.6, "Hola, ¿atiendes esta semana?", False), (2.0, "¿Tienes horarios hoy?", False), (3.4, "¿Cuánto cuesta la primera sesión?", False), (4.8, "Hola…?", False))

    def fn(t):
        im = bg.copy()
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle([60, 240, 1020, 330], 30, fill=(20, 52, 48, 255))
        dr.ellipse([88, 256, 148, 316], fill=(90, 150, 130, 255))
        dr.text((172, 285), "Paciente nuevo", font=A.font(40), fill=(235, 245, 240), anchor="lm")
        dr.text((172, 316), "en línea", font=A.font(26), fill=(120, 200, 160), anchor="lm")
        y = 400
        for t0, txt, me in msgs:
            u = _ease((t - t0) / 0.35)
            if u <= 0:
                continue
            f = A.font(40)
            w = int(dr.textlength(txt, font=f)) + 70
            h = 96
            x0 = 80
            yy = y + (1 - u) * 40
            dr.rounded_rectangle([x0, yy, x0 + w, yy + h], 34, fill=(31, 70, 64, int(255 * u)))
            dr.text((x0 + 35, yy + h / 2), txt, font=f, fill=(235, 245, 240), anchor="lm")
            dr.text((x0 + w - 8, yy + h + 8), "11:42 p. m.", font=A.font(24), fill=(120, 150, 140), anchor="rm")
            y += 160
        if t > 5.4:  # nadie responde: puntos "esperando"
            for k in range(3):
                on = int(t * 3) % 3 == k
                r = 12 if on else 8
                dr.ellipse([100 + k * 36 - r, y + 40 - r, 100 + k * 36 + r, y + 40 + r], fill=(120, 150, 140, 255))
        dr.rounded_rectangle([60, 1180, 1020, 1270], 45, fill=(20, 52, 48, 255))
        dr.text((110, 1225), "Escribe un mensaje…", font=A.font(36), fill=(100, 130, 120), anchor="lm")
        return im.convert("RGB")
    return fn


def _fuga():
    """Pacientes (siluetas) que se van caminando; los colores delatan la fuga."""
    bg = _gradient((255, 208, 150), (240, 150, 110))
    ppl = [(_persona(520, CLOTH[i % 6], SKINS[i % 4]), 120 + i * 170, 0.55 + 0.1 * (i % 3)) for i in range(5)]
    door = _ss(lambda dr, s: (dr.rounded_rectangle([0, 0, 300 * s, 760 * s], 30 * s, fill=(120, 70, 60, 255)),
                              dr.rounded_rectangle([30 * s, 30 * s, 270 * s, 730 * s], 20 * s, fill=(255, 238, 200, 255))), (300, 760))

    def fn(t):
        im = bg.copy()
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 1180, W, H], fill=(190, 100, 80, 255))
        dr.rectangle([0, 1180, W, 1196], fill=(160, 80, 66, 255))
        _put(im, door, 900, 800)
        for i, (p, x0, sp) in enumerate(ppl):
            x = x0 + (t * 90 * sp) + i * 14
            bob = 8 * math.sin(t * 7 + i)
            if x < 900:
                _put(im, p, x, 940 + bob)
        txt = f"{min(5, int(t / 1.4) + 0)} se fueron" if False else ""
        return im.convert("RGB")
    return fn


def _reloj():
    bg = _gradient((70, 40, 110), (30, 20, 60))
    face = _ss(lambda dr, s: (dr.ellipse([0, 0, 640 * s, 640 * s], fill=(255, 255, 255, 255), outline=(224, 96, 68, 255), width=22 * s),
                              [dr.line([(320 * s + 250 * s * math.sin(math.radians(a)), 320 * s - 250 * s * math.cos(math.radians(a))),
                                        (320 * s + 290 * s * math.sin(math.radians(a)), 320 * s - 290 * s * math.cos(math.radians(a)))], fill=(47, 74, 124, 255), width=10 * s) for a in range(0, 360, 30)]), (640, 640))

    def fn(t):
        im = bg.copy()
        _put(im, face, 540, 760)
        dr = ImageDraw.Draw(im)
        a_m, a_h = t * 260, t * 22
        for a, ln, w_, col in ((a_h, 150, 22, (47, 74, 124)), (a_m, 220, 14, (224, 96, 68))):
            dr.line([(540, 760), (540 + ln * math.sin(math.radians(a)), 760 - ln * math.cos(math.radians(a)))], fill=col + (255,), width=w_)
        dr.ellipse([524, 744, 556, 776], fill=(47, 74, 124, 255))
        for k in range(5):  # notificaciones que se acumulan sin respuesta
            u = ((t * 0.5 + k * 0.2) % 1.0)
            x = 150 + k * 190
            y = 1120 - u * 250
            dr.rounded_rectangle([x - 64, y - 34, x + 64, y + 34], 30, fill=(224, 96, 68, int(255 * min(1, u * 6, (1 - u) * 3))))
            dr.text((x, y), "1", font=A.font(38), fill=(255, 255, 255), anchor="mm")
        return im.convert("RGB")
    return fn


def _recepcion():
    bg = _gradient((255, 226, 130), (250, 190, 90))
    p = _persona(800, CLOTH[1], SKINS[0], pose="stand")
    desk = _ss(lambda dr, s: dr.rounded_rectangle([0, 0, 860 * s, 300 * s], 30 * s, fill=(120, 70, 56, 255)), (860, 300))

    def fn(t):
        im = bg.copy()
        dr = ImageDraw.Draw(im)
        _put(im, p, 540, 800 + 6 * math.sin(t * 3))
        _put(im, desk, 540, 1190)
        for k in range(6):  # papeles y mensajes que caen
            u = ((t * 0.35 + k / 6) % 1.0)
            x = 140 + k * 160 + 30 * math.sin(t * 2 + k)
            y = 260 + u * 700
            dr.rounded_rectangle([x - 50, y - 36, x + 50, y + 36], 8, fill=(255, 255, 255, 255), outline=(200, 190, 170, 255), width=3)
            dr.line([x - 30, y - 8, x + 30, y - 8], fill=(200, 190, 170, 255), width=5)
            dr.line([x - 30, y + 12, x + 12, y + 12], fill=(200, 190, 170, 255), width=5)
        ring = int(t * 6) % 2  # telefono que suena
        dr.rounded_rectangle([760 + ring * 4, 1010, 880 + ring * 4, 1140], 18, fill=(40, 44, 70, 255))
        dr.ellipse([930 - 40, 1010 - 40, 930 + 40, 1010 + 40], fill=(224, 96, 68, 255))
        dr.text((930, 1010), "!", font=A.font(56), fill=(255, 255, 255), anchor="mm")
        return im.convert("RGB")
    return fn


def _espera():
    bg = _gradient((190, 215, 232), (150, 180, 205))
    p = _persona(700, CLOTH[2], SKINS[2], pose="sit")
    bench = _ss(lambda dr, s: (dr.rounded_rectangle([0, 0, 760 * s, 56 * s], 20 * s, fill=(110, 78, 60, 255)),
                               dr.rectangle([60 * s, 56 * s, 90 * s, 170 * s], fill=(80, 58, 46, 255)),
                               dr.rectangle([670 * s, 56 * s, 700 * s, 170 * s], fill=(80, 58, 46, 255))), (760, 170))

    def fn(t):
        im = bg.copy()
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 1250, W, H], fill=(120, 140, 160, 255))
        _put(im, p, 520, 900)
        _put(im, bench, 540, 1195)
        # reloj de pared y burbuja de pensamiento con puntos
        dr.ellipse([760, 330, 960, 530], fill=(255, 255, 255, 255), outline=(47, 74, 124, 255), width=10)
        a = t * 120
        dr.line([(860, 430), (860 + 70 * math.sin(math.radians(a)), 430 - 70 * math.cos(math.radians(a)))], fill=(224, 96, 68, 255), width=9)
        dr.line([(860, 430), (860 + 45 * math.sin(math.radians(a / 12)), 430 - 45 * math.cos(math.radians(a / 12)))], fill=(47, 74, 124, 255), width=12)
        dr.ellipse([180, 300, 620, 500], fill=(255, 255, 255, 255))
        dr.ellipse([420, 505, 450, 535], fill=(255, 255, 255, 255))
        for k in range(3):
            on = int(t * 2.5) % 4 > k
            r = 20 if on else 12
            dr.ellipse([290 + k * 90 - r, 400 - r, 290 + k * 90 + r, 400 + r], fill=(47, 74, 124, 255))
        return im.convert("RGB")
    return fn


_BUILD = {"noche": _noche, "papeles": _papeles, "paisaje": _paisaje,
          "importar": _importar, "vista_previa": _vista_previa, "deshacer": _deshacer,
          "chat": _chat, "fuga": _fuga, "reloj": _reloj, "recepcion": _recepcion, "espera": _espera}
_CACHE = {}


def bg_fn(name):
    """Devuelve fn(t) -> imagen RGB del arte `name` (noche | papeles | paisaje | importar | vista_previa | deshacer)."""
    if name not in _BUILD:
        raise ValueError(f"arte debe ser uno de {list(_BUILD)}")
    if name not in _CACHE:
        _CACHE[name] = _BUILD[name]()
    return _CACHE[name]
