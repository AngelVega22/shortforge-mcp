"""Musica de fondo sintetizada (sin derechos, sin internet) en varios estilos para reels:

  motivacional  piano en arpegio + pad + pulso que va creciendo (el clasico de frases de superacion)
  epica         drone grave, pad que sube, timbales y riser (cine / superacion intensa)
  calma         pad suave + campanitas (meditacion, mente, olas)
  lofi          acordes jazz suaves, bombo flojo y ruido de vinilo (estudio, enfoque)
  upbeat / dark groove con bombo y palmas (scenes.groove)

Tambien puedes usar TU musica: pon .mp3/.wav en la carpeta `music/` (del proyecto o de shortforge) y pasa su nombre.
"""
import math
import os

import numpy as np

import scenes

SR = scenes.SR
STYLES = {
    "motivacional": "piano + pad, pulso creciente; superacion y frases",
    "epica": "drone, timbales y riser; cine, intensidad",
    "calma": "pad y campanitas; mente, olas, meditacion",
    "lofi": "acordes suaves y vinilo; enfoque, estudio",
    "upbeat": "groove alegre con palmas; trends y memes",
    "dark": "groove oscuro; misterio, datos curiosos",
}
HERE = os.path.dirname(os.path.abspath(__file__))
LIB_DIRS = lambda folder: [os.path.join(folder, "music"), os.path.join(HERE, "music"), os.path.join(os.path.expanduser("~"), ".shortforge", "music")]
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac")

# progresion C - G - Am - F (frecuencias de la fundamental, tercera y quinta)
CH = [(130.81, 164.81, 196.0), (98.0, 123.47, 146.83), (110.0, 130.81, 164.81), (87.31, 110.0, 130.81)]
CH_MIN = [(110.0, 130.81, 164.81), (87.31, 110.0, 130.81), (130.81, 155.56, 196.0), (98.0, 123.47, 146.83)]


def _t(d):
    return np.arange(int(SR * d)) / SR


def _add(out, t, seg):
    i = int(t * SR)
    seg = seg[:max(0, len(out) - i)]
    out[i:i + len(seg)] += seg


def _pad(freqs, dur, amp=0.12, vib=0.0):
    t = _t(dur)
    w = np.zeros_like(t)
    for f in freqs:
        for det in (-0.004, 0.0, 0.004):
            ff = f * (1 + det)
            w += np.sin(2 * math.pi * ff * t + vib * np.sin(t * 5)) + 0.35 * np.sin(2 * math.pi * 2 * ff * t) + 0.12 * np.sin(2 * math.pi * 3 * ff * t)
    env = np.minimum(1, t / 0.9) * np.minimum(1, (dur - t) / 0.9)
    return w / (len(freqs) * 3) * env * amp


def _pluck(f, dur=0.9, amp=0.2):
    t = _t(dur)
    w = (np.sin(2 * math.pi * f * t) + 0.5 * np.sin(2 * math.pi * 2 * f * t) * np.exp(-t * 6) + 0.2 * np.sin(2 * math.pi * 3 * f * t) * np.exp(-t * 9))
    return w * np.exp(-t * 3.6) * amp * np.minimum(1, t / 0.004)


def _strings(freqs, dur, amp=0.2):
    """Cuerdas: sierra suavizada (armonicos 1-6) con ataque lento y vibrato; suena a 'orquesta' que sube."""
    t = _t(dur)
    w = np.zeros_like(t)
    for f in freqs:
        for det in (-0.006, 0.0, 0.006):
            ph = 2 * math.pi * f * (1 + det) * t + 0.35 * np.sin(2 * math.pi * 5.2 * t)
            for h in range(1, 7):
                w += np.sin(ph * h) / (h ** 1.15)
    env = np.minimum(1, t / 0.7) * np.minimum(1, (dur - t) / 0.5)
    return w / (len(freqs) * 3) * env * amp


def _piano_chord(freqs, dur=1.6, amp=0.2):
    out = np.zeros(int(SR * dur))
    for k, f in enumerate(freqs):
        seg = _pluck(f, dur, amp / len(freqs) * 2.2)
        out[:len(seg)] += seg
    return out


def _bass(f, dur=0.5, amp=0.42):
    t = _t(dur)
    return (np.sin(2 * math.pi * f * t) + 0.35 * np.sin(2 * math.pi * 2 * f * t)) * np.exp(-t * 2.2) * np.minimum(1, t / 0.01) * amp


def _snare(amp=0.5):
    t = _t(0.2)
    r = np.random.RandomState(8)
    return (r.uniform(-1, 1, len(t)) * 0.7 + np.sin(2 * math.pi * 190 * t) * 0.5) * np.exp(-t * 20) * amp


def _hat(amp=0.18):
    t = _t(0.06)
    r = np.random.RandomState(9)
    return np.diff(r.uniform(-1, 1, len(t) + 1)) * np.exp(-t * 90) * amp


def _riser(dur, amp=0.25):
    t = _t(dur)
    r = np.random.RandomState(4)
    n = r.uniform(-1, 1, len(t))
    sweep = np.sin(2 * math.pi * (200 + 1800 * (t / dur) ** 2) * t)
    return (n * 0.5 + sweep * 0.5) * (t / dur) ** 2.2 * amp


def _kick(amp=0.8):
    t = _t(0.25)
    return np.sin(2 * math.pi * (45 + 80 * np.exp(-t * 28)) * t) * np.exp(-t * 12) * amp


def _tim(amp=0.9):
    t = _t(0.9)
    return np.sin(2 * math.pi * (62 + 40 * np.exp(-t * 6)) * t) * np.exp(-t * 4.2) * amp + np.random.RandomState(3).uniform(-1, 1, len(t)) * np.exp(-t * 20) * 0.1


def _finish(out, dur, path, peak=0.85):
    n = int(SR * dur)
    out = out[:n]
    fi, fo = int(SR * 1.2), int(SR * 2.0)
    out[:fi] *= np.linspace(0, 1, fi)
    out[-fo:] *= np.linspace(1, 0, fo)
    out = out / max(1e-6, np.abs(out).max()) * peak
    scenes._wav(path, out)
    return path


def make(style, dur, path):
    """Genera `dur` segundos de musica del estilo `style` en `path` (wav). Devuelve la ruta."""
    dur = float(dur)
    n = int(SR * (dur + 3))
    out = np.zeros(n)
    if style in ("upbeat", "dark"):
        return scenes.groove(dur, path, bpm=104 if style == "upbeat" else 90, mood=style)
    rs = np.random.RandomState(1)
    if style == "epica":
        bpm, chords = 76, CH_MIN
    elif style == "calma":
        bpm, chords = 60, CH
    elif style == "lofi":
        bpm, chords = 78, CH_MIN
    else:
        bpm, chords = 108, CH
    beat = 60 / bpm
    bar = beat * 4
    nb = int(dur / bar) + 2
    for b in range(nb):
        t0 = b * bar
        r, th, fi = chords[b % 4]
        prog = min(1.0, t0 / max(dur * 0.55, 1))  # intensidad que crece
        if style == "motivacional":
            # estructura: bar 0-1 intro (piano + cuerdas) | 2-3 entra bajo y bombo | 4+ DROP: bateria completa, melodia y cuerdas arriba
            drop = 4
            _add(out, t0, _strings((r * 2, th * 2, fi * 2), bar + 0.4, 0.16 + 0.16 * min(prog * 1.5, 1) + (0.08 if b >= drop else 0)))
            _add(out, t0, _piano_chord((r * 2, th * 2, fi * 2), 1.9, 0.5))
            _add(out, t0 + 2 * beat, _piano_chord((th * 2, fi * 2, r * 4), 1.7, 0.4))
            for k in range(8):  # arpegio de piano
                f = (r * 4, th * 4, fi * 4, th * 4, r * 4, fi * 4, th * 4, fi * 8)[k]
                _add(out, t0 + k * beat / 2, _pluck(f, 0.7, 0.10 + 0.08 * prog))
            if b >= 2:
                for k in range(4):
                    _add(out, t0 + k * beat, _bass(r, beat * 0.95, 0.45))
                    _add(out, t0 + k * beat, _kick(0.55 + 0.3 * prog))
            if b >= drop:
                for k in (1, 3):
                    _add(out, t0 + k * beat, _snare(0.55))
                for k in range(8):
                    _add(out, t0 + k * beat / 2 + (0.0 if k % 2 == 0 else 0.015), _hat(0.2 if k % 2 else 0.12))
                mel = (fi * 4, th * 4, r * 4, th * 4)  # melodia simple y memorable (notas del acorde)
                for k in range(4):
                    _add(out, t0 + k * beat, _pluck(mel[(k + b) % 4] * 2, 0.9, 0.16))
            if b == drop - 1:  # golpe de entrada: riser + redoble antes del drop
                _add(out, t0, _riser(bar, 0.3))
            if (b + 1) % 4 == 0 and b >= drop:  # redoble al final de cada 4 compases
                for k in range(4):
                    _add(out, t0 + 3 * beat + k * beat / 4, _snare(0.3 + 0.1 * k))
        elif style == "epica":
            _add(out, t0, _pad((r / 2, th / 2, fi / 2), bar + 1.0, 0.30, vib=0.3))
            _add(out, t0, _pad((r * 2, fi * 2), bar + 1.0, 0.07 + 0.12 * prog, vib=0.4))
            _add(out, t0, _tim(0.5 + 0.5 * prog))
            if b % 2 == 1:
                _add(out, t0 + beat * 2, _tim(0.5))
            if b == nb - 3:  # riser
                tt = _t(bar)
                _add(out, t0, rs.uniform(-1, 1, len(tt)) * (tt / bar) ** 2 * 0.2)
        elif style == "calma":
            _add(out, t0, _pad((r, th, fi), bar + 1.2, 0.26, vib=0.2))
            if b % 2 == 0:
                _add(out, t0 + beat, _pluck(fi * 4, 1.6, 0.10))
                _add(out, t0 + beat * 2.5, _pluck(th * 4, 1.6, 0.07))
        else:  # lofi
            _add(out, t0, _pad((r, th * 1.0, fi, r * 1.5), bar + 0.5, 0.17))
            for k in (0, 2):
                _add(out, t0 + k * beat + (0.06 if k else 0), _kick(0.45))
            for k in (1, 3):
                _add(out, t0 + k * beat, rs.uniform(-1, 1, int(SR * 0.12)) * np.exp(-_t(0.12) * 26) * 0.16)
            for k in range(8):
                if rs.rand() > 0.45:
                    _add(out, t0 + k * beat / 2 + (0.03 if k % 2 else 0), _pluck((r * 4, th * 4, fi * 4)[rs.randint(3)], 0.5, 0.07))
    if style == "lofi":
        out += rs.uniform(-1, 1, n) * 0.012  # vinilo
    return _finish(out, dur, path)


# Pistas REALES libres (Kevin MacLeod, incompetech.com, CC BY 4.0: se puede usar en videos monetizados con atribucion).
TRACKS = {
    "inspired": ("Inspired", "uplifting electronica; motivacional, emprendimiento"),
    "heroic age": ("Heroic Age", "orquestal heroica; superacion epica"),
    "crossing the chasm": ("Crossing the Chasm", "ambiental esperanzada; reflexion, mente"),
    "dreams become real": ("Dreams Become Real", "cuerdas suaves, new age; suenos, calma"),
    "impact moderato": ("Impact Moderato", "cinematica seria; datos, intensidad"),
    "carefree": ("Carefree", "alegre y ligera; humor, trends"),
    "sneaky snitch": ("Sneaky Snitch", "pizzicato juguetón; humor, memes, travesura"),
    "wallpaper": ("Wallpaper", "ligera y amable; educativo, tips"),
    "bossa antigua": ("Bossa Antigua", "bossa nova tranquila; relajado, servicio"),
}
ATTRIB = 'Musica: "{t}" de Kevin MacLeod (incompetech.com), licencia Creative Commons Atribucion 4.0 (http://creativecommons.org/licenses/by/4.0/)'


def download(key, folder=""):
    """Descarga una pista de TRACKS a music/ (junto a shortforge) con su archivo de atribucion. Devuelve la ruta o None."""
    import urllib.parse
    import urllib.request
    k = key.lower().strip().replace("_", " ")
    if k not in TRACKS:
        return None
    title = TRACKS[k][0]
    d = os.path.join(HERE, "music")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, title.replace(" ", "_") + ".mp3")
    if not os.path.exists(path):
        try:
            url = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/" + urllib.parse.quote(title) + ".mp3"
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "shortforge"}), timeout=120) as r, open(path, "wb") as fh:
                fh.write(r.read())
        except Exception:
            if os.path.exists(path):
                os.remove(path)
            return None
    open(path + ".txt", "w", encoding="utf-8").write(ATTRIB.format(t=title))
    return path


def attribution(path):
    p = (path or "") + ".txt"
    return open(p, encoding="utf-8").read().strip() if path and os.path.exists(p) else ""


def list_library(folder):
    out = []
    for d in LIB_DIRS(folder):
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.lower().endswith(AUDIO_EXT):
                    out.append(os.path.join(d, f))
    return out


def resolve(music, folder, dur):
    """music: None | 'none' | ruta | nombre en la libreria | estilo | {'style':..} | {'file':..}.
    Devuelve (ruta_o_None, descripcion)."""
    if isinstance(music, dict):
        music = music.get("file") or music.get("style")
    if not music:
        return None, "auto"
    m = str(music).strip()
    if m.lower() in ("none", "ninguna", "sin musica", "silencio"):
        return None, "sin musica"
    for cand in (m, os.path.join(folder, m)):
        if os.path.isfile(cand):
            return os.path.abspath(cand), "tu archivo"
    lib = list_library(folder)
    hit = [p for p in lib if m.lower() in os.path.basename(p).lower()]
    if hit:
        for k, (title, _d) in TRACKS.items():  # pistas del catalogo: asegura el archivo de atribucion
            if os.path.basename(hit[0]).lower().startswith(title.lower().replace(" ", "_")) and not os.path.exists(hit[0] + ".txt"):
                open(hit[0] + ".txt", "w", encoding="utf-8").write(ATTRIB.format(t=title))
        return hit[0], "libreria"
    got = download(m)  # pistas reales del catalogo (Kevin MacLeod): se bajan la primera vez
    if got:
        return got, "pista real (Kevin MacLeod, CC BY 4.0: pide atribucion)"
    key = m.lower().replace("é", "e").replace("í", "i").replace("á", "a")
    alias = {"motivational": "motivacional", "epic": "epica", "calm": "calma", "chill": "calma", "relax": "calma"}
    key = alias.get(key, key)
    if key in STYLES:
        path = os.path.join(folder, f"_musica_{key}.wav")
        make(key, dur + 1, path)
        return path, f"sintetizada ({key})"
    return None, f"no encontre '{m}' (pistas reales: {', '.join(TRACKS)}; estilos sintetizados: {', '.join(STYLES)}; o pon tu archivo en music/)"
