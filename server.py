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
def generate_voice(text: str, out: str = "", reference_voice: str = "", language: str = "es",
                   engine: str = "chatterbox") -> dict:
    """Genera voz a partir de texto, clonando la de reference_voice (5-30 s de TU voz o con permiso).
    engine="chatterbox": licencia MIT (uso comercial OK)  -> pip install chatterbox-tts   (Python 3.11 recomendado)
    engine="xtts": XTTS-v2, licencia NO comercial (CPML)  -> pip install coqui-tts[codec] six
    Sin reference_voice y con espeak-ng instalado usa una voz generica."""
    out = out or os.path.join(OUT, "voz.wav")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    try:
        if reference_voice and engine == "chatterbox":
            import torch
            import torchaudio as ta
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            model = ChatterboxMultilingualTTS.from_pretrained(device=dev)
            wav = model.generate(text, language_id=language, audio_prompt_path=reference_voice)
            ta.save(out, wav, model.sr)
        elif reference_voice and engine == "xtts":
            from TTS.api import TTS  # coqui XTTS-v2 (no comercial)
            TTS("tts_models/multilingual/multi-dataset/xtts_v2").tts_to_file(
                text=text, speaker_wav=reference_voice, language=language, file_path=out)
        elif shutil.which("espeak-ng"):
            subprocess.run(["espeak-ng", "-v", language, "-s", "165", "-w", out, text], check=True)
        else:
            return {"error": "Indica reference_voice (clonar) o instala espeak-ng para una voz generica."}
    except ImportError as e:
        return {"error": f"Falta una dependencia para '{engine}': {e}"}
    return {"out": out, "duration": engine_probe(out)}


def engine_probe(path):
    return engine.probe(path)["duration"]


if __name__ == "__main__":
    mcp.run()
