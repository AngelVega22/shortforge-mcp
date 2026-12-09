# reels-mcp — editor de Reels gratis (ffmpeg + MCP)

Requisitos: ffmpeg, Python 3.10+.
    python -m venv .venv && .venv/bin/pip install -r requirements.txt

Conectar a Claude Code (en tu PC):
    claude mcp add reels -- /ruta/reels-mcp/.venv/bin/python /ruta/reels-mcp/server.py

Opcional gratis: `pip install faster-whisper` (tiempos por palabra) y `pip install TTS` (clonar tu voz con XTTS-v2).
Herramientas: probe_media, render_reel, preview_frame, transcribe_words, generate_voice.
