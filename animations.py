"""Motor de animaciones ilustradas 9:16 (sin videos de entrada): dibujo con Pillow + audio con numpy -> ffmpeg.

Plantillas: money-split, chain-reaction, pixel-game, papercut.  Todo es una funcion del tiempo (determinista).
"""
import math
import os
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SS, SR = 1080, 1920, 30, 2, 44100

# ------------------------------------------------------------------ utilidades
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
lerp = lambda a, b, t: a + (b - a) * t
ease_out = lambda t: 1 - (1 - clamp(t)) ** 3
ease_in = lambda t: clamp(t) ** 3
ease_io = lambda t: (lambda u: u * u * (3 - 2 * u))(clamp(t))
_FONTS = {}
_FONT_PATHS = ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
               "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
               "/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"]


def font(size):
    size = max(int(size), 6)
    if size not in _FONTS:
        for p in _FONT_PATHS:
            if os.path.exists(p):
                _FONTS[size] = ImageFont.truetype(p, size)
                break
        else:
            _FONTS[size] = ImageFont.load_default(size)
    return _FONTS[size]


_BG = {}


def gradient(c0, c1, ss=SS):
    key = (c0, c1, ss)
    if key not in _BG:
        y = np.linspace(0, 1, H * ss)[:, None, None]
        arr = (np.array(c0)[None, None, :] * (1 - y) + np.array(c1)[None, None, :] * y)
        arr = np.repeat(arr, W * ss, axis=1).astype("uint8")
        _BG[key] = Image.fromarray(arr, "RGB")
    return _BG[key].copy()


class Cv:
    """Lienzo supermuestreado: se dibuja en coordenadas 1080x1920 y se reduce al final (bordes suaves)."""

    def __init__(self, c0=(15, 18, 32), c1=(26, 31, 58)):
        self.s = SS
        self.im = gradient(c0, c1)
        self.d = ImageDraw.Draw(self.im, "RGBA")

    def rr(self, x0, y0, x1, y1, r, fill):
        s = self.s
        self.d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], r * s, fill=fill)

    def circle(self, cx, cy, r, fill):
        s = self.s
        self.d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=fill)

    def poly(self, pts, fill):
        self.d.polygon([(x * self.s, y * self.s) for x, y in pts], fill=fill)

    def line(self, p0, p1, w, fill):
        s = self.s
        self.d.line([p0[0] * s, p0[1] * s, p1[0] * s, p1[1] * s], fill=fill, width=int(w * s))

    def text(self, x, y, txt, size, fill=(255, 255, 255, 255), anchor="mm", stroke=0, stroke_fill=(0, 0, 0, 255)):
        s = self.s
        self.d.text((x * s, y * s), txt, font=font(size * s), fill=fill, anchor=anchor,
                    stroke_width=int(stroke * s), stroke_fill=stroke_fill)

    def width(self, txt, size):
        return font(size * self.s).getlength(txt) / self.s

    def fit(self, x, y, txt, size, maxw, **kw):
        while size > 18 and self.width(txt, size) > maxw:
            size -= 2
        self.text(x, y, txt, size, **kw)

    def out(self):
        return self.im.reduce(self.s)


def rot(pts, cx, cy, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def rgba(c, a=255):
    return (c[0], c[1], c[2], int(clamp(a / 255) * 255))


PALETTE = [(255, 94, 91), (255, 190, 11), (46, 204, 113), (79, 172, 254), (176, 124, 255), (255, 138, 76)]


def fmt_money(v, cur, dec):
    return f"{cur} {v:,.2f}" if dec else f"{cur} {int(round(v)):,}"


# ------------------------------------------------------------------ audio (numpy)
def tone(f, d, kind="sine", vol=0.3, decay=3.0):
    t = np.arange(int(SR * d)) / SR
    w = {"sine": np.sin(2 * np.pi * f * t), "square": np.sign(np.sin(2 * np.pi * f * t)),
         "tri": 2 / np.pi * np.arcsin(np.sin(2 * np.pi * f * t)),
         "noise": np.random.RandomState(1).uniform(-1, 1, len(t))}[kind]
    return w * np.minimum(1, t / 0.004) * np.exp(-decay * t / max(d, 1e-3)) * vol


def sfx(name):
    if name == "tick":
        return tone(1400, 0.06, "sine", 0.35, 6)
    if name == "coin":
        return np.concatenate([tone(988, 0.07, "square", 0.18, 2), tone(1319, 0.2, "square", 0.18, 4)])
    if name == "bonk":
        return tone(180, 0.18, "sine", 0.6, 5)
    if name == "jump":
        t = np.arange(int(SR * 0.18)) / SR
        return np.sign(np.sin(2 * np.pi * (300 + 900 * t / 0.18) * t)) * np.exp(-3 * t / 0.18) * 0.2
    if name == "hit":
        return tone(0, 0.15, "noise", 0.35, 6)
    if name == "chime":
        return sum(np.pad(tone(f, 0.9, "sine", 0.2, 3), (int(SR * i * 0.09), 0)) [:int(SR * 0.9)] for i, f in enumerate((523, 659, 784, 1047)))
    if name == "fanfare":
        return np.concatenate([tone(f, 0.12, "square", 0.18, 1.5) for f in (523, 659, 784, 1047, 784, 1047)])
    return tone(800, 0.05)


def music(dur, style="soft"):
    n = int(SR * dur)
    out = np.zeros(n)
    bpm = 120 if style == "chip" else 96
    beat = 60 / bpm
    prog = [(220, 261.6, 329.6), (174.6, 220, 261.6), (261.6, 329.6, 392), (196, 246.9, 293.7)]
    t = 0.0
    k = 0
    while t < dur:
        ch = prog[(k // 4) % 4]
        if style == "chip":
            f = ch[(k % 3)] * 2
            seg = tone(f, beat * 0.9, "square", 0.05, 2) + tone(ch[0] / 2, beat * 0.9, "tri", 0.11, 1.5)
        else:
            seg = sum(tone(f, beat * 4 if k % 4 == 0 else 0.01, "sine", 0.05, 1.2) for f in ch) if k % 4 == 0 else 0
        if isinstance(seg, np.ndarray):
            i = int(t * SR)
            seg = seg[:max(0, n - i)]
            out[i:i + len(seg)] += seg
        t += beat
        k += 1
    return out


def make_audio(path, dur, events, style="soft", with_music=True):
    out = music(dur, style) if with_music else np.zeros(int(SR * dur))
    for t, name in events:
        s = sfx(name)
        i = int(t * SR)
        s = s[:max(0, len(out) - i)]
        out[i:i + len(s)] += s
    fade = int(0.8 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)
    out = out / max(1e-6, np.abs(out).max()) * 0.55
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype("<i2").tobytes())
    return path


# ------------------------------------------------------------------ plantilla: money-split
def money_split(spec):
    total = float(spec["total"])
    parts = spec["parts"]
    cur = spec.get("currency", "US$")
    dur = float(spec.get("dur", 24))
    if abs(sum(p["pct"] for p in parts) - 100) > 0.01:
        raise ValueError("Los porcentajes deben sumar 100.")
    amts = [round(total * p["pct"] / 100, 2) for p in parts]
    amts[-1] = round(total - sum(amts[:-1]), 2)
    dec = not all(abs(a - round(a)) < 1e-9 for a in amts + [total])
    n = len(parts)
    ts0, per = 0.24 * dur, (0.78 * dur - 0.24 * dur) / n
    ev = [(ts0 + i * per, "coin") for i in range(n)] + [(0.8 * dur, "chime")]
    cum = [sum(p["pct"] for p in parts[:i]) / 100 for i in range(n)]
    row_h = min(140, 560 / n)

    def frame(t):
        c = Cv()
        c.fit(540, 250, spec.get("title", "Asi se reparte tu dinero"), 56, 900, fill=(190, 200, 230, 255))
        v = total * ease_out((t - 0.3) / (0.2 * dur - 0.3))
        c.fit(540, 480, fmt_money(v, cur, dec), 130, 940, fill=(255, 255, 255, 255))
        c.rr(100, 660, 980, 740, 22, (255, 255, 255, 28))
        for i, p in enumerate(parts):
            ts = ts0 + i * per
            col = PALETTE[i % len(PALETTE)]
            pr = ease_out((t - ts) / 0.6)
            x0 = 100 + cum[i] * 880
            if pr > 0:
                c.rr(x0, 660, x0 + max(p["pct"] / 100 * 880 * pr, 8) - 4, 740, 18, rgba(col))
            if 0 < (t - ts + 0.35) < 0.35:
                u = ease_io((t - ts + 0.35) / 0.35)
                c.circle(lerp(540, x0 + p["pct"] / 200 * 880, u), lerp(560, 700, u) - math.sin(u * math.pi) * 90, 22, rgba(col))
            q = ease_out((t - ts - 0.2) / 0.5)
            if q > 0:
                y, a = 840 + i * row_h, q * 255
                dx = (1 - q) * 300
                c.rr(80 + dx, y, 1000 + dx, y + row_h - 16, 28, (255, 255, 255, int(24 * q)))
                c.circle(135 + dx, y + (row_h - 16) / 2, 20, rgba(col, a))
                c.text(180 + dx, y + (row_h - 16) / 2 - (14 if p.get("note") else 0), p["name"], 44, rgba((255, 255, 255), a), "lm")
                if p.get("note"):
                    c.text(180 + dx, y + (row_h - 16) / 2 + 26, p["note"], 28, rgba((170, 180, 210), a), "lm")
                c.text(690 + dx, y + (row_h - 16) / 2, f"{p['pct']:g}%", 44, rgba(col, a), "mm")
                c.text(980 + dx, y + (row_h - 16) / 2, fmt_money(amts[i] * q, cur, dec), 40, rgba((255, 255, 255), a), "rm")
        e = ease_out((t - 0.82 * dur) / 0.6)
        if e > 0:
            c.fit(540, 1490, spec.get("cta", "Guardalo para tu proximo presupuesto"), 46, 940, fill=rgba((255, 214, 71), e * 255))
            if spec.get("disclaimer", True):
                c.text(540, 1565, "Ejemplo educativo, no es asesoria financiera", 26, rgba((150, 160, 190), e * 255))
        return c.out()

    return frame, dur, ev, "soft"


# ------------------------------------------------------------------ plantilla: chain-reaction
KIND_COL = {"domino": (255, 138, 76), "ball": (94, 168, 255), "lever": (94, 214, 130),
            "gear": (176, 124, 255), "button": (255, 94, 150), "result": (255, 214, 71)}
SFX_KIND = {"domino": "tick", "ball": "bonk", "lever": "bonk", "gear": "tick", "button": "coin", "result": "chime"}


def chain_reaction(spec):
    steps = [dict(s) for s in spec["steps"]]
    for s in steps:
        s.setdefault("kind", "domino")
    steps.append({"label": spec.get("result", "Resultado"), "kind": "result"})
    dur = float(spec.get("dur", 24))
    t0, SP, GY = 1.8, 640, 1180
    step = (dur - t0 - 3.2) / (len(steps) - 1)
    ta = [t0 + i * step for i in range(len(steps))]
    ev = [(ta[i], SFX_KIND[s["kind"]]) for i, s in enumerate(steps)]
    wx = [540 + i * SP for i in range(len(steps))]

    def cam(t):
        return wx[0] + sum((wx[i] - wx[i - 1]) * ease_io((t - (ta[i] - 0.5)) / 0.9) for i in range(1, len(steps)))

    def frame(t):
        c = Cv((20, 24, 44), (34, 40, 70))
        cx = cam(t)
        sx = lambda x: x - cx + 540
        c.fit(540, 240, spec.get("title", "Todo empieza con un empujon"), 60, 920, fill=(255, 255, 255, 255))
        c.rr(0, GY, W, GY + 14, 0, (90, 100, 140, 255))
        c.rr(0, GY + 14, W, H, 0, (28, 33, 60, 255))
        for i, s in enumerate(steps):
            col, lt, x = KIND_COL[s["kind"]], t - ta[i], sx(wx[i])
            if x < -500 or x > W + 500:
                continue
            on = lt >= 0
            if s["kind"] == "domino":
                for j in range(5):
                    ang = math.radians(80) * ease_in((lt - j * 0.11) / 0.45)
                    px, py = x - 140 + j * 70, GY
                    pts = [(px - 14, py - 150), (px + 14, py - 150), (px + 14, py), (px - 14, py)]
                    c.poly(rot(pts, px + 14, py, ang), rgba(col))
            elif s["kind"] == "ball":
                c.line((x - 260, GY - 24), (x + 260, GY - 24), 12, (110, 120, 160, 255))
                bx = lerp(x - 240, x + 240, clamp(0.5 * (max(lt, 0) / (step * 0.8)) ** 2 * 2))
                c.circle(bx, GY - 70, 46, rgba(col))
                a = bx / 46
                c.line((bx, GY - 70), (bx + 46 * math.cos(a), GY - 70 + 46 * math.sin(a)), 8, (255, 255, 255, 200))
            elif s["kind"] == "lever":
                ang = math.radians(28 if lt < 0 else 28 * math.exp(-2.2 * lt) * math.cos(7 * lt) - 6)
                pts = [(x - 200, GY - 150), (x + 200, GY - 150), (x + 200, GY - 125), (x - 200, GY - 125)]
                c.poly(rot(pts, x, GY - 138, -ang), rgba(col))
                c.poly([(x - 40, GY), (x + 40, GY), (x, GY - 138)], (110, 120, 160, 255))
            elif s["kind"] == "gear":
                for gx, gr, sg in ((x - 90, 90, 1), (x + 78, 70, -1)):
                    a0 = sg * max(lt, 0) * 2.2 * (90 / gr)
                    pts = [(gx + (gr + (22 if k % 2 == 0 else 0)) * math.cos(a0 + k * math.pi / 8),
                            GY - 120 + (gr + (22 if k % 2 == 0 else 0)) * math.sin(a0 + k * math.pi / 8)) for k in range(16)]
                    c.poly(pts, rgba(col))
                    c.circle(gx, GY - 120, gr * 0.35, (34, 40, 70, 255))
            elif s["kind"] == "button":
                c.rr(x - 120, GY - 50, x + 120, GY, 14, (110, 120, 160, 255))
                press = 18 * ease_out(lt / 0.2) if on else 0
                c.rr(x - 90, GY - 90 + press, x + 90, GY - 50, 18, rgba(col))
                c.circle(x, GY - 230, 40, rgba(col) if on else (70, 78, 110, 255))
            else:  # result
                u = ease_out(lt / 0.5)
                if on:
                    c.circle(x, GY - 280, 40 + 520 * ease_out(lt / 0.9), (255, 214, 71, int(70 * (1 - ease_out(lt / 1.3)))))
                c.circle(x, GY - 240, 110 * (0.4 + 0.6 * u), rgba(col, 255 * u))
                c.text(x, GY - 240, "OK", int(110 * u), (30, 30, 40, int(255 * u)))
            a = 255 if on else 90
            if i == len(steps) - 1 and not on:
                a = 90
            c.circle(x - 0, GY - 560, 34, rgba(col, a))
            c.text(x, GY - 560, str(i + 1) if s["kind"] != "result" else "★", 38, (20, 20, 30, a))
            c.fit(x, GY - 470, s["label"], 46, 560, fill=(255, 255, 255, a if on else 110))
        nst = len(steps)
        gap = min(130, 800 / nst)
        for i in range(nst):
            xx = 540 + (i - (nst - 1) / 2) * gap
            if i:
                c.rr(xx - gap + 26, 1388, xx - 26, 1396, 4, (255, 255, 255, 60 if t < ta[i] else 200))
            c.circle(xx, 1392, 26, rgba(KIND_COL[steps[i]["kind"]]) if t >= ta[i] else (70, 78, 110, 255))
            c.text(xx, 1392, str(i + 1) if i < nst - 1 else "★", 28, (20, 20, 30, 255))
        e = ease_out((t - (dur - 2.6)) / 0.6)
        if e > 0:
            c.fit(540, 1500, spec.get("cta", "Guardalo y compartelo"), 48, 940, fill=rgba((255, 214, 71), e * 255))
        return c.out()

    return frame, dur, ev, "soft"


# ------------------------------------------------------------------ plantilla: pixel-game
LW, LH, SC = 135, 240, 8
GP = 150  # y del suelo (px logicos)
_BF = ImageFont.load_default_imagefont()


def _ascii(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c)).encode("ascii", "ignore").decode()


def ptext(im, x, y, t, col, scale=1, anchor="la"):
    t = _ascii(t)
    if not t:
        return
    bb = _BF.getbbox(t)
    w, h = max(bb[2], 1), max(bb[3], 1)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((0, 0), t, font=_BF, fill=255)
    m = m.point(lambda v: 255 if v > 110 else 0)
    if scale > 1:
        m = m.resize((w * scale, h * scale), Image.NEAREST)
    ox = x - (m.size[0] // 2 if anchor[0] == "m" else 0)
    oy = y - (m.size[1] // 2 if anchor[1] == "m" else 0)
    im.paste(Image.new("RGB", m.size, col), (int(ox), int(oy)), m)
P8 = {"0": (26, 28, 44), "1": (93, 39, 93), "2": (177, 62, 83), "3": (239, 125, 87), "4": (255, 205, 117),
      "5": (167, 240, 112), "6": (56, 183, 100), "7": (37, 113, 121), "8": (41, 54, 111), "9": (59, 93, 201),
      "a": (65, 166, 246), "b": (115, 239, 247), "c": (244, 244, 244), "d": (148, 176, 194), "e": (86, 108, 134),
      "f": (51, 60, 87)}
HERO = [["...cccc..", "..caaaac.", "..cffffc.", "..cf0f0c.", "..cffffc.", "...2222..", "..222222.", ".f222222f", "..222222.", "..99..99.", ".99...99."],
        ["...cccc..", "..caaaac.", "..cffffc.", "..cf0f0c.", "..cffffc.", "...2222..", "..222222.", ".f222222f", "..222222.", "...9999..", "...9..9.."]]
ENEMY = ["..00000000..", ".0111111111.0"[:12], "011111111111"[:12], "01c0111101c0"[:12], "01c0111101c0"[:12],
         "011111111111", "011000000110", "01100c0c0c10"[:12], "011000000110", ".0111111110.", "..00000000.."]


def _sprite(rows, flip=False):
    h, w = len(rows), max(len(r) for r in rows)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in P8:
                px[(w - 1 - x) if flip else x, y] = P8[ch] + (255,)
    return im


def pixel_game(spec):
    title = spec.get("title", "SUPER LUNES")
    levels = spec.get("levels", [{"name": "WORLD 1-1", "enemy": "BOSS"}])
    dur = float(spec.get("dur", 24))
    cta = spec.get("cta", "LEVEL CLEAR")
    nl = len(levels)
    t_title, t_lv = 0.14 * dur, 0.74 * dur / nl
    ev = [(0.02 * dur, "coin")]
    for i in range(nl):
        b = t_title + i * t_lv
        ev += [(b + 0.45 * t_lv, "jump"), (b + 0.6 * t_lv, "hit"), (b + 0.66 * t_lv, "coin")]
    ev.append((t_title + nl * t_lv + 0.1, "fanfare"))
    hero = [_sprite(r) for r in HERO]
    enemy = _sprite(ENEMY)
    stars = [((i * 37) % LW, (i * 53) % 150, i % 3) for i in range(28)]

    def frame(t):
        im = Image.new("RGB", (LW, LH), P8["8"])
        d = ImageDraw.Draw(im)
        txt = lambda _d, x, y, t_, size, col, anchor="la": ptext(im, x, y, t_, col, 3 if size >= 16 else 2 if size >= 12 else 1, anchor)
        for sx, sy, k in stars:
            if int(t * 3 + sx) % 3 != 0 or k:
                d.point(((sx - int(t * (3 + k * 3))) % LW, sy), P8["c"] if k == 2 else P8["d"])
        if t < t_title:  # titulo
            d.rectangle([0, 0, LW, LH], fill=P8["0"])
            for sx, sy, k in stars:
                d.point((sx, (sy * 2 + int(t * 8)) % LH), P8["d"])
            col = [P8["4"], P8["3"], P8["5"]][int(t * 4) % 3]
            words = title.upper().split(" ")
            for k, wd in enumerate(words):
                txt(d, LW // 2, 70 + k * 22, wd, 18 if len(wd) < 8 else 13, col, "mm")
            if int(t * 2) % 2 == 0 and t > 0.5:
                txt(d, LW // 2, 170, "PRESS START", 9, P8["c"], "mm")
            txt(d, LW // 2, 225, "(C) SHORTFORGE", 7, P8["e"], "mm")
        else:
            i = min(int((t - t_title) / t_lv), nl - 1)
            lt = (t - t_title - i * t_lv) / t_lv if t < t_title + nl * t_lv else 1.0
            lv = levels[i]
            d.rectangle([0, GP, LW, LH], fill=P8["6"])
            for yy in range(GP + 10, LH, 10):
                d.rectangle([0, yy, LW, yy + 1], fill=P8["7"])
            d.ellipse([105, 38, 119, 52], fill=P8["c"])
            d.ellipse([110, 41, 123, 54], fill=P8["8"])
            for k in range(2):
                cx0 = int((t * (5 + 3 * k) + 70 * k) % (LW + 40)) - 20
                d.rectangle([cx0, 70 + 28 * k, cx0 + 22, 76 + 28 * k], fill=P8["e"])
                d.rectangle([cx0 + 5, 66 + 28 * k, cx0 + 16, 70 + 28 * k], fill=P8["e"])
            d.rectangle([0, GP, LW, GP + 3], fill=P8["5"])
            for x in range(0, LW, 8):
                d.rectangle([x, GP + 4 + (x // 8 % 2) * 6, x + 3, GP + 6 + (x // 8 % 2) * 6], fill=P8["7"])
            for k in range(3):  # colinas parallax
                off = int(t * (4 + 3 * k)) % LW
                for x in range(0, LW):
                    h = 14 + k * 6 + int(8 * math.sin((x + off) / (18 + k * 5)))
                    d.line([(x, GP - h), (x, GP)], fill=[P8["9"], P8["7"], P8["6"]][k]) if k < 2 else None
            hy = GP - 11
            hx = 18 + int(26 * ease_out(lt / 0.35))
            ey = GP - 11
            ex = int(lerp(150, 84, ease_out(lt / 0.35)))
            jump = clamp((lt - 0.45) / 0.3)
            hx_, hy_ = hx + int(jump * 40), hy - int(math.sin(jump * math.pi) * 38)
            dead = lt > 0.6
            blink = dead and (int(t * 20) % 2 == 0) and lt < 0.78
            if not (dead and lt >= 0.78):
                if not blink:
                    en = enemy if not dead else enemy.resize((12, 6))
                    im.paste(en, (ex, ey if not dead else ey + 5), en)
                    txt(d, min(max(ex + 6, 40), 95), ey - 14, lv.get("enemy", "BOSS").upper()[:18], 8, P8["4"], "mm")
            fr = hero[int(t * 8) % 2] if jump in (0.0, 1.0) else hero[1]
            im.paste(fr, (hx_, hy_), fr)
            if 0.66 < lt < 0.92:
                txt(d, ex + 6, ey - 24 - int((lt - 0.66) * 60), "+100", 8, P8["4"], "mm")
            score = 300 * i + (100 if lt > 0.66 else 0) + 100 * (i > 0)
            d.rectangle([0, 0, LW, 22], fill=P8["0"])
            txt(d, 3, 3, f"SCORE {score:06d}", 8, P8["c"])
            txt(d, 3, 13, lv.get("name", f"WORLD 1-{i + 1}").upper(), 8, P8["4"])
            for hh in range(3):
                d.rectangle([LW - 30 + hh * 9, 4, LW - 25 + hh * 9, 8], fill=P8["2"])
            if t >= t_title + nl * t_lv:
                d.rectangle([0, 80, LW, 160], fill=P8["0"])
                txt(d, LW // 2, 100, "LEVEL CLEAR", 12, P8["5"] if int(t * 6) % 2 else P8["4"], "mm")
                words = cta.upper().split(" ")
                line = ""
                y = 125
                for wd in words:
                    if len(line) + len(wd) > 16:
                        txt(d, LW // 2, y, line, 9, P8["c"], "mm")
                        y += 12
                        line = wd
                    else:
                        line = (line + " " + wd).strip()
                txt(d, LW // 2, y, line, 9, P8["c"], "mm")
        out = np.array(im.resize((W, H), Image.NEAREST), dtype="uint16")
        out[SC - 1::SC] = out[SC - 1::SC] * 9 // 10
        return Image.fromarray(out.astype("uint8"))

    return frame, dur, ev, "chip"


# ------------------------------------------------------------------ plantilla: papercut
def papercut(spec):
    dur = float(spec.get("dur", 22))
    caps = spec.get("captions", [])
    title = spec.get("title", "Todo crece con paciencia")
    ev = [(dur * 0.1 + i * 2.4, "tick") for i in range(len(caps))] + [(dur * 0.85, "chime")]

    def hills(c, base, amp, freq, phase, col, shadow=True, off=0):
        pts = [(x, base + amp * math.sin(x / freq + phase + off)) for x in range(-20, W + 40, 24)]
        poly = pts + [(W + 40, H), (-20, H)]
        if shadow:
            c.poly([(x, y + 16) for x, y in poly], (0, 0, 0, 70))
        c.poly(poly, col)

    def tree(c, x, y, h, col):
        c.rr(x - h * .06, y - h * .35, x + h * .06, y, 0, (120, 78, 52, 255))
        for k in range(3):
            w = h * (0.34 - k * .06)
            yy = y - h * (0.3 + k * .24)
            c.poly([(x - w + 10, yy + 12), (x + w + 10, yy + 12), (x + 10, yy - h * .34 + 12)], (0, 0, 0, 60))
            c.poly([(x - w, yy), (x + w, yy), (x, yy - h * .34)], col)

    def frame(t):
        c = Cv((250, 214, 165), (240, 160, 120))
        sw = math.sin(t * 0.6)
        c.circle(540 + sw * 20, 520 + 200 * (1 - ease_out(t / 3)), 190, (255, 240, 200, 255))
        c.circle(540 + sw * 20, 520 + 200 * (1 - ease_out(t / 3)), 150, (255, 224, 160, 255))
        for k in range(3):
            xx = ((t * (14 + 6 * k) + k * 420) % (W + 500)) - 250
            for dx, dy, r in ((-60, 0, 50), (0, -20, 70), (70, 0, 50)):
                c.circle(xx + dx, 360 + k * 110 + dy, r, (255, 250, 240, 235))
        hills(c, 1050, 40, 90, 0.5, (96, 150, 130, 255), off=sw * 0.3)
        hills(c, 1200, 55, 120, 2.0, (62, 120, 110, 255), off=sw * 0.2)
        for j, (tx, th) in enumerate(((180, 300), (880, 360), (520, 250))):
            g = ease_out((t - 1.2 - j * 0.9) / 1.2)
            if g > 0:
                tree(c, tx + sw * 10, 1180 + 20 * j, th * g, (44, 100, 90, 255))
        hills(c, 1400, 70, 140, 4.0, (38, 84, 84, 255), off=sw * 0.1)
        hills(c, 1620, 60, 100, 1.0, (24, 58, 64, 255))
        a = ease_out(t / 1.0)
        c.fit(540 + 6, 240 + 8, title, 76, 920, fill=(90, 50, 40, int(70 * a)))
        c.fit(540, 240, title, 76, 920, fill=(255, 255, 255, int(255 * a)))
        for i, cp in enumerate(caps):
            s0 = dur * 0.1 + i * 2.4
            u = ease_out((t - s0) / 0.6) * (1 - ease_in((t - s0 - 2.0) / 0.4))
            if u > 0:
                w = min(900, c.width(cp, 48) + 80)
                y = 1470 - 30 * (1 - u)
                c.rr(540 - w / 2 + 8, y - 52 + 10, 540 + w / 2 + 8, y + 52 + 10, 18, (0, 0, 0, int(60 * u)))
                c.rr(540 - w / 2, y - 52, 540 + w / 2, y + 52, 18, (255, 248, 235, int(255 * u)))
                c.fit(540, y, cp, 48, 820, fill=(60, 50, 50, int(255 * u)))
        e = ease_out((t - dur * 0.84) / 0.6)
        if e > 0:
            c.fit(540, 780, spec.get("cta", ""), 56, 900, fill=(255, 255, 255, int(255 * e)), stroke=3, stroke_fill=(60, 80, 80, int(255 * e)))
        return c.out()

    return frame, dur, ev, "soft"



# ------------------------------------------------------------------ fondos disenados (escenas sin clips)
BG_PAL = {
    "kura": [[(47, 74, 124), (224, 96, 68), (240, 228, 210), (14, 22, 46)], [(224, 96, 68), (47, 74, 124), (120, 150, 200), (12, 20, 42)]],
    "sunset": [[(255, 94, 98), (255, 153, 102), (118, 75, 162), (30, 10, 60)], [(255, 126, 95), (254, 180, 123), (190, 60, 140), (50, 12, 70)]],
    "aurora": [[(0, 201, 167), (0, 132, 200), (103, 58, 183), (6, 14, 40)], [(67, 206, 162), (24, 90, 157), (150, 80, 220), (8, 20, 50)]],
    "pixel": [[(255, 106, 0), (238, 9, 121), (90, 30, 140), (20, 12, 50)], [(0, 201, 120), (30, 120, 220), (120, 60, 200), (12, 14, 40)]],
    "neon": [[(247, 37, 133), (114, 9, 183), (0, 180, 216), (6, 0, 28)], [(0, 180, 216), (144, 19, 254), (247, 37, 133), (4, 0, 22)]],
    "mono": [[(90, 100, 125), (60, 70, 95), (40, 46, 66), (14, 16, 24)], [(110, 110, 135), (60, 62, 90), (36, 40, 60), (12, 14, 22)]],
}
_NOISE = {}


def _grain():
    if "g" not in _NOISE:
        _NOISE["g"] = [np.random.RandomState(i).randint(-7, 8, (H, W, 1)).astype("int16") for i in range(4)]
    return _NOISE["g"]


def _vignette():
    if "v" not in _NOISE:
        y, x = np.ogrid[:H, :W]
        d = np.sqrt(((x - W / 2) / (W * 0.75)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
        _NOISE["v"] = np.clip(1.15 - 0.55 * d ** 2, 0.55, 1.0)[:, :, None].astype("float32")
    return _NOISE["v"]


def _halftone(shift=0):
    """Puntos tipo comic (grandes abajo, chicos arriba), nitidos, que se deslizan lento en diagonal."""
    key = ("ht", shift % 54)
    if key not in _NOISE:
        im = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        step = 54
        for j in range(-1, H // step + 3):
            for i in range(-1, W // step + 3):
                x = i * step + (step // 2 if j % 2 else 0) + shift % step
                y = j * step
                u = max(0.0, min(1.0, y / H))
                r = 3 + 13 * u * u
                d.ellipse([x * 2 - r * 2, y * 2 - r * 2, x * 2 + r * 2, y * 2 + r * 2], fill=(255, 255, 255, 46))
        _NOISE[key] = im.resize((W, H), Image.LANCZOS)
        if len(_NOISE) > 80:
            _NOISE.pop(next(iter(_NOISE)))
    return _NOISE[key]


def bg_frame_fn(theme, idx=0, overlay=True):
    from PIL import ImageFilter
    pal = BG_PAL.get(theme, BG_PAL["sunset"])[idx % 2]
    base = pal[3]
    cw, chh = 270, 480
    ph = [(0.0, 1.0), (2.1, 0.6), (4.2, 1.4), (1.3, 0.8), (5.0, 1.1)]

    def fn(t):
        im = Image.new("RGB", (cw, chh), base)
        d = ImageDraw.Draw(im, "RGBA")
        for k in range(5):
            col = pal[k % 3]
            a, sp = ph[k]
            cx = cw * (0.5 + 0.42 * math.sin(t * 0.35 * sp + a + idx))
            cy = chh * (0.5 + 0.40 * math.cos(t * 0.28 * sp + a * 1.7 + idx))
            r = 120 + 30 * math.sin(t * 0.5 + k)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (200,))
        im = im.filter(ImageFilter.GaussianBlur(22))
        if theme == "pixel":
            im = im.resize((68, 120), Image.BILINEAR).resize((W, H), Image.NEAREST)
        else:
            im = im.resize((W, H), Image.BICUBIC)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        o = ImageDraw.Draw(ov)
        ot = theme if overlay else ""
        if ot == "sunset":  # sol retro con franjas
            o.ellipse([240, 380, 840, 980], fill=(255, 230, 170, 70))
            for j in range(9):
                yy = 620 + j * 44
                o.rectangle([200, yy, 880, yy + 6 + j * 3], fill=(0, 0, 0, 0))
            for j in range(9):
                o.rectangle([200, 640 + j * 40, 880, 640 + j * 40 + 4 + j * 2], fill=(40, 10, 60, 120))
        elif ot == "neon":  # suelo cuadriculado en perspectiva
            hz = 1240
            for k in range(-9, 10):
                o.line([(540 + k * 40, hz), (540 + k * 260, H)], fill=(255, 60, 200, 120), width=3)
            for j in range(10):
                p = ((j + (t * 0.8) % 1) / 10) ** 2
                yy = hz + p * (H - hz)
                o.line([(0, yy), (W, yy)], fill=(0, 220, 255, int(60 + 120 * p)), width=3)
            o.rectangle([0, hz - 3, W, hz + 2], fill=(255, 255, 255, 90))
        elif ot in ("aurora", "mono"):  # estrellas / polvo
            rs = np.random.RandomState(3)
            for k in range(34):
                x, y, s = rs.randint(20, W - 20), rs.randint(40, H - 40), rs.randint(2, 5)
                tw = 0.5 + 0.5 * math.sin(t * 2 + k)
                o.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255, int(40 + 150 * tw * (1 if theme == "aurora" else .5))))
        elif ot == "pixel":
            rs = np.random.RandomState(5)
            for k in range(30):
                x, y = rs.randint(0, 67) * 16, rs.randint(0, 119) * 16
                if int(t * 2 + k) % 3:
                    o.rectangle([x, y, x + 15, y + 15], fill=(255, 255, 255, 60))
        if theme != "pixel":  # trama de puntos NITIDA: el fondo ya no es una mancha borrosa
            ov.alpha_composite(_halftone(int(t * 18)))
        arr = np.array(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"), dtype="int16")
        arr = arr + _grain()[int(t * 12) % 4]
        arr = (arr * _vignette()).clip(0, 255).astype("uint8")
        return Image.fromarray(arr)

    return fn


def bg_clip(theme, dur, idx, out):
    fn = bg_frame_fn(theme, idx)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for i in range(int(dur * FPS) + 1):
        p.stdin.write(fn(i / FPS).tobytes())
    p.stdin.close()
    err = p.stderr.read().decode(errors="ignore")
    if p.wait() != 0:
        raise RuntimeError("ffmpeg fallo (fondo):\n" + err[-1200:])
    return dur


# ------------------------------------------------------------------ plantilla: cross-section (corte transversal)
def _shade(c, k):
    return tuple(int(clamp(v * k, 0, 255)) for v in c[:3])


def cross_section(spec):
    """Un objeto 3D (bloque isometrico) se corta con una cuchilla y revela sus capas, cada una con su etiqueta."""
    layers = spec["layers"]
    n = len(layers)
    dur = float(spec.get("dur", 22))
    shares = [float(l.get("share", 1)) for l in layers]
    tot = sum(shares)
    bx0, bx1, by0, by1 = 70, 500, 560, 1440
    dx, dy = 100, -75  # profundidad 3D
    ys, acc = [], by0
    for s in shares:
        ys.append((acc, acc + (by1 - by0) * s / tot))
        acc += (by1 - by0) * s / tot
    def _col(v):
        if isinstance(v, str):
            v = v.lstrip("#")
            return tuple(int(v[j:j + 2], 16) for j in (0, 2, 4))
        return tuple(v)
    cols = [_col(l.get("color", PALETTE[i % len(PALETTE)])) for i, l in enumerate(layers)]
    shell = tuple(spec.get("shell", (120, 132, 160)))
    t0, t1 = 0.13 * dur, 0.30 * dur
    ts0, per = 0.34 * dur, (0.86 * dur - 0.34 * dur) / n
    ev = [(t0, "hit")] + [(ts0 + i * per, "tick") for i in range(n)] + [(0.88 * dur, "chime")]
    rs = np.random.RandomState(11)
    dots = [[(rs.uniform(bx0 + 10, bx1 - 10), rs.uniform(y0 + 8, y1 - 8), rs.uniform(3, 9)) for _ in range(34)] for y0, y1 in ys]

    def frame(t):
        c = Cv((8, 16, 34), (14, 30, 60))
        for gx in range(0, 1081, 60):  # plano tecnico
            c.line((gx, 0), (gx, 1920), 1, (120, 170, 255, 14))
        for gy in range(0, 1921, 60):
            c.line((0, gy), (1080, gy), 1, (120, 170, 255, 14))
        c.fit(540, 230, spec.get("title", "Por dentro de..."), 62, 940, fill=(255, 255, 255, 255))
        c.fit(540, 330, spec.get("subtitle", "Corte transversal"), 36, 900, fill=(120, 190, 255, 255))
        pop = ease_out((t - 0.2) / 0.7)
        if pop <= 0:
            return c.out()
        oy = (1 - pop) * 200
        pr = clamp((t - t0) / (t1 - t0))
        ycut = lerp(by0, by1, ease_io(pr)) if t >= t0 else by0 - 1
        # cara superior y lateral (carcasa)
        c.poly([(bx0, by0 + oy), (bx1, by0 + oy), (bx1 + dx, by0 + dy + oy), (bx0 + dx, by0 + dy + oy)], _shade(shell, 1.25) + (255,))
        c.poly([(bx1, by0 + oy), (bx1 + dx, by0 + dy + oy), (bx1 + dx, by1 + dy + oy), (bx1, by1 + oy)], _shade(shell, 0.62) + (255,))
        c.rr(bx0, by0 + oy, bx1, by1 + oy, 6, shell + (255,))
        act = -1
        for i in range(n):
            if t >= ts0 + i * per:
                act = i
        for i, (y0, y1) in enumerate(ys):
            yb = min(y1, ycut)
            if yb > y0 + 0.5:
                col = cols[i]
                lit = 1.0 + (0.22 if i == act and t < 0.9 * dur else 0)
                c.rr(bx0, y0 + oy, bx1, yb + oy, 0, _shade(col, lit) + (255,))
                c.poly([(bx1, y0 + oy), (bx1 + dx, y0 + dy + oy), (bx1 + dx, yb + dy + oy), (bx1, yb + oy)], _shade(col, 0.6 * lit) + (255,))
                for (px, py, pr_) in dots[i]:
                    if py < yb - 4:
                        c.circle(px, py + oy, pr_, (255, 255, 255, 34))
                c.line((bx0, y0 + oy), (bx1, y0 + oy), 3, (255, 255, 255, 70))
        if 0 < pr < 1:  # cuchilla de luz
            c.rr(bx0 - 70, ycut - 5 + oy, bx1 + dx + 70, ycut + 5 + oy, 5, (255, 255, 255, 255))
            c.rr(bx0 - 70, ycut - 22 + oy, bx1 + dx + 70, ycut + 22 + oy, 20, (120, 200, 255, 60))
            for k in range(6):
                sx = bx0 - 40 + ((t * 700 + k * 190) % (bx1 - bx0 + 80))
                c.circle(sx, ycut + oy + math.sin(t * 20 + k) * 14, 5, (255, 240, 180, 200))
        for i, (y0, y1) in enumerate(ys):  # etiquetas con linea guia
            ts = ts0 + i * per
            q = ease_out((t - ts) / 0.45)
            if q <= 0 or ycut < y1 - 2:
                continue
            a = int(q * 255)
            cy = (y0 + y1) / 2 + oy
            xs = bx1 + dx + 6
            c.line((xs, cy + dy / 2), (lerp(xs, 660, q), cy), 3, rgba(cols[i], a))
            c.circle(xs, cy + dy / 2, 9, rgba(cols[i], a))
            slide = (1 - q) * 160
            c.rr(660 + slide, cy - 62, 1040 + slide, cy + 62, 26, (255, 255, 255, int(34 * q)))
            c.rr(660 + slide, cy - 62, 674 + slide, cy + 62, 6, rgba(cols[i], a))
            c.fit(694 + slide, cy - (16 if layers[i].get("note") else 0), layers[i]["name"], 38, 330, fill=rgba((255, 255, 255), a), anchor="lm")
            if layers[i].get("note"):
                c.fit(694 + slide, cy + 24, layers[i]["note"], 26, 330, fill=rgba((170, 190, 225), a), anchor="lm")
        e = ease_out((t - 0.88 * dur) / 0.6)
        if e > 0:
            c.fit(540, 1650, spec.get("cta", "Guardalo para recordarlo"), 46, 940, fill=rgba((255, 214, 71), e * 255))
        return c.out()

    return frame, dur, ev, "soft"


# ------------------------------------------------------------------ plantilla: zack-d-films (personaje 3D estilizado)
CHAR_COL = {"rojo": (232, 76, 76), "azul": (70, 140, 240), "verde": (70, 200, 120), "amarillo": (250, 200, 60),
            "morado": (160, 110, 240), "naranja": (250, 140, 60), "rosa": (245, 120, 180)}
ZBG = [((20, 24, 60), (70, 40, 110), (255, 150, 90)), ((10, 30, 50), (20, 90, 120), (120, 220, 200)),
       ((40, 16, 40), (120, 40, 80), (255, 110, 120)), ((12, 14, 30), (40, 40, 100), (110, 140, 255))]


def _shaded_ellipse(d, cx, cy, rx, ry, col, s, steps=12):
    """Elipse con degradado radial (luz arriba-izquierda): da volumen tipo 3D."""
    dark, light = _shade(col, 0.55), _shade(col, 1.28)
    for k in range(steps):
        u = k / (steps - 1)
        r = 1 - 0.62 * u
        ox, oy = -0.30 * rx * u, -0.34 * ry * u
        cc = tuple(int(lerp(dark[j], light[j], u ** 0.8)) for j in range(3))
        d.ellipse([(cx + ox - rx * r) * s, (cy + oy - ry * r) * s, (cx + ox + rx * r) * s, (cy + oy + ry * r) * s], fill=cc + (255,))


def _limb(d, p0, p1, w, col, s):
    d.line([p0[0] * s, p0[1] * s, p1[0] * s, p1[1] * s], fill=_shade(col, 0.72) + (255,), width=int(w * s))
    d.line([p0[0] * s, p0[1] * s, p1[0] * s, p1[1] * s], fill=col + (255,), width=int(w * 0.72 * s))
    for p in (p0, p1):
        r = w / 2
        d.ellipse([(p[0] - r) * s, (p[1] - r) * s, (p[0] + r) * s, (p[1] + r) * s], fill=_shade(col, 0.72) + (255,))
        r = w * 0.36
        d.ellipse([(p[0] - r) * s, (p[1] - r) * s, (p[0] + r) * s, (p[1] + r) * s], fill=col + (255,))


def _pose(action, t):
    """Pose del personaje (t = segundos dentro de la escena)."""
    p = dict(dx=0, dy=0, sx=1, sy=1, rot=0, legL=0, legR=0, armL=0, armR=0, look=(0.0, 0.0), eye=1.0, mouth="smile", shake=0, sc=1.0, fx=None)
    w = t * 9
    if action in ("walk", "run"):
        k = 1.0 if action == "walk" else 1.8
        p.update(dy=abs(math.sin(w * k)) * 16 * k, legL=math.sin(w * k) * 34 * k, legR=-math.sin(w * k) * 34 * k,
                 armL=-math.sin(w * k) * 30 * k, armR=-math.sin(w * k) * 30 * k, rot=(7 * k) if action == "run" else 0,
                 dx=lerp(-230, 200, clamp(t / 2.6)) if action == "run" else lerp(-120, 80, clamp(t / 2.6)), look=(1, 0))
        p["mouth"] = "open" if action == "run" else "smile"
    elif action == "jump":
        T = 1.05
        ph = (t % T) / T
        h = 4 * ph * (1 - ph)
        sq = 1 + 0.22 * max(0, 1 - ph * 9) + 0.2 * max(0, 1 - (1 - ph) * 9)
        p.update(dy=h * 330, sy=sq * (1 + 0.1 * h), sx=1 / sq, armL=-70 * h, armR=70 * h, legL=14 * h, legR=-14 * h, mouth="open", look=(0, -0.6))
    elif action == "surprised":
        u = clamp(t / 0.35)
        p.update(sc=1 + 0.3 * math.sin(u * math.pi) * (1 - clamp((t - 0.35) / 0.6)) + 0.04, eye=1.5, mouth="o", fx="!",
                 shake=(10 * max(0, 1 - t / 0.8)), armL=-40, armR=40, dy=40 * math.sin(u * math.pi) * (1 - u))
    elif action == "dance":
        p.update(rot=math.sin(w * 0.9) * 9, dy=abs(math.sin(w * 0.9)) * 24, armL=-80 * math.sin(w * 0.9), armR=80 * math.sin(w * 0.9 + 1.6),
                 legL=22 * math.sin(w * 0.9), legR=-22 * math.sin(w * 0.9), mouth="open", sx=1 + 0.04 * math.sin(w * 1.8), sy=1 - 0.04 * math.sin(w * 1.8))
    elif action == "fall":  # tropiezo: se inclina hacia atras, rebota y se endereza (sin salirse de cuadro)
        u = clamp(t / 0.55)
        back = clamp((t - 0.55) / 1.0)
        rot = -24 * ease_in(u) * (1 - ease_out(back)) + 5 * math.sin(back * math.pi * 3) * (1 - back)
        p.update(rot=rot, dy=abs(math.sin(back * math.pi * 2)) * 36 * (1 - back), mouth="o", eye=1.4, armL=-70 * (1 - back * 0.7), armR=70 * (1 - back * 0.7),
                 fx="x" if 0.5 < t < 1.6 else None, legL=18 * math.sin(t * 14) * (1 - u * 0.5), legR=-18 * math.sin(t * 14) * (1 - u * 0.5), shake=6 * max(0, 1 - t / 1.2))
    elif action == "sad":
        p.update(sy=0.94, rot=3 * math.sin(t * 1.5), mouth="sad", look=(0, 0.7), armL=14, armR=-14, fx="tear")
    else:  # idle / think
        p.update(dy=4 * math.sin(t * 3), armL=6 * math.sin(t * 2), armR=-6 * math.sin(t * 2), look=(math.sin(t), 0))
    return p


SKIN = {"clara": (244, 205, 176), "media": (226, 170, 128), "morena": (176, 120, 84), "oscura": (120, 78, 54)}
HAIR = {"negro": (36, 30, 34), "castano": (92, 58, 38), "rubio": (214, 170, 88), "rojo": (176, 70, 40), "gris": (170, 170, 176)}


def _seg(d, p0, p1, w, col, s):
    """Segmento redondeado con borde oscuro (brazo/pierna)."""
    for ww, cc in ((w, _shade(col, 0.66)), (w * 0.8, col)):
        d.line([p0[0] * s, p0[1] * s, p1[0] * s, p1[1] * s], fill=cc + (255,), width=int(ww * s))
        for q in (p0, p1):
            r = ww / 2
            d.ellipse([(q[0] - r) * s, (q[1] - r) * s, (q[0] + r) * s, (q[1] + r) * s], fill=cc + (255,))


def _char_layer(p, col, st=None):
    """Persona estilizada (cabeza grande, pelo, cara, torso, brazos con manos, piernas, zapatos) en capa RGBA
    supermuestreada. col = color de la camisa. st: piel, pelo, pantalon, bata (True = bata de doctor)."""
    st = st or {}
    skin = SKIN.get(st.get("piel", "media"), st.get("piel") if isinstance(st.get("piel"), tuple) else SKIN["media"])
    hair = HAIR.get(st.get("pelo", "castano"), st.get("pelo") if isinstance(st.get("pelo"), tuple) else HAIR["castano"])
    pants = tuple(st.get("pantalon", (44, 52, 84)))
    coat = bool(st.get("bata", False))
    top = (246, 246, 250) if coat else col
    s = SS
    Wl, Hl = 560, 640
    im = Image.new("RGBA", (Wl * s, Hl * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    gx, gy = Wl / 2, Hl - 16
    hipy, shy = gy - 215, gy - 352
    # piernas + zapatos
    for sx_, lg in ((-1, p["legL"]), (1, p["legR"])):
        foot = (gx + sx_ * 36 + lg * 0.6, gy - 26 - max(0, lg) * 0.6)
        _seg(d, (gx + sx_ * 30, hipy), foot, 44, pants, s)
        _shaded_ellipse(d, foot[0] + sx_ * 6, foot[1] + 14, 40, 22, (250, 250, 252), s, 6)
        d.arc([(foot[0] + sx_ * 6 - 40) * s, (foot[1] + 20) * s, (foot[0] + sx_ * 6 + 40) * s, (foot[1] + 34) * s], 0, 180, fill=(110, 110, 130, 255), width=4 * s)
    # brazos (detras del torso si bajan, delante al levantar): hombro -> codo -> mano
    def arm(sx_, lift):
        ang = math.radians(12 + lift * 1.7)
        sh = (gx + sx_ * 74, shy + 14)
        el = (sh[0] + sx_ * math.sin(ang) * 82, sh[1] + math.cos(ang) * 82)
        ang2 = ang + math.radians(8 + max(0, lift) * 0.25)
        wr = (el[0] + sx_ * math.sin(ang2) * 76, el[1] + math.cos(ang2) * 76)
        _seg(d, sh, el, 36, top, s)
        _seg(d, el, wr, 28, skin, s)
        _shaded_ellipse(d, wr[0], wr[1], 19, 21, skin, s, 6)
    arm(-1, -p["armL"])
    arm(1, p["armR"])
    # torso y cuello
    mask = Image.new("L", im.size, 0)
    md = ImageDraw.Draw(mask)
    md.polygon([((gx - 78) * s, (shy + 8) * s), ((gx + 78) * s, (shy + 8) * s), ((gx + 62) * s, (hipy + 10) * s), ((gx - 62) * s, (hipy + 10) * s)], fill=255)
    for sx_ in (-1, 1):
        md.ellipse([(gx + sx_ * 78 - 26) * s, (shy - 18) * s, (gx + sx_ * 78 + 26) * s, (shy + 34) * s], fill=255)
    md.rounded_rectangle([(gx - 62) * s, (hipy - 30) * s, (gx + 62) * s, (hipy + 14) * s], 14 * s, fill=255)
    grad = Image.new("RGBA", im.size)
    gd = ImageDraw.Draw(grad)
    x0, x1 = int((gx - 104) * s), int((gx + 104) * s)
    for xx in range(x0, x1, max(1, s)):
        u = (xx - x0) / (x1 - x0)
        cc = tuple(int(lerp(_shade(top, 1.12)[j], _shade(top, 0.66)[j], u ** 1.3)) for j in range(3))
        gd.rectangle([xx, 0, xx + s, Hl * s], fill=cc + (255,))
    im.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(im)
    if coat:  # bata: solapas y camisa de color debajo
        d.polygon([((gx - 22) * s, (shy - 4) * s), ((gx + 22) * s, (shy - 4) * s), ((gx + 10) * s, (hipy - 40) * s), ((gx - 10) * s, (hipy - 40) * s)], fill=col + (255,))
        d.line([gx * s, (shy + 30) * s, gx * s, (hipy + 20) * s], fill=(200, 200, 210, 255), width=3 * s)
        d.rounded_rectangle([(gx + 34) * s, (shy + 70) * s, (gx + 70) * s, (shy + 104) * s], 6 * s, outline=(200, 200, 210, 255), width=3 * s)
    d.rounded_rectangle([(gx - 74) * s, (hipy - 14) * s, (gx + 74) * s, (hipy + 22) * s], 12 * s, fill=_shade(pants, 0.9) + (255,))
    d.rectangle([(gx - 18) * s, (shy - 26) * s, (gx + 18) * s, (shy + 8) * s], fill=_shade(skin, 0.85) + (255,))
    # cabeza
    hx, hy = gx, gy - 452
    for sx_ in (-1, 1):  # orejas
        _shaded_ellipse(d, hx + sx_ * 62, hy + 6, 14, 20, skin, s, 5)
    _shaded_ellipse(d, hx, hy - 12, 70, 68, hair, s, 10)  # pelo (atras)
    _shaded_ellipse(d, hx, hy + 8, 60, 68, skin, s, 14)  # cara
    d.pieslice([(hx - 66) * s, (hy - 84) * s, (hx + 66) * s, (hy + 30) * s], 190, 350, fill=_shade(hair, 1.05) + (255,))  # flequillo
    d.pieslice([(hx - 66) * s, (hy - 84) * s, (hx + 66) * s, (hy + 6) * s], 190, 350, fill=hair + (255,))
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl).ellipse([(hx - 52) * s, (hy - 70) * s, (hx - 14) * s, (hy - 52) * s], fill=(255, 255, 255, 70))
    im.alpha_composite(hl.filter(ImageFilter.GaussianBlur(5 * s)))
    d = ImageDraw.Draw(im)
    ex, ey = 26, hy + 2
    for sx_ in (-1, 1):  # ojos
        er = 15 * p["eye"]
        d.ellipse([(hx + sx_ * ex - er) * s, (ey - er * 1.2) * s, (hx + sx_ * ex + er) * s, (ey + er * 1.2) * s], fill=(255, 255, 255, 255), outline=(40, 30, 40, 255), width=2 * s)
        px, py = hx + sx_ * ex + p["look"][0] * 5, ey + p["look"][1] * 5
        pr_ = 8.5 * (1.1 if p["eye"] > 1 else 1)
        d.ellipse([(px - pr_) * s, (py - pr_) * s, (px + pr_) * s, (py + pr_) * s], fill=(52, 34, 24, 255))
        d.ellipse([(px - 2) * s, (py - 6) * s, (px + 3) * s, (py - 1) * s], fill=(255, 255, 255, 255))
        yy = ey - 25 * p["eye"] + (5 if p["mouth"] == "sad" else 0)
        sl = 5 if p["mouth"] == "sad" else -2
        d.line([(hx + sx_ * ex - 15) * s, (yy + sx_ * sl) * s, (hx + sx_ * ex + 15) * s, (yy - sx_ * sl) * s], fill=_shade(hair, 0.8) + (255,), width=5 * s)
        d.ellipse([(hx + sx_ * 40 - 11) * s, (ey + 22) * s, (hx + sx_ * 40 + 11) * s, (ey + 36) * s], fill=tuple(int(lerp(skin[j], (238, 130, 130)[j], 0.35)) for j in range(3)) + (255,))  # rubor
    d.arc([(hx - 9) * s, (ey + 8) * s, (hx + 9) * s, (ey + 30) * s], 20, 160, fill=_shade(skin, 0.7) + (255,), width=3 * s)  # nariz
    my = ey + 38
    if p["mouth"] == "smile":
        d.arc([(hx - 22) * s, (my - 14) * s, (hx + 22) * s, (my + 14) * s], 15, 165, fill=(120, 40, 50, 255), width=4 * s)
    elif p["mouth"] == "open":
        d.ellipse([(hx - 18) * s, (my - 8) * s, (hx + 18) * s, (my + 20) * s], fill=(90, 24, 36, 255))
        d.pieslice([(hx - 18) * s, (my - 8) * s, (hx + 18) * s, (my + 6) * s], 0, 180, fill=(255, 255, 255, 255))
        d.ellipse([(hx - 10) * s, (my + 8) * s, (hx + 10) * s, (my + 19) * s], fill=(224, 100, 110, 255))
    elif p["mouth"] == "o":
        d.ellipse([(hx - 10) * s, (my - 4) * s, (hx + 10) * s, (my + 22) * s], fill=(90, 24, 36, 255))
    else:
        d.arc([(hx - 18) * s, (my + 2) * s, (hx + 18) * s, (my + 24) * s], 195, 345, fill=(120, 40, 50, 255), width=4 * s)
    return im


def zack_d_films(spec):
    """Corto de personaje 3D estilizado (estilo 'Zack D. Films'): camara de cine, barras, subtitulos dramaticos."""
    scenes = spec["scenes"]
    n = len(scenes)
    dur = float(spec.get("dur", 24))
    per = dur / n
    col = CHAR_COL.get(str(spec.get("color", "rojo")).lower(), spec.get("color") if isinstance(spec.get("color"), (tuple, list)) else CHAR_COL["rojo"])
    col = tuple(col)
    ev = []
    for i, sc in enumerate(scenes):
        t0 = i * per
        ev.append((t0, "hit"))
        a = sc.get("action", "walk")
        if a == "surprised":
            ev.append((t0 + 0.05, "bonk"))
        if a == "jump":
            ev += [(t0 + 1.05 * k, "jump") for k in range(int(per / 1.05))]
        if a == "fall":
            ev.append((t0 + 0.7, "bonk"))
    ev.append((dur - 1.2, "fanfare"))
    rs = np.random.RandomState(5)
    bld = [(rs.randint(0, 1500), rs.randint(260, 760), rs.randint(110, 230)) for _ in range(16)]
    bld2 = [(rs.randint(0, 1500), rs.randint(160, 470), rs.randint(160, 300)) for _ in range(12)]
    horizon = 1180
    cache = {}

    def build(i):
        top, mid, glow = ZBG[i % len(ZBG)]
        sky = gradient(top, mid, 1).convert("RGBA")
        dd = ImageDraw.Draw(sky, "RGBA")
        dd.ellipse([780 - 260, 640 - 260, 780 + 260, 640 + 260], fill=(*glow, 60))
        dd.ellipse([780 - 150, 640 - 150, 780 + 150, 640 + 150], fill=(*glow, 110))
        dd.rectangle([0, horizon, W, H], fill=(*_shade(top, 0.45), 255))
        for k in range(-6, 7):
            dd.line([540 + k * 60, horizon, 540 + k * 360, H], fill=(255, 255, 255, 18), width=2)
        far = Image.new("RGBA", (1500, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(far)
        for (x, h, w) in bld2:
            fd.rectangle([x, horizon - h, x + w, horizon], fill=(*_shade(mid, 0.55), 255))
            fd.rectangle([x - 1500, horizon - h, x + w - 1500, horizon], fill=(*_shade(mid, 0.55), 255))
        near = Image.new("RGBA", (1500, H), (0, 0, 0, 0))
        nd = ImageDraw.Draw(near)
        for (x, h, w) in bld:
            for off in (0, -1500):
                xx = x + off
                nd.rectangle([xx, horizon - h, xx + w, horizon], fill=(*_shade(top, 0.62), 255))
                for wy in range(int(horizon - h + 30), int(horizon - 20), 56):
                    for wx in range(int(xx + 18), int(xx + w - 20), 44):
                        if (wx * 7 + wy * 3) % 5 < 2:
                            nd.rectangle([wx, wy, wx + 20, wy + 28], fill=(255, 225, 140, 150))
        return sky, far, near

    def frame(t):
        i = min(int(t // per), n - 1)
        tl = t - i * per
        sc = scenes[i]
        action = sc.get("action", "walk")
        if i not in cache:
            cache[i] = build(i)
        sky, far, near = cache[i]
        run = action == "run"
        scroll = (t * (420 if run else 60))
        im = sky.copy()
        for layer, sp in ((far, 0.35), (near, 0.7)):
            off = int(scroll * sp) % 1500
            for x0 in (-off, 1500 - off):
                if x0 < W:
                    im.alpha_composite(layer.crop((0, 0, min(1500, W - x0), H)) if x0 >= 0 else layer.crop((-x0, 0, 1500, H)), (max(x0, 0), 0))
        dd = ImageDraw.Draw(im, "RGBA")
        for k in range(8):
            yy = horizon + ((k + (scroll * 0.004) % 1) / 8) ** 2 * (H - horizon)
            dd.line([0, yy, W, yy], fill=(255, 255, 255, 18), width=2)
        # personaje
        p = _pose(action, tl)
        lay = _char_layer(p, col, spec.get("personaje"))
        k = 1.55 * p["sc"]
        if p["rot"]:
            lay = lay.rotate(p["rot"], Image.BICUBIC, expand=True, center=(lay.width // 2, lay.height - 20 * SS))
        lay = lay.resize((int(lay.width / SS * k * p["sx"]), int(lay.height / SS * k * p["sy"])), Image.LANCZOS)
        gxp, gyp = 540 + p["dx"] + math.sin(t * 90) * p["shake"], 1440
        sh = 1 - clamp(p["dy"] / 360) * 0.5
        dd.ellipse([gxp - 190 * sh, gyp - 20, gxp + 190 * sh, gyp + 30], fill=(0, 0, 0, int(120 * sh)))
        im.alpha_composite(lay, (max(int(gxp - lay.width / 2), 0), max(int(gyp - p["dy"] - lay.height + 14), 0)))
        dd = ImageDraw.Draw(im, "RGBA")
        fxf = font(210)
        if p["fx"] == "!":
            u = ease_out(tl / 0.25)
            dd.text((gxp + 210, gyp - 760 - (1 - u) * 60), "!", font=font(int(210 * u) + 10), fill=(255, 80, 70, 255), anchor="mm", stroke_width=10, stroke_fill=(255, 255, 255, 255))
        elif p["fx"] == "x":
            for j in range(3):
                a_ = t * 6 + j * 2.1
                dd.text((gxp + math.cos(a_) * 150, gyp - 640 + math.sin(a_) * 28), "*", font=font(90), fill=(255, 230, 90, 255), anchor="mm")
        elif p["fx"] == "tear":
            dd.ellipse([gxp - 130, gyp - 560 + (tl * 120) % 120, gxp - 106, gyp - 536 + (tl * 120) % 120], fill=(120, 190, 255, 220))
        im = im.convert("RGB")
        # camara: zoom lento + golpe al cortar
        z = 1.0 + 0.10 * (tl / per) * (1 if i % 2 == 0 else -1) + (0.10 if i % 2 else 0) + 0.09 * max(0, 1 - tl / 0.25)
        zw, zh = int(W * z), int(H * z)
        im = im.resize((zw, zh), Image.BILINEAR).crop(((zw - W) // 2, (zh - H) // 2, (zw - W) // 2 + W, (zh - H) // 2 + H))
        if tl < 0.1:  # frame de impacto
            im = Image.blend(im, Image.new("RGB", (W, H), (255, 255, 255)), 0.5 * (1 - tl / 0.1))
        arr = np.array(im, dtype="int16") + _grain()[int(t * 12) % 4]
        im = Image.fromarray((arr * _vignette()).clip(0, 255).astype("uint8"))
        d = ImageDraw.Draw(im, "RGBA")
        d.rectangle([0, 0, W, 170], fill=(0, 0, 0, 255))  # barras de cine
        d.rectangle([0, H - 190, W, H], fill=(0, 0, 0, 255))
        title = spec.get("title", "")
        if title:
            f = font(34)
            while f.getlength(title.upper()) > 900 and f.size > 18:
                f = font(f.size - 2)
            d.text((W // 2, 92), title.upper(), font=f, fill=(255, 255, 255, 235), anchor="mm")
        cap = sc.get("caption", "")
        if cap:
            q = ease_out(tl / 0.25)
            size = int(80 * (0.8 + 0.2 * q))
            f = font(size)
            lines, cur = [], ""
            for wd in cap.split():
                tt = (cur + " " + wd).strip()
                if cur and f.getlength(tt) > 900:
                    lines.append(cur)
                    cur = wd
                else:
                    cur = tt
            lines.append(cur)
            y0 = 1580 - (len(lines) - 1) * 48
            for j, ln in enumerate(lines):
                d.text((W // 2, y0 + j * 98), ln, font=f, fill=(255, 255, 255, int(255 * q)), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0, int(255 * q)))
        if t > dur - 2.2 and spec.get("cta"):
            e = ease_out((t - (dur - 2.2)) / 0.5)
            d.rectangle([0, 1690, W, 1730], fill=(0, 0, 0, 0))
            d.text((W // 2, 1670), spec["cta"], font=font(48), fill=(255, 214, 71, int(255 * e)), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, int(255 * e)))
        return im

    return frame, dur, ev, "chip" if spec.get("music") == "chip" else "soft"


KINDS = {"money-split": money_split, "chain-reaction": chain_reaction, "pixel-game": pixel_game, "papercut": papercut,
         "cross-section": cross_section, "zack-d-films": zack_d_films}


def render_animation(kind, spec, out, with_music=True):
    fn, dur, ev, style = KINDS[kind](spec)
    audio = os.path.splitext(out)[0] + "_audio.wav"
    make_audio(audio, dur, ev, style, with_music)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", audio, "-af", "loudnorm=I=-14:TP=-2:LRA=9", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(int(dur * FPS)):
            p.stdin.write(fn(i / FPS).convert("RGB").tobytes())
        p.stdin.close()
        err = p.stderr.read().decode(errors="ignore")
        if p.wait() != 0:
            raise RuntimeError("ffmpeg fallo:\n" + err[-1500:])
    except BrokenPipeError:
        raise RuntimeError("ffmpeg se cerro antes de tiempo:\n" + p.stderr.read().decode(errors="ignore")[-1500:])
    return {"out": out, "audio": audio, "duration": dur, "width": W, "height": H}


def still(kind, spec, t, out_png):
    fn = KINDS[kind](spec)[0]
    fn(t).convert("RGB").save(out_png)
    return out_png
