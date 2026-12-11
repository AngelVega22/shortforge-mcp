# shortforge-mcp — editor de videos cortos verticales (Reels, TikTok, Shorts)

Servidor MCP gratis (ffmpeg + Python) para que Claude edite videos 9:16: cortes, zoom, color,
transiciones, textos animados, subtítulos palabra por palabra, voz clonada y música con ducking.

## Instalación
    git clone https://github.com/AngelVega22/shortforge-mcp && cd shortforge-mcp
    git checkout claude/reels-editor-mcp
    python -m venv .venv && .venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip

Requisitos: ffmpeg y Python 3.10+.

## Conectar a Claude Code
    claude mcp add shortforge -- $PWD/.venv/bin/python $PWD/server.py   # Windows: .venv\Scripts\python.exe

## Opcional (gratis, en tu PC)
    pip install faster-whisper   # tiempos exactos por palabra
    pip install TTS              # clonar tu voz con XTTS-v2 (~2 GB la primera vez)

Pon tu muestra de voz (6-30 s) en `voice/` (está en .gitignore, no se sube).

## Herramientas
probe_media, render_reel, preview_frame, transcribe_words, generate_voice.
