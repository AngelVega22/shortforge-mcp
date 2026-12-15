#!/bin/bash
# Instalacion de un solo paso para macOS. Uso:  bash instalar_mac.sh
set -e
cd "$(dirname "$0")"
DIR="$(pwd)"
command -v brew >/dev/null || { echo "Primero instala Homebrew: https://brew.sh  (y vuelve a ejecutar)"; exit 1; }
echo "[1/5] ffmpeg y Python 3.11 (con Tk)..."
brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
brew list python@3.11 >/dev/null 2>&1 || brew install python@3.11
brew list python-tk@3.11 >/dev/null 2>&1 || brew install python-tk@3.11
PY311="$(brew --prefix)/bin/python3.11"
echo "[2/5] Entorno de Python y dependencias (la primera vez tarda)..."
[ -d .venv311 ] || "$PY311" -m venv .venv311
.venv311/bin/pip install -q -r requirements.txt chatterbox-tts faster-whisper
echo "[3/5] Conectando el MCP a Claude Code..."
claude mcp remove shortforge --scope user >/dev/null 2>&1 || true
claude mcp add shortforge --scope user -- "$DIR/.venv311/bin/python" "$DIR/server.py"
echo "[4/5] Instalando agentes..."
mkdir -p "$HOME/.claude/agents" && cp agents/*.md "$HOME/.claude/agents/"
mkdir -p "$HOME/.claude/skills/ver-video" && cp .claude/skills/ver-video/SKILL.md "$HOME/.claude/skills/ver-video/"
echo "[5/5] Creando icono en el Escritorio..."
APP="$HOME/Desktop/Shortforge.command"
printf '#!/bin/bash\ncd "%s"\nexec "%s/.venv311/bin/python" "%s/launcher.pyw" "$@"\n' "$DIR" "$DIR" "$DIR" > "$APP"
chmod +x "$APP"
echo; echo "Listo. Abriendo Shortforge..."
"$APP" &
