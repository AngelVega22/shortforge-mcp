"""shortforge: MCP para crear videos cortos verticales (Reels / TikTok / Shorts).

Flujo recomendado (1 llamada):  make_short(folder, script, title, style)
"""
import os
import shutil
import subprocess
import sys

from mcp.server.fastmcp import FastMCP

import engine
import qa

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
VOICE_NAMES = ("voz", "voice", "muestra", "short_")

mcp = FastMCP("shortforge", instructions=(
    "Crea videos cortos verticales 9:16 desde una carpeta de clips. Flujo: "
    "0) si algo falla, llama check_setup (dice exactamente que falta); 1) list_workspace(folder) para ver clips/audios; 2) escribe el guion (si el usuario no lo dio) "
    "ajustado a ~150 palabras/minuto; 3) make_short(folder, script, title, style) hace TODO: voz clonada, "
    "subtitulos palabra por palabra, efectos, musica y render; 4) revisa los fotogramas de 'previews' "
    "y ajusta con make_short(..., style=...) o render_reel para cambios finos. "
    "Si existen los subagentes short-guionista y short-qa, delegales el guion y la revision; si no, hazlo tu. "
    "SIEMPRE revisa los fotogramas de 'previews' con Read y el reporte 'qa': si hay errores o texto cortado, "
    "corrige y vuelve a ejecutar (maximo 3 iteraciones) antes de entregar. "
    "No pidas al usuario rutas ni parametros tecnicos: usa los valores por defecto. "
    "Solo clona voces propias o con permiso."))

PRESETS = {
    "viral": {"grade": "punchy", "zooms": ["punch", "in", "punch", "out"], "transition": "slideup",
              "caption": {"size": 80, "highlight": "FFD400", "words_per_line": 3, "upper": True}},
    "cinematic": {"grade": "cinematic", "zooms": ["in", "out"], "transition": "fade",
                  "caption": {"size": 76, "highlight": "FFFFFF", "words_per_line": 4, "upper": False}},
    "limpio": {"grade": "none", "zooms": [None], "transition": "fade",
               "caption": {"size": 80, "highlight": "00E5FF", "words_per_line": 3, "upper": False}},
}


def _folder(folder):
    return os.path.abspath(folder or os.getcwd())


def _scan(folder):
    folder = _folder(folder)
    vids, auds, txts = [], [], []
    for n in sorted(os.listdir(folder)):
        p = os.path.join(folder, n)
        e = os.path.splitext(n)[1].lower()
        if not os.path.isfile(p) or n.lower().startswith("short_"):
            continue
        if e in VIDEO_EXT:
            vids.append(p)
        elif e in AUDIO_EXT:
            auds.append(p)
        elif e == ".txt":
            txts.append(p)
    music = [a for a in auds if not os.path.basename(a).lower().startswith(VOICE_NAMES)]
    voice = [a for a in auds if os.path.basename(a).lower().startswith(VOICE_NAMES)]
    return folder, vids, music, voice, txts


@mcp.tool()
def list_workspace(folder: str = "") -> dict:
    """Lista los clips, audios y textos de una carpeta (por defecto la carpeta actual)."""
    folder, vids, music, voice, txts = _scan(folder)
    info = lambda p: {"file": os.path.basename(p), "seconds": round(engine.probe(p)["duration"], 1)}
    return {"folder": folder, "videos": [info(v) for v in vids], "music": [info(m) for m in music],
            "voice_samples": [os.path.basename(v) for v in voice], "texts": [os.path.basename(t) for t in txts],
            "styles": list(PRESETS)}


@mcp.tool()
def make_short(folder: str = "", script: str = "", title: str = "", style: str = "viral",
               clips: list = None, music: str = "", voice_file: str = "", voice_sample: str = "",
               language: str = "es", music_volume: float = 0.15, name: str = "short_01.mp4") -> dict:
    """TODO EN UNO: crea el short completo desde una carpeta.

    - folder: carpeta con los clips (por defecto la actual). Usa todos los videos en orden alfabetico,
      o pasa 'clips' con nombres concretos.
    - script: texto que dira la voz (si vacio, lee guion.txt de la carpeta).
    - title: titulo animado arriba (opcional).
    - style: viral | cinematic | limpio.
    - voice_sample: tu muestra de voz (por defecto voice/muestra.wav del proyecto o muestra.* de la carpeta).
    - voice_file: audio de voz ya hecho (omite la generacion).
    - music: archivo de musica (por defecto el primer audio de la carpeta que no sea voz).
    Devuelve la ruta del video y fotogramas de vista previa."""
    folder, vids, musics, voices, txts = _scan(folder)
    if clips:
        vids = [c if os.path.isabs(c) else os.path.join(folder, c) for c in clips]
    if not vids:
        return {"error": f"No hay videos en {folder}"}
    if not script:
        g = next((t for t in txts if os.path.basename(t).lower().startswith("guion")), None)
        script = open(g, encoding="utf-8").read().strip() if g else ""
    if not script and not voice_file:
        return {"error": "Falta el guion: pasalo en 'script' o crea guion.txt en la carpeta."}
    preset = PRESETS.get(style, PRESETS["viral"])

    # 1) voz
    if voice_file:
        voice = voice_file if os.path.isabs(voice_file) else os.path.join(folder, voice_file)
    else:
        sample = voice_sample or os.environ.get("SHORTFORGE_VOICE", "")
        if not sample:
            for c in [*voices, os.path.join(HERE, "voice", "muestra.wav"), os.path.join(HERE, "voice", "muestra.m4a")]:
                if os.path.exists(c) and "voz" not in os.path.basename(c).lower():
                    sample = c
                    break
        voice = os.path.join(folder, "voz.wav")
        r = generate_voice(script, voice, sample, language)
        if "error" in r:
            return r
    vdur = engine.probe(voice)["duration"]

    # 2) tiempos por palabra
    words = None
    tw = transcribe_words(voice, language)
    if tw and "w" in tw[0]:
        words = tw

    # 3) reparto de clips segun la duracion de la voz
    n = len(vids)
    tdur = 0.25 if n > 1 else 0
    needed = vdur + 0.4
    share = (needed + tdur * (n - 1)) / n
    tl_clips = []
    for i, v in enumerate(vids):
        cd = engine.probe(v)["duration"]
        use = min(cd, share)
        z = preset["zooms"][i % len(preset["zooms"])]
        tl_clips.append({"path": v, "start": 0, "end": round(use, 3), "grade": preset["grade"],
                         "zoom": z, "fit": "cover"})
    total = sum(c["end"] for c in tl_clips) - tdur * (n - 1)
    if total < needed:
        tl_clips[-1]["hold"] = round(needed - total, 3)
    if not music and musics:
        music = musics[0]
    out = os.path.join(folder, name)
    texts = [{"text": title, "start": 0.2, "end": min(3.0, needed), "position": "top", "anim": "pop"}] if title else []
    spec = {"clips": tl_clips, "transition": preset["transition"], "transition_dur": tdur or 0.25,
            "voice": voice, "script": script, "words": words, "music": music or None,
            "music_volume": music_volume, "texts": texts, "caption_style": preset["caption"], "out": out}
    res = engine.render(spec)
    d = res["duration"]
    prev = [engine.frame(out, round(t, 1), os.path.join(folder, f"short_preview_{k}.png"))
            for k, t in enumerate((0.8, d * 0.25, d * 0.5, d * 0.75, max(d - 0.8, 0.5)))]
    report = qa.check(out, voice, res.pop("warnings", []))
    return {**res, "previews": prev, "style": style, "words_exactos": bool(words), "qa": report}


@mcp.tool()
def qa_check(video: str, voice: str = "") -> dict:
    """Control de calidad automatico: resolucion, audio, voz cortada, pantallas negras, imagen congelada.
    Devuelve ok/issues y una lista visual para revisar los fotogramas (usa preview_frame)."""
    return qa.check(video, voice or None)


@mcp.tool()
def probe_media(path: str) -> dict:
    """Duracion, resolucion y si tiene audio/video de un archivo."""
    return engine.probe(path)


@mcp.tool()
def render_reel(timeline: dict) -> dict:
    """Control fino: renderiza un timeline completo (usa make_short para el caso normal).

    timeline = {
      "clips": [{"path", "start", "end", "speed":1.0, "fit":"cover|blur", "hold":0,
                 "zoom":"in|out|punch", "grade":"none|warm|cool|punchy|cinematic|bw"}],
      "transition": "fade|wipeleft|slideup|circleopen|zoomin|...", "transition_dur": 0.25,
      "voice": "voz.wav", "script": "texto", "words": [{"w","s","e"}],
      "music": "musica.mp3", "music_volume": 0.18,
      "texts": [{"text","start","end","position":"top|center|bottom","anim":"pop|fade|slide"}],
      "caption_style": {"font":"Inter","size":84,"highlight":"FFD400","words_per_line":3,"y":1350,"upper":true},
      "out": "short.mp4" }"""
    timeline.setdefault("out", os.path.join(os.getcwd(), "short_01.mp4"))
    return engine.render(timeline)


@mcp.tool()
def preview_frame(video: str, seconds: float) -> str:
    """Guarda un fotograma PNG para revisar el resultado visualmente."""
    return engine.frame(video, seconds, os.path.join(os.path.dirname(os.path.abspath(video)),
                                                     f"short_frame_{seconds:.1f}.png"))


def _ensure(module, package=None):
    """Importa un modulo; si falta, lo instala solo en este mismo entorno (el MCP queda 'todo listo')."""
    import importlib
    try:
        return importlib.import_module(module)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", package or module],
                       check=True, capture_output=True, timeout=900)
        importlib.invalidate_caches()
        return importlib.import_module(module)


@mcp.tool()
def transcribe_words(media: str, language: str = "es", model: str = "small") -> list:
    """Tiempos por palabra con faster-whisper (local, gratis). Si falta, se instala automaticamente."""
    try:
        fw = _ensure("faster_whisper", "faster-whisper")
        segs, _ = fw.WhisperModel(model, compute_type="int8").transcribe(media, language=language, word_timestamps=True)
        return [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
    except Exception as e:  # sin whisper se estiman los tiempos
        return [{"error": str(e)[:300]}]


@mcp.tool()
def check_setup() -> dict:
    """Revisa que todo este listo (ffmpeg, subtitulos, voz, muestra) y dice como arreglar lo que falte."""
    import importlib.util as iu
    has = lambda m: iu.find_spec(m) is not None
    sample = next((p for p in (os.path.join(HERE, "voice", "muestra.wav"), os.path.join(HERE, "voice", "muestra.m4a"))
                   if os.path.exists(p)), None)
    r = {"ffmpeg": bool(shutil.which("ffmpeg")), "libass_subtitulos": "subtitles" in
         subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout,
         "faster_whisper": has("faster_whisper") or "se instala solo al usarlo",
         "voz_chatterbox": has("chatterbox"), "muestra_de_voz": sample or False}
    fix = []
    if not r["ffmpeg"]:
        fix.append("Instala ffmpeg (Windows: winget install Gyan.FFmpeg | Mac: brew install ffmpeg) y reabre la terminal.")
    if not r["voz_chatterbox"]:
        fix.append("Instala la voz: pip install chatterbox-tts (en el entorno de este MCP).")
    if not sample:
        fix.append("Copia tu muestra de voz (10-20 s) a voice/muestra.wav dentro del proyecto.")
    return {**r, "listo": not fix, "pendiente": fix}


@mcp.tool()
def generate_voice(text: str, out: str = "", reference_voice: str = "", language: str = "es",
                   engine_name: str = "chatterbox") -> dict:
    """Genera voz clonando reference_voice (5-30 s de TU voz o con permiso).
    chatterbox: MIT, uso comercial OK. xtts: licencia no comercial. Sin muestra usa espeak-ng si existe."""
    out = out or os.path.join(os.getcwd(), "voz.wav")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    try:
        if reference_voice and engine_name == "chatterbox":
            import torch
            import torchaudio as ta
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
            devs = (["cuda"] if torch.cuda.is_available() else
                    ["mps"] if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else []) + ["cpu"]
            model = None
            for dev in devs:  # prueba GPU / Apple Silicon y cae a CPU si falla
                try:
                    model = ChatterboxMultilingualTTS.from_pretrained(device=dev)
                    break
                except Exception:
                    if dev == "cpu":
                        raise
            wav = model.generate(text, language_id=language, audio_prompt_path=reference_voice)
            ta.save(out, wav, model.sr)
        elif reference_voice and engine_name == "xtts":
            from TTS.api import TTS
            TTS("tts_models/multilingual/multi-dataset/xtts_v2").tts_to_file(
                text=text, speaker_wav=reference_voice, language=language, file_path=out)
        elif shutil.which("espeak-ng"):
            subprocess.run(["espeak-ng", "-v", language, "-s", "165", "-w", out, text], check=True)
        else:
            return {"error": "No hay muestra de voz. Pon voice/muestra.wav o pasa voice_sample."}
    except ImportError as e:
        return {"error": f"Falta una dependencia para '{engine_name}': {e}"}
    return {"out": out, "duration": engine.probe(out)["duration"]}


@mcp.prompt()
def short(tema: str = "") -> str:
    """Crea un short completo con los clips de la carpeta actual."""
    return (f"Usa el MCP shortforge. Mira la carpeta actual con list_workspace. Tema: {tema or '(preguntame solo el tema)'}. "
            "Actua como director: 1) delega el guion al subagente short-guionista (25-35 s, gancho en la primera frase) "
            "y define un titulo de maximo 8 palabras; 2) ejecuta make_short con style=viral; 3) delega la revision "
            "al subagente short-qa pasandole 'previews' y 'qa'; 4) aplica sus correcciones y repite (maximo 3 veces); "
            "5) entregame la ruta del video y un resumen de 3 lineas.")


if __name__ == "__main__":
    mcp.run()
