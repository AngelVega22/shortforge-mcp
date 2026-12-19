"""Tres estilos de animacion nuevos (de las referencias del usuario), todo dibujado por codigo (Pillow + numpy), sin GPU:

  blobs      -> blobs planos de colores sobre papel crema, titulo "a mano", notas tipo post-it, monedas.
  pixelroom  -> cuarto pixel-art (cama, escritorio, ventana con luna) con barra de vida (HP) y sobres/avisos que llegan.
  split      -> pantalla dividida: mundo 3D (mundo3d.py) arriba y tarjeta educativa abajo (titulo, lineas, imagen).

Cada uno expone scene_fn(beat, idx, dur) -> fn(t) -> PIL.Image RGB 1080x1920, igual que mundo3d.
Beats:
  blobs:     {"fondo":"crema|menta|rosa","titulo":"...","blobs":[{"x":.3,"y":.55,"color":[r,g,b],"cara":"shock|happy|sad|angry|think|smirk","anim":"bounce|shake|idle|squish","size":300,"label":"..."}],
              "items":[{"tipo":"nota|moneda|tab","x":.5,"y":.4,"texto":"..","color":[..],"rot":-6,"t0":0.3,"cae":true}], "props":[...stickman props...]}
  pixelroom: {"hp":[100,40],"hp_label":"PACIENCIA","avisos":[{"t0":0.4,"texto":"¿Tiene hora?"}],"noche":true,"cara":"shock|happy|sad|neutral","anim":"idle|shake|jump","props":[...]}
  split:     {"top":{...beat mundo3d (mundo: {...})},"card":{"titulo":"..","lineas":["..",".."],"imagen":"web/x.png","color":[..],"numero":"3"}, "props":[...]}
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import animations as A

W, H = 1080, 1920
SS = 2
INK = (34, 30, 40)

_CACHE = {}


def _ease(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def _back(u):
    u = max(0.0, min(1.0, u))
    c1 = 1.70158
    return 1 + (c1 + 1) * (u - 1) ** 3 + c1 * (u - 1) ** 2


def _overlay_props(rgb, beat, t):
    props = beat.get("props") or []
    if not props:
        return rgb
    import stickman as K
    lay = Image.new("RGBA", (K.W * K.SS, K.H * K.SS), (0, 0, 0, 0))
    for p in props:
        K.draw_prop(lay, p, t)
    return Image.alpha_composite(rgb.convert("RGBA"), lay.reduce(K.SS)).convert("RGB")


# =================================================================== BLOBS
PAPEL = {"crema": ((247, 238, 218), (238, 226, 198)), "menta": ((226, 244, 232), (204, 232, 214)), "rosa": ((252, 232, 232), (244, 210, 214)),
         "azul": ((226, 236, 250), (204, 220, 244))}


def _papel(nombre):
    k = ("papel", nombre)
    if k in _CACHE:
        return _CACHE[k]
    c0, c1 = PAPEL.get(nombre, PAPEL["crema"])
    yy = np.linspace(0, 1, H)[:, None, None]
    base = np.array(c0)[None, None, :] * (1 - yy) + np.array(c1)[None, None, :] * yy
    base = np.broadcast_to(base, (H, W, 3)).copy()
    rs = np.random.RandomState(3)
    base += rs.normal(0, 3.2, (H, W, 1))  # grano de papel
    img = Image.fromarray(np.clip(base, 0, 255).astype("uint8"), "RGB")
    d = ImageDraw.Draw(img)
    for yv in range(160, H, 120):  # renglones muy tenues de cuaderno
        d.line([(0, yv), (W, yv)], fill=tuple(int(v * 0.965) for v in c1), width=2)
    _CACHE[k] = img
    return img


def _blob_pts(cx, cy, r, t, seed, squish=0.0):
    n = 56
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        w = 1 + 0.055 * math.sin(3 * a + t * 2.2 + seed) + 0.04 * math.sin(5 * a - t * 1.7 + seed * 2)
        rx = r * w * (1 + squish)
        ry = r * w * (1 - squish) * 0.96
        pts.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry))
    return pts


def _cara_blob(d, cx, cy, r, cara, t):
    s = r / 150.0
    ex = 52 * s
    ey = cy - 18 * s
    pupil = lambda x, y, rr: d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=INK)
    eye = lambda x, y, rr: d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255), outline=INK, width=int(5 * s) + 1)
    look = math.sin(t * 1.3) * 5 * s
    if cara == "shock":
        for sx in (-1, 1):
            eye(cx + sx * ex, ey, 34 * s)
            pupil(cx + sx * ex + look, ey, 7 * s)
        d.ellipse([cx - 22 * s, cy + 34 * s, cx + 22 * s, cy + 86 * s], fill=INK)
    elif cara == "happy":
        for sx in (-1, 1):
            eye(cx + sx * ex, ey, 24 * s)
            pupil(cx + sx * ex + look, ey, 11 * s)
        d.arc([cx - 50 * s, cy + 6 * s, cx + 50 * s, cy + 84 * s], 15, 165, fill=INK, width=int(8 * s) + 1)
    elif cara == "sad":
        for sx in (-1, 1):
            eye(cx + sx * ex, ey + 6 * s, 24 * s)
            pupil(cx + sx * ex, ey + 14 * s, 11 * s)
            d.line([(cx + sx * ex - 28 * s * (-sx), ey - 34 * s), (cx + sx * ex + 28 * s * (-sx), ey - 22 * s)], fill=INK, width=int(7 * s) + 1)
        d.arc([cx - 40 * s, cy + 50 * s, cx + 40 * s, cy + 110 * s], 195, 345, fill=INK, width=int(8 * s) + 1)
    elif cara == "angry":
        for sx in (-1, 1):
            eye(cx + sx * ex, ey, 22 * s)
            pupil(cx + sx * ex, ey + 3 * s, 10 * s)
            d.line([(cx + sx * ex - 30 * s * sx, ey - 38 * s), (cx + sx * ex + 24 * s * sx, ey - 20 * s)], fill=INK, width=int(9 * s) + 1)
        d.line([(cx - 38 * s, cy + 58 * s), (cx + 38 * s, cy + 58 * s)], fill=INK, width=int(9 * s) + 1)
    elif cara == "think":
        for sx in (-1, 1):
            eye(cx + sx * ex, ey, 24 * s)
            pupil(cx + sx * ex + 9 * s, ey - 9 * s, 10 * s)
        d.line([(cx - 24 * s, cy + 56 * s), (cx + 30 * s, cy + 50 * s)], fill=INK, width=int(8 * s) + 1)
    else:  # smirk
        for sx in (-1, 1):
            eye(cx + sx * ex, ey, 26 * s)
            pupil(cx + sx * ex + 8 * s, ey, 11 * s)
        d.arc([cx - 30 * s, cy + 30 * s, cx + 60 * s, cy + 84 * s], 10, 150, fill=INK, width=int(8 * s) + 1)


def _fuente(sz):
    return A.font(int(sz))


def _nota(img, d, cx, cy, texto, color, rot, sc=1.0, w=330, h=300):
    tile = Image.new("RGBA", (int(w * SS * sc) + 80, int(h * SS * sc) + 80), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    ox, oy = 40, 40
    ww, hh = int(w * SS * sc), int(h * SS * sc)
    td.rectangle([ox + 8, oy + 12, ox + ww + 8, oy + hh + 12], fill=(0, 0, 0, 60))  # sombra
    td.rectangle([ox, oy, ox + ww, oy + hh], fill=tuple(color) + (255,), outline=INK, width=5 * SS // 2)
    td.rectangle([ox, oy, ox + ww, oy + 34 * SS // 2], fill=tuple(int(v * 0.88) for v in color) + (255,), outline=INK, width=4)
    f = _fuente(46 * SS * sc)
    words = texto.split()
    lines, cur = [], ""
    for wd in words:
        if cur and td.textlength(cur + " " + wd, font=f) > ww - 40:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    lines.append(cur)
    y0 = oy + hh / 2 - (len(lines) - 1) * 28 * SS * sc / 2 + 12
    for i, ln in enumerate(lines):
        td.text((ox + ww / 2, y0 + i * 56 * SS * sc / 2 * 1.1), ln, font=f, fill=INK, anchor="mm")
    tile = tile.rotate(rot, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)))


def blobs_fn(beat, idx, dur):
    fondo = beat.get("fondo", "crema")
    blobs = beat.get("blobs", [])
    items = beat.get("items", [])
    titulo = beat.get("titulo")

    def fn(t):
        bg = _papel(fondo).convert("RGBA").resize((W * SS, H * SS), Image.BILINEAR)
        d = ImageDraw.Draw(bg)
        # titulo "a mano": inclinado, con subrayado ondulado
        if titulo:
            u = _back((t - 0.1) / 0.45)
            f = _fuente(104 * SS)
            lines = titulo.split("\n")
            tl = Image.new("RGBA", (W * SS, 520 * SS), (0, 0, 0, 0))
            td = ImageDraw.Draw(tl)
            yy = 90 * SS
            for ln in lines:
                td.text((W * SS / 2 + 5, yy + 6), ln, font=f, fill=(0, 0, 0, 40), anchor="mm")
                td.text((W * SS / 2, yy), ln, font=f, fill=INK, anchor="mm")
                tw = td.textlength(ln, font=f)
                pts = [(W * SS / 2 - tw / 2 + k * 14 * SS, yy + 66 * SS + math.sin(k * 0.9) * 7 * SS) for k in range(int(tw / (14 * SS)) + 1)]
                td.line(pts, fill=(230, 90, 70), width=9 * SS)
                yy += 150 * SS
            tl = tl.rotate(-2.2, resample=Image.BICUBIC)
            if u < 1:
                tl = tl.resize((max(1, int(tl.width * (0.6 + 0.4 * u))), max(1, int(tl.height * (0.6 + 0.4 * u)))), Image.BILINEAR)
            bg.alpha_composite(tl, (int(W * SS / 2 - tl.width / 2), int(150 * SS)))
        # items: notas, monedas, tabs
        for k, it in enumerate(items):
            t0 = float(it.get("t0", 0.2 + 0.25 * k))
            if t < t0:
                continue
            u = _ease((t - t0) / 0.55)
            x, y = it.get("x", 0.5) * W * SS, it.get("y", 0.5) * H * SS
            if it.get("cae", True):
                y = y - (1 - u) * 420 * SS
            tipo = it.get("tipo", "nota")
            if tipo == "moneda":
                r = it.get("size", 70) * SS
                d.ellipse([x - r + 6, y - r + 10, x + r + 6, y + r + 10], fill=(0, 0, 0, 50))
                d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(it.get("color", (250, 204, 70))), outline=INK, width=6)
                d.text((x, y), it.get("texto", "S/"), font=_fuente(r * 0.9), fill=INK, anchor="mm")
            else:
                _nota(bg, d, x, y, it.get("texto", ""), it.get("color", (255, 226, 120)), it.get("rot", -5) + math.sin(t * 2 + k) * 1.2, it.get("sc", 1.0),
                      it.get("w", 330), it.get("h", 300))
        # blobs
        for k, b in enumerate(blobs):
            cx, cy = b.get("x", 0.5) * W * SS, b.get("y", 0.6) * H * SS
            r = b.get("size", 300) / 2 * SS
            anim = b.get("anim", "bounce")
            t0 = float(b.get("t0", 0.0))
            tt = max(t - t0, 0)
            u = _back(tt / 0.5)
            sq = 0.0
            if anim == "bounce":
                cy -= abs(math.sin(tt * 3.0 + k)) * 60 * SS
                sq = 0.05 * math.cos(tt * 6.0 + k)
            elif anim == "shake":
                cx += math.sin(tt * 38) * 10 * SS
            elif anim == "squish":
                sq = 0.12 * math.sin(tt * 5)
            elif anim == "jump":
                cy -= abs(math.sin(tt * 5.0)) * 130 * SS
            r *= max(0.01, u)
            col = tuple(b.get("color", (110, 150, 240)))
            # sombra
            d.ellipse([cx - r * 0.8, cy + r * 0.9, cx + r * 0.8, cy + r * 1.05], fill=(0, 0, 0, 38))
            pts = _blob_pts(cx, cy, r, t, k * 1.7, sq)
            d.polygon(pts, fill=col, outline=INK)
            d.line(pts + [pts[0]], fill=INK, width=7 * SS // 2 + 2, joint="curve")
            # brillo
            d.ellipse([cx - r * 0.55, cy - r * 0.62, cx - r * 0.2, cy - r * 0.32], fill=tuple(min(255, int(v + 50)) for v in col))
            _cara_blob(d, cx, cy, r, b.get("cara", "happy"), t)
            if b.get("label"):
                f = _fuente(54 * SS)
                tw = d.textlength(b["label"], font=f)
                d.rounded_rectangle([cx - tw / 2 - 28 * SS, cy + r + 24 * SS, cx + tw / 2 + 28 * SS, cy + r + 98 * SS], 28 * SS, fill=(255, 255, 255, 235), outline=INK, width=5)
                d.text((cx, cy + r + 61 * SS), b["label"], font=f, fill=INK, anchor="mm")
        rgb = bg.convert("RGB").resize((W, H), Image.LANCZOS)
        return _overlay_props(rgb, beat, t)
    return fn


# =================================================================== PIXELROOM
PW, PH, PS = 270, 480, 4  # lienzo pixel -> x4 = 1080x1920
PAL = {"pared": (58, 52, 104), "pared2": (70, 62, 120), "piso": (150, 98, 62), "piso2": (128, 82, 52), "luna": (255, 244, 190), "cielo": (22, 24, 60),
       "cama": (210, 80, 90), "cama2": (170, 56, 70), "manta": (240, 220, 190), "mesa": (120, 76, 46), "pc": (40, 44, 60), "pc2": (90, 220, 190), "lampara": (255, 214, 96)}


def _px(d, x, y, w, h, c):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=c)


def _sprite(d, x, y, cara, bob, camisa=(70, 150, 225)):
    # personaje 14x22 px
    y += bob
    _px(d, x + 3, y, 8, 8, (232, 184, 140))      # cabeza
    _px(d, x + 3, y, 8, 3, (60, 40, 30))         # pelo
    ink = (24, 20, 28)
    if cara == "shock":
        _px(d, x + 4, y + 4, 2, 2, (255, 255, 255)); _px(d, x + 8, y + 4, 2, 2, (255, 255, 255))
        _px(d, x + 5, y + 5, 1, 1, ink); _px(d, x + 9, y + 5, 1, 1, ink); _px(d, x + 6, y + 6, 2, 2, ink)
    elif cara == "sad":
        _px(d, x + 5, y + 4, 1, 2, ink); _px(d, x + 9, y + 4, 1, 2, ink); _px(d, x + 6, y + 7, 3, 1, ink)
    elif cara == "happy":
        _px(d, x + 5, y + 4, 1, 2, ink); _px(d, x + 9, y + 4, 1, 2, ink); _px(d, x + 5, y + 6, 1, 1, ink); _px(d, x + 9, y + 6, 1, 1, ink); _px(d, x + 6, y + 7, 3, 1, ink)
    else:
        _px(d, x + 5, y + 4, 1, 2, ink); _px(d, x + 9, y + 4, 1, 2, ink); _px(d, x + 6, y + 7, 3, 1, ink)
    _px(d, x + 2, y + 8, 10, 8, camisa)           # cuerpo
    _px(d, x, y + 9, 2, 6, camisa); _px(d, x + 12, y + 9, 2, 6, camisa)  # brazos
    _px(d, x + 3, y + 16, 3, 6, (34, 40, 90)); _px(d, x + 8, y + 16, 3, 6, (34, 40, 90))  # piernas


def pixelroom_fn(beat, idx, dur):
    hp = beat.get("hp")
    avisos = beat.get("avisos", [])
    noche = beat.get("noche", True)
    cara = beat.get("cara", "neutral")
    anim = beat.get("mov", "idle")  # (no "anim": esa clave la usa reel.py para las animaciones ilustradas)
    label = beat.get("hp_label", "HP")

    def fn(t):
        im = Image.new("RGB", (PW, PH), PAL["pared"])
        d = ImageDraw.Draw(im)
        # pared con franjas
        for yy in range(0, 330, 24):
            _px(d, 0, yy, PW, 12, PAL["pared2"])
        # ventana con cielo y luna
        _px(d, 150, 90, 96, 110, (200, 190, 220)); _px(d, 154, 94, 88, 102, PAL["cielo"] if noche else (130, 200, 250))
        rs = np.random.RandomState(2)
        if noche:
            for _ in range(14):
                _px(d, 156 + rs.randint(0, 84), 96 + rs.randint(0, 48), 1, 1, (255, 255, 255))
            _px(d, 214, 104, 14, 14, PAL["luna"]); _px(d, 218, 104, 10, 12, PAL["cielo"] if False else PAL["luna"])
        _px(d, 196, 94, 2, 102, (200, 190, 220)); _px(d, 154, 144, 88, 2, (200, 190, 220))
        # piso
        _px(d, 0, 330, PW, PH - 330, PAL["piso"])
        for xx in range(0, PW, 30):
            _px(d, xx, 330, 2, PH - 330, PAL["piso2"])
        # cama (izquierda)
        _px(d, 14, 250, 92, 34, PAL["cama2"]); _px(d, 14, 268, 92, 44, PAL["cama"]); _px(d, 20, 256, 30, 14, PAL["manta"])
        _px(d, 10, 244, 6, 76, PAL["cama2"])
        # escritorio + pc (derecha)
        _px(d, 160, 260, 96, 10, PAL["mesa"]); _px(d, 166, 270, 6, 50, PAL["mesa"]); _px(d, 244, 270, 6, 50, PAL["mesa"])
        _px(d, 186, 226, 36, 28, PAL["pc"]); _px(d, 189, 229, 30, 22, PAL["pc2"] if int(t * 2) % 2 == 0 else (60, 180, 160)); _px(d, 200, 254, 8, 6, PAL["pc"])
        _px(d, 232, 244, 4, 16, (200, 200, 210)); _px(d, 228, 238, 12, 8, PAL["lampara"])
        # sprite
        bob = int(round(math.sin(t * 3.0) * 1.2))
        sx = 112
        if anim == "shake":
            sx += int(round(math.sin(t * 40) * 2))
        elif anim == "jump":
            bob -= int(abs(math.sin(t * 5)) * 22)
        spr = Image.new("RGBA", (14, 22), (0, 0, 0, 0))
        _sprite(ImageDraw.Draw(spr), 0, 0, cara, 0)
        z = int(beat.get("zoom", 3))  # personaje x3 (x5 en miniaturas): se ve de verdad
        spr = spr.resize((14 * z, 22 * z), Image.NEAREST)
        im.paste(spr, (sx + 7 - 7 * z if z == 3 else 135 - 7 * z, (262 if z == 3 else 342 - 22 * z) + bob), spr)
        # avisos (sobres) que llegan
        for k, a in enumerate(avisos):
            t0 = float(a.get("t0", 0.3 + 0.5 * k))
            if t < t0:
                continue
            u = _ease((t - t0) / 0.5)
            ex = int(30 + (sx + 6 - 30) * u)
            ey = int(40 + (236 - 40) * u * u) if u < 1 else 236
            _px(d, ex, ey, 18, 12, (255, 255, 255)); _px(d, ex, ey, 18, 1, INK); _px(d, ex, ey + 11, 18, 1, INK)
            d.line([(ex, ey), (ex + 9, ey + 6), (ex + 18, ey)], fill=INK)
        # HP bar (arriba)
        if hp:
            u = _ease(t / max(dur * 0.8, 0.5))
            v = hp[0] + (hp[1] - hp[0]) * u
            _px(d, 18, 16, 234, 28, (20, 16, 30)); _px(d, 20, 18, 230, 24, (60, 30, 40))
            col = (90, 220, 120) if v > 55 else (250, 200, 60) if v > 28 else (240, 70, 70)
            _px(d, 22, 20, int(226 * max(v, 0) / 100), 20, col)
            _px(d, 22, 20, int(226 * max(v, 0) / 100), 6, tuple(min(255, c + 50) for c in col))
        big = im.resize((W, H), Image.NEAREST)
        # texto HP y avisos (con fuente normal para que se lea)
        dd = ImageDraw.Draw(big)
        if hp:
            f = _fuente(46)
            dd.text((24, 190), label, font=f, fill=(255, 255, 255), anchor="lm", stroke_width=5, stroke_fill=INK)
            dd.text((W - 24, 190), f"{int(round(max(v, 0)))}/100", font=f, fill=(255, 255, 255), anchor="rm", stroke_width=5, stroke_fill=INK)
        for k, a in enumerate(avisos):
            t0 = float(a.get("t0", 0.3 + 0.5 * k))
            if t >= t0 + 0.5 and a.get("texto"):
                uu = _back((t - t0 - 0.5) / 0.3)
                f = _fuente(50)
                tw = dd.textlength(a["texto"], font=f)
                bx, by = 540, 310 + k * 96
                dd.rounded_rectangle([bx - tw / 2 - 30, by - 36 * uu, bx + tw / 2 + 30, by + 36 * uu], 24, fill=(255, 255, 255), outline=INK, width=6)
                if uu > 0.9:
                    dd.text((bx, by), a["texto"], font=f, fill=INK, anchor="mm")
        return _overlay_props(big, beat, t)
    return fn


# =================================================================== SPLIT
def split_fn(beat, idx, dur):
    import mundo3d
    top = beat.get("top", {})
    card = beat.get("card", {})
    top_fn = mundo3d.scene_fn({"mundo": top.get("mundo", top), "props": top.get("props"), "label": top.get("label")}, idx, dur)
    color = tuple(card.get("color", (28, 36, 84)))
    lineas = card.get("lineas", [])
    imagen = card.get("imagen")
    img_card = None
    if imagen:
        p = imagen if os.path.isabs(imagen) else os.path.join(beat.get("_folder", "."), imagen)
        if os.path.exists(p):
            img_card = Image.open(p).convert("RGB")

    def fn(t):
        frame = top_fn(t)
        out = Image.new("RGB", (W, H), color)
        out.paste(frame.crop((0, 330, W, 1330)), (0, 0))  # 1000 px de mundo 3D arriba
        d = ImageDraw.Draw(out, "RGBA")
        # borde entre las dos mitades
        d.rectangle([0, 996, W, 1012], fill=(255, 214, 0))
        # tarjeta compacta: todo entre y=1030 y ~1560; los subtitulos de los videos split van abajo (y~1780)
        tit = card.get("titulo", "")
        nt = len(tit.split("\n")) if tit else 0
        base = 1030 + nt * 62 + 34
        bot = max(1250, base + len(lineas) * 58 + 22)
        d.rounded_rectangle([40, 1030, W - 40, bot], 40, fill=(255, 255, 255, 245), outline=INK, width=6)
        if card.get("numero"):
            d.ellipse([56, 1010, 140, 1094], fill=(255, 214, 0), outline=INK, width=6)
            d.text((98, 1052), str(card["numero"]), font=_fuente(56), fill=INK, anchor="mm")
        for i, ln in enumerate(tit.split("\n") if tit else []):
            d.text((W / 2 + 20, 1070 + i * 62), ln, font=_fuente(54), fill=INK, anchor="mm")
        for i, ln in enumerate(lineas):
            t0 = 0.5 + i * 0.6
            if t < t0:
                continue
            uu = _ease((t - t0) / 0.4)
            d.rounded_rectangle([90, base + i * 58, W - 90, base + i * 58 + 50], 18, fill=(235, 240, 255, int(255 * uu)))
            if uu > 0.5:
                d.text((116, base + i * 58 + 25), f"{i + 1}  {ln}", font=_fuente(42), fill=INK, anchor="lm")
        if img_card is not None:
            ih = min(300, 1730 - bot - 30)
            if ih >= 120:
                iw = int(img_card.width * ih / img_card.height)
                im2 = img_card.resize((iw, ih), Image.LANCZOS)
                out.paste(im2, ((W - iw) // 2, bot + 24))
        return _overlay_props(out, beat, t)
    return fn


FNS = {"blobs": blobs_fn, "pixelroom": pixelroom_fn, "split": split_fn}


def scene_fn(beat, idx, dur):
    return FNS[beat["layout"]](beat, idx, dur)
