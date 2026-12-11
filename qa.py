"""Control de calidad automatico de un short ya renderizado."""
import json
import re
import subprocess

import engine


def _ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True).stderr


def loudness(path):
    err = _ff(["-i", path, "-vn", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    return json.loads(m.group(0)) if m else None


def check(video, voice=None, warnings=()):
    issues = [{"level": "warn", "msg": w} for w in warnings]
    add = lambda lvl, msg: issues.append({"level": lvl, "msg": msg})
    info = engine.probe(video)
    if (info["width"], info["height"]) != (engine.W, engine.H):
        add("error", f"Resolucion {info['width']}x{info['height']}; debe ser 1080x1920.")
    dur = info["duration"]
    if dur < 5:
        add("warn", f"Dura solo {dur:.1f}s: muy corto.")
    if dur > 90:
        add("warn", f"Dura {dur:.0f}s: supera el maximo de Reels (90s).")
    if not info["has_audio"]:
        add("error", "El video no tiene audio.")
    else:
        if voice and dur < engine.probe(voice)["duration"] - 0.05:
            add("error", "La voz queda cortada: el video es mas corto que el audio.")
        ld = loudness(video)
        if ld:
            i, tp = float(ld["input_i"]), float(ld["input_tp"])
            if i < -17:
                add("warn", f"Audio bajo ({i:.0f} LUFS). Objetivo para redes: -14.")
            if i > -11:
                add("warn", f"Audio muy fuerte ({i:.0f} LUFS).")
            if tp > -0.5:
                add("warn", f"Posible saturacion (pico {tp:.1f} dB).")
    err = _ff(["-i", video, "-an", "-vf", "blackdetect=d=0.4:pix_th=0.04,freezedetect=n=-55dB:d=2.6", "-f", "null", "-"])
    for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err):
        add("warn", f"Pantalla negra entre {float(a):.1f}s y {float(b):.1f}s.")
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", err)]
    durs = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", err)]
    for k, st in enumerate(starts):
        du = durs[k] if k < len(durs) else max(dur - st, 0)  # congelado hasta el final
        add("warn", f"Imagen congelada {du:.1f}s desde {st:.1f}s (faltan clips o son cortos).")
    return {"ok": not any(i["level"] == "error" for i in issues), "issues": issues,
            "visual_checklist": [
                "Titulo y subtitulos completos, sin cortar en los bordes",
                "Texto legible sobre el fondo (contraste suficiente)",
                "Nada importante tapado por subtitulos ni por la interfaz (arriba 12%, abajo 20%)",
                "El sujeto del video esta bien encuadrado en vertical",
                "Los primeros 2 segundos tienen gancho visual",
                "Color y brillo coherentes entre clips"]}


def audio_check(video):
    """Analisis de audio de un video: sonoridad, pico, silencios largos y recortes. Para el subagente short-audio."""
    info = engine.probe(video)
    if not info["has_audio"]:
        return {"ok": False, "issues": [{"level": "error", "msg": "El video no tiene audio."}]}
    issues, add = [], lambda l, m: issues.append({"level": l, "msg": m})
    ld = loudness(video) or {}
    lufs, tp, lra = (float(ld.get(k, 0)) for k in ("input_i", "input_tp", "input_lra"))
    if lufs < -17:
        add("warn", f"Volumen general bajo ({lufs:.1f} LUFS): objetivo -14 (subir voz o bajar fondo).")
    if lufs > -11:
        add("warn", f"Volumen general muy alto ({lufs:.1f} LUFS).")
    if tp > -1.0:
        add("warn", f"Pico {tp:.1f} dBTP: riesgo de distorsion en plataformas (objetivo <= -1.5).")
    if lra > 15:
        add("warn", f"Rango dinamico alto ({lra:.0f} LU): voz y fondo muy desiguales.")
    err = _ff(["-i", video, "-vn", "-af", "silencedetect=n=-45dB:d=1.2", "-f", "null", "-"])
    sil = [(float(a), float(b)) for a, b in re.findall(r"silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)", err)]
    for a, b in sil:
        add("warn", f"Silencio de {b - a:.1f}s desde {a:.1f}s.")
    err = _ff(["-i", video, "-vn", "-af", "astats=metadata=0:reset=0", "-f", "null", "-"])
    m = re.search(r"Overall[\s\S]*?Peak level dB:\s*(-?[\d.]+)", err)
    peak = float(m.group(1)) if m else None
    if peak is not None and peak > -0.3:
        add("warn", f"Pico de muestra {peak:.1f} dB: posible recorte.")
    return {"ok": not any(i["level"] == "error" for i in issues), "lufs": round(lufs, 1), "true_peak_db": round(tp, 1),
            "lra": round(lra, 1), "peak_db": peak, "silencios": sil, "issues": issues,
            "objetivo": "-14 LUFS integrado, pico real <= -1.5 dBTP, voz claramente por encima de musica y efectos"}
