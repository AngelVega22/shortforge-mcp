"""Ver y escuchar un video con Gemini (API de Google AI): imagen + AUDIO + texto en pantalla.

Sirve para revisar los videos que genera shortforge (ruidos raros, pronunciacion, musica, texto cortado, ritmo, coherencia).
Necesita una clave GRATIS de Google AI Studio (https://aistudio.google.com/apikey): variable GEMINI_API_KEY, `set_gemini_key`, o
la credencial de la sesion (en sesiones en la nube el proxy la inyecta). Los videos se bajan a 540p para ir en la peticion (<20 MB).
"""
import base64
import json
import os
import subprocess
import tempfile
import urllib.error
import urllib.request

CONF = os.path.join(os.path.expanduser("~"), ".shortforge.json")
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MODELS = ("gemini-2.5-flash", "gemini-flash-latest", "gemini-2.0-flash")
MAX_INLINE = 19 * 1024 * 1024

REVISION = """Eres un critico de videos verticales para Reels/TikTok (espanol). MIRA y ESCUCHA el video completo y responde en espanol, breve y concreto, con tiempos (mm:ss):
1. AUDIO DE LA VOZ: ¿se entiende todo? ¿hay ruidos raros, respiros, balbuceos, clics, eco o cortes entre frases? Lista cada uno con su tiempo.
2. PRONUNCIACION: transcribe literalmente como se oye el nombre de la marca y el dominio ("Bon Digital", "puntocom") y di si suena natural o con pausas raras.
3. RITMO DE LA VOZ: ¿apurada, lenta, monotona? ¿las pausas entre frases son naturales?
4. MUSICA: ¿se oye?, ¿tapa la voz?, ¿combina con el mensaje?, ¿suena bien o artificial? ¿hay sonidos de fondo que no deberian estar?
5. IMAGEN: texto cortado o ilegible, imagenes que no tienen que ver con lo que se dice (con tiempo), saltos raros, partes aburridas.
6. MENSAJE: ¿es concreto o generico? ¿el gancho de los primeros 3 s funciona? ¿el cierre pide UNA accion clara?
7. VEREDICTO: APROBADO o REPROBADO + los 3 cambios mas importantes (exactos)."""


def get_key():
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    if not k and os.path.exists(CONF):
        try:
            k = json.load(open(CONF, encoding="utf-8")).get("gemini_key", "")
        except Exception:
            pass
    return k.strip()


def save_key(key):
    conf = {}
    if os.path.exists(CONF):
        try:
            conf = json.load(open(CONF, encoding="utf-8"))
        except Exception:
            conf = {}
    conf["gemini_key"] = key.strip()
    json.dump(conf, open(CONF, "w", encoding="utf-8"))


def _shrink(path, workdir):
    """Version ligera (540x960, 24 fps) para que quepa en la peticion."""
    out = os.path.join(workdir, "para_gemini.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", "scale=-2:960:flags=bicubic,fps=24", "-c:v", "libx264", "-crf", "30",
                    "-preset", "veryfast", "-c:a", "aac", "-b:a", "96k", "-ac", "1", "-movflags", "+faststart", out], check=True)
    if os.path.getsize(out) > MAX_INLINE:  # aun grande: mas compresion
        out2 = os.path.join(workdir, "para_gemini2.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", "scale=-2:640,fps=15", "-c:v", "libx264", "-crf", "34",
                        "-preset", "veryfast", "-c:a", "aac", "-b:a", "64k", "-ac", "1", "-movflags", "+faststart", out2], check=True)
        out = out2
    return out


def build_request(video_path, pregunta):
    with open(video_path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode()
    return {"contents": [{"parts": [{"inline_data": {"mime_type": "video/mp4", "data": b64}}, {"text": pregunta or REVISION}]}],
            "generationConfig": {"temperature": 0.2}}


def analizar(video, pregunta="", model=""):
    """Devuelve {"respuesta": texto, "modelo": ...} o {"error": ...}."""
    if not os.path.isfile(video):
        return {"error": f"No existe {video}"}
    key = get_key() or "clave-inyectada-por-el-proxy"  # en sesiones en la nube el proxy pone la credencial real
    with tempfile.TemporaryDirectory() as wd:
        small = _shrink(video, wd)
        body = json.dumps(build_request(small, pregunta)).encode()
        last = ""
        for m in ([model] if model else list(MODELS)):
            req = urllib.request.Request(API.format(model=m), data=body, method="POST",
                                         headers={"Content-Type": "application/json", "x-goog-api-key": key, "User-Agent": "shortforge"})
            try:
                data = json.load(urllib.request.urlopen(req, timeout=300))
            except urllib.error.HTTPError as e:
                txt = e.read().decode("utf-8", "ignore")[:400]
                last = f"{m}: HTTP {e.code} {txt}"
                if e.code in (401, 403):
                    return {"error": "Gemini rechazo la clave (HTTP %d). Crea una gratis en https://aistudio.google.com/apikey y guardala con set_gemini_key o GEMINI_API_KEY. %s" % (e.code, txt)}
                continue
            except Exception as e:
                last = f"{m}: {str(e)[:200]}"
                continue
            try:
                parts = data["candidates"][0]["content"]["parts"]
                return {"respuesta": "".join(p.get("text", "") for p in parts), "modelo": m}
            except Exception:
                last = f"{m}: respuesta sin texto: {json.dumps(data)[:300]}"
        return {"error": "No pude analizar el video con Gemini. " + last}
