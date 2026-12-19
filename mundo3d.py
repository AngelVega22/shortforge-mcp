"""Mundo 3D de bloques (estilo Roblox / low-poly) hecho a mano con numpy + PIL: sin GPU, sin APIs, sin modelos.

Se usa como escena de reel: {"estilo": "mundo3d", "mundo": {...}, "props": [...stickman props encima...], "say": "..."}.

mundo = {
  "cielo": "noche|dia|atardecer|nieve|interior", "suelo": "calle|pasto|nieve|piso|ninguno", "niebla": 0.5, "lluvia": false, "nieve": false,
  "camara": {"desde": [0, 3.2, 11], "hacia": [0, 2.2, 0], "a_desde": [..], "a_hacia": [..], "orbita": 0},     # a_* = hacia donde se mueve durante la escena
  "personajes": [{"x": 0, "z": 0, "gira": 0, "camisa": [r,g,b], "patron": "liso|cuadros|rayas", "color2": [..], "pantalon": [..], "piel": [..],
                  "gorro": [r,g,b]|null, "pelo": [..]|null, "cara": "neutral|shock|happy|sad|angry", "anim": "idle|walk|wave|shock|point|jump|talk|estornuda",
                  "camina_a": [x, z], "escala": 1.0}],
  "objetos": [{"tipo": "cartel", "x": 3, "z": 0, "texto": "PROHIBIDO\\nESTORNUDAR", "sub": "ORDEN MUNICIPAL N.º 1904", "gira": -10},
              {"tipo": "casa|arbol|edificio|caja|torre|pantalla|farol", "x": 0, "z": -5, "color": [..], "size": [w,h,d], "image": "web/captura.png", "texto": ".."}]
}"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
S = 2  # supersampling
_FP = ["/usr/share/fonts/opentype/inter/Inter-Black.otf", "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
_F = {}
_TEX = {}


def _font(size):
    size = int(size)
    if size not in _F:
        for p in _FP:
            if os.path.exists(p):
                _F[size] = ImageFont.truetype(p, size)
                break
    return _F[size]


# ------------------------------------------------------------------ matematicas
def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def _norm(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


SKY = {  # (arriba, horizonte)
    "noche": ((6, 10, 34), (40, 52, 96)), "dia": ((96, 170, 240), (214, 236, 250)), "atardecer": ((92, 70, 140), (250, 170, 120)),
    "nieve": ((18, 44, 120), (196, 206, 240)), "interior": ((70, 40, 130), (110, 70, 170))}
GROUND = {"calle": ((52, 54, 64), (62, 64, 76)), "pasto": ((92, 160, 70), (82, 148, 62)), "nieve": ((236, 236, 250), (222, 224, 244)),
          "piso": ((120, 80, 150), (110, 72, 140))}
LIGHT = _norm([-0.45, 0.85, 0.55])


class Escena:
    def __init__(self, cam_pos, cam_target, fov=58, fog=(0, 0, 0), fog_d=40.0, fog_k=0.0):
        self.c = np.array(cam_pos, float)
        f = _norm(np.array(cam_target, float) - self.c)
        r = _norm(np.cross(f, [0, 1, 0]))
        u = np.cross(r, f)
        self.f, self.r, self.u = f, r, u
        self.focal = (W * S / 2) / math.tan(math.radians(fov) / 2)
        self.faces = []  # (depth, tipo, datos)
        self.fog, self.fog_d, self.fog_k = fog, fog_d, fog_k

    def proj(self, p):
        v = np.asarray(p, float) - self.c
        z = float(v @ self.f)
        if z < 0.15:
            return None
        return (W * S / 2 + self.focal * float(v @ self.r) / z, H * S / 2 - self.focal * float(v @ self.u) / z, z)

    def _shade(self, col, n, dist):
        k = 0.50 + 0.50 * max(0.0, float(np.dot(n, LIGHT)))
        c = np.array(col, float) * k
        if self.fog_k > 0:
            t = min(1.0, (dist / self.fog_d)) ** 1.4 * self.fog_k
            c = c * (1 - t) + np.array(self.fog, float) * t
        return tuple(int(max(0, min(255, v))) for v in c)

    def quad(self, pts, col, n, doble=False, sesgo=0.0):
        pr = [self.proj(p) for p in pts]
        if any(p is None for p in pr):
            return
        cen = np.mean(np.array(pts, float), axis=0)
        if not doble and float(np.dot(n, self.c - cen)) <= 0:
            return
        d = float(np.linalg.norm(cen - self.c)) - sesgo
        self.faces.append((d, "poly", ([(p[0], p[1]) for p in pr], self._shade(col, n, d))))

    def tex(self, pts, img, n):
        """pts: esquinas [sup-izq, sup-der, inf-der, inf-izq] en el mundo; img: RGBA."""
        pr = [self.proj(p) for p in pts]
        if any(p is None for p in pr):
            return
        cen = np.mean(np.array(pts, float), axis=0)
        if float(np.dot(n, self.c - cen)) <= 0:
            return
        d = float(np.linalg.norm(cen - self.c)) - 0.05
        self.faces.append((d, "tex", ([(p[0], p[1]) for p in pr], img)))

    def box(self, pivot, R, off, size, col, patron=None, col2=None, celdas=5):
        """Caja: pivot (mundo), R (rotacion 3x3), off (centro respecto al pivote), size (w,h,d)."""
        hw, hh, hd = size[0] / 2, size[1] / 2, size[2] / 2
        pivot = np.asarray(pivot, float)
        off = np.asarray(off, float)

        def P(x, y, z):
            return pivot + R @ (off + np.array([x, y, z]))
        caras = [((0, 0, 1), [(-hw, hh, hd), (hw, hh, hd), (hw, -hh, hd), (-hw, -hh, hd)]),
                 ((0, 0, -1), [(hw, hh, -hd), (-hw, hh, -hd), (-hw, -hh, -hd), (hw, -hh, -hd)]),
                 ((1, 0, 0), [(hw, hh, hd), (hw, hh, -hd), (hw, -hh, -hd), (hw, -hh, hd)]),
                 ((-1, 0, 0), [(-hw, hh, -hd), (-hw, hh, hd), (-hw, -hh, hd), (-hw, -hh, -hd)]),
                 ((0, 1, 0), [(-hw, hh, -hd), (hw, hh, -hd), (hw, hh, hd), (-hw, hh, hd)]),
                 ((0, -1, 0), [(-hw, -hh, hd), (hw, -hh, hd), (hw, -hh, -hd), (-hw, -hh, -hd)])]
        for nrm, vs in caras:
            n = R @ np.array(nrm, float)
            if patron and nrm[1] == 0:  # cuadros / rayas solo en las caras laterales
                a, b, c_, d_ = [np.array(v, float) for v in vs]
                for i in range(celdas):
                    for j in range(celdas):
                        if patron == "rayas" and i % 2:
                            col_ = col2
                        elif patron == "cuadros" and (i + j) % 2:
                            col_ = col2
                        else:
                            col_ = col
                        u0, u1, v0, v1 = i / celdas, (i + 1) / celdas, j / celdas, (j + 1) / celdas
                        def Q(u, v):
                            top = a + (b - a) * u
                            bot = d_ + (c_ - d_) * u
                            return top + (bot - top) * v
                        self.quad([P(*Q(u0, v0)), P(*Q(u1, v0)), P(*Q(u1, v1)), P(*Q(u0, v1))], col_, n)
            else:
                self.quad([P(*v) for v in vs], col, n)

    def tri(self, pts, col, n):
        pr = [self.proj(p) for p in pts]
        if any(p is None for p in pr):
            return
        cen = np.mean(np.array(pts, float), axis=0)
        d = float(np.linalg.norm(cen - self.c))
        self.faces.append((d, "poly", ([(p[0], p[1]) for p in pr], self._shade(col, n, d))))

    def pir(self, base_c, ancho, alto, col, lados=4, rot=0.0):
        """Piramide / cono bajo (tejados, arboles)."""
        bc = np.asarray(base_c, float)
        ap = bc + np.array([0, alto, 0])
        ang = [rot + i * 2 * math.pi / lados for i in range(lados)]
        pts = [bc + np.array([math.cos(a) * ancho, 0, math.sin(a) * ancho]) for a in ang]
        for i in range(lados):
            p0, p1 = pts[i], pts[(i + 1) % lados]
            n = _norm(np.cross(p1 - p0, ap - p0))
            if np.dot(n, (p0 + p1) / 2 - bc) < 0:
                n = -n
            self.tri([p0, p1, ap], col, n)

    # ------------------------------------------------------------ dibujo
    def render(self, im, draw):
        self.faces.sort(key=lambda f: -f[0])
        for d, tipo, datos in self.faces:
            if tipo == "poly":
                pts, col = datos
                draw.polygon(pts, fill=col)
            else:
                pts, tex = datos
                _pegar_textura(im, pts, tex)


def _homografia(src, dst):
    """Coeficientes PIL (salida->origen) para PERSPECTIVE: dst son esquinas de salida, src esquinas de la textura."""
    A, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    return np.linalg.solve(np.array(A, float), np.array(b, float)).tolist()


def _pegar_textura(im, pts, tex):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0, x1, y1 = int(max(min(xs), -50)), int(max(min(ys), -50)), int(min(max(xs), im.width + 50)), int(min(max(ys), im.height + 50))
    if x1 - x0 < 3 or y1 - y0 < 3 or x1 - x0 > 6000 or y1 - y0 > 8000:
        return
    dst = [(p[0] - x0, p[1] - y0) for p in pts]
    tw, th = tex.size
    src = [(0, 0), (tw, 0), (tw, th), (0, th)]
    try:
        co = _homografia(src, dst)
    except Exception:
        return
    out = tex.transform((x1 - x0, y1 - y0), Image.PERSPECTIVE, co, Image.BILINEAR)
    mask = Image.new("L", out.size, 0)
    ImageDraw.Draw(mask).polygon(dst, fill=255)
    a = out.getchannel("A")
    from PIL import ImageChops
    mask = ImageChops.multiply(mask, a)
    im.paste(out.convert("RGB"), (x0, y0), mask)


# ------------------------------------------------------------------ texturas
def _tex_cartel(texto, sub, w=760, h=420):
    t = Image.new("RGBA", (w, h), (126, 78, 40, 255))
    d = ImageDraw.Draw(t)
    d.rectangle([0, 0, w - 1, h - 1], outline=(200, 140, 80, 255), width=14)
    for i in range(1, 5):
        d.line([(0, i * h // 5), (w, i * h // 5)], fill=(110, 66, 32, 255), width=3)
    lines = texto.split("\n")
    size = 120
    while size > 30 and max(_font(size).getbbox(l)[2] for l in lines) > w - 80:
        size -= 4
    f = _font(size)
    y = (h - len(lines) * size * 1.1) / 2 - (14 if sub else 0)
    for l in lines:
        d.text((w / 2, y + size * 0.55), l, font=f, fill=(255, 255, 255, 255), anchor="mm")
        y += size * 1.1
    if sub:
        d.text((w / 2, h - 46), sub, font=_font(30), fill=(255, 235, 200, 255), anchor="mm")
    return t


def _tex_ventanas(w=512, h=1024, col=(255, 214, 120), filas=14, cols=6, base=(60, 40, 52), prob=0.55, seed=3):
    t = Image.new("RGBA", (w, h), base + (255,))
    d = ImageDraw.Draw(t)
    rnd = np.random.RandomState(seed)
    for i in range(filas):
        for j in range(cols):
            x0 = int(j * w / cols + w / cols * 0.18)
            y0 = int(i * h / filas + h / filas * 0.2)
            on = rnd.rand() < prob
            d.rectangle([x0, y0, x0 + int(w / cols * 0.64), y0 + int(h / filas * 0.58)], fill=(col if on else (30, 30, 46)) + (255,))
    return t


def _tex_semaforo(w=400, h=700):
    t = Image.new("RGBA", (w, h), (30, 20, 30, 255))
    d = ImageDraw.Draw(t)
    for i, c in enumerate(((70, 210, 140), (250, 205, 40), (255, 90, 90))):
        cy = int(h * (0.2 + 0.3 * i))
        d.ellipse([w // 2 - 120, cy - 120, w // 2 + 120, cy + 120], outline=c + (255,), width=34)
    return t


def _tex_img(path, w=700, h=1000):
    key = ("img", path, w, h)
    if key not in _TEX:
        im = Image.open(path).convert("RGB")
        k = w / im.width
        im = im.resize((w, int(im.height * k)), Image.LANCZOS).crop((0, 0, w, min(h, int(im.height * k))))
        _TEX[key] = im.convert("RGBA")
    return _TEX[key]


def _tex_texto(texto, w=600, h=300, fg=(255, 255, 255), bg=(40, 90, 200)):
    t = Image.new("RGBA", (w, h), bg + (255,))
    d = ImageDraw.Draw(t)
    lines = texto.split("\n")
    size = 110
    while size > 24 and max(_font(size).getbbox(l)[2] for l in lines) > w - 50:
        size -= 4
    y = (h - len(lines) * size * 1.1) / 2
    for l in lines:
        d.text((w / 2, y + size * 0.55), l, font=_font(size), fill=fg + (255,), anchor="mm")
        y += size * 1.1
    return t


# ------------------------------------------------------------------ personaje
def _persona(sc, p, t, dur):
    e = float(p.get("escala", 1.0))
    x, z = float(p.get("x", 0)), float(p.get("z", 0))
    yaw = math.radians(float(p.get("gira", 0)))
    anim = p.get("anim", "idle")
    ca = p.get("camina_a")
    if ca:  # camina de (x,z) a camina_a durante la escena
        u = min(1.0, t / max(dur * 0.9, 0.5))
        u = u * u * (3 - 2 * u)
        nx, nz = x + (ca[0] - x) * u, z + (ca[1] - z) * u
        if abs(ca[0] - x) + abs(ca[1] - z) > 1e-3:
            yaw = math.atan2(ca[0] - x, ca[1] - z)
        x, z = nx, nz
        anim = "walk"
    ph = t * 7.0
    camisa = tuple(p.get("camisa", (60, 120, 220)))
    c2 = tuple(p.get("color2", (30, 40, 90)))
    patron = p.get("patron", "liso")
    pant = tuple(p.get("pantalon", (36, 48, 90)))
    piel = tuple(p.get("piel", (232, 176, 120)))
    gorro = p.get("gorro")
    pelo = p.get("pelo")
    bob = 0.03 * math.sin(t * 2.2)
    la = ra = 0.0  # angulos de brazos (rad, positivo = adelante)
    ll = rl = 0.0
    head_p = 0.0
    dy = 0.0
    cara = p.get("cara", "neutral")
    boca_abierta = 0.0
    if anim == "walk":
        la, ra, ll, rl = 0.6 * math.sin(ph), -0.6 * math.sin(ph), -0.55 * math.sin(ph), 0.55 * math.sin(ph)
        dy = 0.06 * abs(math.sin(ph))
    elif anim == "wave":
        ra = math.radians(165) + 0.35 * math.sin(t * 9)
    elif anim == "shock":
        la = ra = math.radians(150) + 0.1 * math.sin(t * 14)
        dy = 0.08 * abs(math.sin(t * 6))
        cara = "shock"
    elif anim == "point":
        ra = math.radians(90)
    elif anim == "jump":
        dy = 0.9 * abs(math.sin(t * 4.0))
        la = ra = math.radians(130) * (dy > 0.2)
    elif anim == "estornuda":
        k = (t * 1.4) % 1.0
        head_p = -0.5 * (1 - abs(2 * k - 1)) if k < 0.5 else 0.7 * math.exp(-8 * (k - 0.5))
        la = ra = 0.25
    if anim == "talk" or p.get("habla"):
        boca_abierta = 0.5 + 0.5 * math.sin(t * 13)
        la = 0.05 * math.sin(t * 3)
    R0 = _ry(yaw)
    base = np.array([x, dy + bob, z], float)
    s = e

    def loc(v):
        return base + R0 @ (np.asarray(v, float) * s)

    def caja(pivot, Rl, off, size, col, **kw):
        sc.box(loc(pivot), R0 @ Rl, np.asarray(off, float) * s, np.asarray(size, float) * s, col, **kw)
    # piernas
    caja([-0.30, 1.0, 0], _rx(ll), [0, -0.5, 0], [0.55, 1.0, 0.55], pant)
    caja([0.30, 1.0, 0], _rx(rl), [0, -0.5, 0], [0.55, 1.0, 0.55], pant)
    # zapatos
    caja([-0.30, 1.0, 0], _rx(ll), [0, -0.95, 0.07], [0.58, 0.16, 0.7], (24, 24, 30))
    caja([0.30, 1.0, 0], _rx(rl), [0, -0.95, 0.07], [0.58, 0.16, 0.7], (24, 24, 30))
    # torso
    caja([0, 1.0, 0], np.eye(3), [0, 0.55, 0], [1.25, 1.1, 0.65], camisa, patron=None if patron == "liso" else patron, col2=c2)
    # brazos
    caja([-0.85, 2.0, 0], _rx(la), [0, -0.5, 0], [0.45, 1.05, 0.45], camisa, patron=None if patron == "liso" else patron, col2=c2, celdas=4)
    caja([0.85, 2.0, 0], _rx(ra), [0, -0.5, 0], [0.45, 1.05, 0.45], camisa, patron=None if patron == "liso" else patron, col2=c2, celdas=4)
    caja([-0.85, 2.0, 0], _rx(la), [0, -1.0, 0], [0.42, 0.2, 0.42], piel)
    caja([0.85, 2.0, 0], _rx(ra), [0, -1.0, 0], [0.42, 0.2, 0.42], piel)
    # cabeza
    Rh = _rx(head_p)
    caja([0, 2.15, 0], Rh, [0, 0.5, 0], [0.95, 0.95, 0.95], piel)
    if gorro:
        caja([0, 2.15, 0], Rh, [0, 1.02, 0], [1.02, 0.34, 1.02], tuple(gorro))
        caja([0, 2.15, 0], Rh, [0, 0.9, 0.0], [1.04, 0.14, 1.04], tuple(gorro))
    elif pelo:
        caja([0, 2.15, 0], Rh, [0, 1.0, -0.02], [1.0, 0.28, 1.0], tuple(pelo))
    # cara (cuadritos pegados al frente de la cabeza, z=+0.48)
    fz = 0.482

    def cuad(cx, cy, w_, h_, col):
        P = lambda a, b: loc(np.array([0, 2.15, 0]) + Rh @ np.array([a, 0.5 + b, fz]))
        n = R0 @ Rh @ np.array([0, 0, 1.0])
        sc.quad([P(cx - w_ / 2, cy + h_ / 2), P(cx + w_ / 2, cy + h_ / 2), P(cx + w_ / 2, cy - h_ / 2), P(cx - w_ / 2, cy - h_ / 2)], col, n, sesgo=0.6)
    ink = (24, 20, 28)
    if cara == "shock":
        cuad(-0.22, 0.08, 0.17, 0.26, (255, 255, 255)); cuad(0.22, 0.08, 0.17, 0.26, (255, 255, 255))
        cuad(-0.22, 0.06, 0.08, 0.12, ink); cuad(0.22, 0.06, 0.08, 0.12, ink)
        cuad(0, -0.22, 0.2, 0.3, ink)
    else:
        cuad(-0.22, 0.08, 0.1, 0.17, ink); cuad(0.22, 0.08, 0.1, 0.17, ink)
        if cara == "angry":
            cuad(-0.22, 0.24, 0.2, 0.05, ink); cuad(0.22, 0.24, 0.2, 0.05, ink)
        if cara == "sad":
            cuad(-0.22, 0.24, 0.16, 0.04, ink); cuad(0.22, 0.24, 0.16, 0.04, ink)
        if cara == "happy":
            cuad(0, -0.2, 0.34, 0.07, ink); cuad(-0.19, -0.14, 0.07, 0.07, ink); cuad(0.19, -0.14, 0.07, 0.07, ink)
        elif boca_abierta > 0.05:
            cuad(0, -0.2, 0.2, 0.06 + 0.2 * boca_abierta, ink)
        else:
            cuad(0, -0.2, 0.22, 0.05, ink)


# ------------------------------------------------------------------ objetos
def _objeto(sc, o, t):
    tipo = o.get("tipo", "caja")
    x, z = float(o.get("x", 0)), float(o.get("z", 0))
    yaw = math.radians(float(o.get("gira", 0)))
    R = _ry(yaw)
    pos = np.array([x, 0, z], float)
    if tipo == "cartel":
        sc.box(pos, R, [0, 1.3, 0], [0.22, 2.6, 0.22], (92, 60, 36))
        sc.box(pos, R, [0, 3.0, 0], [3.4, 1.9, 0.18], (126, 78, 40))
        tx = _tex_cartel(o.get("texto", "CARTEL"), o.get("sub", ""))
        hw, hh = 1.6, 0.88
        pts = [pos + R @ np.array(v) for v in ((-hw, 3.0 + hh, 0.1), (hw, 3.0 + hh, 0.1), (hw, 3.0 - hh, 0.1), (-hw, 3.0 - hh, 0.1))]
        sc.tex(pts, tx, R @ np.array([0, 0, 1.0]))
    elif tipo == "casa":
        col = tuple(o.get("color", (220, 190, 150)))
        w_, h_, d_ = o.get("size", (3.2, 2.2, 3.2))
        sc.box(pos, R, [0, h_ / 2, 0], [w_, h_, d_], col)
        sc.pir(pos + np.array([0, h_, 0]), max(w_, d_) * 0.78, 1.5, tuple(o.get("techo", (180, 70, 60))), 4, yaw + math.pi / 4)
        sc.box(pos, R, [0, 0.6, d_ / 2 + 0.01], [0.7, 1.2, 0.05], (92, 58, 40))
        sc.box(pos, R, [w_ * 0.28, 1.3, d_ / 2 + 0.01], [0.6, 0.6, 0.05], (255, 224, 140))
    elif tipo == "arbol":
        sc.box(pos, R, [0, 0.8, 0], [0.45, 1.6, 0.45], (96, 62, 38))
        sc.pir(pos + np.array([0, 1.4, 0]), 1.3, 2.6, tuple(o.get("color", (46, 130, 70))), 6)
    elif tipo == "edificio":
        w_, h_, d_ = o.get("size", (6, 12, 6))
        col = tuple(o.get("color", (90, 56, 66)))
        sc.box(pos, R, [0, h_ / 2, 0], [w_, h_, d_], col)
        tx = _tex_ventanas(base=tuple(max(0, c - 20) for c in col), seed=int(abs(x * 7 + z * 3)) % 97)
        for nrm, (ax, az) in (((0, 0, 1), (1, 0)),):
            hw = w_ / 2
            pts = [pos + R @ np.array(v) for v in ((-hw, h_, d_ / 2 + 0.02), (hw, h_, d_ / 2 + 0.02), (hw, 0, d_ / 2 + 0.02), (-hw, 0, d_ / 2 + 0.02))]
            sc.tex(pts, tx, R @ np.array([0, 0, 1.0]))
    elif tipo == "torre":  # objeto gigante con tres aros de color (referencia: la torre-semaforo)
        w_, h_, d_ = o.get("size", (4, 8, 3))
        sc.box(pos, R, [0, h_ / 2, 0], [w_, h_, d_], (210, 70, 60), )
        pts = [pos + R @ np.array(v) for v in ((-w_ / 2, h_, d_ / 2 + 0.02), (w_ / 2, h_, d_ / 2 + 0.02), (w_ / 2, 0, d_ / 2 + 0.02), (-w_ / 2, 0, d_ / 2 + 0.02))]
        sc.tex(pts, _tex_semaforo(), R @ np.array([0, 0, 1.0]))
    elif tipo == "pantalla":  # pantalla/monitor con una imagen (captura) o un texto
        w_, h_ = o.get("size", (3.2, 5.0))[:2]
        yb = float(o.get("y", 0.0))
        sc.box(pos, R, [0, yb + h_ / 2, 0], [w_ + 0.3, h_ + 0.3, 0.3], (26, 28, 40))
        tx = _tex_img(o["image"]) if o.get("image") else _tex_texto(o.get("texto", ""), 600, int(600 * h_ / w_))
        pts = [pos + R @ np.array(v) for v in ((-w_ / 2, yb + h_, 0.17), (w_ / 2, yb + h_, 0.17), (w_ / 2, yb, 0.17), (-w_ / 2, yb, 0.17))]
        sc.tex(pts, tx, R @ np.array([0, 0, 1.0]))
    elif tipo == "farol":
        sc.box(pos, R, [0, 1.5, 0], [0.18, 3.0, 0.18], (50, 50, 60))
        sc.box(pos, R, [0, 3.1, 0], [0.5, 0.4, 0.5], (255, 230, 150))
    else:  # caja generica
        sz = o.get("size", (2, 2, 2))
        sc.box(pos, R, [0, sz[1] / 2 + float(o.get("y", 0)), 0], sz, tuple(o.get("color", (200, 90, 90))),
               patron=o.get("patron"), col2=tuple(o.get("color2", (240, 240, 240))))


# ------------------------------------------------------------------ escena
def _cielo(nombre, noche_estrellas=True):
    arriba, hor = SKY.get(nombre, SKY["noche"])
    h = H * S
    gy = np.linspace(0, 1, h)[:, None]
    col = np.array(arriba, float)[None, :] * (1 - gy) + np.array(hor, float)[None, :] * gy
    arr = np.repeat(col[:, None, :], W * S, axis=1)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


_SKYC = {}


def _cielo_c(nombre):
    if nombre not in _SKYC:
        _SKYC[nombre] = _cielo(nombre)
    return _SKYC[nombre].copy()


def scene_fn(beat, idx, dur):
    mundo = beat.get("mundo", {})
    cielo = mundo.get("cielo", "noche")
    suelo = mundo.get("suelo", "calle")
    cam = mundo.get("camara", {})
    d0, h0 = np.array(cam.get("desde", [0, 3.4, 12]), float), np.array(cam.get("hacia", [0, 2.2, 0]), float)
    d1, h1 = np.array(cam.get("a_desde", d0), float), np.array(cam.get("a_hacia", h0), float)
    orb = math.radians(float(cam.get("orbita", 0)))
    props = beat.get("props") or []
    label = beat.get("label")
    niebla = float(mundo.get("niebla", 0.35))
    sky_c = SKY.get(cielo, SKY["noche"])[1]
    base_sky = _cielo_c(cielo)
    rnd = np.random.RandomState(11 + idx)
    estrellas = [(rnd.randint(0, W * S), rnd.randint(0, int(H * S * 0.35)), rnd.randint(2, 5) * S) for _ in range(70)] if cielo in ("noche", "nieve") else []
    gcols = GROUND.get(suelo)
    pers = mundo.get("personajes", [])
    objs = mundo.get("objetos", [])

    def fn(t):
        u = min(1.0, t / max(dur, 0.1))
        u = u * u * (3 - 2 * u)
        c = d0 + (d1 - d0) * u
        tg = h0 + (h1 - h0) * u
        if orb:
            r = c - tg
            c = tg + _ry(orb * u) @ r
        sc = Escena(c, tg, fog=sky_c, fog_d=45, fog_k=niebla)
        im = base_sky.copy()
        dr = ImageDraw.Draw(im)
        for (sx, sy, sr) in estrellas:
            dr.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(255, 255, 255))
        if cielo == "noche":
            dr.ellipse([W * S * 0.72, H * S * 0.07, W * S * 0.72 + 150 * S, H * S * 0.07 + 150 * S], fill=(250, 240, 200))
        elif cielo == "dia":
            dr.ellipse([W * S * 0.2, H * S * 0.06, W * S * 0.2 + 160 * S, H * S * 0.06 + 160 * S], fill=(255, 244, 190))
        if gcols:
            fw = np.array([sc.f[0], 0, sc.f[2]], float)
            fw = fw / (np.linalg.norm(fw) + 1e-9)
            hz = sc.proj(sc.c * np.array([1, 0, 1]) + fw * 260)
            yh = int(hz[1]) if hz else int(H * S * 0.5)
            dr.rectangle([0, max(yh, 0), W * S, H * S], fill=sc._shade(gcols[0], np.array([0, 1.0, 0]), 120))  # suelo lejano (tambien lo que queda detras de la camara)
            N, A = 14, 6.0
            for i in range(-N, N):
                for j in range(-N, N):
                    col = gcols[(i + j) % 2]
                    pts = [(i * A, 0, j * A), ((i + 1) * A, 0, j * A), ((i + 1) * A, 0, (j + 1) * A), (i * A, 0, (j + 1) * A)]
                    pr = [sc.proj(p) for p in pts]
                    if any(p is None for p in pr):
                        continue
                    dist = float(np.linalg.norm(np.array([i * A + A / 2, 0, j * A + A / 2]) - sc.c))
                    sc.faces.append((1000 + dist, "poly", ([(p[0], p[1]) for p in pr], sc._shade(col, np.array([0, 1.0, 0]), dist))))
            if suelo == "calle":  # rayas de la calle
                for k in range(-8, 8):
                    pts = [(-0.15, 0.01, k * 3.0), (0.15, 0.01, k * 3.0), (0.15, 0.01, k * 3.0 + 1.4), (-0.15, 0.01, k * 3.0 + 1.4)]
                    sc.quad(pts, (230, 230, 210), np.array([0, 1.0, 0]))
        for o in objs:
            _objeto(sc, o, t)
        for p in pers:
            _persona(sc, p, t, dur)
        sc.render(im, dr)
        rgb = im.reduce(S).convert("RGB")
        if mundo.get("lluvia") or mundo.get("nieve"):
            ov = Image.new("RGBA", rgb.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            rr = np.random.RandomState(5)
            n = 120 if mundo.get("lluvia") else 90
            for k in range(n):
                x0 = rr.randint(0, W)
                sp = rr.uniform(0.8, 1.6)
                y0 = (rr.randint(0, H) + t * (1400 if mundo.get("lluvia") else 260) * sp) % H
                if mundo.get("lluvia"):
                    od.line([(x0, y0), (x0 - 6, y0 + 36)], fill=(200, 210, 255, 120), width=2)
                else:
                    r_ = rr.randint(3, 7)
                    od.ellipse([x0 - r_, y0 - r_, x0 + r_, y0 + r_], fill=(255, 255, 255, 190))
            rgb = Image.alpha_composite(rgb.convert("RGBA"), ov).convert("RGB")
        if props or label:
            import stickman as K
            lay = Image.new("RGBA", (K.W * K.SS, K.H * K.SS), (0, 0, 0, 0))
            for p in props:
                K.draw_prop(lay, p, t)
            if label:
                K.draw_prop(lay, {"kind": "label", "x": 0.5, "y": label.get("y", 300) if isinstance(label, dict) else 300, "text": label["text"] if isinstance(label, dict) else label,
                                  "font": label.get("font", 110) if isinstance(label, dict) else 110, "t0": 0.0}, t)
            rgb = Image.alpha_composite(rgb.convert("RGBA"), lay.reduce(K.SS)).convert("RGB")
        return rgb
    return fn
