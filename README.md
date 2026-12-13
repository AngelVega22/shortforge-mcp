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
    pip install coqui-tts torch torchaudio  # clonar tu voz con XTTS-v2 (~2 GB la primera vez)

Pon tu muestra de voz (6-30 s) en `voice/` (está en .gitignore, no se sube).

## Herramientas
probe_media, render_reel, preview_frame, transcribe_words, generate_voice.

## Uso sin MCP (CLI)
    python cli.py render examples/ejemplo.json
    python cli.py voz "Hola, esto es una prueba" --ref voice/muestra.wav --out out/voz.wav

## Flujo típico
1. `voz` (o `generate_voice`) clona tu voz y genera el audio del guion.
2. `transcribe_words` saca los tiempos por palabra (o usa `script` y se estiman).
3. `render_reel` junta clips, efectos, texto, voz y música en 1080x1920.
4. `preview_frame` para revisar fotogramas antes de publicar.

## Prueba
    python tests/smoke.py

## Notas
- El audio original de los clips se descarta (solo voz + música).
- Clona únicamente tu propia voz o una con permiso de su dueño.
- Transiciones: cualquiera de ffmpeg `xfade` (fade, wipeleft, slideup, circleopen, zoomin...).

## Problemas comunes (Windows)
- `FileNotFoundError` al renderizar: ffmpeg no esta en el PATH. Instala (`winget install ffmpeg`) y **reabre la terminal**.
- `No matching distribution found for TTS`: el paquete `TTS` original no soporta Python 3.12+. Usa `pip install coqui-tts`.
  Si aun falla con Python 3.13, instala Python 3.11 (`winget install Python.Python.3.11`) y crea el venv con `py -3.11 -m venv .venv`.
- Licencia: el modelo XTTS-v2 es de uso no comercial (CPML). Revisalo si vas a monetizar los videos.

## Voz con licencia libre (recomendado si monetizas)
Motor por defecto: **Chatterbox Multilingual** (MIT, uso comercial permitido, espanol incluido).
Se recomienda un venv aparte con Python 3.11:

    py -3.11 -m venv .venv311
    .venv311\Scripts\pip install -r requirements.txt chatterbox-tts
    .venv311\Scripts\python cli.py voz "Hola, prueba" --ref voice\muestra.wav --out out\voz.wav

Funciona en CPU pero es lento; con GPU NVIDIA es mucho mas rapido. Las voces salen con una marca de agua
inaudible (PerTh). XTTS-v2 sigue disponible con `--engine xtts` (solo uso no comercial).

## Uso rapido (Windows)
    shortforge voz "Hola, esta es mi voz"          # usa voice\muestra.wav y guarda en out\voz.wav
    shortforge voz guion.txt --out out\guion.wav   # texto largo desde archivo
    shortforge render examples\ejemplo.json

Conectar a Claude Code una sola vez (luego solo hablas): doble clic a `conectar_claude.bat`.
Despues, en Claude Code: "genera la voz de este guion con mi muestra y monta un short con los clips de esta carpeta".

## Flujo corto (recomendado)
1. Una vez: doble clic a **`instalar.bat`** (conecta el MCP, instala los agentes, agrega clic derecho y acceso directo).
2. Cada video: **clic derecho en la carpeta de clips > "Crear short con Shortforge"** (o el icono Shortforge del escritorio),
   escribe el tema y pulsa Crear. (Alternativa: arrastrar la carpeta sobre `short.bat`.)
3. Claude escribe el guion y llama `make_short`: voz clonada, subtitulos, efectos, musica y render en una sola llamada.
   Estilos: `viral`, `cinematic`, `limpio`. Resultado: `short_01.mp4` dentro de la misma carpeta.

Dentro de Claude Code tambien puedes escribir `/mcp__shortforge__short mi tema`.

## Calidad automatica
Cada short pasa por un control de calidad: titulo y subtitulos que se ajustan solos al ancho de pantalla,
y un reporte (`qa`) que revisa resolucion, audio, voz cortada, pantallas negras e imagen congelada.
Los subagentes `short-guionista` y `short-qa` (carpeta `agents/`) escriben el guion y revisan los fotogramas;
Claude corrige y repite hasta 3 veces antes de entregar. Tambien puedes llamar a `qa_check` en cualquier video.

## Windows 11: el clic derecho
El menu compacto oculta las opciones de programas: usa Shift + clic derecho, o ejecuta una vez
`menu_clasico_windows11.bat` (opcional; se deshace con `menu_clasico_deshacer.bat`).
La ventana Shortforge recuerda tu ultima carpeta y estilo.

## macOS
    bash instalar_mac.sh
Instala ffmpeg y Python 3.11 con Homebrew, crea el entorno, conecta el MCP, instala los agentes y deja
`Shortforge.command` en el Escritorio (doble clic: eliges carpeta, escribes el tema y se abre Terminal con Claude Code).
La voz usa la GPU de Apple Silicon (MPS) si funciona y, si no, la CPU.

## Animaciones ilustradas y mezclas (sin necesitar videos)
Dibujadas por codigo (Pillow + numpy), con musica y efectos de sonido generados. Herramientas del MCP:

| Herramienta | Que hace |
|---|---|
| `make_animation(kind, spec)` (acepta `voice_pitch` en semitonos y `voice_speed` para cambiar el tono/velocidad de la voz; también `make_short` y `compose_video`) | `money-split` (reparto de dinero), `chain-reaction` (dominos/bolas/palancas), `pixel-game` (8-bit con HUD), `papercut` (paisaje de papel recortado), `cross-section` (corte transversal de un objeto por capas), `zack-d-films` (una persona animada con escenas; se personaliza con `personaje`: piel, pelo, bata) |
| `compose_video(segments)` | Combina TUS videos con animaciones y escenas generadas, en el orden que quieras, con voz y subtitulos opcionales |
| `make_short(mode=...)` | `clips`, `generado` (sin videos), `mixto`, `auto` |
| `list_templates` | Catalogo con ejemplos de `spec` |

Ejemplo de mezcla (en Claude Code: "mezcla mi clip con una animacion de reparto de dinero y cierra con un texto"):

    compose_video([{"clip":"a.mp4","start":0,"end":4},
                   {"anim":"money-split","spec":{"total":1500,"dur":9,"parts":[...]}},
                   {"gen":"Y ASI DE FACIL","dur":3}], script="...", style="neon")

Todavia no incluye: `cross-section` ni personajes estilo 3D (`zack-d-films`).

## Videos tipo redes (sin clips) — escenas virales

`make_short` en modo generado crea **una escena por idea corta** (cada 2-3 s): emoji-sticker animado con rebote,
rayos y flash de impacto, **contador de numeros** (cuenta de 0 a `$1,200` o `73%`), subtitulos palabra por palabra,
**whoosh en cada corte, pop y ding**, y una **musica groove** sintetizada si no pones una. Todo gratis.
Para dirigirlo tu mismo: `beats=[{"text": "...", "emoji": "💰", "number": "$1,200", "query": "money counting"}]`.

### Videos reales de stock (gratis, opcional)
1. Crea una clave gratis en https://www.pexels.com/api/ (1 minuto).
2. Dile a Claude: `set_pexels_key <tu clave>` (o variable `PEXELS_API_KEY`).
3. `make_short` alternara automaticamente **videos verticales reales** (por el `query` de cada beat) con las escenas animadas.

Emojis: Twemoji (CC-BY 4.0), se descargan una vez a `~/.shortforge/emoji`.


## Guionista y ficha de marca
El subagente `short-guionista` escribe guion, titulo y plan de escenas (una frase = una escena, usable como segmentos `say` en `compose_video`, que ajusta la duracion de cada escena a la voz real). Copia `examples/marca_kuramente.md` como `marca.md` en tu carpeta y edita los datos de tu marca: el guionista solo usa hechos de esa ficha.

## Voz
- `generate_voice` limpia tu muestra antes de clonar (`clean_reference`, `clean_level`). `limpiar_voz(file, nivel)` limpia cualquier grabacion.
- `voice_pitch` (semitonos) y `voice_speed` cambian tono y velocidad sin perder tu timbre.
- La musica de fondo nunca se toma de un audio que tenga voz hablada.
- Pruebas: `python tests/smoke.py` y `python tests/unit.py`.

## Publicar (portada, descripcion, hashtags)
Cada video trae `*_portada.png` (9:16), `*_portada_grid.png` (3:4) y `*_publicar.md` con descripcion y hashtags. El subagente `agents/short-publicador.md` los mejora y `publicar_video` los regraba. Pon tus hashtags en la linea `Hashtags:` de `marca.md`. En Meta Business Suite sube como **Reel**, no como Publicacion (9:16 en feed da *Wrong aspect ratio*).
