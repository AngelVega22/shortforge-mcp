"""Analizador de videos de referencia (local, sin APIs ni claves).

Dado un video (mp4) que el usuario pasa como referencia, saca su "ficha" de estilo y ritmo:
  - tecnica: duracion, resolucion, fps
  - cortes: tiempos de cambio de plano y duracion media (ritmo visual)
  - voz: transcripcion con tiempos (Whisper local), palabras por segundo, pausas, gancho (primeros 3 s)
  - audio: sonoridad (LUFS), musica (BPM aproximado) y nivel relativo musica/voz
  - efectos: golpes/whooshes/dings detectados fuera de la voz, con su tiempo
  - paleta: colores dominantes por plano; hoja de fotogramas para MIRARLA (Read)
  - voz_ref: el tramo de voz mas limpio (wav) por si el usuario quiere usarlo como muestra
Luego `plantilla()` arma un esqueleto de spec para make_reel que copia el RITMO (duracion y nº de palabras por escena, efectos, volumen de
musica, pausas, subtitulos) con un TEMA NUEVO que el usuario elige. Copia estructura y estilo, nunca el guion ni las imagenes del original.

Voz: una muestra sacada de un video SOLO se usa para clonar si la voz es del usuario o tiene permiso de su dueno.
"""
import json
import math
import os
import re
import subprocess
import wave

import numpy as np

SR = 16000
CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "referencias")


def _run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def _probe(path):
    r = _run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration", "-of", "json", path])
    j = json.loads(r.stdout or "{}")
    st = (j.get("streams") or [{}])[0]
    num, den = (st.get("r_frame_rate") or "30/1").split("/")
    return {"duracion": round(float(j.get("format", {}).get("duration", 0)), 2), "ancho": st.get("width"), "alto": st.get("height"),
            "fps": round(float(num) / max(float(den), 1), 2)}


def _audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def cortes(path, umbral=0.1):
    """Tiempos (s) de cambio de plano con el detector de escena de ffmpeg."""
    r = _run(["ffmpeg", "-i", path, "-vf", f"select='gt(scene,{umbral})',showinfo", "-an", "-f", "null", "-"])
    ts = [round(float(m), 2) for m in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    out = []
    for t in sorted(set(ts)):  # una transicion (fundido/slide) dispara varios fotogramas seguidos: cuenta como UN corte
        if not out or t - out[-1] > 0.6:
            out.append(t)
    return out


def _bpm(x):
    """BPM aproximado por autocorrelacion de la envolvente de energia en graves/medios. (valor, confianza 0..1)."""
    if len(x) < SR * 4:
        return None, 0.0
    hop = 512
    n = (len(x) - 1024) // hop
    frames = np.lib.stride_tricks.sliding_window_view(x, 1024)[::hop][:n]
    mag = np.abs(np.fft.rfft(frames * np.hanning(1024), axis=1))[:, 1:120]  # ~0-1.8 kHz
    flux = np.maximum(np.diff(np.log1p(mag * 30), axis=0), 0).sum(axis=1)
    flux = flux - flux.mean()
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    fps = SR / hop
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 60)
    if hi >= len(ac) or lo >= hi:
        return None, 0.0
    seg = ac[lo:hi]
    k = int(np.argmax(seg)) + lo
    return round(60 * fps / k, 1), round(float(max(0.0, min(1.0, ac[k] / (ac[0] + 1e-9) * 2))), 2)


def _efectos(x, palabras):
    """Golpes de energia FUERA de la voz: (t, tipo). tipo por centroide espectral: boom (grave), ding (tonal agudo), whoosh/hus (ruido)."""
    hop = int(SR * 0.01)
    n = len(x) // hop
    if n < 50:
        return []
    fr = x[:n * hop].reshape(n, hop)
    e = np.sqrt((fr ** 2).mean(axis=1) + 1e-12)
    voz = np.zeros(n, bool)
    for w in palabras:
        voz[int(w["s"] * 100):int(w["e"] * 100) + 8] = True
    base = np.median(e[~voz]) if (~voz).sum() > 20 else np.median(e)
    out, ult = [], -1.0
    for i in range(2, n - 2):
        if voz[i] or e[i] < max(base * 3.2, 0.02) or e[i] < e[i - 1] or e[i] < e[i + 1]:
            continue
        t = i / 100
        if t - ult < 0.35:
            continue
        seg = x[max(0, i * hop - 800):i * hop + 3200]
        sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        fq = np.fft.rfftfreq(len(seg), 1 / SR)
        cen = float((sp * fq).sum() / (sp.sum() + 1e-9))
        plano = float(np.exp(np.log(sp + 1e-9).mean()) / (sp.mean() + 1e-9))  # ~1 ruido, ~0 tonal
        tipo = "boom" if cen < 700 else ("whoosh" if plano > 0.25 and cen > 1500 else "ding" if plano < 0.12 else "pop")
        out.append({"t": round(t, 2), "tipo": tipo, "fuerza": round(float(e[i] / (base + 1e-9)), 1)})
        ult = t
    return out[:40]


def _lufs(path):
    r = _run(["ffmpeg", "-i", path, "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def _colores(path, tiempos):
    cols = []
    for t in tiempos:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf", "scale=16:28", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True).stdout
        if len(raw) >= 16 * 28 * 3:
            a = np.frombuffer(raw[:16 * 28 * 3], np.uint8).reshape(-1, 3)
            cols.append([int(v) for v in a.mean(axis=0)])
    return cols


def _voz_ref(x, palabras, dst):
    """Tramo de voz de 6-14 s con mas relacion voz/resto y sin pausas largas. Devuelve (ruta, t0, t1) o None."""
    if len(palabras) < 8:
        return None
    mejor = None
    i = 0
    while i < len(palabras):
        j = i
        while j + 1 < len(palabras) and palabras[j + 1]["s"] - palabras[j]["e"] < 0.6 and palabras[j + 1]["e"] - palabras[i]["s"] <= 14:
            j += 1
        dur = palabras[j]["e"] - palabras[i]["s"]
        if dur >= 6:
            seg = x[int(palabras[i]["s"] * SR):int(palabras[j]["e"] * SR)]
            ds = float(np.sqrt((seg ** 2).mean()))
            if mejor is None or dur * ds > mejor[0]:
                mejor = (dur * ds, palabras[i]["s"], palabras[j]["e"])
        i = j + 1
    if not mejor:
        return None
    _, a, b = mejor
    seg = x[int(a * SR):int(b * SR)]
    seg = seg / max(1e-6, np.abs(seg).max()) * 0.9
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with wave.open(dst, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((seg * 32767).astype("<i2").tobytes())
    return dst, round(a, 2), round(b, 2)


def analizar(path, nombre=None, umbral_corte=0.1, con_voz=True):
    """Devuelve la ficha del video y la guarda en referencias/<nombre>/ficha.json (+ hoja.png y voz_ref.wav)."""
    nombre = nombre or re.sub(r"[^a-zA-Z0-9_-]+", "_", os.path.splitext(os.path.basename(path))[0])
    carpeta = os.path.join(CARPETA, nombre)
    os.makedirs(carpeta, exist_ok=True)
    f = {"nombre": nombre, "origen": os.path.basename(path), **_probe(path)}
    dur = f["duracion"]
    ts = cortes(path, umbral_corte)
    lim = [0.0] + ts + [dur]
    planos = [round(b - a, 2) for a, b in zip(lim[:-1], lim[1:]) if b - a > 0.05]
    f["cortes"] = ts
    f["planos"] = planos
    f["ritmo_visual"] = {"n_planos": len(planos), "plano_medio_s": round(float(np.mean(planos)), 2) if planos else dur,
                         "plano_corto_s": min(planos) if planos else dur, "cortes_por_10s": round(len(ts) / max(dur, 1) * 10, 1)}
    x = _audio(path)
    palabras = []
    if con_voz and len(x) > SR:
        try:
            import server
            palabras = server.transcribe_words(path)
        except Exception as e:  # sin whisper: se analiza el resto igual
            f["aviso_voz"] = f"sin transcripcion: {e}"
    habla = sum(w["e"] - w["s"] for w in palabras)
    pausas = [round(b["s"] - a["e"], 2) for a, b in zip(palabras[:-1], palabras[1:]) if b["s"] - a["e"] > 0.25]
    f["voz"] = {"palabras": len(palabras), "palabras_por_s": round(len(palabras) / max(dur, 1), 2), "palabras_por_s_hablando": round(len(palabras) / max(habla, 0.1), 2),
                "pausa_media_s": round(float(np.mean(pausas)), 2) if pausas else 0.0, "pausas_largas": sum(1 for p in pausas if p > 0.6),
                "gancho_3s": " ".join(w["w"] for w in palabras if w["s"] < 3.0), "texto": " ".join(w["w"] for w in palabras)}
    f["palabras"] = [{"w": w["w"], "s": round(w["s"], 2), "e": round(w["e"], 2)} for w in palabras]
    bpm, conf = _bpm(x)
    f["audio"] = {"lufs": _lufs(path), "bpm": bpm, "bpm_confianza": conf}
    voz_mask = np.zeros(len(x), bool)
    for w in palabras:
        voz_mask[int(w["s"] * SR):int(w["e"] * SR)] = True
    if voz_mask.any() and (~voz_mask).sum() > SR:
        rv = float(np.sqrt((x[voz_mask] ** 2).mean()))
        rr = float(np.sqrt((x[~voz_mask] ** 2).mean()))
        f["audio"]["musica_vs_voz_db"] = round(20 * math.log10((rr + 1e-9) / (rv + 1e-9)), 1)
        f["audio"]["musica_volume_sugerido"] = round(max(0.05, min(0.35, 0.12 * 10 ** (f["audio"]["musica_vs_voz_db"] / 20) / 0.3)), 2)
    f["efectos"] = _efectos(x, palabras)
    mids = [round((a + b) / 2, 2) for a, b in zip(lim[:-1], lim[1:]) if b - a > 0.05][:14]
    f["paleta_por_plano"] = _colores(path, mids)
    try:
        import inspeccion
        inspeccion.hoja_fotogramas(path, os.path.join(carpeta, "hoja.png"), n=12, cols=6)
        f["hoja"] = os.path.join(carpeta, "hoja.png")
    except Exception as e:
        f["aviso_hoja"] = str(e)
    if palabras:
        r = _voz_ref(x, palabras, os.path.join(carpeta, "voz_ref.wav"))
        if r:
            f["voz_ref"] = {"archivo": r[0], "desde": r[1], "hasta": r[2],
                            "aviso": "Usala para clonar SOLO si la voz es tuya o tienes permiso de su dueno."}
    with open(os.path.join(carpeta, "ficha.json"), "w", encoding="utf-8") as fh:
        json.dump(f, fh, ensure_ascii=False, indent=1)
    return f


def cargar(nombre):
    with open(os.path.join(CARPETA, nombre, "ficha.json"), encoding="utf-8") as fh:
        return json.load(fh)


def plantilla(nombre_o_ficha, tema, marca="kuramente", estilo="stick"):
    """Esqueleto de spec que copia el RITMO de la referencia. Cada escena = un plano del original, con nº de palabras objetivo
    segun su duracion y la velocidad de habla. Los textos `say` hay que escribirlos (y aprobarlos) sobre el TEMA nuevo."""
    f = cargar(nombre_o_ficha) if isinstance(nombre_o_ficha, str) else nombre_o_ficha
    wps = max(f["voz"]["palabras_por_s_hablando"], 1.6) if f["voz"]["palabras"] else 2.4
    planos = f["planos"] or [f["duracion"]]
    # planos muy cortos (<1.0 s) se agrupan para que quepa una frase
    escenas, acum = [], 0.0
    for d in planos:
        acum += d
        if acum >= 1.6 or d == planos[-1]:
            escenas.append(round(acum, 2))
            acum = 0.0
    t, sc = 0.0, []
    for i, d in enumerate(escenas):
        sc.append({"estilo": estilo, "say": f"[ESCRIBIR: ~{max(2, int(round(d * wps * 0.92)))} palabras sobre '{tema}']", "dur_ref_s": d, "palabras_objetivo": max(2, int(round(d * wps * 0.92))),
                   "t_inicio_ref": round(t, 2), "funcion": "gancho" if i == 0 else "cierre" if i == len(escenas) - 1 else "desarrollo"})
        t += d
    # el motor ya pone un whoosh en cada corte: solo copiamos los efectos que NO caen en un corte
    fx = [[e["t"], e["tipo"]] for e in f["efectos"] if e["tipo"] in ("boom", "whoosh", "pop", "ding") and not (e["tipo"] == "whoosh" and any(abs(e["t"] - c) < 0.35 for c in f["cortes"]))]
    return {"referencia": f["nombre"], "tema": tema, "marca": marca, "duracion_objetivo_s": f["duracion"], "escenas": sc,
            "sfx_eventos": fx, "voice_pause": round(min(0.6, max(0.15, f["voz"]["pausa_media_s"] or 0.3)), 2),
            "music_volume": f["audio"].get("musica_volume_sugerido", 0.12), "bpm_musica": f["audio"].get("bpm"),
            "subs_palabra": bool(f["voz"]["palabras_por_s_hablando"] >= 3.3 or f["ritmo_visual"]["plano_medio_s"] < 1.3),
            "gancho_original": f["voz"]["gancho_3s"],
            "nota": "Copia ritmo, estructura y sonidos; NO el guion ni las imagenes. Escribe los `say`, apruebalos con el usuario y pasa por validar_reel."}
