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


def extra_emojis(text, main, k=3):
    t = " " + _norm(text) + " "
    out = []
    for stems, code in EMOJI_MAP:
        if code != main and code not in out and any(x in t for x in stems):
            out.append(code)
    for c in ("2728", "2b50", "1f4a5", "1f525"):
        if len(out) >= k:
            break
        if c != main and c not in out:
            out.append(c)
    return out[:k]


def key_word(text):
    ws = [w.strip(".,;:!?\u00a1\u00bf\"'") for w in text.split()]
    ws = [w for w in ws if _norm(w) not in STOP and len(w) > 3 and not re.search(r"\d", w)]
    return max(ws, key=len).upper() if ws else text.split()[0].upper()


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
        b.setdefault("extras", extra_emojis(b["text"], b["emoji"]))
        b.setdefault("word", key_word(b["text"]))
        b.setdefault("layout", "stat" if b["number"] else ("hero" if i in (0, n - 1) or i % 2 == 0 else "bigword"))
    return beats


# --------------------------------------------------------------- emoji
_EMO = {}
SVG_URL = "https://raw.githubusercontent.com/jdecked/twemoji/main/assets/svg/{code}.svg"


def _fetch(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": "shortforge"})
    with urllib.request.urlopen(req, timeout=15) as r, open(path, "wb") as f:
        f.write(r.read())


def emoji_img(code):
    """RGBA nitido del emoji: Twemoji SVG renderizado a 512px (resvg), o PNG 72px, o estrella de respaldo."""
    code = str(code).lower().replace("u+", "").replace("-fe0f", "")
    if not re.fullmatch(r"[0-9a-f]+(-[0-9a-f]+)*", code):  # el usuario paso el emoji en si
        code = "-".join(f"{ord(c):x}" for c in code if ord(c) != 0xfe0f)
    if code in _EMO:
        return _EMO[code]
    os.makedirs(CACHE, exist_ok=True)
    big, small, svg = (os.path.join(CACHE, code + e) for e in ("_512.png", ".png", ".svg"))
    img = None
    try:
        if os.path.exists(big):
            img = Image.open(big).convert("RGBA")
        else:
            try:
                if not os.path.exists(svg):
                    _fetch(SVG_URL.format(code=code), svg)
                import io
                import resvg_py
                data = resvg_py.svg_to_bytes(svg_path=svg, width=512, height=512)
                img = Image.open(io.BytesIO(bytes(data))).convert("RGBA")
                img.save(big)
            except Exception:
                img = None
            if img is None:
                if not os.path.exists(small):
                    _fetch(EMOJI_URL.format(code=code), small)
                img = Image.open(small).convert("RGBA")
    except Exception:
        img = None
    if img is None:  # respaldo: estrella dibujada
        img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pts = [(128 + (110 if k % 2 == 0 else 48) * math.sin(k * math.pi / 5), 134 - (110 if k % 2 == 0 else 48) * math.cos(k * math.pi / 5)) for k in range(10)]
        d.polygon(pts, fill=(255, 205, 40, 255))
    _EMO[code] = img
    return img


_ST = {}


def sticker(code, size, outline=None):
    """Emoji con contorno blanco + sombra suave (look sticker de TikTok). Cacheado por (codigo, tamano)."""
    size = max(int(size // 6 * 6), 24)
    key = (code, size)
    if key in _ST:
        return _ST[key]
    if len(_ST) > 80:
        _ST.clear()
    outline = outline or max(8, size // 22)
    big = emoji_img(code).resize((size, size), Image.LANCZOS)
    pad = outline + size // 12
    canvas = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    canvas.alpha_composite(big, (pad, pad))
    a = canvas.split()[3]
    ring = a.filter(ImageFilter.MaxFilter(2 * (outline // 2) + 1)).filter(ImageFilter.GaussianBlur(1.0))
    white = Image.new("RGBA", canvas.size, (255, 255, 255, 255))
    white.putalpha(ring)
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 255))
    shadow.putalpha(ring.point(lambda v: int(v * 0.5)).filter(ImageFilter.GaussianBlur(size // 28 + 6)))
    out = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, size // 20 + 6))
    out.alpha_composite(white)
    out.alpha_composite(canvas)
    _ST[key] = out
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


ACC = {"kura": (255, 138, 101), "sunset": (255, 212, 0), "neon": (255, 60, 220), "pixel": (0, 229, 160), "aurora": (0, 240, 190), "mono": (0, 229, 255)}


def _paste(im, st, cx, cy, ang=0):
    if ang:
        st = st.rotate(ang, Image.BICUBIC, expand=True)
    im.alpha_composite(st, (int(cx - st.width / 2), int(cy - st.height / 2)))


def _text(im, txt, cx, cy, size, fill, stroke=14, ang=0, maxw=940):
    size = int(size)
    bb = A.font(size).getbbox(txt, stroke_width=stroke)
    if bb[2] - bb[0] > maxw:  # reduce la letra para que quepa (antes de dibujar)
        size = max(int(size * maxw / (bb[2] - bb[0])), 20)
    f = A.font(size)
    layer = Image.new("RGBA", (W + 300, int(size * 2.2)), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((layer.width // 2, layer.height // 2), txt, font=f, fill=fill + (255,), anchor="mm",
                               stroke_width=stroke, stroke_fill=(14, 8, 28, 255))
    _paste(im, layer, cx, cy, ang)


def kinetic_fn(beat, theme, idx, dur=3.0):
    if beat.get("layout") in ("photo", "phone", "logo", "art", "stick", "layers", "mundo3d", "blobs", "pixelroom", "split"):
        return media_fn(beat, theme, idx, dur)
    bg = A.bg_frame_fn(theme, idx, overlay=False)
    main = beat.get("emoji") or "2728"
    extras = [e for e in beat.get("extras", [])][:3]
    num = parse_number(beat["number"]) if beat.get("number") else None
    layout = beat.get("layout", "stat" if num else "hero")
    if layout == "stat" and not num:
        layout = "bigword"
    acc = ACC.get(theme, (255, 212, 0))
    rs = np.random.RandomState(idx * 7 + 3)
    bokeh = [(rs.uniform(0, 540), rs.uniform(0, 960), rs.uniform(14, 46), rs.uniform(18, 60), rs.uniform(14, 42)) for _ in range(16)]
    cy0 = 800

    def fn(t):
        im = bg(t).convert("RGBA")
        # --- capa suave (medio tamano): bokeh que sube + rayos + anillo
        ov = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for x, y, r, sp, al in bokeh:
            yy = (y - t * sp) % 1040 - 40
            d.ellipse([x - r, yy - r, x + r, yy + r], fill=(255, 255, 255, int(al)))
        ov = ov.filter(ImageFilter.GaussianBlur(5))
        d = ImageDraw.Draw(ov)
        for k in range(12):
            a0 = k * 2 * math.pi / 12 + t * 0.22
            d.polygon([(270, cy0 / 2), (270 + 800 * math.cos(a0), cy0 / 2 + 800 * math.sin(a0)),
                       (270 + 800 * math.cos(a0 + 0.1), cy0 / 2 + 800 * math.sin(a0 + 0.1))], fill=(255, 255, 255, 18))
        u = A.clamp(t / 0.7)
        if u < 1:
            r = 100 + 330 * A.ease_out(u)
            d.ellipse([270 - r, cy0 / 2 - r, 270 + r, cy0 / 2 + r], outline=(255, 255, 255, int(170 * (1 - u))), width=7)
        im.alpha_composite(ov.resize((W, H), Image.BILINEAR))

        pop = max(_back(t / 0.42), 0.001)
        bob = 14 * math.sin(t * 2.4)
        if layout == "hero":
            sz = 560 * pop * (1 + 0.025 * math.sin(t * 3.2))
            ang = (1 - A.ease_out(t / 0.42)) * -28 + 4 * math.sin(t * 1.7)
            for k, e in enumerate(extras):  # mini stickers orbitando
                ph = t * 0.9 + k * 2 * math.pi / max(len(extras), 1)
                sc = max(_back((t - 0.25 - k * 0.12) / 0.4), 0.001)
                _paste(im, sticker(e, 250 * sc), 540 + 400 * math.cos(ph), cy0 + 70 * math.sin(ph) * 1.0 + 330 * math.sin(ph) * 0.55, 10 * math.sin(t * 2 + k))
            _paste(im, sticker(main, sz), 540, cy0 + bob, ang)
        elif layout == "stat":
            frac = A.ease_out((t - 0.25) / 1.1)
            cp = max(_back((t - 0.05) / 0.4), 0.001)
            cw, ch = 940 * cp, 520 * cp
            card = Image.new("RGBA", (960, 540), (0, 0, 0, 0))
            cd = ImageDraw.Draw(card)
            cd.rounded_rectangle([10, 10, 950, 530], 70, fill=(20, 8, 40, 150), outline=(255, 255, 255, 200), width=5)
            card = card.resize((max(int(cw), 4), max(int(ch), 4)), Image.LANCZOS)
            _paste(im, card, 540, 860 + bob * 0.4)
            ns = max(_back((t - 0.15) / 0.4), 0.05)
            _text(im, fmt_number(num, frac), 540, 880 + bob * 0.4, int(270 * ns), acc if frac >= 1 else (255, 255, 255), 14, maxw=820)
            _paste(im, sticker(main, 330 * pop), 830, 560 + bob, (1 - A.ease_out(t / 0.42)) * 40 + 12)
            for k, e in enumerate(extras[:2]):
                sc = max(_back((t - 0.35 - k * 0.15) / 0.4), 0.001)
                _paste(im, sticker(e, 220 * sc), 190 + k * 700, 1230 + 24 * math.sin(t * 2 + k * 2), -12 + 24 * k)
        else:  # bigword: palabra gigante
            w = beat.get("word") or beat["text"].split()[0].upper()
            ws = max(_back((t - 0.05) / 0.4), 0.05)
            _text(im, w, 540, 880 + bob * 0.5, int(240 * ws), acc, 18, ang=-4 * ws, maxw=960)
            _paste(im, sticker(main, 460 * pop), 300, 560 + bob, (1 - A.ease_out(t / 0.42)) * -40 - 10)
            for k, e in enumerate(extras[:2]):
                sc = max(_back((t - 0.3 - k * 0.15) / 0.4), 0.001)
                _paste(im, sticker(e, 250 * sc), 860 - k * 560, 1180 + 20 * math.sin(t * 2 + k), 14 - 28 * k)

        # --- camara: zoom lento + temblor al impacto
        rgb = im.convert("RGB")
        z = 1.0 + 0.06 * A.clamp(t / dur) + 0.04 * (1 - A.ease_out(t / 0.5))
        dx = 16 * math.sin(t * 90) * max(0, 1 - t / 0.25)
        dy = 12 * math.cos(t * 77) * max(0, 1 - t / 0.25)
        zw, zh = int(W * z), int(H * z)
        rgb = rgb.resize((zw, zh), Image.BILINEAR)
        x0, y0 = int((zw - W) / 2 + dx), int((zh - H) / 2 + dy)
        rgb = rgb.crop((x0, y0, x0 + W, y0 + H))
        if idx > 0 and t < 0.14:
            rgb = Image.blend(rgb, Image.new("RGB", (W, H), (255, 255, 255)), 0.42 * (1 - t / 0.14))
        return rgb

    return fn



# --------------------------------------------------------------- escenas con TUS imagenes (foto / celular / logo)
def _cover(img, w, h):
    k = max(w / img.width, h / img.height)
    im = img.resize((int(img.width * k) + 1, int(img.height * k) + 1), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def _grad(h0, h1, a0, a1):
    """Capa RGBA de oscurecimiento vertical (para que el texto se lea sobre fotos)."""
    col = np.zeros((H, W, 4), dtype="uint8")
    y = np.arange(H)
    col[:, :, 3] = np.clip(a0 + (a1 - a0) * (y - h0) / max(h1 - h0, 1), 0, 255).astype("uint8")[:, None]
    col[:, :, 0], col[:, :, 1], col[:, :, 2] = 8, 12, 30
    return Image.fromarray(col, "RGBA")


def media_fn(beat, theme, idx, dur):
    lay = beat["layout"]
    if lay == "layers":  # fondo (codigo / stock / foto) + frase animada + stickman opcional (ver layers.py)
        import layers
        return layers.layers_fn(beat, idx, dur)
    if lay in ("blobs", "pixelroom", "split"):  # estilos nuevos (ver estilos_nuevos.py)
        import estilos_nuevos
        return estilos_nuevos.scene_fn(beat, idx, dur)
    if lay == "mundo3d":  # mundo 3D de bloques (ver mundo3d.py)
        import mundo3d
        return mundo3d.scene_fn(beat, idx, dur)
    if lay == "stick":  # personitas de palitos 2D (ver stickman.py)
        import stickman
        return stickman.scene_fn(beat, idx, dur)
    acc = ACC.get(theme, (255, 138, 101))
    emo = beat.get("emoji")
    stick = beat.get("sticker", True)
    if lay == "photo":
        big = _cover(Image.open(beat["image"]).convert("RGB"), int(W * 1.3), int(H * 1.3))
        shade = _grad(0, H, 40, 40)
        shade.alpha_composite(_grad(int(H * 0.55), H, 0, 190))
        tint = Image.new("RGBA", (W, H), (20, 40, 90, 46))
        direction = 1 if idx % 2 == 0 else -1

        def fn(t):
            u = A.clamp(t / dur)
            u = u if direction > 0 else 1 - u
            cw = big.width / (1.30 - 0.15 * u)
            chh = cw * H / W
            cx = big.width / 2 + (u - 0.5) * (big.width - cw) * 0.9
            cy = big.height / 2 + (0.5 - u) * (big.height - chh) * 0.6 * (1 if idx % 3 else -1)
            box = (cx - cw / 2, cy - chh / 2, cx + cw / 2, cy + chh / 2)
            im = big.resize((W, H), Image.BILINEAR, box=box).convert("RGBA")
            im.alpha_composite(tint)
            im.alpha_composite(shade)
            if emo and stick:
                sc = max(_back((t - 0.45) / 0.45), 0.001)
                _paste(im, sticker(emo, 300 * sc), 860, 470 + 14 * math.sin(t * 2.4), 12 + 4 * math.sin(t * 1.7))
            rgb = im.convert("RGB")
            if idx > 0 and t < 0.16:
                rgb = Image.blend(rgb, Image.new("RGB", (W, H), (255, 255, 255)), 0.5 * (1 - t / 0.16))
            return rgb
        return fn

    bgf = A.bg_frame_fn(theme, idx, overlay=False)
    if beat.get("art") or lay == "art":  # arte ilustrado como fondo (ver arte.py)
        import arte
        _af = arte.bg_fn(beat.get("art", "paisaje"))
        bgf = lambda t, _f=_af: _f(t)
    if lay == "art":
        shade = _grad(int(H * 0.62), H, 0, 150)

        def fn(t):
            im = bgf(t).convert("RGBA")
            im.alpha_composite(shade)
            for k, e in enumerate(beat.get("extras", [])[:2]):
                sc = max(_back((t - 0.5 - k * 0.15) / 0.4), 0.001)
                _paste(im, sticker(e, 300 * sc), 160 + k * 760, 300 + 16 * math.sin(t * 2 + k), -12 + 24 * k)
            rgb = im.convert("RGB")
            if idx > 0 and t < 0.14:
                rgb = Image.blend(rgb, Image.new("RGB", (W, H), (255, 255, 255)), 0.4 * (1 - t / 0.14))
            return rgb
        return fn
    if beat.get("bg"):
        bgi = _cover(Image.open(beat["bg"]).convert("RGB"), W, H).filter(ImageFilter.GaussianBlur(26))
        bgi = Image.blend(bgi, Image.new("RGB", (W, H), (18, 30, 62)), 0.45)
        bgf = lambda t, _b=bgi: _b

    if lay == "phone":
        pw, phh, bz = 600, 1066, 18
        shot = Image.open(beat["image"]).convert("RGB")
        body = Image.new("RGBA", (pw + 2 * bz + 80, phh + 2 * bz + 80), (0, 0, 0, 0))
        bd = ImageDraw.Draw(body)
        bd.rounded_rectangle([40, 40, 40 + pw + 2 * bz, 40 + phh + 2 * bz], 78, fill=(14, 18, 32, 255), outline=(255, 255, 255, 70), width=3)
        sh = Image.new("RGBA", body.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([40, 70, 40 + pw + 2 * bz, 70 + phh + 2 * bz], 78, fill=(0, 0, 0, 150))
        sh = sh.filter(ImageFilter.GaussianBlur(26))
        k_ = pw / shot.width  # la captura se ajusta al ANCHO de la pantalla: nunca se corta por los lados
        full = shot.resize((pw, max(int(shot.height * k_), 1)), Image.LANCZOS)
        rng = max(full.height - phh, 0)
        mask = Image.new("L", (pw, phh), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, phh - 1], 62, fill=255)

        def fn(t):
            im = bgf(t).convert("RGBA")
            u = A.ease_out(t / 0.6)
            off = rng * (beat.get("scroll_from", 0.0) + (beat.get("scroll_to", 1.0) - beat.get("scroll_from", 0.0)) * A.ease_io(t / dur))
            scr = Image.new("RGB", (pw, phh), (246, 240, 228))
            if rng > 0:  # captura larga: se desplaza como un scroll real, sin recortar a los lados
                scr = full.crop((0, int(off), pw, int(off) + phh))
            else:  # captura corta: se centra completa
                scr.paste(full, (0, (phh - full.height) // 2))
            ph = body.copy()
            ph.paste(scr, (40 + bz, 40 + bz), mask)
            ang = -7 * (1 - u) + 1.6 * math.sin(t * 1.2)
            cy = 790 + (1 - u) * 1000 + 10 * math.sin(t * 2.2)
            both = Image.alpha_composite(sh, ph)
            _paste(im, both, 540, cy, ang)
            for k, e in enumerate(beat.get("extras", [])[:2]):
                sc = max(_back((t - 0.55 - k * 0.15) / 0.4), 0.001)
                _paste(im, sticker(e, 190 * sc), 120 + k * 840, 400 + k * 640 + 18 * math.sin(t * 2 + k), -14 + 28 * k)
            rgb = im.convert("RGB")
            if idx > 0 and t < 0.12:
                rgb = Image.blend(rgb, Image.new("RGB", (W, H), (255, 255, 255)), 0.35 * (1 - t / 0.12))
            return rgb
        return fn

    # logo: tarjeta crema con el logo + url
    logo = Image.open(beat["image"]).convert("RGBA")
    k = 780 / logo.width
    logo = logo.resize((780, int(logo.height * k)), Image.LANCZOS)
    card = Image.new("RGBA", (940, 460), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([0, 0, 939, 459], 80, fill=(246, 240, 228, 255))
    card.alpha_composite(logo, ((940 - logo.width) // 2, (460 - logo.height) // 2))

    def fn(t):
        im = bgf(t).convert("RGBA")
        cp = max(_back((t - 0.05) / 0.5), 0.001)
        c = card.resize((max(int(940 * cp), 4), max(int(460 * cp), 4)), Image.LANCZOS)
        _paste(im, c, 540, 760 + 10 * math.sin(t * 2.2), -3 * (1 - A.ease_out(t / 0.5)))
        if beat.get("url"):
            _text(im, beat["url"], 540, 1090, int(86 * A.clamp((t - 0.3) / 0.3 + 0.05)), acc, 10, maxw=900)
        return im.convert("RGB")
    return fn


def render_scene(beat, theme, dur, idx, out):
    fn = kinetic_fn(beat, theme, idx, dur)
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
    elif name == "hus":  # swish corto y aereo: el clasico 'hus'
        n = int(SR * 0.2)
        env = np.sin(np.linspace(0, math.pi, n)) ** 1.1
        w = _lp(rs.uniform(-1, 1, n), np.linspace(0.12, 0.6, n)) * env * 2.2
    elif name == "boing":
        t = np.arange(int(SR * 0.35)) / SR
        w = np.sin(2 * math.pi * (260 + 220 * np.sin(t * 38)) * t) * np.exp(-t * 7) * 0.9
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
    elif name == "grito":  # grito de susto sintetizado (sin APIs): tono que sube y baja, vibrato, formantes de 'a' y distorsion
        n = int(SR * 1.05)
        t = np.arange(n) / SR
        f0 = 480 + 520 * np.sin(np.pi * np.minimum(t / 0.55, 1.0)) ** 0.8 - 160 * np.clip((t - 0.55) / 0.5, 0, 1)
        f0 = f0 + 28 * np.sin(2 * math.pi * 6.5 * t) * np.clip(t / 0.3, 0, 1)
        ph = 2 * math.pi * np.cumsum(f0) / SR
        w = np.zeros(n)
        for h in range(1, 16):
            fh = f0 * h
            form = 1.0 * np.exp(-((fh - 850) / 350) ** 2) + 0.7 * np.exp(-((fh - 1350) / 450) ** 2) + 0.35 * np.exp(-((fh - 2900) / 700) ** 2)
            w += np.sin(h * ph) * form / h ** 0.35
        w = w / max(1e-6, np.abs(w).max())
        w += 0.22 * _lp(rs.uniform(-1, 1, n), np.full(n, 0.5)) * np.clip(f0 / 1000, 0.3, 1)  # aire/aspereza
        env = np.minimum(t / 0.03, 1.0) * np.exp(-np.clip(t - 0.6, 0, None) * 5.0)
        w = np.tanh(w * 2.4) * env
    elif name == "jadeo":  # inhalacion rapida de susto
        n = int(SR * 0.32)
        env = np.sin(np.linspace(0, math.pi, n)) ** 0.8
        w = _lp(rs.uniform(-1, 1, n), np.linspace(0.08, 0.35, n)) * env * 3.0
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
