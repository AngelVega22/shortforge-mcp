"""Escenas 'virales' generadas: director de beats, emoji-sticker animado, contadores de numeros, SFX y musica groove.

Todo gratis: emojis Twemoji (CC-BY 4.0, se descargan 1 vez a ~/.shortforge/emoji), audio sintetizado con numpy.
"""
import math
import os
import re
import subprocess
import unicodedata
import urllib.request
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import animations as A

W, H, FPS, SR = A.W, A.H, A.FPS, A.SR
CACHE = os.path.join(os.path.expanduser("~"), ".shortforge", "emoji")
EMOJI_URL = "https://raw.githubusercontent.com/jdecked/twemoji/main/assets/72x72/{code}.png"

# --------------------------------------------------------------- director de beats
STOP = set("el la los las un una unos unas de del al y o que en a por para con sin es son se lo le su sus mi tu me te "
           "the a an of to and or is are in on for with this that it you your".split())

# (raices de palabras, codigo twemoji). Se prueba en orden: gana la primera coincidencia.
EMOJI_MAP = [
    (("gasto", "gastar", "cuesta", "costo", "caro", "pagar", "spend", "cost", "expens"), "1f4b8"),
    (("dinero", "plata", "ahorr", "money", "cash", "ingreso", "sueldo", "salario", "ganar dinero", "rico", "rich", "salary"), "1f4b0"),
    (("papel", "higien", "paper"), "1f9fb"),
    (("tiempo", "hora", "reloj", "minuto", "segundo", "time", "clock", "rapido", "fast"), "23f0"),
    (("fuego", "viral", "caliente", "trending", "fire", "hot"), "1f525"),
    (("cerebro", "mente", "pensar", "brain", "mind", "think", "inteligen", "aprend", "learn"), "1f9e0"),
    (("idea", "truco", "tip", "consejo", "hack", "secret"), "1f4a1"),
    (("mira", "ojo", "ver ", "look", "watch", "atencion", "nadie ve"), "1f440"),
    (("amor", "corazon", "love", "heart", "pareja"), "2764"),
    (("risa", "gracios", "chiste", "funny", "joke"), "1f602"),
    (("increible", "wow", "sorpresa", "locura", "shock", "mind blow", "impresion"), "1f92f"),
    (("crec", "cohete", "exito", "escala", "launch", "grow", "success", "lanza"), "1f680"),
    (("grafico", "estadist", "datos", "metrica", "chart", "stats", "sube", "aument"), "1f4c8"),
    (("baja", "caida", "pierd", "perder", "lose", "drop", "crisis"), "1f4c9"),
    (("candado", "segur", "privac", "lock", "secure", "proteg"), "1f512"),
    (("celular", "telefono", "movil", "phone", "app", "redes", "instagram", "tiktok"), "1f4f1"),
    (("computador", "laptop", "codigo", "program", "software", "web", "internet", "digital", "ia ", "inteligencia artificial", "ai "), "1f4bb"),
    (("casa", "hogar", "home", "renta", "alquiler", "hipoteca"), "1f3e0"),
    (("auto", "carro", "coche", "car", "manej"), "1f697"),
    (("comer", "comida", "hambre", "food", "burger", "cocin", "recet"), "1f354"),
    (("cafe", "coffee", "manana", "morning"), "2615"),
    (("salud", "ejercicio", "gym", "fuerza", "health", "workout", "entren"), "1f4aa"),
    (("dormir", "sueno", "cansad", "sleep", "tired", "descans"), "1f634"),
    (("ganar", "gana", "trofeo", "campeon", "win", "best", "mejor", "numero 1"), "1f3c6"),
    (("cuidado", "alerta", "peligro", "error", "ojo con", "warning", "danger", "ojo:"), "26a0"),
    (("correcto", "listo", "hecho", "solucion", "funciona", "done", "works", "facil", "easy", "simple"), "2705"),
    (("nunca", "jamas", "no hagas", "never", "stop", "deja de", "evita", "mito", "mentira", "falso"), "274c"),
    (("secreto", "oculto", "nadie", "scondid", "hidden", "nobody"), "1f92b"),
    (("pregunta", "porque", "por que", "como ", "why", "how ", "sabias", "did you"), "2753"),
    (("mundo", "global", "pais", "world", "viaj", "travel"), "1f30d"),
    (("libro", "leer", "estudi", "book", "read", "curso", "escuela"), "1f4d6"),
    (("musica", "cancion", "music", "song", "audio"), "1f3b5"),
    (("video", "camara", "pelicula", "reel", "film", "grab"), "1f3ac"),
    (("trabajo", "jefe", "oficina", "empleo", "job", "work", "negocio", "empresa", "business"), "1f4bc"),
    (("estrella", "favorito", "star", "premium", "vip"), "2b50"),
    (("suscrib", "sigue", "seguime", "follow", "subscribe", "comparte", "share", "guarda"), "1f449"),
    (("regalo", "gratis", "free", "gift", "oferta", "descuento", "sale"), "1f381"),
    (("tarjeta", "credito", "deuda", "banco", "credit", "debt", "bank", "impuesto"), "1f4b3"),
    (("bitcoin", "cripto", "crypto"), "1fa99"),
    (("perro", "dog", "mascota"), "1f436"), (("gato", "cat"), "1f431"),
    (("pensar", "duda", "hmm", "quiza", "tal vez", "maybe"), "1f914"),
    (("enojo", "furia", "rabia", "angry", "odio"), "1f621"),
    (("llor", "triste", "sad", "cry"), "1f62d"),
    (("feliz", "alegr", "happy", "contento"), "1f604"),
    (("luz", "energia", "rayo", "electric", "power", "poder"), "26a1"),
    (("bomba", "explot", "boom", "impacto"), "1f4a5"),
]
FALLBACK = ["2728", "1f4a5", "1f525", "1f449", "1f31f"]  # sparkles, boom, fuego, mano, brillo
NUM_RE = re.compile(r"(?<![\w.])([$€£]|US\$|S/\.?)?\s?(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d{1,2})?)\s?(%|k\b|K\b|M\b)?")


def _norm(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


def pick_emoji(text, i=0, n=1):
    t = " " + _norm(text) + " "
    for stems, code in EMOJI_MAP:
        if any(s in t for s in stems):
            return code
    if i == 0:
        return "1f92f"
    if i == n - 1:
        return "1f449"
    return FALLBACK[i % len(FALLBACK)]


def find_number(text):
    for m in NUM_RE.finditer(text):
        core = m.group(2)
        if re.fullmatch(r"(19|20)\d\d", core) and not m.group(1) and not m.group(3):
            continue  # un anio no es un contador
        return m.group(0).strip()
    return ""


def keywords(text, k=3):
    ws = [w for w in re.findall(r"[a-zA-Záéíóúñü]+", text) if _norm(w) not in STOP and len(w) > 3]
    ws.sort(key=lambda w: -len(w))
    return " ".join(ws[:k])


def split_sentences(text):
    parts = [p.strip() for p in re.split(r"(?<=[.!?…])\s+", text.strip()) if p.strip()]
    out = []
    for p in parts:
        if out and len(p.split()) < 3:
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def plan_beats(script, user_beats=None, max_words=9):
    """Divide el guion en beats cortos (cambio de escena cada ~2-3 s) y asigna emoji / numero / busqueda de stock."""
    if user_beats:
        beats = [dict(b) if isinstance(b, dict) else {"text": str(b)} for b in user_beats]
    else:
        beats = []
        for s in split_sentences(script):
            ws = s.split()
            if len(ws) > max_words + 3:  # parte frases largas en la coma / conjuncion mas cercana al centro
                mid, best = len(ws) // 2, None
                for j, w in enumerate(ws[2:-2], 2):
                    if w[-1] in ",;:" or _norm(w) in ("y", "pero", "porque", "and", "but", "entonces", "cuando", "si"):
                        if best is None or abs(j - mid) < abs(best - mid):
                            best = j + (1 if w[-1] in ",;:" else 0)
                if best:
                    beats += [{"text": " ".join(ws[:best])}, {"text": " ".join(ws[best:])}]
                    continue
            beats.append({"text": s})
    n = len(beats)
    for i, b in enumerate(beats):
        b.setdefault("emoji", pick_emoji(b["text"], i, n))
        b.setdefault("number", find_number(b["text"]))
        b.setdefault("query", keywords(b["text"]))
    return beats


# --------------------------------------------------------------- emoji
_EMO = {}


def emoji_img(code):
    """RGBA del emoji (Twemoji 72px, cacheado). Si no hay red devuelve un sticker generico."""
    code = str(code).lower().replace("u+", "").replace("-fe0f", "")
    if code in _EMO:
        return _EMO[code]
    if not re.fullmatch(r"[0-9a-f]+(-[0-9a-f]+)*", code):  # el usuario paso el emoji en si
        code = "-".join(f"{ord(c):x}" for c in code if ord(c) != 0xfe0f)
    p = os.path.join(CACHE, code + ".png")
    img = None
    try:
        if not os.path.exists(p):
            os.makedirs(CACHE, exist_ok=True)
            req = urllib.request.Request(EMOJI_URL.format(code=code), headers={"User-Agent": "shortforge"})
            with urllib.request.urlopen(req, timeout=15) as r, open(p, "wb") as f:
                f.write(r.read())
        img = Image.open(p).convert("RGBA")
    except Exception:
        img = None
    if img is None:  # respaldo: estrella dibujada
        img = Image.new("RGBA", (72, 72), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pts = [(36 + (30 if k % 2 == 0 else 13) * math.sin(k * math.pi / 5), 38 - (30 if k % 2 == 0 else 13) * math.cos(k * math.pi / 5)) for k in range(10)]
        d.polygon(pts, fill=(255, 205, 40, 255))
    _EMO[code] = img
    return img


def sticker(img, size, outline=22):
    """Emoji grande y nitido con contorno blanco + sombra (look sticker de TikTok)."""
    big = img.resize((size, size), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 90, 2))
    pad = outline + 30
    canvas = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    canvas.alpha_composite(big, (pad, pad))
    a = canvas.split()[3]
    ring = a.filter(ImageFilter.MaxFilter(2 * (outline // 2) + 1)).filter(ImageFilter.GaussianBlur(1.2))
    white = Image.new("RGBA", canvas.size, (255, 255, 255, 255))
    white.putalpha(ring)
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 255))
    shadow.putalpha(ring.point(lambda v: int(v * 0.45)).filter(ImageFilter.GaussianBlur(16)))
    out = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 24))
    out.alpha_composite(white)
    out.alpha_composite(big, (pad, pad)) if False else None
    out.alpha_composite(canvas)
    return out


# --------------------------------------------------------------- contador
def parse_number(txt):
    m = NUM_RE.fullmatch(txt.strip()) or NUM_RE.search(txt)
    if not m:
        return None
    pre, core, suf = (m.group(1) or ""), m.group(2), (m.group(3) or "")
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", core):
        sep, val, dec = core[-4], float(re.sub(r"[.,]", "", core)), 0
    elif re.fullmatch(r"\d+[.,]\d{1,2}", core):
        sep, val, dec = ",", float(core.replace(",", ".")), len(core) - len(re.split(r"[.,]", core)[0]) - 1
    else:
        sep, val, dec = "", float(core), 0
    return pre, val, dec, sep, suf


def fmt_number(spec, frac):
    pre, val, dec, sep, suf = spec
    v = val * frac
    s = f"{v:,.{dec}f}" if dec else f"{int(round(v)):,}"
    if sep == ".":
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    elif not sep and "," in s:
        s = s.replace(",", "")
    return f"{pre}{s}{suf}"


# --------------------------------------------------------------- escena cinetica
def _back(u):
    u = A.clamp(u)
    c1 = 1.70158
    return 1 + (c1 + 1) * (u - 1) ** 3 + c1 * (u - 1) ** 2


def kinetic_fn(beat, theme, idx):
    bg = A.bg_frame_fn(theme, idx)
    emo = emoji_img(beat.get("emoji") or "2728")
    num = parse_number(beat["number"]) if beat.get("number") else None
    ecy = 640 if num else 800
    esize = 330 if num else 470
    cache = {}
    accent = {"neon": (255, 43, 214), "sunset": (255, 212, 0), "pixel": (0, 229, 160)}.get(theme, (255, 212, 0))

    def sticker_at(size):
        size = max(int(size // 8 * 8), 16)
        if size not in cache:
            if len(cache) > 12:
                cache.clear()
            cache[size] = sticker(emo, size)
        return cache[size]

    def fn(t):
        im = bg(t).convert("RGBA")
        ov = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0))  # medio tamano: es suave y rinde el doble
        d = ImageDraw.Draw(ov)
        cy2 = ecy / 2
        for k in range(14):  # rayos giratorios
            a0 = k * 2 * math.pi / 14 + t * 0.25
            a1 = a0 + 0.11
            d.polygon([(270, cy2), (270 + 750 * math.cos(a0), cy2 + 750 * math.sin(a0)),
                       (270 + 750 * math.cos(a1), cy2 + 750 * math.sin(a1))], fill=(255, 255, 255, 20))
        u = A.clamp(t / 0.7)
        if u < 1:  # anillo de impacto
            r = 100 + 325 * A.ease_out(u)
            d.ellipse([270 - r, cy2 - r, 270 + r, cy2 + r], outline=(255, 255, 255, int(160 * (1 - u))), width=7)
        im.alpha_composite(ov.resize((W, H), Image.BILINEAR))
        # emoji: entra con rebote, luego flota
        sc = max(_back(t / 0.42), 0.001) * (1 + 0.025 * math.sin(t * 3.2))
        st = sticker_at(esize * sc)
        ang = (1 - A.ease_out(t / 0.42)) * -28 + 4 * math.sin(t * 1.7)
        st = st.rotate(ang, Image.BICUBIC, expand=True)
        bob = 16 * math.sin(t * 2.4)
        im.alpha_composite(st, (int(540 - st.width / 2), int(ecy + bob - st.height / 2)))
        # numero grande con cuenta ascendente
        if num:
            frac = A.ease_out((t - 0.25) / 1.1)
            txt = fmt_number(num, frac)
            ns = 250 * max(_back((t - 0.15) / 0.4), 0.05)
            f = A.font(int(ns))
            layer = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            col = accent if frac >= 1 else (255, 255, 255)
            ld.text((540, 210), txt, font=f, fill=col + (255,), anchor="mm", stroke_width=16, stroke_fill=(15, 8, 30, 255))
            if layer.getbbox() and layer.getbbox()[2] - layer.getbbox()[0] > 960:  # no salirse de la pantalla
                k = 960 / (layer.getbbox()[2] - layer.getbbox()[0])
                layer = layer.resize((int(W * k), int(420 * k)), Image.LANCZOS)
                layer = layer.crop((int(W * k / 2) - 540, 0, int(W * k / 2) + 540, layer.height)) if layer.width > W else layer
            im.alpha_composite(layer, ((W - layer.width) // 2, 960 - layer.height // 2 + 20))
        # flash de impacto
        if t < 0.14:
            fl = Image.new("RGBA", (W, H), (255, 255, 255, int(110 * (1 - t / 0.14))))
            im.alpha_composite(fl)
        return im.convert("RGB")

    return fn


def render_scene(beat, theme, dur, idx, out):
    fn = kinetic_fn(beat, theme, idx)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(int(dur * FPS) + 1):
            p.stdin.write(fn(i / FPS).tobytes())
        p.stdin.close()
    except BrokenPipeError:
        pass
    err = p.stderr.read().decode(errors="ignore")
    if p.wait() != 0:
        raise RuntimeError("ffmpeg fallo (escena):\n" + err[-1200:])
    return dur


def still(beat, theme, t, out_png, idx=0):
    kinetic_fn(beat, theme, idx)(t).save(out_png)
    return out_png


# --------------------------------------------------------------- audio: SFX y musica
def _lp(x, a):
    """Filtro paso-bajo de 1 polo con coeficiente variable a[i] (barrido de whoosh)."""
    y = np.empty_like(x)
    s = 0.0
    for i in range(len(x)):
        s += a[i] * (x[i] - s)
        y[i] = s
    return y


_SFX = {}


def sfx_wave(name):
    if name in _SFX:
        return _SFX[name]
    rs = np.random.RandomState(4)
    if name == "whoosh":
        n = int(SR * 0.38)
        env = np.sin(np.linspace(0, math.pi, n)) ** 1.6
        w = _lp(rs.uniform(-1, 1, n), np.linspace(0.015, 0.45, n)) * env * 2.6
    elif name == "pop":
        t = np.arange(int(SR * 0.16)) / SR
        w = np.sin(2 * math.pi * (180 + 900 * np.exp(-t * 40)) * t) * np.exp(-t * 22) * 0.9
    elif name == "ding":
        w = A.tone(1568, 0.55, "sine", 0.45, 5) + A.tone(2349, 0.55, "sine", 0.22, 6)
    elif name == "tick":
        w = A.tone(1900, 0.03, "sine", 0.35, 8)
    elif name == "boom":
        t = np.arange(int(SR * 0.5)) / SR
        w = np.sin(2 * math.pi * (95 * np.exp(-t * 4) + 30) * t) * np.exp(-t * 7) * 1.0
    else:
        w = A.tone(800, 0.05)
    _SFX[name] = w
    return w


def sfx_track(events, total, path):
    out = np.zeros(int(SR * (total + 1)))
    for t, name in events:
        s = sfx_wave(name)
        i = int(max(t, 0) * SR)
        s = s[:max(0, len(out) - i)]
        out[i:i + len(s)] += s
    out = out / max(1e-6, np.abs(out).max()) * 0.9
    _wav(path, out)
    return path


def _wav(path, a):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def groove(dur, path, bpm=112, mood="upbeat"):
    """Musica de fondo con bombo, hi-hat, palmas, bajo y arpegio (sintetizada)."""
    n = int(SR * (dur + 1))
    out = np.zeros(n)
    beat = 60 / bpm
    roots = {"upbeat": [110.0, 87.31, 130.81, 98.0], "dark": [98.0, 87.31, 82.41, 98.0]}[mood if mood in ("upbeat", "dark") else "upbeat"]
    minor = mood == "dark"

    def add(t, seg):
        i = int(t * SR)
        seg = seg[:max(0, n - i)]
        out[i:i + len(seg)] += seg

    tt = np.arange(int(SR * 0.22)) / SR
    kick = np.sin(2 * math.pi * (46 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 13) * 0.95
    rs = np.random.RandomState(2)
    hat = np.diff(rs.uniform(-1, 1, int(SR * 0.05) + 1)) * np.exp(-np.arange(int(SR * 0.05)) / SR * 70) * 0.22
    clap = rs.uniform(-1, 1, int(SR * 0.14)) * np.exp(-np.arange(int(SR * 0.14)) / SR * 28) * 0.28
    k, t = 0, 0.0
    while t < dur + 0.5:
        bar, b = divmod(k, 4)
        root = roots[bar % 4]
        third = root * (1.1892 if (minor or mood == "upbeat") else 1.26)
        add(t, kick)
        add(t + beat / 2, hat)
        if b in (1, 3):
            add(t, clap)
        add(t + (0 if b != 2 else beat * 0.5), A.tone(root, beat * 0.42, "tri", 0.34, 2.2))
        for j, f in enumerate((root * 4, third * 4, root * 6, third * 4)):
            add(t + j * beat / 4, A.tone(f, beat * 0.22, "sine", 0.075, 7))
        t += beat
        k += 1
    fade = int(SR * 0.9)
    out[int(SR * dur):] = 0
    seg = out[:int(SR * dur)]
    seg[-fade:] *= np.linspace(1, 0, fade)
    seg = seg / max(1e-6, np.abs(seg).max()) * 0.6
    _wav(path, seg)
    return path
