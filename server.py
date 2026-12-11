"""Servidor MCP: editor de Reels. Ejecutar:  python server.py  (stdio)"""
import json
import os
import shutil
import subprocess

from mcp.server.fastmcp import FastMCP

import engine

mcp = FastMCP("reels-editor")
OUT = os.path.abspath("out")
os.makedirs(OUT, exist_ok=True)


@mcp.tool()
def probe_media(path: str) -> dict:
    """Duracion, resolucion y si tiene audio/video de un archivo."""
    return engine.probe(path)


@mcp.tool()
def render_reel(timeline: dict) -> dict:
    """Renderiza un Reel 1080x1920 a partir de un timeline.

    timeline = {
      "clips": [{"path", "start", "end", "speed":1.0, "fit":"cover|blur",
                 "zoom":"in|out|punch", "grade":"none|warm|cool|punchy|cinematic|bw"}],
      "transition": "fade|wipeleft|slideup|circleopen|zoomin|...", "transition_dur": 0.25,
      "voice": "voz.wav", "script": "texto de la voz (tiempos estimados)",
      "words": [{"w","s","e"}]   # opcional, tiempos exactos (de transcribe_words)
      "music": "musica.mp3", "music_volume": 0.18,   # se baja solo cuando habla la voz
      "texts": [{"text","start","end","position":"top|center|bottom","anim":"pop|fade|slide"}],
      "caption_style": {"font":"Inter","size":84,"highlight":"FFD400","words_per_line":3,"y":1350},
      "out": "out/reel.mp4"
    }"""
    timeline.setdefault("out", os.path.join(OUT, "reel.mp4"))
    return engine.render(timeline)


@mcp.tool()
def preview_frame(video: str, seconds: float) -> str:
    """Guarda un fotograma PNG para revisar el resultado visualmente."""
    return engine.frame(video, seconds, os.path.join(OUT, f"frame_{seconds:.1f}.png"))


@mcp.tool()
def transcribe_words(media: str, language: str = "es", model: str = "small") -> list:
    """Tiempos por palabra con faster-whisper (local, gratis). Requiere: pip install faster-whisper."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return [{"error": "pip install faster-whisper"}]
    segs, _ = WhisperModel(model, compute_type="int8").transcribe(media, language=language, word_timestamps=True)
    return [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]


@mcp.tool()
def generate_voice(text: str, out: str = "", reference_voice: str = "", language: str = "es") -> dict:
    """Genera voz a partir de texto. Con reference_voice (6-30 s de TU voz) clona la voz usando XTTS-v2
    (local, gratis; pip install TTS). Sin ella usa espeak-ng/piper si existen. Solo voces propias o con permiso."""
    out = out or os.path.join(OUT, "voz.wav")
    try:
        if reference_voice:
            from TTS.api import TTS  # coqui XTTS-v2
            TTS("tts_models/multilingual/multi-dataset/xtts_v2").tts_to_file(
                text=text, speaker_wav=reference_voice, language=language, file_path=out)
        elif shutil.which("espeak-ng"):
            subprocess.run(["espeak-ng", "-v", language, "-s", "165", "-w", out, text], check=True)
        else:
            return {"error": "Instala TTS (XTTS) para clonar voz o espeak-ng para voz generica."}
    except ImportError as e:
        return {"error": f"Falta una dependencia para XTTS: {e}. Prueba: pip install coqui-tts torch torchaudio"}
    return {"out": out, "duration": engine.probe(out)["duration"]}


if __name__ == "__main__":
    mcp.run()
