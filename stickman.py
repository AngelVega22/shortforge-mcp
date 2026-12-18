"""Escenas 2D de personitas de palitos (stickman), el estilo clasico de explicadores virales.

Cada escena es un escenario de color plano con personajes articulados (cinematica directa: cuerpo, brazos y piernas con
angulos), caras expresivas y objetos animados (ventana de navegador, cronometro, burbujas de chat, grafica...).
Todo se dibuja por codigo (Pillow) a doble resolucion para que las lineas salgan lisas, con rebote al aparecer
(squash & stretch), camara con golpe y temblor.

Uso en compose_video:
  {"scene": {"layout": "stick", "bg": "cream",
             "actors": [{"x": 0.3, "act": "think", "face": "think"}],
             "props":  [{"kind": "window", "x": 0.68, "y": 760, "content": "text", "t0": 0.4}]}, "say": "..."}
"""
import math

import numpy as np
from PIL import Image, ImageDraw

import animations as A

W, H, SS = 1080, 1920, 2
INK = (26, 26, 34)
BG = {"cream": ((252, 245, 228), (240, 228, 200)), "yellow": ((255, 216, 72), (255, 190, 44)),
      "blue": ((96, 172, 255), (58, 122, 232)), "navy": ((34, 40, 84), (20, 24, 56)),
      "pink": ((255, 150, 178), (240, 104, 146)), "mint": ((126, 226, 184), (74, 192, 152)),
      "red": ((255, 108, 98), (226, 70, 72)), "black": ((16, 16, 22), (8, 8, 12))}
GROUND = 1240  # linea del suelo (los subtitulos viven debajo, ~y 1480)
SKIN = (255, 255, 255)
_BGC = {}
_IMG = {}


# ----------------------------------------------------------------- utilidades
def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _ease(u):
    u = _clamp(u)
    return 1 - (1 - u) ** 3


def _back(u):
    """Entrada con rebote (sobrepasa 1 y vuelve)."""
    u = _clamp(u)
    c = 2.2
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2 if u < 1 else 1.0


def _bg(name):
    if name not in _BGC:
        top, bot = BG.get(name, BG["cream"])
        g = np.linspace(0, 1, H)[:, None, None]
        arr = (np.array(top)[None, None, :] * (1 - g) + np.array(bot)[None, None, :] * g)
        arr = np.repeat(arr, W, axis=1).astype("uint8")
        im = Image.fromarray(arr).convert("RGBA")
        d = ImageDraw.Draw(im, "RGBA")
        dark = name in ("navy",)
        shade = (255, 255, 255, 26) if dark else (0, 0, 0, 30)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle([0, GROUND, W, H], fill=shade)  # suelo (se mezcla, no tapa)
        od.rectangle([0, GROUND, W, GROUND + 7], fill=(255, 255, 255, 70) if dark else (0, 0, 0, 55))
        im.alpha_composite(ov)
        im.alpha_composite(A._halftone(0))
        _BGC[name] = im
    return _BGC[name].copy()


# ----------------------------------------------------------------- figura articulada
TORSO, HEAD_R, UA, FA, TH, SH = 118, 44, 64, 62, 82, 80


def _v(a, r):
    """Vector de longitud r a angulo a (grados) medido desde 'abajo' hacia 'adelante'."""
    a = math.radians(a)
    return r * math.sin(a), r * math.cos(a)


def _pose(**k):
    base = dict(lean=0, tilt=0, aL=(10, 8), aR=(-10, 8), lL=(0, 0), lR=(0, 0), dy=0, dx=0)
    base.update(k)
    return base


def act_pose(name, t, ph=0.0):
    s = math.sin
    t = t + ph
    if name == "walk":
        w = s(t * 8)
        return _pose(lean=4, lL=(30 * w, 12 + 18 * max(-w, 0)), lR=(-30 * w, 12 + 18 * max(w, 0)),
                     aL=(-28 * w, 12), aR=(28 * w, 12), dy=-5 * abs(s(t * 8)))
    if name == "run":
        w = s(t * 13)
        return _pose(lean=16, lL=(52 * w, 44 + 36 * max(-w, 0)), lR=(-52 * w, 44 + 36 * max(w, 0)),
                     aL=(-62 * w, 78), aR=(62 * w, 78), dy=-16 * abs(s(t * 13)))
    if name == "pant":  # jadeando, manos en las rodillas (el meme 'hus')
        w = s(t * 11)
        return _pose(lean=30 + 4 * w, tilt=16, aL=(28, -10), aR=(34, -10), lL=(14, 22), lR=(-6, 18), dy=6 * w, dx=10)
    if name == "fly":  # volando, brazos al frente, ondulando
        return _pose(lean=62, tilt=-10, aL=(150, 5), aR=(160, 5), lL=(-14, 30), lR=(-28, 50), dy=-20 + 12 * s(t * 5), dx=0)
    if name == "wave":
        return _pose(aR=(160 + 8 * s(t * 3), 18 + 40 * s(t * 11)), aL=(8, 6), dy=2 * s(t * 3))
    if name == "shock":
        sh = s(t * 40) * max(0, 1 - t * 2.2)
        return _pose(lean=-10, aL=(150, 14), aR=(150, 14), lL=(8, 4), lR=(-14, 8), dx=6 * sh + -14 * _ease(t * 6),
                     dy=-26 * max(0, 1 - t * 4) + 3 * s(t * 30))
    if name == "think":
        return _pose(tilt=-6 + 3 * s(t * 1.6), aR=(66, 150), aL=(10, 70), dy=3 * s(t * 1.6))
    if name == "phone":
        return _pose(lean=8, tilt=12, aL=(48, 70), aR=(52, 72), dy=2 * s(t * 2))
    if name == "cry":
        return _pose(lean=7, tilt=10, aL=(80, 140), aR=(80, 140), dy=4 * s(t * 16), dx=2 * s(t * 16))
    if name == "jump":
        u = (t * 1.6) % 1
        up = 4 * u * (1 - u)
        return _pose(aL=(165, 12), aR=(165, 12), lL=(18 * up, 40 * up), lR=(-18 * up, 40 * up), dy=-110 * up)
    if name == "point":
        return _pose(lean=5, aR=(92, 4), aL=(8, 8), dy=2 * s(t * 3))
    if name == "facepalm":
        return _pose(lean=10, tilt=14, aR=(34, 150), aL=(8, 8), dy=2 * s(t * 2))
    if name == "type":
        return _pose(lean=9, tilt=8, aL=(52 + 6 * s(t * 18), 52), aR=(52 + 6 * s(t * 18 + 2), 52))
    if name == "wait":  # brazos cruzados, golpeando el pie
        return _pose(aL=(50, 130), aR=(-50, 130), lR=(10 * max(s(t * 8), 0), 4), dy=1.5 * s(t * 2))
    if name == "dance":
        return _pose(aL=(120 + 40 * s(t * 8), 30), aR=(120 - 40 * s(t * 8), 30), lL=(18 * s(t * 8), 12), lR=(-18 * s(t * 8), 12),
                     dy=-10 * abs(s(t * 8)), dx=12 * s(t * 4), tilt=8 * s(t * 8))
    return _pose(aL=(8 + 3 * s(t * 2), 10), aR=(-8 - 3 * s(t * 2), 10), dy=2 * s(t * 2))  # idle


def _line(d, pts, w, col=INK):
    d.line(pts, fill=col, width=w, joint="curve")
    r = w / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def _face(d, c, r, kind, t, dirx, col=INK):
    cx, cy = c
    ex = 0.36 * r * dirx
    blink = (t % 3.2) > 3.08
    eyes = [(cx + ex - 0.34 * r, cy - 0.12 * r), (cx + ex + 0.34 * r, cy - 0.12 * r)]
    k = kind
    if k == "dizzy":  # ojos en espiral, resaca
        for (x, y) in eyes:
            pts = [(x + 0.05 * r * u * math.cos(u * 3 + t * 8), y + 0.05 * r * u * math.sin(u * 3 + t * 8)) for u in range(1, 6)]
            d.line(pts, fill=col, width=SS * 3)
        d.arc([cx + ex - 0.25 * r, cy + 0.38 * r, cx + ex + 0.25 * r, cy + 0.72 * r], 200, 340, fill=col, width=SS * 4)
        return
    if k == "tired":  # ojos entrecerrados, boca abierta jadeando
        for (x, y) in eyes:
            d.line([x - 0.16 * r, y, x + 0.16 * r, y + 0.03 * r], fill=col, width=SS * 4)
        o = 0.1 + 0.07 * math.sin(t * 22)
        d.ellipse([cx + ex - 0.2 * r, cy + 0.34 * r, cx + ex + 0.2 * r, cy + (0.5 + o * 4) * r], fill=col)
        for j in range(3):  # gotas de sudor
            u = (t * 1.6 + j / 3) % 1
            sx = cx + (0.95 + 0.2 * j) * r * dirx
            d.ellipse([sx - 0.07 * r, cy - 0.6 * r + u * 1.6 * r, sx + 0.07 * r, cy - 0.4 * r + u * 1.6 * r], fill=(90, 175, 255))
        return
    if k == "shock":
        for (x, y) in eyes:
            d.ellipse([x - 0.22 * r, y - 0.26 * r, x + 0.22 * r, y + 0.26 * r], fill=(255, 255, 255), outline=col, width=SS * 3)
            d.ellipse([x - 0.07 * r, y - 0.07 * r, x + 0.07 * r, y + 0.07 * r], fill=col)
        d.ellipse([cx + ex - 0.17 * r, cy + 0.28 * r, cx + ex + 0.17 * r, cy + 0.68 * r], fill=col)
        return
    for (x, y) in eyes:
        if blink:
            d.line([x - 0.12 * r, y, x + 0.12 * r, y], fill=col, width=SS * 3)
        else:
            d.ellipse([x - 0.1 * r, y - 0.13 * r, x + 0.1 * r, y + 0.13 * r], fill=col)
    mx, my = cx + ex, cy + 0.42 * r
    w3 = SS * 4
    if k in ("smile", "happy"):
        d.arc([mx - 0.4 * r, my - 0.32 * r, mx + 0.4 * r, my + 0.34 * r], 15, 165, fill=col, width=w3)
    elif k == "sad":
        d.arc([mx - 0.3 * r, my - 0.02 * r, mx + 0.3 * r, my + 0.5 * r], 195, 345, fill=col, width=w3)
        for (x, y), s in zip(eyes, (1, -1)):
            d.line([x - 0.2 * r * s, y - 0.3 * r + 0.1 * r * s, x + 0.2 * r * s, y - 0.3 * r - 0.1 * r * s], fill=col, width=SS * 3)
    elif k == "angry":
        for (x, y), s in zip(eyes, (1, -1)):
            d.line([x - 0.22 * r, y - 0.28 * r - 0.14 * r * s, x + 0.22 * r, y - 0.28 * r + 0.14 * r * s], fill=col, width=SS * 4)
        d.line([mx - 0.28 * r, my + 0.14 * r, mx + 0.28 * r, my + 0.14 * r], fill=col, width=w3)
    elif k == "think":
        d.line([eyes[1][0] - 0.2 * r, eyes[1][1] - 0.34 * r, eyes[1][0] + 0.2 * r, eyes[1][1] - 0.44 * r], fill=col, width=SS * 3)
        d.line([mx - 0.18 * r, my + 0.1 * r, mx + 0.22 * r, my + 0.04 * r], fill=col, width=w3)
    elif k == "cry":
        d.arc([mx - 0.32 * r, my, mx + 0.32 * r, my + 0.5 * r], 190, 350, fill=col, width=w3)
        for i, (x, y) in enumerate(eyes):
            for j in range(3):
                u = (t * 1.8 + j / 3 + i * 0.2) % 1
                d.ellipse([x - 0.06 * r, y + 0.1 * r + u * 1.2 * r, x + 0.06 * r, y + 0.26 * r + u * 1.2 * r], fill=(80, 170, 255))
    elif k == "smirk":
        d.arc([mx - 0.2 * r, my - 0.1 * r, mx + 0.45 * r, my + 0.3 * r], 10, 150, fill=col, width=w3)
    else:  # neutral
        d.line([mx - 0.2 * r, my + 0.08 * r, mx + 0.2 * r, my + 0.08 * r], fill=col, width=w3)


def draw_actor(layer, a, t, sc_in=1.0):
    """Dibuja un personaje en la capa (coordenadas ya multiplicadas por SS). `a` = especificacion del actor."""
    d = ImageDraw.Draw(layer)
    flip = -1 if a.get("flip") else 1
    s = float(a.get("scale", 1.8)) * SS * sc_in
    hx = (a.get("x", 0.5) + (a.get("x_to", a.get("x", 0.5)) - a.get("x", 0.5)) * _ease(t / max(a.get("move", 1.6), 0.2))) * W * SS
    hy = (a["y"] if "y" in a else GROUND - 162 * float(a.get("scale", 1.8))) * SS
    p = act_pose(a.get("act", "idle"), max(t - a.get("t0", 0), 0), a.get("phase", 0.0))
    hx += p["dx"] * s / SS * flip * SS / 1
    hy += p["dy"] * s / SS * SS / 1
    lw = int(14 * s / SS * SS / 1.3 * 1.0) + 2
    col = tuple(a.get("color", INK))
    shirt = a.get("shirt")

    def P(x, y):
        return (hx + flip * x * s, hy + y * s)

    # piernas
    for (hip, kn), side in ((p["lL"], -1), (p["lR"], 1)):
        k = P(*_v(hip + side * 6, TH))
        kx, ky = _v(hip + side * 6, TH)
        fx, fy = _v(hip + side * 6 - kn, SH)
        _line(d, [P(side * 8, 0), k, P(kx + fx, ky + fy)], lw, col)
        # zapato
        fxp, fyp = P(kx + fx + 12, ky + fy)
        _line(d, [P(kx + fx, ky + fy), (fxp, fyp)], lw, col)
    # torso
    lean = p["lean"]
    nx, ny = TORSO * math.sin(math.radians(lean)), -TORSO * math.cos(math.radians(lean))
    neck = P(nx, ny)
    if shirt:
        _line(d, [P(0, 0), neck], lw + 10, INK)
        _line(d, [P(0, 0), neck], lw + 2, tuple(shirt))
    else:
        _line(d, [P(0, 0), neck], lw, col)
    # brazos
    for sh, el in (p["aL"], p["aR"]):
        e = (nx + _v(sh, UA)[0], ny + _v(sh, UA)[1])
        hnd = (e[0] + _v(sh + el, FA)[0], e[1] + _v(sh + el, FA)[1])
        _line(d, [neck, P(*e), P(*hnd)], lw, col)
    # cabeza
    hr = HEAD_R + 2
    ca = math.radians(lean + p["tilt"])
    hc = P(nx + (hr + 4) * math.sin(ca), ny - (hr + 4) * math.cos(ca))
    r = hr * s
    d.ellipse([hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r], fill=tuple(a.get("skin", SKIN)), outline=col, width=lw)
    _face(d, hc, r, a.get("face", "neutral") if t >= a.get("t0", 0) else "neutral", t, flip, col)
    hat = a.get("hat")
    if hat == "cap":
        d.pieslice([hc[0] - r, hc[1] - r * 1.05, hc[0] + r, hc[1] + r * 0.95], 180, 360, fill=tuple(a.get("hat_color", (230, 60, 60))), outline=col, width=lw // 2)
        d.rectangle([hc[0] + (0 if flip > 0 else -1.7 * r), hc[1] - 0.1 * r, hc[0] + (1.7 * r if flip > 0 else 0), hc[1] + 0.12 * r],
                    fill=tuple(a.get("hat_color", (230, 60, 60))), outline=col, width=lw // 2)
    elif hat == "tophat":  # alcalde: sombrero de copa
        hc2 = tuple(a.get("hat_color", (40, 40, 52)))
        d.rectangle([hc[0] - 1.25 * r, hc[1] - 0.95 * r, hc[0] + 1.25 * r, hc[1] - 0.75 * r], fill=hc2, outline=col, width=lw // 2)
        d.rectangle([hc[0] - 0.8 * r, hc[1] - 2.2 * r, hc[0] + 0.8 * r, hc[1] - 0.8 * r], fill=hc2, outline=col, width=lw // 2)
        d.rectangle([hc[0] - 0.8 * r, hc[1] - 1.2 * r, hc[0] + 0.8 * r, hc[1] - 1.0 * r], fill=(230, 60, 60))
    elif hat == "chef":  # gorro de panadero
        d.ellipse([hc[0] - 1.0 * r, hc[1] - 2.0 * r, hc[0] + 1.0 * r, hc[1] - 0.8 * r], fill=(255, 255, 255), outline=col, width=lw // 2)
        d.rectangle([hc[0] - 0.8 * r, hc[1] - 1.1 * r, hc[0] + 0.8 * r, hc[1] - 0.7 * r], fill=(255, 255, 255), outline=col, width=lw // 2)
        d.arc([hc[0] - 0.5 * r, hc[1] + 0.35 * r, hc[0] + 0.5 * r, hc[1] + 0.85 * r], 200, 340, fill=col, width=lw // 2)  # bigote
    elif hat == "hair":
        for k in range(5):
            ang = math.radians(-70 + k * 35)
            _line(d, [(hc[0] + r * 0.9 * math.sin(ang), hc[1] - r * 0.9 * math.cos(ang)),
                      (hc[0] + r * 1.35 * math.sin(ang), hc[1] - r * 1.35 * math.cos(ang))], lw // 2 + 2, col)
    elif hat == "glasses":
        for ox in (-0.34, 0.34):
            ex = hc[0] + (0.36 * flip + ox) * r
            d.ellipse([ex - 0.26 * r, hc[1] - 0.4 * r, ex + 0.26 * r, hc[1] + 0.12 * r], outline=col, width=SS * 3)
    return hc, P(*(nx, ny))


# ----------------------------------------------------------------- objetos
def _rr(d, box, r, fill, outline=INK, w=SS * 5):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=w)


def _txt(d, xy, text, size, fill=INK, anchor="mm"):
    d.text(xy, text, font=A.font(int(size * SS)), fill=fill, anchor=anchor)


def _bubble(d, cx, cy, text, size, tail=(0, 1), col=(255, 255, 255)):
    f = A.font(int(size * SS))
    lines = text.split("\n")
    tw = max(f.getbbox(l)[2] for l in lines)
    th = int(size * SS * 1.25) * len(lines)
    pad = size * SS * 0.7
    box = [cx - tw / 2 - pad, cy - th / 2 - pad * 0.7, cx + tw / 2 + pad, cy + th / 2 + pad * 0.7]
    tx = cx + tail[0] * tw * 0.3
    pts = [(tx - 26 * SS, box[3] - 4), (tx + 26 * SS, box[3] - 4), (tx + tail[0] * 60 * SS, box[3] + 62 * SS)]
    d.polygon(pts, fill=col)
    _rr(d, box, size * SS * 0.8, col)
    d.polygon(pts, fill=col)
    d.line([pts[0], pts[2], pts[1]], fill=INK, width=SS * 5)
    d.line([pts[0], pts[1]], fill=col, width=SS * 7)
    for i, l in enumerate(lines):
        d.text((cx, cy - th / 2 + (i + 0.5) * th / len(lines)), l, font=f, fill=INK, anchor="mm")


def draw_prop(layer, p, t):
    d = ImageDraw.Draw(layer)
    k = p["kind"]
    lt = t - p.get("t0", 0)
    u_mv = _ease(lt / max(p.get("move", 1.5), 0.2))
    x = (p.get("x", 0.5) + (p.get("x_to", p.get("x", 0.5)) - p.get("x", 0.5)) * u_mv) * W * SS
    y = (p.get("y", 700) + (p.get("y_to", p.get("y", 700)) - p.get("y", 700)) * u_mv) * SS
    z = p.get("size", 1.0)
    if lt < 0:
        return
    pop = _back(lt / 0.4)
    z = z * max(pop, 0.001)
    if pop < 0.08:
        return
    if k == "window":  # ventana de navegador
        w, h = 560 * z * SS, 440 * z * SS
        bx = [x - w / 2, y - h / 2, x + w / 2, y + h / 2]
        _rr(d, bx, 26 * SS * z, (255, 255, 255))
        d.rounded_rectangle([bx[0], bx[1], bx[2], bx[1] + 64 * SS * z], 26 * SS * z, fill=(222, 226, 235), outline=INK, width=SS * 5)
        for i, c in enumerate(((255, 96, 92), (255, 189, 68), (0, 202, 78))):
            cx0 = bx[0] + (40 + i * 40) * SS * z
            d.ellipse([cx0 - 11 * SS * z, bx[1] + 21 * SS * z, cx0 + 11 * SS * z, bx[1] + 43 * SS * z], fill=c)
        if p.get("url"):
            _rr(d, [bx[0] + 170 * SS * z, bx[1] + 14 * SS * z, bx[2] - 22 * SS * z, bx[1] + 50 * SS * z], 18 * SS * z, (255, 255, 255), w=SS * 3)
            _txt(d, ((bx[0] + 170 * SS * z + bx[2] - 22 * SS * z) / 2, bx[1] + 32 * SS * z), p["url"], 24 * z, INK)
        c = p.get("content", "text")
        top = bx[1] + 92 * SS * z
        if c == "text":  # pagina vieja: puras lineas de texto
            for i in range(7):
                ww = (0.86 - 0.16 * ((i * 7) % 4) / 3) * (w - 70 * SS * z)
                if i == 0:
                    ww = 0.5 * (w - 70 * SS * z)
                    d.rectangle([bx[0] + 35 * SS * z, top, bx[0] + 35 * SS * z + ww, top + 22 * SS * z], fill=(40, 80, 220))
                else:
                    d.rectangle([bx[0] + 35 * SS * z, top + i * 40 * SS * z, bx[0] + 35 * SS * z + ww, top + i * 40 * SS * z + 14 * SS * z], fill=(130, 136, 150))
            if p.get("tag"):
                _rr(d, [bx[2] - 210 * SS * z, bx[3] - 120 * SS * z, bx[2] - 24 * SS * z, bx[3] - 36 * SS * z], 20 * SS * z, (255, 224, 80))
                _txt(d, (bx[2] - 117 * SS * z, bx[3] - 78 * SS * z), p["tag"], 46 * z, INK)
        elif c == "noimage":  # recuadro de imagen tachado
            _rr(d, [bx[0] + 60 * SS * z, top, bx[2] - 60 * SS * z, top + 230 * SS * z], 18 * SS * z, (230, 236, 248), w=SS * 4)
            d.ellipse([bx[0] + 110 * SS * z, top + 40 * SS * z, bx[0] + 170 * SS * z, top + 100 * SS * z], fill=(255, 205, 60))
            d.polygon([(bx[0] + 90 * SS * z, top + 210 * SS * z), (bx[0] + 220 * SS * z, top + 110 * SS * z), (bx[0] + 300 * SS * z, top + 210 * SS * z)], fill=(110, 190, 120))
            u = _ease((lt - 0.5) / 0.35)
            cxm, cym = x, top + 115 * SS * z
            d.line([cxm - 120 * SS * z * u, cym - 90 * SS * z * u, cxm + 120 * SS * z * u, cym + 90 * SS * z * u], fill=(236, 40, 60), width=int(22 * SS * z))
            d.line([cxm + 120 * SS * z * u, cym - 90 * SS * z * u, cxm - 120 * SS * z * u, cym + 90 * SS * z * u], fill=(236, 40, 60), width=int(22 * SS * z))
        elif c == "loading":  # barra que casi no avanza + circulo girando
            _rr(d, [bx[0] + 60 * SS * z, top + 150 * SS * z, bx[2] - 60 * SS * z, top + 196 * SS * z], 22 * SS * z, (235, 238, 246), w=SS * 4)
            fr = min(0.18 + 0.1 * lt, 0.5) * ((w - 120 * SS * z) / (w - 120 * SS * z))
            d.rounded_rectangle([bx[0] + 64 * SS * z, top + 154 * SS * z, bx[0] + 64 * SS * z + fr * (w - 128 * SS * z), top + 192 * SS * z], 18 * SS * z, fill=(255, 160, 40))
            cx0, cy0 = x, top + 70 * SS * z
            for i in range(10):
                an = i / 10 * 2 * math.pi + lt * 7
                g = int(70 + 185 * ((i / 10 + 0.0) % 1))
                d.ellipse([cx0 + 48 * SS * z * math.cos(an) - 9 * SS * z, cy0 + 48 * SS * z * math.sin(an) - 9 * SS * z,
                           cx0 + 48 * SS * z * math.cos(an) + 9 * SS * z, cy0 + 48 * SS * z * math.sin(an) + 9 * SS * z], fill=(g, g, g))
        elif c == "site":  # pagina moderna
            d.rectangle([bx[0] + 4 * SS, top - 18 * SS * z, bx[2] - 4 * SS, top + 120 * SS * z], fill=(88, 120, 255))
            _txt(d, (x, top + 38 * SS * z), p.get("title", "bundigital.com"), 44 * z, (255, 255, 255))
            for i in range(3):
                x0 = bx[0] + (40 + i * 170) * SS * z
                _rr(d, [x0, top + 150 * SS * z, x0 + 150 * SS * z, top + 290 * SS * z], 18 * SS * z, [(255, 214, 70), (120, 220, 170), (255, 130, 160)][i], w=SS * 4)
            _rr(d, [x - 110 * SS * z, top + 300 * SS * z, x + 110 * SS * z, top + 346 * SS * z], 23 * SS * z, (40, 200, 120), w=SS * 4)
    elif k == "stopwatch":
        r = 170 * z * SS
        d.rectangle([x - 22 * SS * z, y - r - 38 * SS * z, x + 22 * SS * z, y - r + 8 * SS * z], fill=INK)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255), outline=INK, width=SS * 8)
        for i in range(12):
            an = i / 12 * 2 * math.pi
            d.line([x + 0.82 * r * math.sin(an), y - 0.82 * r * math.cos(an), x + 0.94 * r * math.sin(an), y - 0.94 * r * math.cos(an)], fill=INK, width=SS * 5)
        an = lt * 2.4 * math.pi / 1.0
        d.line([x, y, x + 0.72 * r * math.sin(an), y - 0.72 * r * math.cos(an)], fill=(236, 40, 60), width=SS * 9)
        d.ellipse([x - 14 * SS, y - 14 * SS, x + 14 * SS, y + 14 * SS], fill=INK)
        secs = min(int(lt * 1.2) + 1, 3)
        _txt(d, (x, y + 0.45 * r), f"{secs}s", 62 * z, INK)
    elif k == "bubble":
        _bubble(d, x, y, p.get("text", "..."), p.get("font", 56) * z, tail=(p.get("tail", 0), 1))
    elif k == "chat":  # burbujas de WhatsApp que se apilan
        for i, tx in enumerate(p.get("lines", ["Hola", "¿Tienen horarios?"])):
            u = _back((lt - 0.2 - i * 0.45) / 0.35)
            if u <= 0.01:
                continue
            f = A.font(int(46 * SS))
            tw = f.getbbox(tx)[2]
            right = i % 2 == 1
            bw = tw + 70 * SS
            x0 = x + (300 * SS - bw if right else -300 * SS)
            yy = y + i * 130 * SS * z
            cx0, cy0 = x0 + bw / 2, yy
            hw, hh = bw / 2 * u, 52 * SS * u
            _rr(d, [cx0 - hw, cy0 - hh, cx0 + hw, cy0 + hh], 34 * SS, (190, 245, 160) if right else (255, 255, 255))
            if u > 0.9:
                d.text((cx0, cy0), tx, font=f, fill=INK, anchor="mm")
    elif k == "chart_down":
        w, h = 520 * z * SS, 380 * z * SS
        d.line([x - w / 2, y - h / 2, x - w / 2, y + h / 2, x + w / 2, y + h / 2], fill=INK, width=SS * 8)
        n = 40
        pts = []
        for i in range(int(n * _clamp(lt / 1.1)) + 1):
            u = i / n
            pts.append((x - w / 2 + 30 * SS + u * (w - 40 * SS), y - h / 2 + 30 * SS + (u ** 1.3) * (h - 90 * SS) + 12 * SS * math.sin(u * 22)))
        if len(pts) > 1:
            d.line(pts, fill=(236, 40, 60), width=SS * 12, joint="curve")
    elif k == "shop":  # letrero de negocio chiquito
        w, h = 360 * z * SS, 280 * z * SS
        _rr(d, [x - w / 2, y - h / 2 + 70 * SS * z, x + w / 2, y + h / 2], 16 * SS, (255, 255, 255))
        d.polygon([(x - w / 2 - 20 * SS, y - h / 2 + 76 * SS * z), (x + w / 2 + 20 * SS, y - h / 2 + 76 * SS * z), (x + w / 2, y - h / 2), (x - w / 2, y - h / 2)], fill=(236, 80, 80), outline=INK)
        for i in range(5):
            x0 = x - w / 2 + i * w / 5
            if i % 2 == 0:
                d.polygon([(x0, y - h / 2 + 76 * SS * z), (x0 + w / 5, y - h / 2 + 76 * SS * z), (x0 + w / 5 - 8 * SS, y - h / 2), (x0 + 8 * SS, y - h / 2)], fill=(255, 255, 255))
        _txt(d, (x, y + 30 * SS * z), p.get("text", "MI NEGOCIO"), 40 * z, INK)
    elif k == "magnifier":
        r = 110 * z * SS
        cx0, cy0 = x + 14 * SS * math.sin(lt * 3), y
        d.line([cx0 + r * 0.7, cy0 + r * 0.7, cx0 + r * 1.7, cy0 + r * 1.7], fill=INK, width=int(26 * SS * z))
        d.ellipse([cx0 - r, cy0 - r, cx0 + r, cy0 + r], fill=(220, 240, 255), outline=INK, width=SS * 9)
        _txt(d, (cx0, cy0), "?", 150 * z, (236, 40, 60))
    elif k in ("qmark", "exclaim"):
        ch = "?" if k == "qmark" else "!"
        _txt(d, (x, y - 10 * SS * math.sin(lt * 5)), ch, p.get("font", 190) * z, p.get("color", (236, 40, 60)))
    elif k == "steps":  # tarjeta de pasos numerados; `hl` resalta el paso que se explica ahora
        items = p.get("items", [])
        hl = p.get("hl")
        w = 940 * SS * z
        rowh = 175 * SS * z
        gap = 26 * SS * z
        tot = len(items) * rowh + (len(items) - 1) * gap
        f = A.font(int(42 * SS * z))
        for i, tx in enumerate(items):
            u = _back((lt - 0.15 - i * 0.35) / 0.35)
            if u <= 0.01:
                continue
            on = hl is None or hl == i
            cy0 = y - tot / 2 + rowh / 2 + i * (rowh + gap)
            hh = rowh / 2 * min(u, 1)
            fillc = (255, 255, 255) if on else (226, 232, 244)
            _rr(d, [x - w / 2, cy0 - hh, x + w / 2, cy0 + hh], 36 * SS * z, fillc, outline=(30, 110, 200) if on else (150, 160, 190), w=int(SS * (9 if on else 4)))
            if u > 0.85:
                r = 52 * SS * z
                cx0 = x - w / 2 + 90 * SS * z
                d.ellipse([cx0 - r, cy0 - r, cx0 + r, cy0 + r], fill=(30, 110, 200) if on else (150, 160, 190))
                d.text((cx0, cy0), str(i + 1), font=A.font(int(64 * SS * z)), fill=(255, 255, 255), anchor="mm")
                lines = tx.split("\n")
                lh = 58 * SS * z
                for j, ln in enumerate(lines):
                    d.text((x - w / 2 + 175 * SS * z, cy0 + (j - (len(lines) - 1) / 2) * lh), ln, font=f, fill=INK if on else (110, 118, 140), anchor="lm")
    elif k == "flow":  # cajas conectadas con flechas; la ultima (verde) es el resultado
        items = p.get("items", [])
        w, bh, ag = 860 * SS * z, 130 * SS * z, 70 * SS * z
        f = A.font(int(48 * SS * z))
        tot = len(items) * bh + (len(items) - 1) * ag
        for i, tx in enumerate(items):
            u = _back((lt - 0.15 - i * 0.7) / 0.4)
            if u <= 0.01:
                continue
            cy0 = y - tot / 2 + bh / 2 + i * (bh + ag)
            last = i == len(items) - 1
            hh = bh / 2 * min(u, 1)
            _rr(d, [x - w / 2, cy0 - hh, x + w / 2, cy0 + hh], 34 * SS * z, (190, 245, 160) if last else (255, 255, 255), w=int(SS * 6))
            if u > 0.85:
                d.text((x, cy0), tx, font=f, fill=INK, anchor="mm")
            if i < len(items) - 1 and _clamp((lt - 0.15 - i * 0.7 - 0.35) / 0.3) > 0:
                ay = cy0 + bh / 2 + ag / 2
                d.line([x, ay - ag * 0.38, x, ay + ag * 0.3], fill=(30, 110, 200), width=int(SS * 12 * z))
                d.polygon([(x - 26 * SS * z, ay + ag * 0.12), (x + 26 * SS * z, ay + ag * 0.12), (x, ay + ag * 0.46)], fill=(30, 110, 200))
    elif k == "bars":  # grafico de barras que crece; values/labels/texts + titulo + nota
        vals = p.get("values", [1, 2, 3])
        labs = p.get("labels", [""] * len(vals))
        txts = p.get("texts", [str(v) for v in vals])
        cw, chh = 900 * SS * z, 520 * SS * z
        base = y + chh / 2
        if p.get("title"):
            d.text((x, y - chh / 2 - 170 * SS * z), p["title"], font=A.font(int(58 * SS * z)), fill=(255, 255, 255), anchor="mm", stroke_width=int(8 * SS * z), stroke_fill=INK)
        d.line([x - cw / 2, base, x + cw / 2, base], fill=INK, width=int(SS * 8))
        n = len(vals)
        slot = cw / n
        bw = slot * 0.62
        mx = max(vals)
        for i, v in enumerate(vals):
            u = _ease((lt - 0.3 - i * 0.4) / 0.7)
            cx0 = x - cw / 2 + slot * (i + 0.5)
            hgt = chh * (v / mx) * u
            lastb = i == n - 1
            _rr(d, [cx0 - bw / 2, base - hgt, cx0 + bw / 2, base], 14 * SS * z, (255, 200, 60) if lastb else (30, 110, 200), w=int(SS * 5))
            d.text((cx0, base + 46 * SS * z), labs[i], font=A.font(int(42 * SS * z)), fill=(255, 255, 255), anchor="mm", stroke_width=int(6 * SS * z), stroke_fill=INK)
            if u > 0.9:
                d.text((cx0, base - hgt - 40 * SS * z), txts[i], font=A.font(int(50 * SS * z)), fill=(255, 255, 255), anchor="mm", stroke_width=int(8 * SS * z), stroke_fill=INK)
        if p.get("note"):
            d.text((x, base + 130 * SS * z), p["note"], font=A.font(int(34 * SS * z)), fill=(255, 255, 255), anchor="mm", stroke_width=int(6 * SS * z), stroke_fill=INK)
    elif k == "badge":  # sello circular con estrella: cifra grande + subtitulo
        r = 250 * SS * z
        pts = []
        for i in range(32):
            an = i / 32 * 2 * math.pi + lt * 0.6
            rr = r if i % 2 == 0 else r * 0.88
            pts.append((x + rr * math.cos(an), y + rr * math.sin(an)))
        d.polygon(pts, fill=(255, 200, 60), outline=INK, width=int(SS * 6))
        d.text((x, y - 20 * SS * z), p.get("text", "10%"), font=A.font(int(p.get("font", 190) * SS * z)), fill=INK, anchor="mm")
        sl = p.get("sub", "").split("\n")
        for j, ln in enumerate(sl):
            d.text((x, y + (105 + j * 46) * SS * z), ln, font=A.font(int(40 * SS * z)), fill=INK, anchor="mm")
    elif k == "banner":  # franja de oferta: cifra grande a la izquierda + 3 lineas
        w, h = 960 * SS * z, 330 * SS * z
        _rr(d, [x - w / 2, y - h / 2, x + w / 2, y + h / 2], 44 * SS * z, (16, 62, 118), w=int(SS * 6))
        d.text((x - w / 2 + 40 * SS * z, y), p.get("big", "20%"), font=A.font(int(150 * SS * z)), fill=(255, 214, 80), anchor="lm")
        tx0 = x - w / 2 + 400 * SS * z
        d.text((tx0, y - 90 * SS * z), p.get("top", ""), font=A.font(int(36 * SS * z)), fill=(150, 190, 255), anchor="lm")
        d.text((tx0, y - 10 * SS * z), p.get("mid", ""), font=A.font(int(52 * SS * z)), fill=(255, 255, 255), anchor="lm")
        d.text((tx0, y + 85 * SS * z), p.get("bot", ""), font=A.font(int(40 * SS * z)), fill=(200, 215, 240), anchor="lm")
    elif k == "label":  # texto grande tipo meme
        f = A.font(int(p.get("font", 120) * z * SS))
        tw = f.getbbox(p["text"], stroke_width=14 * SS)[2]
        maxw = W * SS * 0.92
        if tw > maxw:
            f = A.font(int(p.get("font", 120) * z * SS * maxw / tw))
        d.text((x, y), p["text"], font=f, fill=tuple(p.get("color", (255, 214, 0))), anchor="mm", stroke_width=14 * SS, stroke_fill=INK)
    elif k == "rocket":
        yy = y - 360 * _ease(lt / 1.4) * SS
        for i in range(6):
            r0 = (60 - i * 8) * SS * z
            d.ellipse([x - r0, yy + 150 * SS * z + i * 34 * SS * z, x + r0, yy + 150 * SS * z + i * 34 * SS * z + 2 * r0], fill=(255, 190 - i * 20, 40 + i * 10))
        d.polygon([(x, yy - 170 * SS * z), (x + 70 * SS * z, yy + 70 * SS * z), (x - 70 * SS * z, yy + 70 * SS * z)], fill=(240, 240, 250), outline=INK)
        d.ellipse([x - 30 * SS * z, yy - 40 * SS * z, x + 30 * SS * z, yy + 20 * SS * z], fill=(90, 170, 255), outline=INK, width=SS * 5)
        d.polygon([(x - 70 * SS * z, yy + 70 * SS * z), (x - 120 * SS * z, yy + 130 * SS * z), (x - 40 * SS * z, yy + 100 * SS * z)], fill=(236, 60, 60), outline=INK)
        d.polygon([(x + 70 * SS * z, yy + 70 * SS * z), (x + 120 * SS * z, yy + 130 * SS * z), (x + 40 * SS * z, yy + 100 * SS * z)], fill=(236, 60, 60), outline=INK)
    elif k == "phone":
        w, h = 150 * z * SS, 250 * z * SS
        _rr(d, [x - w / 2, y - h / 2, x + w / 2, y + h / 2], 26 * SS, (40, 44, 60), w=SS * 4)
        d.rounded_rectangle([x - w / 2 + 10 * SS, y - h / 2 + 18 * SS, x + w / 2 - 10 * SS, y + h / 2 - 18 * SS], 14 * SS, fill=(120, 220, 130))
    elif k == "banana":
        z2 = 1.0 * z * SS
        cx0, cy0, R = x, y - 40 * z2, 170 * z2  # banana: franja curva que se afina en las puntas
        outer, inner = [], []
        N = 36
        for i in range(N + 1):
            u = i / N
            a = math.radians(30 + 120 * u)  # arco inferior (sonrisa)
            th = (0.2 + 0.8 * math.sin(math.pi * u)) * 62 * z2
            outer.append((cx0 + (R + th / 2) * math.cos(a), cy0 + (R + th / 2) * math.sin(a)))
            inner.append((cx0 + (R - th / 2) * math.cos(a), cy0 + (R - th / 2) * math.sin(a)))
        poly = outer + inner[::-1]
        d.polygon(poly, fill=(255, 224, 60))
        d.line(poly + [poly[0]], fill=INK, width=SS * 6, joint="curve")
        d.ellipse([outer[0][0] - 9 * z2, outer[0][1] - 9 * z2, outer[0][0] + 9 * z2, outer[0][1] + 9 * z2], fill=(110, 70, 30))
        d.ellipse([outer[-1][0] - 9 * z2, outer[-1][1] - 9 * z2, outer[-1][0] + 9 * z2, outer[-1][1] + 9 * z2], fill=(110, 70, 30))
        y = y + 0 * z2
        ex, ey = x, cy0 + R - 22 * z2
        for ox in (-34, 34):
            d.ellipse([ex + ox * z2 - 9 * z2, ey - 12 * z2, ex + ox * z2 + 9 * z2, ey + 12 * z2], fill=INK)
        op = 4 + 12 * abs(math.sin(lt * 14)) if p.get("talk") else 6
        d.ellipse([ex - 14 * z2, ey + 38 * z2, ex + 14 * z2, ey + 38 * z2 + op * z2], fill=INK)
    elif k == "toaster":
        z2 = z * SS
        fl = 28 * math.sin(lt * 14)
        for sgn in (-1, 1):
            d.ellipse([x + sgn * 190 * z2 - 80 * z2, y - 120 * z2 - fl * sgn * z2 * 0 - 40 * z2 + fl * z2, x + sgn * 190 * z2 + 80 * z2, y - 120 * z2 + 40 * z2 + fl * z2],
                      fill=(255, 255, 255), outline=INK, width=SS * 5)
        _rr(d, [x - 130 * z2, y - 90 * z2, x + 130 * z2, y + 90 * z2], 36 * z2, (190, 198, 214))
        d.rounded_rectangle([x - 90 * z2, y - 100 * z2, x + 90 * z2, y - 76 * z2], 10 * z2, fill=INK)
        for ox in (-45, 45):
            d.rounded_rectangle([x + ox * z2 - 36 * z2, y - 150 * z2 - 20 * z2 * abs(math.sin(lt * 6)), x + ox * z2 + 36 * z2, y - 84 * z2], 12 * z2, fill=(230, 180, 110), outline=INK, width=SS * 4)
        for ox in (-45, 45):
            d.ellipse([x + ox * z2 - 9 * z2, y - 20 * z2, x + ox * z2 + 9 * z2, y + 6 * z2], fill=INK)
        d.arc([x - 30 * z2, y + 4 * z2, x + 30 * z2, y + 56 * z2], 20, 160, fill=INK, width=SS * 5)
    elif k == "fish":
        z2 = z * SS
        d.polygon([(x + 120 * z2, y), (x + 210 * z2, y - 70 * z2), (x + 210 * z2, y + 70 * z2)], fill=(255, 150, 60), outline=INK)
        d.ellipse([x - 150 * z2, y - 90 * z2, x + 150 * z2, y + 90 * z2], fill=(255, 150, 60), outline=INK, width=SS * 6)
        d.ellipse([x - 100 * z2, y - 40 * z2, x - 56 * z2, y + 4 * z2], fill=(255, 255, 255), outline=INK, width=SS * 4)
        d.ellipse([x - 90 * z2, y - 30 * z2, x - 70 * z2, y - 10 * z2], fill=INK)
        d.arc([x - 140 * z2, y + 10 * z2, x - 60 * z2, y + 60 * z2], 20, 160, fill=INK, width=SS * 5)
        sw = 22 * math.sin(lt * 9)
        for ox, sg in ((-40, 1), (40, -1)):
            _line(d, [(x + ox * z2, y + 88 * z2), (x + ox * z2 + sw * sg * z2, y + 160 * z2), (x + ox * z2 + sw * sg * z2 + 34 * z2, y + 200 * z2)], int(11 * SS * z))
    elif k == "ufo":
        z2 = z * SS
        by = y + 14 * SS * math.sin(lt * 4)
        d.polygon([(x - 40 * z2, by + 40 * z2), (x + 40 * z2, by + 40 * z2), (x + 170 * z2, by + 520 * z2), (x - 170 * z2, by + 520 * z2)], fill=(255, 245, 140, 90))
        d.pieslice([x - 80 * z2, by - 110 * z2, x + 80 * z2, by + 50 * z2], 180, 360, fill=(150, 230, 255), outline=INK, width=SS * 5)
        d.ellipse([x - 200 * z2, by - 20 * z2, x + 200 * z2, by + 60 * z2], fill=(190, 196, 214), outline=INK, width=SS * 6)
        for i in range(5):
            on = int(lt * 6 + i) % 2
            d.ellipse([x + (i - 2) * 70 * z2 - 11 * z2, by + 8 * z2, x + (i - 2) * 70 * z2 + 11 * z2, by + 30 * z2], fill=(255, 80, 80) if on else (255, 230, 90))
    elif k == "pizza":
        z2 = z * SS
        d.polygon([(x - 130 * z2, y - 110 * z2), (x + 130 * z2, y - 110 * z2), (x, y + 150 * z2)], fill=(255, 200, 80), outline=INK)
        d.rounded_rectangle([x - 140 * z2, y - 130 * z2, x + 140 * z2, y - 94 * z2], 16 * z2, fill=(225, 150, 60), outline=INK, width=SS * 5)
        d.line([(x - 130 * z2, y - 110 * z2), (x, y + 150 * z2), (x + 130 * z2, y - 110 * z2)], fill=INK, width=SS * 6)
        for ox, oy in ((-50, -50), (40, -40), (-6, 30), (6, -90)):
            d.ellipse([x + ox * z2 - 20 * z2, y + oy * z2 - 20 * z2, x + ox * z2 + 20 * z2, y + oy * z2 + 20 * z2], fill=(220, 60, 60), outline=INK, width=SS * 3)
    elif k == "cloud":
        z2 = z * SS
        for ox, oy, r in ((-90, 20, 70), (0, -20, 95), (95, 20, 72), (30, 40, 70), (-40, 45, 60)):
            d.ellipse([x + (ox - r) * z2, y + (oy - r) * z2, x + (ox + r) * z2, y + (oy + r) * z2], fill=(255, 255, 255))
        for ox in (-35, 35):
            d.ellipse([x + ox * z2 - 8 * z2, y - 2 * z2, x + ox * z2 + 8 * z2, y + 20 * z2], fill=INK)
        d.arc([x - 30 * z2, y + 10 * z2, x + 30 * z2, y + 56 * z2], 20, 160, fill=INK, width=SS * 4)
    elif k == "speedlines":  # lineas de velocidad + 'HUS' (el efecto whoosh)
        rs = np.random.RandomState(int(lt * 24) + 5)
        for i in range(26):
            yy = rs.uniform(120, GROUND + 200) * SS
            x0 = rs.uniform(-0.2, 1.0) * W * SS
            ln = rs.uniform(0.25, 0.7) * W * SS
            d.line([x0, yy, x0 + ln, yy], fill=(255, 255, 255, 190), width=int(rs.uniform(4, 11) * SS))
        if p.get("text"):
            f = A.font(int(p.get("font", 150) * z * SS))
            ang_x = x + 10 * SS * math.sin(lt * 50)
            d.text((ang_x, y), p["text"], font=f, fill=(255, 255, 255), anchor="mm", stroke_width=12 * SS, stroke_fill=INK)
    elif k == "shot":  # pantallazo real con scroll lento, dentro de un marco de celular (path = captura alta)
        key = ("shot", p["path"])
        im = _IMG.get(key)
        if im is None:
            im = Image.open(p["path"]).convert("RGB")
            _IMG[key] = im
        wpx = int(p.get("w", 640) * z * SS)
        hpx = int(p.get("h", 900) * z * SS)
        scale = wpx / im.width
        a0, a1 = p.get("pan", [0.0, 0.0])
        u = _ease(lt / max(float(p.get("pan_t", 5.0)), 0.5))
        top_src = int(im.height * (a0 + (a1 - a0) * u))
        top_src = max(0, min(top_src, max(im.height - int(hpx / scale), 0)))
        crop = im.crop((0, top_src, im.width, min(im.height, top_src + int(hpx / scale)))).resize((wpx, max(int(min(im.height - top_src, hpx / scale) * scale), 4)), Image.BILINEAR)
        bx0, by0 = int(x - wpx / 2), int(y - hpx / 2)
        pad = 16 * SS
        _rr(d, [bx0 - pad, by0 - pad, bx0 + wpx + pad, by0 + hpx + pad], 46 * SS, (30, 34, 48), outline=INK, w=SS * 6)
        mask = Image.new("L", (wpx, hpx), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, wpx - 1, hpx - 1], 34 * SS, fill=255)
        base_im = Image.new("RGBA", (wpx, hpx), (255, 255, 255, 255))
        base_im.paste(crop.convert("RGBA"), (0, 0))
        layer.paste(base_im, (bx0, by0), mask)
    elif k == "image":  # tu logo / imagen (png con transparencia)
        im = _IMG.get(p["path"])
        if im is None:
            im = Image.open(p["path"]).convert("RGBA")
            _IMG[p["path"]] = im
        wpx = int(p.get("w", 760) * z * SS)
        im2 = im.resize((max(wpx, 4), max(int(wpx * im.height / im.width), 4)), Image.LANCZOS)
        layer.alpha_composite(im2, (int(x - im2.width / 2), int(y - im2.height / 2)))
    elif k == "disco":  # bola de disco con destellos y haces de luz
        z2 = z * SS
        d.line([x, y - 400 * z2, x, y - 150 * z2], fill=INK, width=SS * 4)
        for i in range(5):
            an = math.radians(-40 + i * 20 + 12 * math.sin(lt * 3 + i))
            d.polygon([(x, y), (x + 900 * z2 * math.sin(an) - 80 * z2, y + 900 * z2 * math.cos(an)),
                       (x + 900 * z2 * math.sin(an) + 80 * z2, y + 900 * z2 * math.cos(an))], fill=[(255, 90, 200, 60), (90, 220, 255, 60), (255, 230, 90, 60)][i % 3])
        r0 = 150 * z2
        d.ellipse([x - r0, y - r0, x + r0, y + r0], fill=(200, 205, 225), outline=INK, width=SS * 6)
        for gy in range(-3, 4):
            for gx in range(-3, 4):
                if gx * gx + gy * gy < 11 and (gx + gy + int(lt * 6)) % 3 == 0:
                    d.rectangle([x + gx * 38 * z2 - 14 * z2, y + gy * 38 * z2 - 14 * z2, x + gx * 38 * z2 + 14 * z2, y + gy * 38 * z2 + 14 * z2], fill=(255, 255, 255))
    elif k == "laptop":
        z2 = z * SS
        _rr(d, [x - 230 * z2, y - 150 * z2, x + 230 * z2, y + 70 * z2], 20 * z2, (36, 40, 56))
        d.rectangle([x - 205 * z2, y - 128 * z2, x + 205 * z2, y + 48 * z2], fill=(88, 120, 255))
        prog = _clamp(lt / float(p.get("build", 2.0)))
        for i in range(3):
            if prog > i / 3:
                x0 = x - 190 * z2 + i * 130 * z2
                d.rounded_rectangle([x0, y - 60 * z2, x0 + 110 * z2, y + 36 * z2], 10 * z2, fill=[(255, 214, 70), (120, 220, 170), (255, 130, 160)][i])
        if prog > 0.1:
            d.rectangle([x - 190 * z2, y - 116 * z2, x - 190 * z2 + 360 * z2 * min(prog * 1.5, 1), y - 90 * z2], fill=(255, 255, 255))
        d.polygon([(x - 280 * z2, y + 70 * z2), (x + 280 * z2, y + 70 * z2), (x + 250 * z2, y + 104 * z2), (x - 250 * z2, y + 104 * z2)], fill=(190, 196, 214), outline=INK)
    elif k == "router":
        z2 = z * SS
        for ox in (-70, 70):
            d.line([x + ox * z2, y - 40 * z2, x + ox * 1.5 * z2, y - 190 * z2], fill=INK, width=int(10 * z2))
        _rr(d, [x - 150 * z2, y - 50 * z2, x + 150 * z2, y + 50 * z2], 16 * z2, (50, 54, 70))
        for i in range(4):
            on = int(lt * 8 + i * 3) % 4 != 0
            d.ellipse([x - 100 * z2 + i * 56 * z2 - 9 * z2, y - 9 * z2, x - 100 * z2 + i * 56 * z2 + 9 * z2, y + 9 * z2], fill=(255, 70, 70) if on else (70, 70, 80))
    elif k == "searchbar":
        z2 = z * SS
        _rr(d, [x - 300 * z2, y - 55 * z2, x + 300 * z2, y + 55 * z2], 55 * z2, (255, 255, 255))
        d.ellipse([x - 270 * z2, y - 22 * z2, x - 226 * z2, y + 22 * z2], outline=INK, width=int(7 * z2))
        d.line([x - 232 * z2, y + 18 * z2, x - 212 * z2, y + 40 * z2], fill=INK, width=int(8 * z2))
        _txt(d, (x + 20 * z2, y), p.get("text", "buscar..."), 46 * z, (110, 116, 130))
    elif k == "zzz":
        for i in range(3):
            u = (lt * 0.7 + i / 3) % 1
            _txt(d, (x + 40 * SS * i + 30 * SS * u, y - 160 * SS * u - 40 * SS * i), "Z", (60 + 34 * i) * z, (90, 110, 200))
    elif k == "sign":  # letrero grande sobre dos postes (puede volar con x_to/y_to)
        z2 = z * SS
        w, h = 520 * z2, 190 * z2
        d.line([x - w / 3, y + h / 2, x - w / 3, y + h / 2 + 260 * z2], fill=INK, width=int(14 * z2))
        d.line([x + w / 3, y + h / 2, x + w / 3, y + h / 2 + 260 * z2], fill=INK, width=int(14 * z2))
        _rr(d, [x - w / 2, y - h / 2, x + w / 2, y + h / 2], 24 * z2, (255, 214, 70))
        _txt(d, (x, y), p.get("text", "PANADERÍA"), 62 * z, INK)
    elif k == "oldphone":  # telefono con cable
        z2 = z * SS
        _rr(d, [x - 120 * z2, y - 40 * z2, x + 120 * z2, y + 70 * z2], 30 * z2, (200, 60, 60))
        _rr(d, [x - 140 * z2, y - 90 * z2, x + 140 * z2, y - 50 * z2], 20 * z2, (150, 40, 40))
        d.arc([x + 90 * z2, y - 10 * z2, x + 300 * z2, y + 200 * z2], 270, 90, fill=INK, width=int(8 * z2))
        d.ellipse([x - 40 * z2, y - 8 * z2, x + 40 * z2, y + 52 * z2], fill=(255, 255, 255), outline=INK, width=SS * 4)
        sh = 6 * math.sin(lt * 30) if p.get("ring") else 0
        d.line([x - 150 * z2 + sh, y - 110 * z2, x + 150 * z2 - sh, y - 110 * z2], fill=(255, 90, 90), width=int(8 * z2)) if p.get("ring") else None
    elif k == "bread":
        z2 = z * SS
        d.ellipse([x - 120 * z2, y - 60 * z2, x + 120 * z2, y + 60 * z2], fill=(226, 160, 80), outline=INK, width=SS * 6)
        for i in range(3):
            d.arc([x - 70 * z2 + i * 46 * z2, y - 40 * z2, x - 20 * z2 + i * 46 * z2, y + 30 * z2], 240, 330, fill=(150, 90, 40), width=int(7 * z2))
    elif k == "pigeon":
        z2 = z * SS
        fl = 40 * math.sin(lt * 12) * z2
        d.ellipse([x - 70 * z2, y - 40 * z2, x + 70 * z2, y + 40 * z2], fill=(190, 196, 210), outline=INK, width=SS * 5)
        d.ellipse([x + 40 * z2, y - 70 * z2, x + 100 * z2, y - 10 * z2], fill=(190, 196, 210), outline=INK, width=SS * 5)
        d.ellipse([x + 70 * z2, y - 52 * z2, x + 82 * z2, y - 40 * z2], fill=INK)
        d.polygon([(x + 98 * z2, y - 42 * z2), (x + 126 * z2, y - 34 * z2), (x + 98 * z2, y - 28 * z2)], fill=(255, 170, 60))
        d.polygon([(x - 20 * z2, y - 10 * z2), (x - 90 * z2, y - 70 * z2 - fl), (x + 30 * z2, y - 30 * z2)], fill=(160, 168, 186), outline=INK)
        d.polygon([(x - 70 * z2, y), (x - 130 * z2, y + 20 * z2), (x - 70 * z2, y + 30 * z2)], fill=(160, 168, 186), outline=INK)
    elif k == "arrow":
        z2 = z * SS
        d.polygon([(x - 140 * z2, y - 30 * z2), (x + 40 * z2, y - 30 * z2), (x + 40 * z2, y - 80 * z2), (x + 150 * z2, y), (x + 40 * z2, y + 80 * z2), (x + 40 * z2, y + 30 * z2), (x - 140 * z2, y + 30 * z2)],
                  fill=(255, 90, 90), outline=INK)
    elif k == "notebook":  # cuaderno de citas con tachones
        z2 = z * SS
        w, h = 460 * z2, 560 * z2
        d.polygon([(x - w / 2 + 14 * SS, y - h / 2 + 10 * SS), (x + w / 2 + 14 * SS, y - h / 2 + 10 * SS), (x + w / 2 + 14 * SS, y + h / 2 + 10 * SS), (x - w / 2 + 14 * SS, y + h / 2 + 10 * SS)], fill=(0, 0, 0, 50))
        _rr(d, [x - w / 2, y - h / 2, x + w / 2, y + h / 2], 18 * z2, (255, 248, 220))
        for i, ln in enumerate(p.get("lines", ["Juan 5pm", "Juan 5pm", "Juan 5pm", "el de la barba"])):
            yy = y - h / 2 + (90 + i * 95) * z2
            if lt > 0.3 + i * 0.35:
                _txt(d, (x, yy), ln, 46 * z, (40, 40, 140))
                d.line([x - w / 2 + 30 * SS, yy + 30 * z2, x + w / 2 - 30 * SS, yy + 30 * z2], fill=(190, 200, 220), width=SS * 3)
        if p.get("wet"):
            for ox, oy, r in ((-90, 120, 90), (60, 20, 70), (120, 190, 60)):
                d.ellipse([x + (ox - r) * z2, y + (oy - r) * z2, x + (ox + r) * z2, y + (oy + r) * z2], fill=(120, 170, 230, 110))
    elif k == "money":
        for i in range(5):
            u = (lt * 0.8 + i * 0.2) % 1
            bx0, by0 = x + (i - 2) * 120 * SS, y - 200 * SS + u * 520 * SS
            _rr(d, [bx0 - 60 * SS, by0 - 34 * SS, bx0 + 60 * SS, by0 + 34 * SS], 8 * SS, (140, 220, 140), w=SS * 4)
            _txt(d, (bx0, by0), "$", 40, INK)


# ----------------------------------------------------------------- escena
def scene_fn(beat, idx, dur):
    """Devuelve fn(t) -> imagen RGB 1080x1920 para una escena stickman."""
    bgname = beat.get("bg", "cream")
    transparent = bgname == "transparent"  # para ponerlo ENCIMA de un fondo de stock (ver layers.py)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if transparent else _bg(bgname)
    actors = beat.get("actors", [{"x": 0.5, "act": "idle"}])
    props = beat.get("props", [])
    shake = float(beat.get("shake", 0.6))

    def fn(t):
        im = base.copy()
        layer = Image.new("RGBA", (W * SS, (GROUND + 360) * SS), (0, 0, 0, 0))
        # sombra bajo cada actor
        sd = ImageDraw.Draw(layer)
        for a in actors:
            ax = (a.get("x", 0.5) + (a.get("x_to", a.get("x", 0.5)) - a.get("x", 0.5)) * _ease(t / max(a.get("move", 1.6), 0.2))) * W * SS
            if t >= a.get("t0", 0):
                sd.ellipse([ax - 110 * SS, (GROUND + 6) * SS, ax + 110 * SS, (GROUND + 40) * SS], fill=(0, 0, 0, 40))
        for p in props:
            if p.get("front"):
                continue
            draw_prop(layer, p, t)
        for a in actors:
            lt = t - a.get("t0", 0)
            if lt < 0:
                continue
            pop = _back(lt / 0.35)
            if a.get("alpha_to") is None:  # sin desvanecer: se dibuja directo (evita un lienzo RGBA de 2160x3600 por actor y cuadro)
                draw_actor(layer, a, t, sc_in=max(pop, 0.001))
                continue
            sub = Image.new("RGBA", layer.size, (0, 0, 0, 0))
            draw_actor(sub, a, t, sc_in=max(pop, 0.001))
            u = _ease((t - a.get("fade_at", 0.8)) / 1.2)
            al = 1 - (1 - a["alpha_to"]) * u
            ch = sub.getchannel("A").point(lambda v: int(v * al))
            sub.putalpha(ch)
            layer.alpha_composite(sub)
        for p in props:
            if p.get("front"):
                draw_prop(layer, p, t)
        lay = layer.reduce(SS)  # filtro de caja exacto (SS=2): ~8x mas rapido que LANCZOS y igual de suave
        im.alpha_composite(lay, (0, 0))
        if transparent:
            return im
        rgb = im.convert("RGB")
        # camara: golpe de zoom al entrar + temblor
        z = 1.0 + 0.07 * max(0, 1 - t / 0.35) ** 2 + 0.025 * _clamp(t / dur)
        sx = 14 * shake * math.sin(t * 70) * max(0, 1 - t / 0.25)
        sy = 10 * shake * math.cos(t * 61) * max(0, 1 - t / 0.25)
        if z > 1.001 or sx or sy:
            zw, zh = int(W * z), int(H * z)
            rgb = rgb.resize((zw, zh), Image.BILINEAR)
            x0, y0 = int((zw - W) / 2 + sx), int((zh - H) / 2 + sy)
            rgb = rgb.crop((x0, y0, x0 + W, y0 + H))
        if idx > 0 and t < 0.1:
            rgb = Image.blend(rgb, Image.new("RGB", (W, H), (255, 255, 255)), 0.35 * (1 - t / 0.1))
        return rgb

    return fn
