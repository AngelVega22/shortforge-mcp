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
        bpm, chords = 100, CH
    beat = 60 / bpm
    bar = beat * 4
    nb = int(dur / bar) + 2
    for b in range(nb):
        t0 = b * bar
        r, th, fi = chords[b % 4]
        prog = min(1.0, t0 / max(dur * 0.55, 1))  # intensidad que crece
        if style == "motivacional":
            _add(out, t0, _pad((r, th, fi), bar + 0.6, 0.20))
            _add(out, t0, _pluck(r / 2, 1.4, 0.34))
            for k in range(8):  # arpegio de piano
                f = (r * 2, th * 2, fi * 2, th * 4)[k % 4] * (2 if k >= 4 and prog > 0.4 else 1)
                _add(out, t0 + k * beat / 2, _pluck(f, 0.8, 0.11 + 0.1 * prog))
            if b >= 2:
                for k in range(4):
                    _add(out, t0 + k * beat, _kick(0.34 + 0.42 * prog))
                    if k in (1, 3) and prog > 0.35:
                        _add(out, t0 + k * beat, rs.uniform(-1, 1, int(SR * 0.1)) * np.exp(-_t(0.1) * 30) * 0.18 * prog)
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
        return hit[0], "libreria"
    key = m.lower().replace("é", "e").replace("í", "i").replace("á", "a")
    alias = {"motivational": "motivacional", "epic": "epica", "calm": "calma", "chill": "calma", "relax": "calma"}
    key = alias.get(key, key)
    if key in STYLES:
        path = os.path.join(folder, f"_musica_{key}.wav")
        make(key, dur + 1, path)
        return path, f"sintetizada ({key})"
    return None, f"no encontre '{m}' (estilos: {', '.join(STYLES)}; o pon tu archivo en music/)"
