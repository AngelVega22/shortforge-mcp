"""Miniaturas / portadas que "jalan el ojo" (especialista en thumbnails).

Receta (sacada de las miniaturas virales que paso el usuario): 1) titular GIGANTE de 2-3 lineas con contraste (blanco + amarillo)
con borde oscuro y sombra; 2) una CARA enorme con emocion exagerada que mira al espectador; 3) una tarjeta con UN dato/numero
o un chat (la prueba de que hay algo concreto); 4) flecha roja que senala lo importante; 5) fondo saturado con brillo detras del
personaje; 6) nada mas (se lee en 1 segundo, en miniatura). Todo importante dentro de la zona del perfil (3:4 = y 240..1680).

crear(spec, out_png) -> (png 1080x1920, png 1080x1440 para la cuadricula del perfil). spec:
 {"lineas": [["EL ERROR DE","w"], ["TODO PSICOLOGO","y"], ["NUEVO","w"]],   # w blanco, y amarillo, r rojo, g verde
  "fondo": "azul|morado|verde|naranja|rojo", "cara": "shock|happy|angry|think|sad|smirk", "camisa": [r,g,b], "anteojos": true,
  "tarjeta": {"tipo": "stat", "texto": "ERRORES", "valor": "3", "sube": false}   # o {"tipo": "chat", "lineas": ["Hola", "(visto)"]}
  "flecha": true, "logo": "logo_kuramente.png", "sello": "PARTE 1"}"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H, S = 1080, 1920, 2
INK = (20, 20, 32)
PAL = {  # (borde oscuro, color medio, brillo central)
    "azul": ((5, 14, 56), (16, 78, 196), (96, 190, 255)),
    "morado": ((30, 8, 64), (118, 40, 200), (236, 120, 255)),
    "verde": ((4, 40, 30), (14, 140, 80), (120, 255, 160)),
    "naranja": ((70, 14, 6), (220, 84, 20), (255, 200, 90)),
    "rojo": ((60, 4, 14), (200, 24, 48), (255, 110, 120)),
}
COL = {"w": (255, 255, 255), "y": (255, 214, 0), "r": (255, 64, 64), "g": (60, 235, 120)}
_FONTS = {}
_FP = ["/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf", "/usr/share/fonts/opentype/inter/Inter-Black.otf",
       "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def _font(size):
    size = int(size)
    if size not in _FONTS:
        for p in _FP:
            if os.path.exists(p):
                _FONTS[size] = ImageFont.truetype(p, size)
                break
        else:
            import animations as A
            _FONTS[size] = A.font(size)
    return _FONTS[size]


def _blur(layer, r, f=4):
    """GaussianBlur rapido: reduce f veces, difumina y vuelve a ampliar (el blur a 2160x3840 tardaba segundos)."""
    w, h = layer.size
    sm = layer.resize((w // f, h // f), Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(r / f, 0.5)))
    return sm.resize((w, h), Image.BILINEAR)


def _lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _fondo(pal, cx=0.5, cy=0.62):
    dark, mid, glow = PAL[pal]
    w, h = W * S, H * S
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx / w - cx) * 1.0) ** 2 + ((yy / h - cy) * 0.62) ** 2) / 0.62
    t = np.clip(d, 0, 1)
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        a = np.where(t < 0.45, glow[c] + (mid[c] - glow[c]) * (t / 0.45), mid[c] + (dark[c] - mid[c]) * ((t - 0.45) / 0.55))
        out[..., c] = a
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    # rayos de luz detras del personaje
    rays = Image.new("RGBA", img.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    ox, oy = int(cx * w), int(cy * h)
    for i in range(16):
        a0 = math.radians(i * 22.5 + 6)
        a1 = a0 + math.radians(7)
        R = w * 2
        rd.polygon([(ox, oy), (ox + R * math.cos(a0), oy + R * math.sin(a0)), (ox + R * math.cos(a1), oy + R * math.sin(a1))], fill=(255, 255, 255, 34))
    img.alpha_composite(_blur(rays, 10 * S))
    # particulas
    rnd = random.Random(7)
    pd = ImageDraw.Draw(img)
    for _ in range(70):
        x, y, r = rnd.randint(0, w), rnd.randint(0, h), rnd.randint(4, 16) * S
        a = rnd.randint(40, 120)
        pd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
    return img


def _texto_linea(img, txt, col, y, maxw, maxsize=230):
    """Dibuja una linea centrada con borde oscuro + sombra; devuelve (alto usado)."""
    size = maxsize * S
    while size > 60:
        f = _font(size)
        tw = f.getbbox(txt, stroke_width=int(size * 0.09))[2]
        if tw <= maxw * S:
            break
        size -= 6
    f = _font(size)
    sw = int(size * 0.09)
    bb = f.getbbox(txt, stroke_width=sw)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (W * S - tw) // 2 - bb[0]
    # sombra
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x, y + int(size * 0.06)), txt, font=f, fill=(0, 0, 0, 200), stroke_width=sw + 4 * S, stroke_fill=(0, 0, 0, 200))
    img.alpha_composite(_blur(sh, 5 * S, 2))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.text((x, y), txt, font=f, fill=INK + (255,), stroke_width=sw, stroke_fill=INK + (255,))
    if col == COL["y"]:  # degradado amarillo -> naranja
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).text((x, y), txt, font=f, fill=255)
        grad = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        for yy in range(int(y), int(y + th + 20 * S)):
            t = min(max((yy - y) / max(th, 1), 0), 1)
            gd.line([(0, yy), (img.width, yy)], fill=tuple(int(v) for v in _lerp((255, 240, 90), (255, 160, 0), t)) + (255,))
        layer.paste(grad, (0, 0), mask)
    else:
        ld.text((x, y), txt, font=f, fill=col + (255,))
    img.alpha_composite(layer)
    return th + int(size * 0.28)


def _cara(d, c, r, kind, lw):
    cx, cy = c
    def eye(x, y, big=1.0):
        ew, eh = 0.26 * r * big, 0.32 * r * big
        d.ellipse([x - ew, y - eh, x + ew, y + eh], fill=(255, 255, 255), outline=INK, width=lw)
        d.ellipse([x - 0.1 * r * big, y - 0.1 * r * big, x + 0.1 * r * big, y + 0.1 * r * big], fill=INK)
    ex = 0.36 * r
    ey = cy - 0.12 * r
    if kind == "shock":
        eye(cx - ex, ey, 1.25); eye(cx + ex, ey, 1.25)
        for s in (-1, 1):
            d.arc([cx + s * ex - 0.34 * r, ey - 0.92 * r, cx + s * ex + 0.34 * r, ey - 0.32 * r], 200, 340, fill=INK, width=lw)
        d.ellipse([cx - 0.2 * r, cy + 0.2 * r, cx + 0.2 * r, cy + 0.78 * r], fill=INK)
        d.ellipse([cx - 0.12 * r, cy + 0.52 * r, cx + 0.12 * r, cy + 0.74 * r], fill=(230, 80, 100))
    elif kind in ("happy", "smirk"):
        eye(cx - ex, ey); eye(cx + ex, ey)
        for s in (-1, 1):
            d.arc([cx + s * ex - 0.3 * r, ey - 0.78 * r, cx + s * ex + 0.3 * r, ey - 0.3 * r], 200, 340, fill=INK, width=lw)
        d.pieslice([cx - 0.48 * r, cy + 0.08 * r, cx + 0.48 * r, cy + 0.82 * r], 0, 180, fill=INK)
        d.pieslice([cx - 0.4 * r, cy + 0.14 * r, cx + 0.4 * r, cy + 0.5 * r], 0, 180, fill=(255, 255, 255))
    elif kind == "angry":
        eye(cx - ex, ey, 0.9); eye(cx + ex, ey, 0.9)
        for s in (-1, 1):
            d.line([cx + s * ex - s * 0.34 * r, ey - 0.62 * r - 0.14 * r, cx + s * ex + s * 0.14 * r, ey - 0.3 * r + 0.1 * r], fill=INK, width=lw * 2)
        d.arc([cx - 0.4 * r, cy + 0.42 * r, cx + 0.4 * r, cy + 0.92 * r], 200, 340, fill=INK, width=lw)
    elif kind == "sad":
        eye(cx - ex, ey); eye(cx + ex, ey)
        for s in (-1, 1):
            d.line([cx + s * ex - s * 0.3 * r, ey - 0.56 * r + 0.14 * r * s, cx + s * ex + s * 0.2 * r, ey - 0.56 * r - 0.14 * r * s], fill=INK, width=lw)
        d.arc([cx - 0.36 * r, cy + 0.46 * r, cx + 0.36 * r, cy + 0.9 * r], 200, 340, fill=INK, width=lw)
    else:  # think
        eye(cx - ex, ey); eye(cx + ex, ey, 1.1)
        d.line([cx + ex - 0.3 * r, ey - 0.62 * r, cx + ex + 0.3 * r, ey - 0.8 * r], fill=INK, width=lw)
        d.line([cx - 0.34 * r, cy + 0.5 * r, cx + 0.3 * r, cy + 0.42 * r], fill=INK, width=lw)


def _personaje(img, cara, camisa, anteojos, cx, cy, r):
    """Cabeza enorme + hombros, con halo blanco y sombra (al estilo de las miniaturas con cara)."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    lw = int(r * 0.075)
    # hombros
    sy = cy + r * 0.95
    d.rounded_rectangle([cx - r * 1.35, sy, cx + r * 1.35, sy + r * 1.6], int(r * 0.6), fill=tuple(camisa) + (255,), outline=INK, width=lw)
    d.rectangle([cx - r * 0.2, cy + r * 0.8, cx + r * 0.2, sy + r * 0.1], fill=(240, 240, 240, 255), outline=INK, width=lw)
    # cabeza
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(252, 252, 252, 255), outline=INK, width=lw)
    # mechon
    for k in range(5):
        ang = math.radians(-70 + k * 35)
        d.line([(cx + r * 0.92 * math.sin(ang), cy - r * 0.92 * math.cos(ang)), (cx + r * 1.42 * math.sin(ang), cy - r * 1.42 * math.cos(ang))], fill=INK, width=int(lw * 1.5))
    _cara(d, (cx, cy), r, cara, lw)
    if anteojos:
        for s in (-1, 1):
            ex = cx + s * 0.36 * r
            d.ellipse([ex - 0.36 * r, cy - 0.12 * r - 0.42 * r, ex + 0.36 * r, cy - 0.12 * r + 0.42 * r], outline=INK, width=int(lw * 0.9))
        d.line([cx - 0.02 * r, cy - 0.12 * r, cx + 0.02 * r, cy - 0.12 * r], fill=INK, width=int(lw * 0.9))
    # halo blanco + sombra (a baja resolucion: rapido)
    f = 4
    alpha = layer.getchannel("A")
    sm = alpha.resize((alpha.width // f, alpha.height // f), Image.BILINEAR)
    k = max(3, int(r * 0.07 * 2 / f) // 2 * 2 + 1)
    halo = sm.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(2)).resize(alpha.size, Image.BILINEAR)
    glow = Image.new("RGBA", img.size, (255, 255, 255, 0)); glow.putalpha(halo.point(lambda v: min(255, v * 2)))
    shd = sm.filter(ImageFilter.GaussianBlur(28 * S / f)).resize(alpha.size, Image.BILINEAR)
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0)); shadow.putalpha(shd.point(lambda v: v // 2))
    img.alpha_composite(ImageChops.offset(shadow, 0, 30 * S))
    img.alpha_composite(glow)
    img.alpha_composite(layer)


def _flecha(img, p0, p1, curva=0.25, ancho=46):
    """Flecha roja gruesa con borde blanco, de p0 a p1 (curva suave)."""
    x0, y0, x1, y1 = [v * S for v in (*p0, *p1)]
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = -(y1 - y0), (x1 - x0)
    cx, cy = mx + nx * curva, my + ny * curva
    pts = []
    for i in range(41):
        t = i / 40
        pts.append(((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1))
    ang = math.atan2(pts[-1][1] - pts[-4][1], pts[-1][0] - pts[-4][0])
    L = ancho * S * 2.4
    head = [(pts[-1][0] + L * 0.5 * math.cos(ang), pts[-1][1] + L * 0.5 * math.sin(ang)),
            (pts[-1][0] - L * 0.5 * math.cos(ang) + L * 0.55 * math.sin(ang), pts[-1][1] - L * 0.5 * math.sin(ang) - L * 0.55 * math.cos(ang)),
            (pts[-1][0] - L * 0.5 * math.cos(ang) - L * 0.55 * math.sin(ang), pts[-1][1] - L * 0.5 * math.sin(ang) + L * 0.55 * math.cos(ang))]
    for col, extra in (((255, 255, 255), 14 * S), ((235, 30, 40), 0)):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.line(pts[:-3], fill=col + (255,), width=int(ancho * S + extra), joint="curve")
        ld.polygon(head, fill=col + (255,))
        if extra:
            layer = layer.filter(ImageFilter.MaxFilter(5))
        img.alpha_composite(layer)


def _tarjeta(img, t, box):
    """Tarjeta blanca con un dato grande (stat) o burbujas de chat."""
    x0, y0, x1, y1 = [v * S for v in box]
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 10 * S, y0 + 20 * S, x1 + 10 * S, y1 + 20 * S], 56 * S, fill=(0, 0, 0, 140))
    img.alpha_composite(_blur(sh, 14 * S))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([x0, y0, x1, y1], 56 * S, fill=(255, 255, 255, 255), outline=INK, width=8 * S)
    if t.get("tipo") == "chat":
        yy = y0 + 36 * S
        f = _font(44 * S)
        for i, ln in enumerate(t.get("lineas", [])[:3]):
            tw = f.getbbox(ln)[2]
            right = i % 2 == 1
            bw = tw + 50 * S
            bx0 = x1 - 24 * S - bw if right else x0 + 24 * S
            d.rounded_rectangle([bx0, yy, bx0 + bw, yy + 88 * S], 44 * S, fill=(190, 245, 160, 255) if right else (232, 236, 244, 255))
            d.text((bx0 + 25 * S, yy + 44 * S), ln, font=f, fill=INK, anchor="lm")
            yy += 108 * S
    else:
        d.text(((x0 + x1) / 2, y0 + 64 * S), t.get("texto", "").upper(), font=_font(40 * S), fill=(90, 98, 120), anchor="mm")
        vf = _font(210 * S)
        val = str(t.get("valor", ""))
        while vf.getbbox(val)[2] > (x1 - x0 - 150 * S) and vf.size > 60 * S:
            vf = _font(vf.size - 6)
        d.text(((x0 + x1) / 2 - (50 * S if t.get("sube") else 0), (y0 + y1) / 2 + 50 * S), val, font=vf, fill=(20, 150, 70) if t.get("sube") else INK, anchor="mm")
        if t.get("sube"):
            cx, cy = x1 - 100 * S, (y0 + y1) / 2 + 50 * S
            d.ellipse([cx - 60 * S, cy - 60 * S, cx + 60 * S, cy + 60 * S], fill=(30, 200, 90, 255))
            d.polygon([(cx, cy - 36 * S), (cx - 34 * S, cy + 4 * S), (cx - 12 * S, cy + 4 * S), (cx - 12 * S, cy + 34 * S), (cx + 12 * S, cy + 34 * S), (cx + 12 * S, cy + 4 * S), (cx + 34 * S, cy + 4 * S)], fill=(255, 255, 255, 255))
    img.alpha_composite(layer)


def _logo(img, path, cy):
    if not path or not os.path.exists(path):
        return
    lg = Image.open(path).convert("RGBA")
    w = 520 * S
    lg = lg.resize((w, int(lg.height * w / lg.width)), Image.LANCZOS)
    img.alpha_composite(lg, ((img.width - w) // 2, int(cy * S)))


def crear(spec, out_png, base=""):
    pal = spec.get("fondo", "azul")
    e3d = spec.get("escena3d") or spec.get("escena_nueva")
    if e3d:  # fondo = fotograma real del arte del video (mundo 3D, blobs, pixelroom, split), sin cara de stickman
        if spec.get("escena_nueva"):
            import estilos_nuevos
            e3d["_folder"] = base or "."
            fr = estilos_nuevos.scene_fn(e3d, 0, 1.0)(1.0).convert("RGBA").resize((W * S, H * S), Image.LANCZOS)
        else:
            import mundo3d
            fr = mundo3d.scene_fn(e3d, 0, 1.0)(1.0).convert("RGBA").resize((W * S, H * S), Image.LANCZOS)
        sh = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for yy in range(0, 1000 * S, 4):  # degradado oscuro arriba para que el titular se lea
            sd.rectangle([0, yy, W * S, yy + 4], fill=(0, 0, 0, int(95 * (1 - yy / (1000 * S)))))
        img = Image.alpha_composite(fr, sh)
    else:
        img = _fondo(pal)
    # titular (zona segura del perfil: y >= 250)
    y = 300 * S
    for txt, c in spec.get("lineas", []):
        y += _texto_linea(img, txt.upper(), COL.get(c, COL["w"]), y, 980)
    head_bottom = y // S
    # personaje grande abajo; tarjeta y flecha encima
    r = 300
    cy = max(1200, head_bottom + 330 + 70)
    if not e3d:
        _personaje(img, spec.get("cara", "shock"), spec.get("camisa", (255, 214, 0) if pal != "naranja" else (30, 110, 200)), spec.get("anteojos", False), W * S // 2 + 150 * S, cy * S, r * S)
    t = spec.get("tarjeta")
    if t:
        box = (40, cy - 60, 470, cy + 250) if t.get("tipo") != "chat" else (30, cy - 40, 560, cy + 190)
        _tarjeta(img, t, box)
        if spec.get("flecha", True):
            _flecha(img, (box[2] - 40, box[1] - 130), (box[2] - 20, box[1] - 10), 0.0, 30) if False else _flecha(img, (box[0] + 250, box[1] - 200), (box[0] + 250, box[1] - 14), 0.0, 40)
    elif spec.get("flecha"):
        _flecha(img, (930, head_bottom + 10), (800, cy - r - 10), 0.3, 40)
    if spec.get("sello"):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([60 * S, (cy + 380) * S, 400 * S, (cy + 470) * S], 40 * S, fill=(235, 30, 40, 255), outline=(255, 255, 255, 255), width=6 * S)
        ImageDraw.Draw(layer).text((230 * S, (cy + 425) * S), spec["sello"].upper(), font=_font(52 * S), fill=(255, 255, 255, 255), anchor="mm")
        img.alpha_composite(layer)
    logo = spec.get("logo")
    if logo and base and not os.path.isabs(logo):
        logo = os.path.join(base, logo)
    _logo(img, logo, 1600 if e3d else 1495)
    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    out.save(out_png)
    grid = out_png[:-4] + "_grid.png"
    out.crop((0, (H - 1440) // 2, W, (H - 1440) // 2 + 1440)).save(grid)
    return out_png, grid


_CARAS = {"shock": "shock", "happy": "happy", "smile": "happy", "sad": "sad", "angry": "angry", "think": "think", "dizzy": "think",
          "tired": "sad", "cry": "sad", "smirk": "smirk", "neutral": "think"}


def auto(spec, base=""):
    """Miniatura automatica desde el spec del reel: `miniatura` (si existe) o, si no, `cover_title` partido en 2-3 lineas
    (blanco/amarillo/blanco), cara de la 1a escena y fondo azul. El logo se agrega si hay `logo_kuramente.png` en la carpeta."""
    m = spec.get("miniatura")
    if m:
        d = dict(m)
    else:
        title = (spec.get("cover_title") or spec.get("title") or spec.get("name", "")).replace("_", " ").replace(".mp4", "")
        words = title.split()
        lines, cur = [], ""
        for w in words:
            if cur and len(cur) + len(w) + 1 > 15 and len(lines) < 2:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        lines.append(cur)
        cols = ["w", "y", "w"] if len(lines) == 3 else ["w", "y"] if len(lines) == 2 else ["y"]
        face = "shock"
        try:
            face = _CARAS.get(spec["scenes"][0]["stick"]["actors"][0].get("face", "shock"), "shock")
        except Exception:
            pass
        d = {"lineas": [[ln, c] for ln, c in zip(lines, cols)], "fondo": spec.get("fondo", "azul"), "cara": face}
    if "logo" not in d and base and os.path.exists(os.path.join(base, "logo_kuramente.png")):
        d["logo"] = "logo_kuramente.png"
    return d
