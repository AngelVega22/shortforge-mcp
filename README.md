# shortforge-mcp — reels, TikToks y Shorts con tu voz, gratis y en tu PC

Servidor MCP (ffmpeg + Python + modelos abiertos, sin APIs de pago) para que una IA edite videos 9:16: cortes, escenas
ilustradas, animaciones, subtítulos palabra por palabra, **voz clonada** (la tuya), música, portada y descripción con
hashtags. Funciona en Windows y macOS.

![Cómo funciona](docs/img/flujo.png)

## Tutorial: de cero a tu primer video (con Claude Code)

Así se usa, tal cual: abres Claude Code en una carpeta y le pides el video en español normal.

**1. Instala (una vez)**

    git clone https://github.com/AngelVega22/shortforge-mcp && cd shortforge-mcp
    python -m venv .venv
    .venv/bin/pip install -r requirements.txt            # Windows: .venv\Scripts\pip
    .venv/bin/pip install faster-whisper                 # tiempos exactos por palabra (recomendado)

Necesitas ffmpeg y Python 3.10+. En Windows puedes hacer doble clic en `instalar.bat` (macOS: `instalar_mac.sh`).
Para clonar tu voz: `pip install chatterbox-tts` (MIT, ~2 GB la primera vez) o ver la sección *Voz*.

**2. Conéctalo a Claude Code (una vez)**

    claude mcp add shortforge --scope user -- $PWD/.venv/bin/python $PWD/server.py
    # Windows: claude mcp add shortforge --scope user -- "%CD%\.venv\Scripts\python.exe" "%CD%\server.py"

Atajo: `conectar_claude.bat`, o el botón **Conectar a Claude Code** de la ventana (ver más abajo).
Comprueba con `python cli.py check` (o pídele a Claude: «ejecuta check_setup»).

**3. Pon tu voz y tu marca (opcional pero recomendado)**
- Una muestra limpia de tu voz (6–30 s, `.wav`) en `voice/muestra.wav`. La carpeta `voice/` está en `.gitignore`: **nunca se sube**.
  Usa solo tu propia voz o la de alguien que te dio permiso.
- Copia `examples/marca_kuramente.md` como `marca.md` en la carpeta del proyecto y edítala (qué hace tu marca, datos
  verificados, hashtags). El guionista y el director solo usan hechos de ahí.

**4. Pide el video**

    cd mis-videos
    claude

![Ejemplo de conversación](docs/img/claude_code.png)

Pedidos que funcionan bien:
- «Hazme un reel de 25 s para Instagram sobre *X*, con mi voz y con arte ilustrado.»
- «Combina estos clips con una animación de corte transversal y subtítulos.»
- «Usa las capturas de mi web, sin fotos, con animaciones. Pregúntame qué animación prefiero.»

Qué pasa por dentro: **short-guionista** escribe el guion → **short-director** (director creativo) rechaza todo lo que se
diga y no se vea en pantalla → se genera la voz limpia → se montan las escenas con `compose_video` → **short-qa** revisa
fotogramas y audio → **short-publicador** deja la portada, la descripción y los hashtags.

**5. Recoge el resultado** en la misma carpeta: `nombre.mp4`, `nombre_portada.png` (y `_portada_grid.png` para el perfil)
y `nombre_publicar.md` (descripción + hashtags + cómo subirlo). En Instagram sube como **Reel**, no como «Publicación»
(un 9:16 en feed da *Wrong aspect ratio*), y en «Editar portada» sube el PNG.

### Arte incluido (sin videos ni fotos)

![Arte ilustrado](docs/img/arte.png)

`noche`, `papeles`, `paisaje` (ambiente), `chat`, `fuga`, `reloj`, `recepcion`, `espera` (el problema) e `importar`, `vista_previa`, `deshacer` (explican una migración de datos). Se usan
con `{"scene": {"layout": "art", "art": "importar"}}` o como fondo de una escena de teléfono/logo.

## Ventana con botones (sin escribir comandos)

Doble clic en `shortforge.bat` (Windows) o `python launcher.pyw`. Eliges qué crear, la carpeta y tu idea; la ventana abre
Claude Code, avisa cuando el video está listo y muestra la miniatura, la descripción y los hashtags.

![Ventana principal](docs/img/launcher_0.png)

La pestaña **Conectar IA** conecta Claude Code con un clic, copia la configuración MCP para otras herramientas y comprueba la instalación.

![Conectar IA](docs/img/launcher_1.png)

## Úsalo con tu propia IA o sin internet de pago

Shortforge es un servidor **MCP por stdio**: cualquier cliente que lo hable puede usarlo, no solo Claude Code.

| Cómo lo usas | Qué hacer |
|---|---|
| Claude Code (recomendado) | `claude mcp add shortforge …` (paso 2) |
| Claude Desktop, Cursor, Cline, Gemini CLI y similares | pega el bloque de abajo en su archivo de configuración MCP |
| Cualquier otra IA, aunque no hable MCP | en la ventana elige **Otra IA (copiar instrucciones)** y pega el prompt; o usa la CLI |
| Solo tu PC, sin IA | `python cli.py render timeline.json`, `python cli.py compose spec.json`, `python cli.py voz "texto"` |

    {
      "mcpServers": {
        "shortforge": { "command": "/ruta/a/.venv/bin/python", "args": ["/ruta/a/shortforge-mcp/server.py"] }
      }
    }

Todo lo pesado (voz, subtítulos, render) corre **local**; la IA solo decide qué hacer. Los subagentes viven en `agents/`
(`short-guionista`, `short-critico`, `short-tendencias`, `short-director`, `short-audio`, `short-qa`, `short-publicador`): con Claude Code cópialos a
`.claude/agents/`; con otra IA pega su contenido como instrucciones del sistema. El nombre y la ubicación exacta del
archivo de configuración varía según el programa: busca «MCP servers» en su documentación.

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


## Entrega
Cada herramienta que genera un video devuelve `publicar.ENTREGAR`: la IA debe enviarte el video, la portada y la descripcion en el chat, no solo una ruta.


## Trends y memes
El subagente `agents/short-tendencias.md` investiga el trend vigente (Know Your Meme, medios), guarda su ficha (`examples/tendencias/`) y valida que el guion cuente la historia del trend, no solo use su palabra. Ejemplo incluido: `huss_huss_huss.md`. Voz expresiva: `voice_exaggeration` / `voice_cfg` en `compose_video`.

`agents/short-critico.md` es el critico de guion y de humor: rechaza el humor aleatorio (objetos sin relacion con el problema), exige escalada, giro y callback, y reescribe hasta aprobar.


## Reels de stock, musica elegida y tanda diaria
`make_reel` arma un video desde un JSON (frases + fondos + musica + voz opcional + stickman encima):

    python cli.py catalogo                       # fondos, musicas y tu libreria
    python cli.py reel examples/reels/motivacional_sin_voz.json
    python cli.py batch examples/reels/dia_ejemplo.json   # los 3 videos del dia

- **Fondos:** video de stock real (Pexels gratis con `set_pexels_key`, o tus clips en `stock/`), tu video/foto (`{"video":..}`, `{"image":..}`) o
  fondos animados por codigo SIN internet: `waves` (olas), `brain` (cerebro), `stars`, `sunrise`, `particles`, `city`, `rain`.
- **Musica a elegir:** `motivacional`, `epica`, `calma`, `lofi`, `upbeat`, `dark` (sintetizadas, sin derechos) o TU cancion (`music/mi.mp3`, o su nombre).
  `"music": "none"` = sin musica.
- **Con voz o sin voz** (`"voice": true|false`); con voz cada escena trae `say` o `text` y dura lo que tarda su frase. Subtitulos automaticos
  si no hay texto en pantalla.
- **Stock + animacion:** `"stick": {actors, props}` pone personajes stickman y objetos encima de cualquier fondo.
- **Rapido:** la voz se guarda en cache (misma frase + misma voz = no se vuelve a generar) y `batch_videos` produce varios seguidos.
- Subagentes: `short-productor` (plan diario/semanal de 3 videos), `short-guionista` (formatos), `short-critico`, `short-director`.

**Sin clave de Pexels (a veces la pausan):** usa **Pixabay** (clave gratis e inmediata en pixabay.com/api/docs, uso comercial libre): `set_stock_key("pixabay", "TU_CLAVE")` o variable `PIXABAY_API_KEY`. Si no tienes ninguna, usa tus clips en `stock/` o los fondos animados por codigo.

**Claves:** las claves de stock (Pixabay/Pexels) se guardan en `~/.shortforge.json` o en variables de entorno, NUNCA en el repositorio. `tests/unit.py` falla si un archivo versionado contiene algo con forma de clave.

**Musica real libre:** pistas de Kevin MacLeod (CC BY 4.0) bajo demanda: `"music": "inspired" | "heroic age" | "crossing the chasm" | "dreams become real" | "impact moderato" | "carefree"`. Se descargan a `music/` (no se versionan) y `_publicar.md` trae la atribucion que debes pegar en la descripcion.

## Que Claude VEA y ESCUCHE tus videos (local, sin APIs)
`inspeccionar_video(video)` (o `python cli.py ver video.mp4`) le da a Claude ojos y oidos con datos, todo en tu PC: una **hoja de fotogramas** con tiempos y un **espectrograma** del audio
(imagenes que Claude abre), la **transcripcion** por palabra (Whisper), **ruidos raros** entre frases, silencios largos, **LUFS/picos** y la comprobacion del nombre de la marca.
`compose_video` y `make_reel` lo hacen solos y devuelven `inspeccion`. Skill de Claude Code: `.claude/skills/ver-video` (los instaladores la copian). Sin claves ni servicios externos.

## No repetir contenido
`historial_contenido.json` guarda cada video (formato, trend, tema, gancho, guion). `make_reel`/`batch_videos` rechazan guiones parecidos, el mismo gancho, o un trend ya usado con el mismo tema (`"repetir": true` lo permite). Cada spec lleva `formato`, `trend` y `tema`; los videos nuevos se registran solos.


## Galeria de ideas (ganchos, trends, educativos)

`galeria/galeria.json` guarda ideas para OFRECER antes de producir: formulas de gancho ("Tienes que dejar de...", "Nadie te dice que...", "El error que...", POV, etc.), trends virales vigentes (refrescados desde virlo.ai) y temas educativos por marca con su dato verificado. `opciones_video(tipo, marca)` (o `python cli.py opciones ganchos --marca kuramente`) devuelve solo lo que aun no se uso segun `historial_contenido.json`; `python galeria.py` regenera la vista legible `galeria/GALERIA.md`. El flujo es: tipo -> idea concreta -> voz, siempre preguntando al usuario.


## Crear videos nuevos (flujo del MCP)
`make_reel` y `batch_videos` **exigen** las respuestas del usuario a las preguntas previas (`briefing`: idea, estilo de animacion, que hace la animacion, voz). El flujo guiado es el prompt `nuevo_video`: `preguntas_video` -> guion -> `validar_reel` (revisa briefing, historial, director y stock sin renderizar) -> `make_reel` -> `inspeccionar_video` -> entrega (video + portada + `_publicar.md`). Cada escena puede usar un motor distinto (stickman, `anim`: chain-reaction/pixel-game/cross-section/papercut/money-split/zack-d-films, `estilo:"phone"`, `estilo:"art"`, stock + texto cinetico); el catalogo con momentos sugeridos esta en `galeria/GALERIA.md` y `opciones_video('animaciones', tema=...)`. Cada reel genera una miniatura (`miniaturas.py`).
