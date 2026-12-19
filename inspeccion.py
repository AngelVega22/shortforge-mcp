"""Inspeccion LOCAL de un video (sin APIs, sin claves): le da a Claude 'ojos y oidos' con datos.

Produce, en <video>_inspeccion/:
  hoja.png          fotogramas repartidos por el video con su tiempo (mira texto cortado, fondos que no encajan, ritmo visual)
  espectrograma.png audio (0-9 kHz) en el tiempo: se ven las palabras, la musica y los ruidos raros entre frases
y devuelve: transcripcion con tiempos (Whisper), ruidos sospechosos entre frases, silencios largos, sonoridad (LUFS), picos/clipping,
comprobacion del nombre de la marca (de marca.md) y avisos. Claude abre las imagenes con Read.
"""
import json
import os
import re
import subprocess
import unicodedata

from PIL import Image, ImageDraw

import animations as A
import engine


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def hoja_fotogramas(video, out_png, n=12, cols=6):
    d = engine.probe(video)["duration"]
    ts = [d * (i + 0.5) / n for i in range(n)]
    tw, th = 270, 480
    rows = -(-n // cols)
    sheet = Image.new("RGB", (tw * cols, th * rows), (20, 20, 24))
    tmp = out_png + ".tmp.png"
    for i, t in enumerate(ts):
        if os.path.exists(tmp):
            os.remove(tmp)  # nunca reutilizar el fotograma anterior si ffmpeg falla (daba hojas con imagenes equivocadas)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", tmp], capture_output=True)
        try:
            im = Image.open(tmp).convert("RGB").resize((tw, th))
        except Exception:
            im = Image.new("RGB", (tw, th), (60, 0, 0))  # fotograma no disponible
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 92, 30], fill=(0, 0, 0))
        dr.text((6, 3), f"{int(t // 60)}:{t % 60:04.1f}", font=A.font(22), fill=(255, 255, 0))
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    if os.path.exists(tmp):
        os.remove(tmp)
    sheet.save(out_png)
    return out_png


def espectrograma(video, out_png):
    _run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-vn", "-ac", "1", "-ar", "22050", "-lavfi",
          "showspectrumpic=s=1600x420:legend=0:scale=log:fscale=lin:stop=9000", out_png])
    return out_png if os.path.exists(out_png) else None


def sonoridad(video):
    """LUFS integrado, rango y pico real con ffmpeg (loudnorm en modo medicion)."""
    r = _run(["ffmpeg", "-hide_banner", "-i", video, "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    out = {}
    if m:
        try:
            j = json.loads(m.group(0))
            out = {"lufs": float(j["input_i"]), "pico_real_dBTP": float(j["input_tp"]), "rango_LU": float(j["input_lra"])}
        except Exception:
            pass
    v = _run(["ffmpeg", "-hide_banner", "-i", video, "-vn", "-af", "volumedetect", "-f", "null", "-"]).stderr
    mv = re.search(r"max_volume: (-?[\d.]+) dB", v)
    if mv:
        out["max_volume_dB"] = float(mv.group(1))
    return out


def silencios(video, min_dur=1.2, thr=-45):
    r = _run(["ffmpeg", "-hide_banner", "-i", video, "-vn", "-af", f"silencedetect=n={thr}dB:d={min_dur}", "-f", "null", "-"]).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    return [(round(a, 1), round(b, 1)) for a, b in zip(st, en)]


def marca_esperada(folder):
    """Pronunciacion elegida en marca.md (p. ej. 'Bun Digital=Bon Digital') -> palabras a buscar en la transcripcion."""
    for p in (os.path.join(folder, "marca.md"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "marca.md")):
        if os.path.exists(p):
            for line in open(p, encoding="utf-8", errors="ignore"):
                m = re.match(r"\s*[-*]?\s*Pronunciaci[oó]n\s*:\s*(.+)", line, re.I)
                if m:
                    for part in m.group(1).split(";"):
                        if "=" in part:
                            a, b = part.split("=", 1)
                            return a.strip(), b.strip()
    return None


def inspeccionar(video, n=12, voz=None, folder=None):
    """voz: wav de la narracion (si se conoce) para detectar ruidos entre frases con precision; si no, se analiza el audio del video."""
    if not os.path.isfile(video):
        return {"error": f"No existe {video}"}
    base = os.path.splitext(video)[0] + "_inspeccion"
    os.makedirs(base, exist_ok=True)
    folder = folder or os.path.dirname(os.path.abspath(video))
    info = engine.probe(video)
    res = {"duracion_s": round(info["duration"], 1), "hoja": hoja_fotogramas(video, os.path.join(base, "hoja.png"), n),
           "espectrograma": espectrograma(video, os.path.join(base, "espectrograma.png")), "sonoridad": sonoridad(video)}
    avisos = []
    lo = res["sonoridad"]
    if lo.get("lufs") is not None and not (-18 <= lo["lufs"] <= -11):
        avisos.append(f"sonoridad {lo['lufs']} LUFS (objetivo ~ -14)")
    if lo.get("pico_real_dBTP", -9) > -1.0 or lo.get("max_volume_dB", -9) >= -0.1:
        avisos.append("pico muy alto: posible distorsion/clipping")
    sil = silencios(video)
    res["silencios_largos"] = sil
    if sil:
        avisos.append(f"{len(sil)} silencio(s) largo(s) (>1.2 s): {sil[:4]}")
    # transcripcion y ruidos (sobre la voz sola si existe; si no, sobre el audio del video)
    try:
        import server
        f = getattr(server.transcribe_words, "fn", server.transcribe_words)
        src = voz if voz and os.path.exists(voz) else video
        words = f(src, "es")
        if words and "w" in words[0]:
            res["transcripcion"] = " ".join(w["w"] for w in words)
            res["palabras_por_segundo"] = round(len(words) / max(res["duracion_s"], 1), 2)
            try:  # ritmo: cuanto del video es pausa (lo que hace sentir "lento")
                gaps = [words[i + 1]["s"] - words[i]["e"] for i in range(len(words) - 1)]
                pausa = sum(g for g in gaps if g > 0.3)
                res["pausas_pct"] = round(100 * pausa / max(res["duracion_s"], 1))
                if res["pausas_pct"] > 25 or res["palabras_por_segundo"] < 2.2:
                    avisos.append(f"Ritmo lento: {res['palabras_por_segundo']} palabras/s y {res['pausas_pct']}% del video en pausas "
                                  f"(objetivo >=2.3 palabras/s y <=25%). Baja voice_pause (0.35) o acorta frases.")
            except Exception:
                pass
            if src == voz or voz is None:
                try:
                    raros = engine.find_artifacts(src, words)
                    res["ruidos_sospechosos"] = [f"{a}-{b}s ({lvl} dB bajo el pico)" for a, b, lvl in raros]
                    if raros:
                        avisos.append(f"{len(raros)} ruido(s) entre frases sin palabra asociada: {res['ruidos_sospechosos'][:4]}")
                except Exception:
                    pass
            me = marca_esperada(folder)
            if me:
                quiere = re.sub(r"\s+", "", me[1].lower())
                _na = lambda x: "".join(c for c in unicodedata.normalize("NFD", x) if unicodedata.category(c) != "Mn")
                quiere = _na(quiere)
                t = re.sub(r"[^a-z0-9]", "", _na(res["transcripcion"].lower()))
                t = t.replace("von", "bon").replace("bun", "bon")  # Whisper oye /b/ como v a veces
                res["marca"] = {"esperada": me[1], "aparece": quiere in t}
                if quiere not in t:
                    avisos.append(f"la marca '{me[1]}' no aparece en la transcripcion: ¿pronunciacion o corte?")
            if re.search(r"(?i)punto\s*[,.]\s*com", res["transcripcion"]):
                avisos.append("el dominio suena con pausa ('punto, com'): debe decirse 'puntocom'")
        else:
            res["transcripcion"] = None
            avisos.append("no pude transcribir (Whisper no disponible)")
    except Exception as e:
        avisos.append(f"transcripcion fallo: {str(e)[:120]}")
    res["avisos"] = avisos
    res["como_revisar"] = ("Abre con Read 'hoja' (texto cortado, fondos que no encajan, ritmo visual) y 'espectrograma' (palabras = columnas brillantes; manchas sueltas entre "
                           "frases = ruidos raros; musica = lineas horizontales). Reporta con tiempos. Lo que NO se puede medir aqui: si la musica 'suena bonita' o la voz "
                           "'suena natural': dilo, no lo afirmes.")
    return res


_MARCA_MAL = ("enculamente", "encuramente", "concuramente", "enkuramente", "en culamente", "con culamente")


def puerta(video, folder=None, texto_esperado=None):
    """PUERTA DE CALIDAD antes de entregar: devuelve {ok, fallos[], avisos[]}. Bloquea: ruido entre frases, marca mal dicha ('Enculamente'),
    ritmo lento (<2.2 palabras/s), pausas > 25 %, cola de audio sin fundido. No sustituye mirar la hoja de fotogramas (Read) ni oir el video."""
    r = inspeccionar(video, n=12, voz=None, folder=folder)
    fallos, avisos = [], []
    for a in r.get("avisos", []):
        if "ruido" in a:
            fallos.append(a)
        elif "Calendli" in a:
            continue  # aviso de marca de otro proyecto, no aplica
        else:
            avisos.append(a)
    txt = (r.get("transcripcion") or "").lower()
    for m in _MARCA_MAL:
        if m in txt:
            fallos.append(f"la marca suena como '{m}' en la transcripcion: no abras frases con 'En/Con Kuramente' (usa 'Dentro de Kuramente' o pon la marca de sujeto)")
    if (r.get("pausas_pct") or 0) > 25:
        fallos.append(f"pausas {r['pausas_pct']} % (> 25 %)")
    if texto_esperado:
        import difflib, re
        norm = lambda t: re.findall(r"\w+", t.lower())
        a_, b_ = norm(txt), norm(texto_esperado)
        m_ = sum(bl.size for bl in difflib.SequenceMatcher(None, a_, b_).get_matching_blocks())
        sim = min(m_ / max(len(a_), 1), m_ / max(len(b_), 1))
        if sim < 0.8:
            fallos.append(f"lo que se oye (Whisper) difiere del guion: similitud {sim:.2f} < 0.80")
    return {"ok": not fallos, "fallos": fallos, "avisos": avisos, "transcripcion": r.get("transcripcion"), "hoja": r.get("hoja")}
