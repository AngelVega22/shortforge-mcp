"""shortforge: MCP para crear videos cortos verticales (Reels / TikTok / Shorts).

Flujo recomendado (1 llamada):  make_short(folder, script, title, style)
"""
import os
import re
import shutil
import subprocess
import sys

from mcp.server.fastmcp import FastMCP

import animations
import engine
import director
import publicar
import qa
import scenes
import stock

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
VOICE_NAMES = ("voz", "voice", "muestra", "sample", "short_")

mcp = FastMCP("shortforge", instructions=(
    "Crea videos cortos verticales 9:16 con o SIN clips (modo generado: fondos animados + texto) y estilos "
    "viral/cinematic/limpio/pixel/neon (list_templates). ANIMACIONES ilustradas sin clips: make_animation "
    "(money-split, chain-reaction, pixel-game, papercut, cross-section, zack-d-films); MEZCLAS de tus videos con animaciones: compose_video. Flujo: "
    "Para videos tipo redes (sin clips) llama make_short con 'beats': una escena por idea corta con emoji, numero y query de stock en ingles. "
    "0) si algo falla, llama check_setup (dice exactamente que falta); 1) list_workspace(folder) para ver clips/audios; 2) escribe el guion (si el usuario no lo dio) "
    "ajustado a ~150 palabras/minuto; 3) make_short(folder, script, title, style) hace TODO: voz clonada, "
    "subtitulos palabra por palabra, efectos, musica y render; 4) revisa los fotogramas de 'previews' "
    "y ajusta con make_short(..., style=...) o render_reel para cambios finos. "
    "Si existen los subagentes short-guionista, short-qa (imagen) y short-audio (mezcla, usa audio_check), delegales el guion y las revisiones; si no, hazlo tu. "
    "SIEMPRE revisa los fotogramas de 'previews' con Read y el reporte 'qa': si hay errores o texto cortado, "
    "corrige y vuelve a ejecutar (maximo 3 iteraciones) antes de entregar. "
    "No pidas al usuario rutas ni parametros tecnicos: usa los valores por defecto. "
    "Solo clona voces propias o con permiso."))

PRESETS = {
    "viral": {"theme": "sunset", "grade": "punchy", "zooms": ["punch", "in", "punch", "out"], "transition": "slideup",
              "caption": {"size": 80, "highlight": "FFD400", "words_per_line": 3, "upper": True},
              "desc": "Dinamico: zoom con golpe, color fuerte, subtitulos amarillos, fondo atardecer."},
    "cinematic": {"theme": "aurora", "grade": "cinematic", "zooms": ["in", "out"], "transition": "fade",
                  "caption": {"size": 76, "highlight": "FFFFFF", "words_per_line": 4, "upper": False},
                  "desc": "Sobrio y elegante: color de cine, transiciones suaves, fondo aurora."},
    "limpio": {"theme": "mono", "grade": "none", "zooms": [None], "transition": "fade",
               "caption": {"size": 80, "highlight": "00E5FF", "words_per_line": 3, "upper": False},
               "desc": "Minimal: sin efectos de color, subtitulos cian, fondo gris oscuro."},
    "pixel": {"theme": "pixel", "grade": "pixel", "zooms": ["punch", None], "transition": "wipeleft",
              "caption": {"size": 84, "highlight": "00E5A0", "words_per_line": 3, "upper": True},
              "desc": "Retro 8-bit: clips pixelados, fondos de pixeles, subtitulos verde neon."},
    "kuramente": {"theme": "kura", "grade": "none", "zooms": ["in", "out"], "transition": "fade",
                  "caption": {"size": 104, "highlight": "FF8A65", "words_per_line": 3, "upper": False},
                  "desc": "Marca Kuramente: azul marino + coral, fotos propias y mockups de celular."},
    "neon": {"theme": "neon", "grade": "neon", "zooms": ["in", "punch"], "transition": "circleopen",
             "caption": {"size": 80, "highlight": "FF2BD6", "words_per_line": 3, "upper": True},
             "desc": "Futurista: colores neon magenta/azul, particulas cuadradas, transicion circular."},
}


VIRAL_TRANS = {"kuramente": ["slideleft", "fade", "slideup", "circleopen"],
               "viral": ["slideup", "circleopen", "zoomin", "wipeleft", "slideleft"],
               "neon": ["circleopen", "pixelize", "slideup", "zoomin"], "pixel": ["pixelize", "wipeleft", "slideup"],
               "cinematic": ["fade", "dissolve", "fadeblack"], "limpio": ["fade", "slideup"]}


def _mark(out):
    """Anota los videos que genera el MCP para no reutilizarlos como material de entrada."""
    with open(os.path.join(os.path.dirname(out), ".shortforge_out"), "a", encoding="utf-8") as f:
        f.write(os.path.basename(out) + "\n")


def _folder(folder):
    return os.path.abspath(folder or os.getcwd())


def _scan(folder):
    folder = _folder(folder)
    vids, auds, txts = [], [], []
    mk = os.path.join(folder, ".shortforge_out")
    made = set(open(mk, encoding="utf-8").read().split("\n")) if os.path.exists(mk) else set()
    for n in sorted(os.listdir(folder)):
        p = os.path.join(folder, n)
        e = os.path.splitext(n)[1].lower()
        if not os.path.isfile(p) or n.lower().startswith(("short_", "_", "anim_", "mezcla_")) or n in made:
            continue
        if e in VIDEO_EXT:
            vids.append(p)
        elif e in AUDIO_EXT:
            auds.append(p)
        elif e == ".txt":
            txts.append(p)
    is_voice = lambda a: any(k in os.path.basename(a).lower() for k in VOICE_NAMES)  # 'mi_voz.wav', 'voz_clon.wav'...
    music = [a for a in auds if not is_voice(a)]
    voice = [a for a in auds if is_voice(a)]
    return folder, vids, music, voice, txts


@mcp.tool()
def list_workspace(folder: str = "") -> dict:
    """Lista los clips, audios y textos de una carpeta (por defecto la carpeta actual)."""
    folder, vids, music, voice, txts = _scan(folder)
    info = lambda p: {"file": os.path.basename(p), "seconds": round(engine.probe(p)["duration"], 1)}
    return {"folder": folder, "videos": [info(v) for v in vids], "music": [info(m) for m in music],
            "voice_samples": [os.path.basename(v) for v in voice], "texts": [os.path.basename(t) for t in txts],
            "styles": list(PRESETS)}


def _sentences(text):
    parts = [p.strip() for p in re.split(r"(?<=[.!?\u2026])\s+", text.strip()) if p.strip()]
    out = []
    for p in parts:
        if out and len(p.split()) < 4:
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def _retune(path, semitones=0.0, speed=1.0):
    """Cambia el tono (semitonos, + mas agudo / - mas grave) y la velocidad de la voz, conservando el timbre (rubberband)."""
    if not semitones and abs(speed - 1.0) < 1e-3:
        return path
    tmp = path + ".tmp.wav"
    f = f"rubberband=pitch={2 ** (semitones / 12):.5f}:tempo={speed:.4f}:formant=preserved"
    try:
        engine.run(["ffmpeg", "-y", "-i", path, "-af", f, "-ar", "44100", "-ac", "1", tmp])
        os.replace(tmp, path)
    except Exception:
        # sin rubberband: asetrate+atempo (cambia tono y compensa duracion)
        k = 2 ** (semitones / 12)
        engine.run(["ffmpeg", "-y", "-i", path, "-af", f"asetrate=44100*{k:.5f},aresample=44100,atempo={speed / k:.5f}", "-ac", "1", tmp])
        os.replace(tmp, path)
    return path


def _silence(path, seconds):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                    "-t", f"{seconds:.2f}", path], check=True)
    return path


@mcp.tool()
def make_short(folder: str = "", script: str = "", title: str = "", style: str = "viral",
               mode: str = "auto", narrate: bool = True, cta: str = "", progress_bar: bool = True,
               clips: list = None, music: str = "", voice_file: str = "", voice_sample: str = "",
               language: str = "es", music_volume: float = 0.0, name: str = "short_01.mp4",
               beats: list = None, cta_beat: dict = None, sfx_volume: float = 0.15, voice_lufs: float = -14.0, use_stock: bool = True, auto_music: bool = True, sfx: bool = True,
               voice_pitch: float = 0.0, voice_speed: float = 1.0) -> dict:
    """TODO EN UNO: crea el short completo. Funciona CON o SIN videos.

    - mode: auto (usa tus clips si hay; si no, genera todo) | clips | generado (sin videos: fondos animados +
      texto grande + particulas) | mixto (alterna tus clips con escenas generadas).
    - style: viral | cinematic | limpio | pixel | neon (ver list_templates).
    - script: lo que dira la voz (si vacio, lee guion.txt). title: titulo animado arriba.
    - narrate: False = sin voz (solo texto en pantalla y musica).
    - cta: frase final de llamada a la accion (ej. "Sigueme para mas") como tarjeta de cierre.
    - progress_bar: barra de progreso arriba. voice_sample/voice_file/music/clips como antes."""
    folder, vids, musics, voices, txts = _scan(folder)
    if cta_beat:
        cta_beat = dict(cta_beat)
        for k_ in ("image", "bg"):
            if cta_beat.get(k_) and not os.path.isabs(cta_beat[k_]):
                cta_beat[k_] = os.path.join(folder, cta_beat[k_])
    if clips:
        vids = [c if os.path.isabs(c) else os.path.join(folder, c) for c in clips]
    mode = {"auto": "clips" if vids else "generado"}.get(mode, mode)
    if mode in ("clips",) and not vids:
        return {"error": f"Modo 'clips' pero no hay videos en {folder}. Usa mode='generado'."}
    if mode == "mixto" and not vids:
        mode = "generado"
    if not script:
        g = next((t for t in txts if os.path.basename(t).lower().startswith("guion")), None)
        script = open(g, encoding="utf-8").read().strip() if g else ""
    if not script and not voice_file:
        return {"error": "Falta el guion: pasalo en 'script' o crea guion.txt en la carpeta."}
    preset = PRESETS.get(style, PRESETS["viral"])
    theme = preset["theme"]

    # 1) voz (o silencio)
    if voice_file:
        voice = voice_file if os.path.isabs(voice_file) else os.path.join(folder, voice_file)
    elif narrate:
        sample = voice_sample or os.environ.get("SHORTFORGE_VOICE", "")
        if sample and not os.path.isabs(sample) and os.path.exists(os.path.join(folder, sample)):
            sample = os.path.join(folder, sample)
        if not sample:
            for c in [*voices, os.path.join(HERE, "voice", "muestra.wav"), os.path.join(HERE, "voice", "muestra.m4a")]:
                if os.path.exists(c) and "voz" not in os.path.basename(c).lower():
                    sample = c
                    break
        voice = os.path.join(folder, "voz.wav")
        r = generate_voice(script, voice, sample, language, exaggeration=voice_exaggeration, cfg_weight=voice_cfg, pause=voice_pause)
        if "error" in r:
            return r
        _retune(voice, voice_pitch, voice_speed)
    else:
        voice = _silence(os.path.join(folder, "voz_silencio.wav"), max(8.0, len(script.split()) / 2.4 + 0.6))
        music_volume = music_volume or 0.5
    music_volume = music_volume or 0.15
    vdur = engine.probe(voice)["duration"]

    # 2) tiempos por palabra
    words, exact = None, False
    if narrate or voice_file:
        tw = transcribe_words(voice, language)
        if tw and "w" in tw[0]:
            try:
                engine.mute_artifacts(voice, tw)
            except Exception:
                pass
        if tw and "w" in tw[0]:
            words, exact = (engine.align_words(tw, script) if script else tw), True
    if not words:
        words = engine.estimate_words(script, vdur) if script else None
    if words and (narrate or voice_file):
        engine.fit_last_word(words, voice)
    needed = vdur + 0.4
    tdur = 0.25
    tl, center, gen_r, sfx_ev = [], [], [], []

    if mode == "clips":
        n = len(vids)
        share = (needed + tdur * (n - 1)) / n
        for i, v in enumerate(vids):
            use = min(engine.probe(v)["duration"], share)
            tl.append({"path": v, "start": 0, "end": round(use, 3), "grade": preset["grade"],
                       "zoom": preset["zooms"][i % len(preset["zooms"])], "fit": "cover"})
        total = sum(c["end"] for c in tl) - tdur * (n - 1)
        if total < needed:
            tl[-1]["hold"] = round(needed - total, 3)
        visible_end = max(total, needed)
    else:  # generado | mixto: un beat = una escena
        bl = scenes.plan_beats(script, beats)
        for b_ in bl:  # rutas relativas -> carpeta del proyecto
            for k_ in ("image", "bg", "clip"):
                if b_.get(k_) and not os.path.isabs(b_[k_]):
                    b_[k_] = os.path.join(folder, b_[k_])
        sents = [b["text"] for b in bl]
        nw = [max(len(x.split()), 1) for x in sents]
        bounds, cum = [0.0], 0
        for k in range(len(sents) - 1):
            cum += nw[k]
            wi = min(len(words) - 1, round(cum / sum(nw) * len(words)))
            bounds.append(max(words[wi]["s"], bounds[-1] + 1.1))
        bounds.append(max(needed, bounds[-1] + 1.1))
        cursors, vi, stock_ok = {}, 0, use_stock and bool(stock.get_key())
        stock_dir = os.path.join(folder, "stock")
        for i, bt in enumerate(bl):
            d = bounds[i + 1] - bounds[i]
            pad = tdur if i < len(bl) - 1 else 0
            src = None
            if bt.get("clip"):
                src = bt["clip"] if os.path.isabs(bt["clip"]) else os.path.join(folder, bt["clip"])
            elif mode == "mixto" and i % 2 == 0:
                src = vids[vi % len(vids)]
                vi += 1
            elif stock_ok and not bt.get("number") and i % 3 != 1 and i < len(bl) - 1:
                got = stock.search(bt.get("query", ""), stock_dir, 1, min_dur=min(d + pad, 4))
                src = got[0] if got else None
            if src:
                cd = engine.probe(src)["duration"]
                u = min(d + pad, cd)
                st = cursors.get(src, 0.0)
                if st + u > cd:
                    st = 0.0
                cursors[src] = st + u
                c = {"path": src, "start": round(st, 3), "end": round(st + u, 3), "grade": preset["grade"],
                     "zoom": preset["zooms"][i % len(preset["zooms"])], "fit": "cover"}
                if d + pad > u:
                    c["hold"] = round(d + pad - u, 3)
                tl.append(c)
            else:
                tl.append({"scene": bt, "theme": theme, "dur": round(d + pad, 3), "idx": i})
                sfx_ev.append((round(bounds[i] + 0.08, 2), "pop"))
                if bt.get("layout") == "stat":
                    sfx_ev.append((round(bounds[i] + 1.35, 2), "ding"))
        visible_end = bounds[-1]

    texts = [{"text": title, "start": 0.2, "end": min(3.0, needed), "position": "top", "anim": "pop"}] if title else []
    if cta:  # tarjeta de cierre
        cta_d = 1.9
        if tl:
            if "dur" in tl[-1]:
                tl[-1]["dur"] = round(tl[-1]["dur"] + tdur, 3)
            else:
                tl[-1]["end"] = round(tl[-1]["end"], 3)
        tl.append({"scene": cta_beat or {"text": cta, "emoji": "1f449"}, "theme": theme, "dur": cta_d, "idx": len(tl)})
        texts.append({"text": cta, "start": round(visible_end + 0.1, 2), "end": round(visible_end + cta_d - 0.2, 2),
                      "position": "bottom", "anim": "pop"})
        sfx_ev.append((round(visible_end + 0.05, 2), "pop"))

    skipped_music = []
    if not music and musics:
        music, skipped_music = _pick_music(musics, language)
    if not music and auto_music:
        music = scenes.groove(visible_end + (1.9 if cta else 0) + 1, os.path.join(folder, "_musica_auto.wav"),
                              bpm={"cinematic": 88, "limpio": 100, "pixel": 124, "neon": 118}.get(style, 112),
                              mood="dark" if style in ("cinematic", "neon") else "upbeat")
    out = os.path.join(folder, name)
    cap = dict(preset["caption"])
    cap.update({"center_ranges": center, "gen_ranges": gen_r, "theme": theme, "progress": progress_bar})
    cap["size"] = max(cap.get("size", 80), 108)
    has_voice = bool(narrate or voice_file)
    spec = {"clips": tl, "transition": VIRAL_TRANS.get(style, preset["transition"]) if mode != "clips" else preset["transition"],
            "transition_dur": tdur, "voice": voice if has_voice else None, "script": script, "words": words, "music": music or None, "music_volume": music_volume,
            "texts": texts, "caption_style": cap, "out": out, "sfx": sfx, "sfx_events": sfx_ev, "sfx_volume": sfx_volume, "voice_lufs": voice_lufs}
    res = engine.render(spec)
    _mark(out)
    d = res["duration"]
    prev = [engine.frame(out, round(t, 1), os.path.join(folder, f"short_preview_{k}.png"))
            for k, t in enumerate((0.8, d * 0.25, d * 0.5, d * 0.75, max(d - 0.8, 0.5)))]
    report = qa.check(out, voice if has_voice else None, res.pop("warnings", []))
    sheet = None
    if mode != "clips":
        try:
            sheet = _scene_sheet(out, folder, bounds, d)
        except Exception:
            sheet = None
    if skipped_music:
        res["audios_descartados_como_musica"] = skipped_music  # tenian voz hablada
    return {**res, "previews": prev, "qa_escenas": sheet, "style": style, "mode": mode, "escenas": len(tl),
            "words_exactos": exact, "qa": report, "publicar": _pack(out, folder, title, script, cta)}


@mcp.tool()
def list_templates() -> dict:
    """Catalogo de estilos, modos y escenas disponibles."""
    return {"styles": {k: v["desc"] for k, v in PRESETS.items()},
            "modes": {"auto": "usa tus clips si hay; si no, genera todo",
                      "clips": "solo tus videos", "generado": "sin videos: fondos animados + texto grande + particulas",
                      "mixto": "alterna tus clips con escenas generadas"},
            "escenas_virales": "cada frase = escena con emoji-sticker animado, rayos, flash, contador de numeros y SFX; "
                               "con clave Pexels alterna videos reales de stock (beats=[{text,emoji,number,query}] para dirigirlo)",
            "extras": {"cta": "tarjeta final con llamada a la accion", "progress_bar": "barra de progreso superior",
                       "narrate=false": "sin voz: solo texto y musica", "title": "titulo animado arriba"},
            "animaciones": {k: "make_animation(kind, spec) - ejemplo de spec en ANIM_EXAMPLES" for k in animations.KINDS},
            "ejemplos_spec": ANIM_EXAMPLES,
            "mezcla": "compose_video(segments=[{clip},{anim},{gen}...]) combina tus videos con animaciones y escenas generadas",
            "transiciones": ["fade", "slideup", "wipeleft", "circleopen", "zoomin", "dissolve", "pixelize"]}


ANIM_EXAMPLES = {
    "money-split": {"total": 1500, "currency": "US$", "title": "Asi se reparte tu sueldo", "dur": 24,
                    "parts": [{"name": "Necesidades", "pct": 50, "note": "renta, comida"}, {"name": "Deseos", "pct": 30}, {"name": "Ahorro", "pct": 20}],
                    "cta": "Guardalo"},
    "chain-reaction": {"title": "Todo empieza con un mensaje", "dur": 24, "result": "Cita confirmada", "cta": "Compartelo",
                       "steps": [{"label": "Escribes un mensaje", "kind": "domino"}, {"label": "El asistente responde", "kind": "ball"},
                                 {"label": "Se crea la cita", "kind": "lever"}, {"label": "Se confirma", "kind": "button"}]},
    "pixel-game": {"title": "SUPER LUNES", "dur": 24, "cta": "Sigueme para mas",
                   "levels": [{"name": "MONDAY 1-1", "enemy": "9AM MEETING"}, {"name": "TUESDAY 1-2", "enemy": "INBOX 99+"}]},
    "papercut": {"title": "Todo crece con paciencia", "dur": 22, "captions": ["Una semilla", "Un poco de agua", "Mucho tiempo"],
                 "cta": "Sigue creciendo"},
    "cross-section": {"title": "Por dentro de tu cafe", "subtitle": "corte transversal", "dur": 20, "cta": "Guardalo",
                      "layers": [{"name": "Espuma", "note": "aire y aceites", "color": "#F3E3C3", "share": 1},
                                 {"name": "Crema", "note": "la capa dorada", "color": "#C98B4A", "share": 1},
                                 {"name": "Espresso", "note": "el cuerpo", "color": "#5A3319", "share": 2.2},
                                 {"name": "Leche", "note": "suaviza todo", "color": "#EFE6DA", "share": 1.6}]},
    "zack-d-films": {"title": "Las aventuras de Pepe", "color": "azul", "personaje": {"piel": "media", "pelo": "castano", "bata": False}, "dur": 24, "cta": "Sigueme para la parte 2",
                     "scenes": [{"caption": "Pepe sale a pasear", "action": "walk"}, {"caption": "Y ve algo increible", "action": "surprised"},
                                {"caption": "Corre sin pensar", "action": "run"}, {"caption": "Salta el obstaculo", "action": "jump"},
                                {"caption": "Y lo celebra", "action": "dance"}]},
}


def _pack(out, folder, title, script, cta=""):
    """Portada propia + borrador de descripcion/hashtags junto al video (nunca rompe el render)."""
    try:
        r = publicar.build(out, folder, title=title, narration=script, cta=cta)
    except Exception as e:
        return {"error": f"no se pudo crear la portada/descripcion: {e}"}
    if isinstance(r, dict):  # REGLA: el usuario recibe los archivos en el chat, no un camino que quiza no pueda abrir
        r["ENTREGAR"] = {"archivos": [out, r.get("portada"), r.get("archivo")],
                         "regla": "Envia SIEMPRE el video, la portada y el _publicar.md al usuario en el chat "
                                  "(SendUserFile o el medio de entrega del cliente). Nunca respondas solo con una ruta."}
    return r


@mcp.tool()
def publicar_video(video: str, titulo: str = "", descripcion: str = "", hashtags: list = None,
                   folder: str = "", segundo_portada: float = -1) -> dict:
    """Prepara un video para subirlo a Instagram/TikTok/Facebook: PORTADA propia (PNG 9:16 y 3:4 para la cuadricula),
    descripcion con ganchos y HASHTAGS, y las instrucciones para subirlo como Reel. Se llama sola tras cada video;
    usala de nuevo con la descripcion/hashtags que escriba el subagente short-publicador, o con segundo_portada para
    elegir el fotograma. Escribe <video>_publicar.md junto al video."""
    folder = folder or os.path.dirname(os.path.abspath(video))
    if not os.path.isabs(video):
        video = os.path.join(folder, video)
    if not os.path.isfile(video):
        return {"error": f"No existe {video}"}
    return publicar.build(video, folder, title=titulo, caption=descripcion, hashtags=hashtags or None,
                          cover_t=None if segundo_portada < 0 else segundo_portada)


def _previews(out, folder, d, prefix="short_preview"):
    return [engine.frame(out, round(t, 1), os.path.join(folder, f"{prefix}_{k}.png"))
            for k, t in enumerate((0.8, d * 0.25, d * 0.5, d * 0.75, max(d - 0.8, 0.5)))]


def _scene_sheet(out, folder, bounds, total):
    """Hoja de contacto: para CADA escena, un fotograma al inicio y otro al final (donde el zoom/scroll es maximo).
    Sirve para ver recortes de imagenes, texto cortado o stickers que tapan subtitulos."""
    from PIL import Image
    tiles = []
    for i in range(len(bounds) - 1):
        for t in (bounds[i] + 0.45, bounds[i + 1] - 0.25):
            p = os.path.join(folder, "_qa_tmp.png")
            engine.frame(out, round(min(max(t, 0.1), total - 0.1), 2), p)
            tiles.append(Image.open(p).convert("RGB").resize((216, 384)))
    cols = 6
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 220, rows * 388), (30, 30, 30))
    for k, im in enumerate(tiles):
        sheet.paste(im, ((k % cols) * 220, (k // cols) * 388))
    path = os.path.join(folder, "escenas_qa.png")
    sheet.save(path)
    os.remove(os.path.join(folder, "_qa_tmp.png"))
    return path


@mcp.tool()
def make_animation(kind: str, spec: dict = None, folder: str = "", name: str = "animacion_01.mp4",
                   script: str = "", narrate: bool = False, voice_file: str = "", voice_sample: str = "", music: bool = True,
                   voice_pitch: float = 0.0, voice_speed: float = 1.0) -> dict:
    """Crea una ANIMACION ilustrada vertical SIN necesitar videos: dibujada por codigo, con musica y efectos de sonido.

    kind: money-split | chain-reaction | pixel-game | papercut | cross-section (corte transversal) | zack-d-films (persona animada; spec.personaje: piel clara|media|morena|oscura, pelo negro|castano|rubio|rojo|gris, bata True para doctor)  (ver ANIM_EXAMPLES en list_templates).
    spec: datos de la animacion (si se omite se usa el ejemplo). Todos aceptan "dur" (segundos).
    script + narrate=True: ademas la locutas con tu voz clonada y subtitulos. voice_pitch = semitonos para cambiar el tono de la voz (+2 mas aguda, -3 mas grave), voice_speed = velocidad (0.9-1.15);
    voice_sample = TU muestra de voz (se clona);
    voice_file = una narracion YA grabada (se usa tal cual, NO se clona)."""
    if kind not in animations.KINDS:
        return {"error": f"kind debe ser uno de {list(animations.KINDS)}"}
    spec = {**ANIM_EXAMPLES[kind], **(spec or {})}  # lo que falte se completa con el ejemplo
    folder = _folder(folder)
    os.makedirs(folder, exist_ok=True)
    if script and (narrate or voice_file):
        return compose_video([{"anim": kind, "spec": spec}], folder=folder, script=script, narrate=narrate,
                             voice_file=voice_file, voice_sample=voice_sample, voice_pitch=voice_pitch, voice_speed=voice_speed, name=name)
    out = os.path.join(folder, name)
    res = animations.render_animation(kind, spec, out, music)
    _mark(out)
    return {**res, "previews": _previews(out, folder, res["duration"], "anim_preview"), "qa": qa.check(out)}


@mcp.tool()
def compose_video(segments: list, folder: str = "", script: str = "", title: str = "", style: str = "viral",
                  narrate: bool = True, voice_file: str = "", voice_sample: str = "", music: str = "",
                  music_volume: float = 0.15, cta: str = "", name: str = "mezcla_01.mp4",
                  language: str = "es", voice_pitch: float = 0.0, voice_speed: float = 1.0,
                  director_check: bool = True, sfx_volume: float = 0.15,
                  voice_exaggeration: float = 0.5, voice_cfg: float = 0.5, subtitles: bool = True, voice_pause: float = 0.22, cover_title: str = "", caption_style: dict = None, sfx_events: list = None) -> dict:
    """MEZCLA tus videos con escenas generadas y animaciones en el orden que quieras.

    segments: lista en orden, cada elemento uno de:
      {"clip": "a.mp4", "start": 0, "end": 4}            tu video (recortado)
      {"anim": "money-split", "spec": {...}}              animacion ilustrada (spec.dur = segundos, ej. 8)
      {"gen": "FRASE OPCIONAL", "dur": 3}                 fondo animado del estilo con texto grande
      cualquier segmento acepta "sfx": [[0.1,"hus"],[0.6,"boing"]] (efectos de sonido en ese segundo del segmento; hus|whoosh|pop|ding|boom|boing)
      cualquier segmento acepta "say": "frase que se dice ahi" -> la duracion se ajusta sola a la voz real (sincronia exacta)
      {"scene": {"layout": "phone", "image": "captura.png", "extras": ["2728"]}, "dur": 3}   escena viral (phone/stat/bigword/photo/logo)
      cualquier segmento acepta "muestra": "importar" (lo que enseña de verdad). REGLA DEL DIRECTOR: si la frase habla de algo que
      la pantalla no muestra (ej. dice "migracion" y se ve una captura cualquiera) se rechaza antes de generar la voz
      (director_check=False para saltarla). Artes de UI: importar | vista_previa | deshacer; ambiente: noche | papeles | paisaje; problema: chat | fuga | reloj | recepcion | espera (usa uno distinto en cada escena).
    script: si lo das, se locuta (voz clonada) con subtitulos sobre todo el video; si no, solo musica/animaciones."""
    folder = _folder(folder)
    _load_pron(folder)
    preset = PRESETS.get(style, PRESETS["viral"])
    theme, tdur = preset["theme"], 0.25
    segments = [dict(sg) for sg in segments]
    if director_check:
        problems = director.check(segments)
        if problems:
            return {"error": "El director rechazo el guion visual: lo que se dice no se ve en pantalla. Corrige y reintenta.",
                    "incoherencias": problems}
    if any(sg.get("say") for sg in segments):  # SINCRONIA: cada segmento dura lo que tarda su frase en la voz real
        if not script:
            script = " ".join(sg["say"] for sg in segments if sg.get("say"))
        if not voice_file:
            sample, verr = _pick_voice_sample(folder, voice_sample)
            if verr:
                return verr
            vp = os.path.join(folder, "voz.wav")
            r = generate_voice(script, vp, sample, language, exaggeration=voice_exaggeration, cfg_weight=voice_cfg, pause=voice_pause)
            if "error" in r:
                return r
            _retune(vp, voice_pitch, voice_speed)
            voice_file = vp
        vpath = voice_file if os.path.isabs(voice_file) else os.path.join(folder, voice_file)
        vd0 = engine.probe(vpath)["duration"]
        tw0 = transcribe_words(vpath, language)
        if tw0 and "w" in tw0[0]:  # quita ruidos raros del TTS entre frases (no toca palabras reconocidas)
            try:
                engine.mute_artifacts(vpath, tw0)
                _whisper_seed(vpath, tw0, language)
            except Exception:
                pass
        w0 = engine.align_words(tw0, script) if tw0 and "w" in tw0[0] else engine.estimate_words(script, vd0)
        engine.fit_last_word(w0, vpath)
        cum, starts = 0, []
        for sg in segments:
            starts.append(0.0 if not starts else max(0.0, w0[min(cum, len(w0) - 1)]["s"] - 0.12))
            cum += len((sg.get("say") or "").split())
        starts.append(max(vd0 + 0.5, starts[-1] + 1.0))
        for k, sg in enumerate(segments):
            sg["dur"] = round(max(1.2, starts[k + 1] - starts[k]), 3)
            if "anim" in sg:
                sg["spec"] = {**(sg.get("spec") or {}), "dur": sg["dur"]}
        narrate = True
    n = len(segments)
    tl, texts, durs = [], [], []
    for i, sg in enumerate(segments):
        pad = tdur if i < n - 1 else 0
        if "clip" in sg:
            p = sg["clip"] if os.path.isabs(sg["clip"]) else os.path.join(folder, sg["clip"])
            cd = engine.probe(p)["duration"]
            st = float(sg.get("start", 0))
            d = float(sg.get("end", cd)) - st
            u = min(d + pad, cd - st)
            c = {"path": p, "start": st, "end": round(st + u, 3), "grade": preset["grade"],
                 "zoom": preset["zooms"][i % len(preset["zooms"])], "fit": sg.get("fit", "cover")}
            if d + pad > u:
                c["hold"] = round(d + pad - u, 3)
            tl.append(c)
        elif "anim" in sg:
            if sg["anim"] not in animations.KINDS:
                return {"error": f"anim debe ser uno de {list(animations.KINDS)}"}
            sp = {**ANIM_EXAMPLES[sg["anim"]], **(sg.get("spec") or {})}  # lo que falte se completa con el ejemplo
            d = float(sp.get("dur", 10))
            sp["dur"] = d + pad
            ap = os.path.join(folder, f"_anim_{i}.mp4")
            animations.render_animation(sg["anim"], sp, ap, with_music=False)
            tl.append({"path": ap, "start": 0, "end": round(d + pad, 3), "grade": "none"})
        elif "scene" in sg:  # escena con layout (phone/stat/bigword/logo...) igual que los beats de make_short
            d = float(sg.get("dur", 3))
            bt = dict(sg["scene"])
            if bt.get("image") and not os.path.isabs(bt["image"]):
                bt["image"] = os.path.join(folder, bt["image"])
            tl.append({"scene": bt, "theme": theme, "dur": round(d + pad, 3), "idx": i})
        else:
            d = float(sg.get("dur", 3))
            tl.append({"gen": theme, "dur": round(d + pad, 3), "idx": i})
            if sg.get("gen"):
                texts.append({"text": sg["gen"], "start": round(sum(durs) + 0.15, 2), "end": round(sum(durs) + d - 0.1, 2),
                              "position": "center", "anim": "pop"})
        durs.append(d)
    visible = sum(durs)
    sfx_ev = []  # efectos por segmento: {"sfx": [[segundos_desde_el_inicio, "hus"], ...]} (hus, whoosh, pop, ding, boom, boing)
    for i, sg in enumerate(segments):
        for off, nm in sg.get("sfx", []):
            sfx_ev.append((round(sum(durs[:i]) + float(off), 2), nm))
    # voz opcional
    voice, words, has_voice = None, None, False
    if script and (narrate or voice_file):
        if voice_file:
            voice = voice_file if os.path.isabs(voice_file) else os.path.join(folder, voice_file)
        else:
            sample, verr = _pick_voice_sample(folder, voice_sample)
            if verr:
                return verr
            voice = os.path.join(folder, "voz.wav")
            r = generate_voice(script, voice, sample, language)
            if "error" in r:
                return r
            _retune(voice, voice_pitch, voice_speed)
        has_voice = True
        vd = engine.probe(voice)["duration"]
        tw = transcribe_words(voice, language)
        words = engine.align_words(tw, script) if tw and "w" in tw[0] else engine.estimate_words(script, vd)
        engine.fit_last_word(words, voice)
        if vd + 0.4 > visible:  # la voz es mas larga: congela el ultimo segmento
            tl[-1]["hold"] = round(tl[-1].get("hold", 0) + vd + 0.4 - visible, 3) if "dur" not in tl[-1] else tl[-1].get("hold", 0)
            if "dur" in tl[-1]:
                tl[-1]["dur"] = round(tl[-1]["dur"] + vd + 0.4 - visible, 3)
            visible = vd + 0.4
    if title:
        texts.append({"text": title, "start": 0.2, "end": min(3.0, visible), "position": "top", "anim": "pop"})
    if cta:
        tl.append({"gen": theme, "dur": 1.9, "idx": len(tl)})
        texts.append({"text": cta, "start": round(visible + 0.1, 2), "end": round(visible + 1.7, 2), "position": "center", "anim": "pop"})
    skipped_music = []
    if music == "none":  # el usuario pidio SIN musica
        music = None
    elif not music:
        music, skipped_music = _pick_music([a for a in _scan(folder)[2]], language)
    cap = dict(preset["caption"])
    cap.update({"theme": theme, "progress": True, "y": 1480})
    cap.update(caption_style or {})  # p. ej. una palabra a la vez, grande (estilo de los reels que si tienen vistas)
    out = os.path.join(folder, name)
    res = engine.render({"clips": tl, "transition": preset["transition"], "transition_dur": tdur,
                         "voice": voice if has_voice else None, "script": script if subtitles else None, "words": words if subtitles else None,
                         "music": music or None, "music_volume": music_volume, "sfx_volume": sfx_volume, "sfx_events": sfx_ev + [tuple(e) for e in (sfx_events or [])], "texts": texts,
                         "caption_style": cap, "out": out})
    _mark(out)
    d = res["duration"]
    report = qa.check(out, voice if has_voice else None, res.pop("warnings", []))
    extra = {"musica_usada": os.path.basename(music) if music else None}
    if skipped_music:
        extra["audios_descartados_como_musica"] = skipped_music  # tenian voz hablada
    extra["publicar"] = _pack(out, folder, cover_title or title or cta, script, cta)
    try:  # inspeccion local (sin APIs): hoja de fotogramas + espectrograma + transcripcion + ruidos; desactivar con INSPECCION=0
        if os.environ.get("INSPECCION", "1") != "0":
            import inspeccion
            extra["inspeccion"] = inspeccion.inspeccionar(out, 12, voice if has_voice else None, folder)
    except Exception as e:
        extra["inspeccion"] = {"error": str(e)[:200]}
    return {**res, "previews": _previews(out, folder, d), "segmentos": n, "qa": report, **extra}


@mcp.tool()
def make_reel(spec: dict, folder: str = "") -> dict:
    """REEL DECLARATIVO: frases/escenas + fondos (video de stock, animados por codigo, tu video o foto) + musica a elegir +
    voz clonada opcional + animacion stickman encima. Sirve para motivacionales, datos curiosos, tips, trends y mezclas.

    spec: {"name":"reel.mp4", "voice":true|false, "music":"motivacional|epica|calma|lofi|upbeat|dark|archivo.mp3|none",
           "music_volume":0.14, "voice_exaggeration":0.5, "subtitles":null, "cta":"",
           "scenes":[{"text":"frase en pantalla","hl":["palabra"],"bg":"ocean waves"|{"stock":..}|{"proc":"waves"}|{"video":..}|{"image":..},
                      "say":"lo que dice la voz (si voice)","dur":5,"text_pos":"center|upper|lower",
                      "stick":{"actors":[...],"props":[...]}}]}
    Fondos animados por codigo (sin internet): waves, brain, stars, sunrise, particles, city, rain. Con clave de Pexels (set_pexels_key)
    o videos propios en stock/ se usan videos reales; si no hay, cae al animado por codigo y te lo dice en `fondos`.
    Con voz, cada escena necesita `say` (o `text`, que se locuta). Sin voz, cada escena dura `dur`. Ver catalogo_reels().

    OBLIGATORIO: `briefing` = respuestas del usuario a preguntas_video (idea, estilo de animacion, momento/que hace la animacion, voz) y `estilo`
    (id de galeria: stick|stock_cinetico|pixel_game|chain_reaction|cross_section|papercut|zack_d_films|money_split|phone_mockup|arte|infografia).
    Cada escena puede traer otro motor: {"anim":"chain-reaction|pixel-game|cross-section|papercut|money-split|zack-d-films","spec":{...}},
    {"estilo":"phone","image":"web/captura.png","scroll_from":0,"scroll_to":0.5,"extras":["📅"]}, {"estilo":"art","art":"noche|papeles|chat|reloj|recepcion|espera|..."}.
    Valida antes con validar_reel (segundos, sin renderizar). `miniatura` = especificacion de la portada (ver miniaturas.py)."""
    import reel
    folder = _folder(folder)
    try:
        reel.exigir_briefing(spec)  # sin las preguntas previas al usuario no se produce nada
        kw, info = reel.build(spec, folder)
    except Exception as e:
        return {"error": str(e)}
    kw["director_check"] = spec.get("director_check", True)
    res = compose_video.fn(**kw) if hasattr(compose_video, "fn") else compose_video(**kw)
    res["reel"] = info
    try:  # portada limpia con titulo grande (reemplaza el fotograma suelto)
        pub0 = res.get("publicar") or {}
        if "error" not in res and pub0.get("portada"):
            t0 = kw.get("cover_title") or ""
            try:  # miniatura que "jala el ojo" (miniaturas.py); si falla, portada limpia simple
                import miniaturas
                miniaturas.crear(miniaturas.auto({**spec, "cover_title": t0 or spec.get("cover_title", "")}, folder), pub0["portada"], folder)
                res["miniatura"] = True
            except Exception as e2:
                res["aviso_miniatura"] = str(e2)[:120]
                if reel.portada_limpia(spec, pub0["portada"], t0):
                    res["portada_limpia"] = True
    except Exception as e:
        res["aviso_portada"] = f"se dejo la portada simple: {str(e)[:120]}"
    try:  # queda en el historial: ningun video futuro puede repetirlo
        import historial
        if "error" not in res and spec.get("formato") != "test":  # los videos de prueba no cuentan como contenido usado
            historial.registrar(spec.get("name", "reel"), spec.get("formato", "reel"), spec.get("trend"), spec.get("tema", ""),
                                " ".join((s_.get("say") or s_.get("text") or "") for s_ in spec.get("scenes", [])), spec.get("estilo", "stick"))
    except Exception:
        pass
    # atribucion de la musica (CC BY): se agrega a la descripcion lista para copiar
    try:
        import musica
        at = musica.attribution(kw.get("music") if kw.get("music") != "none" else "")
        pub = res.get("publicar") or {}
        if at and pub.get("archivo") and os.path.exists(pub["archivo"]):
            t = open(pub["archivo"], encoding="utf-8").read()
            if at not in t and "## Portada" in t:
                t = t.replace("## Portada", at + "\n\n## Portada", 1)
                open(pub["archivo"], "w", encoding="utf-8").write(t)
        if at:
            res["atribucion_musica"] = at
    except Exception:
        pass
    return res


@mcp.tool()
def batch_videos(specs: list, folder: str = "") -> dict:
    """Produce VARIOS videos seguidos (ej. los 3 del dia). Cada elemento es un spec de make_reel o {"compose": {...}} (compose_video).
    La voz repetida se reutiliza (cache). Devuelve por video: ruta, portada, descripcion o el error; ninguno detiene a los demas."""
    folder = _folder(folder)
    out = []
    for i, sp in enumerate(specs):
        try:
            if isinstance(sp, dict) and "compose" in sp:
                r = (compose_video.fn if hasattr(compose_video, "fn") else compose_video)(**{"folder": folder, **sp["compose"]})
            else:
                r = (make_reel.fn if hasattr(make_reel, "fn") else make_reel)(sp, folder)
            pub = r.get("publicar", {}) if isinstance(r, dict) else {}
            out.append({"n": i + 1, "ok": "error" not in r, "video": r.get("out"), "duracion": r.get("duration"),
                        "entregar": (pub.get("ENTREGAR") or {}).get("archivos"), "error": r.get("error"), "incoherencias": r.get("incoherencias")})
        except Exception as e:
            out.append({"n": i + 1, "ok": False, "error": str(e)[:300]})
    est = [sp.get("estilo", "stick") for sp in specs if isinstance(sp, dict) and "compose" not in sp]
    rep = sorted({e for e in est if est.count(e) > 1})
    res_b = {"videos": out, "ok": sum(1 for o in out if o["ok"]), "total": len(out),
             "regla": "Envia al usuario CADA video, su portada y su _publicar.md en el chat (no solo rutas)."}
    if rep:
        res_b["aviso_variedad"] = f"estilos de animacion repetidos en el lote: {rep}. Cambia alguno (opciones_video('animaciones'))."
    return res_b


@mcp.tool()
def validar_reel(spec: dict, folder: str = "") -> dict:
    """Valida un spec de make_reel SIN renderizar (segundos): briefing de preguntas previas, historial (no repetir), director (lo que se dice debe verse),
    fondos de stock (avisa si el clip es pantalla verde/silueta o cayo a fondo animado) y duracion estimada. Llamala SIEMPRE antes de make_reel/batch_videos:
    cada rechazo del director despues de renderizar cuesta minutos."""
    import reel
    return reel.validar(spec, _folder(folder))


@mcp.tool()
def puerta_calidad(video: str, texto_esperado: str = "") -> dict:
    """PUERTA DE CALIDAD: llamala SIEMPRE antes de entregar un video. Bloquea (ok=false) si hay ruido entre frases, la marca suena mal ('Enculamente'), pausas > 25 %%
    o lo que se oye difiere del guion. Si falla: corrige la causa y re-renderiza solo lo afectado; no entregues."""
    import inspeccion
    return inspeccion.puerta(video, os.path.dirname(os.path.abspath(video)), texto_esperado or None)


@mcp.tool()
def analizar_referencia(video: str, nombre: str = "", umbral_corte: float = 0.1) -> dict:
    """ANALIZADOR DE VIDEOS DE REFERENCIA (local, sin APIs). Saca la ficha de un video que el usuario te pasa: cortes y ritmo visual, transcripcion con tiempos,
    palabras por segundo, pausas, gancho de los primeros 3 s, sonoridad, BPM y volumen de la musica, efectos (boom/whoosh/ding) con su tiempo, paleta por plano,
    hoja de fotogramas (abrela con Read) y el tramo de voz mas limpio (`voz_ref.wav`). Se guarda en referencias/<nombre>/. Luego usa plantilla_referencia
    para generar OTRA version con un tema nuevo. La muestra de voz solo se usa para clonar si la voz es del usuario o tiene permiso de su dueno."""
    import referencia
    f = referencia.analizar(video, nombre or None, umbral_corte)
    f.pop("palabras", None)
    return f


@mcp.tool()
def plantilla_referencia(nombre: str, tema: str, marca: str = "kuramente", estilo: str = "stick") -> dict:
    """Esqueleto de spec que copia el RITMO de una referencia ya analizada (duracion y nº de palabras por escena, efectos con su tiempo, volumen de musica,
    pausas, subtitulos de una palabra si el original es rapido) con un TEMA NUEVO. Despues: preguntas al usuario (tema, estilo, voz), escribe los `say`,
    apruebalos, validar_reel y make_reel. Copia estructura y estilo, nunca el guion ni las imagenes del original."""
    import referencia
    return referencia.plantilla(nombre, tema, marca, estilo)


@mcp.prompt()
def nuevo_video(marca: str = "kuramente", cantidad: int = 1) -> str:
    """Flujo completo para crear videos nuevos con todas las mejoras del MCP."""
    return (f"Usa el MCP shortforge para crear {cantidad} video(s) de la marca {marca}. Por CADA video, en este orden: "
            "1) lee APRENDIZAJES.md y historial; 2) llama preguntas_video(marca, tipo_idea, tema, n_video, estilo_anterior) y lanza esas preguntas con AskUserQuestion "
            "(idea de la galeria -> estilo de animacion distinto al anterior -> que debe HACER la animacion, sugiriendo momentos -> voz, duracion y musica); "
            "3) escribe el guion con el estilo elegido (gancho de problema/pregunta, valor, marca solo al final, cierre con 'sigueme' y pregunta); "
            "4) arma el spec con briefing + estilo + miniatura y validalo con validar_reel hasta que ok=true; "
            "5) make_reel o batch_videos (uno a la vez: la voz usa CPU); 6) inspeccionar_video (ritmo, ruidos, hoja de fotogramas con Read); "
            "7) escribe el _publicar.md (descripcion, hashtags, pregunta para comentarios); 8) entrega SIEMPRE video + portada + _publicar.md con SendUserFile; "
            "9) commit y push sin voz/claves. No repitas temas, ganchos ni estilos del video anterior.")


@mcp.tool()
def opciones_video(tipo: str = "ganchos", marca: str = "", n: int = 4, incluir_usados: bool = False, tema: str = "") -> dict:
    """Galeria de ideas para OFRECER al usuario antes de producir: tipo = "ganchos" (formulas como 'Tienes que dejar de...'),
    "trends" (virales vigentes, ver galeria/galeria.json y short-tendencias) o "animaciones" (estilos de animacion distintos al stickman, ordenados por tema y por menos usados; pasa `tema`), "educativos" (temas con datos verificados por marca:
    'kuramente' o 'bundigital'). Devuelve solo lo que AUN NO se uso (historial_contenido.json). REGLA: antes de escribir un guion,
    presenta 3-4 de estas opciones al usuario (AskUserQuestion) y deja que elija; pregunta tambien la voz."""
    import galeria
    try:
        return {"tipo": tipo, "marca": marca, "opciones": galeria.opciones(tipo, marca, n, incluir_usados, tema),
                "regla": "Ofrece estas opciones al usuario con AskUserQuestion (formato -> idea concreta -> voz). No elijas tu solo."}
    except ValueError as e:
        return {"error": str(e)}


@mcp.tool()
def plan_semana(marca: str = "kuramente", seguidores: int = 12, meta_seguidores: int = 10000, meta_vistas: int = 50000, dias: int = 7,
                presupuesto_usd: float = 0, videos_por_dia: int = 2) -> dict:
    """EQUIPO DE MARKETING: plan de crecimiento con veredicto de REALISMO de la meta (vistas y gasto necesarios con supuestos explicitos), pilares de contenido,
    rutina diaria (publicar, comunidad, Insights) y pauta. Agentes: short-estratega-crecimiento, short-analista-metricas, short-copy-hooks,
    short-community-manager, short-alianzas, short-pauta. Playbook en marketing/PLAYBOOK.md."""
    import marketing
    return marketing.plan_semana(marca, seguidores, meta_seguidores, meta_vistas, dias, presupuesto_usd, videos_por_dia)


@mcp.tool()
def brief_guion(marca: str = "kuramente", idea: str = "", estilo: str = "stick", duracion_s: int = 35) -> dict:
    """Material para ESCRIBIR BIEN el guion de un video: reglas de redaccion hablada, antipatrones de folleto, ejemplo malo/bueno, datos verificados de la marca,
    palabras objetivo. Luego escribe 3 borradores distintos, pasalos por guion_checklist y muestralos COMPLETOS al usuario para que apruebe uno antes de renderizar."""
    import galeria
    return galeria.brief_guion(marca, idea, estilo, duracion_s)


@mcp.tool()
def guion_checklist(guion: str, marca: str = "Kuramente") -> dict:
    """Revisa un guion con metricas objetivas: gancho (max 12 palabras), ritmo hablado, frases de folleto, lista de funciones, escena concreta (hora/dialogo/nombre),
    marca solo al final, siglas que la voz lee mal y cierre con accion. Devuelve puntaje 0-100 y avisos; corrige hasta ok (>=70) antes de mostrarselo al usuario."""
    import galeria
    return galeria.guion_checklist(guion, marca)


@mcp.tool()
def preguntas_video(marca: str = "", tipo_idea: str = "ganchos", tema: str = "", n_video: int = 1, estilo_anterior: str = "") -> dict:
    """Serie de preguntas para lanzar con AskUserQuestion ANTES de CADA video: idea (galeria, sin repetir) -> estilo de animacion
    (sugerencias segun el tema y distintas al video anterior) -> que debe hacer la animacion (momentos sugeridos del estilo) -> voz/duracion/musica.
    tipo_idea: ganchos | trends | educativos. estilo_anterior: id del estilo del video previo (se evita para variar)."""
    import galeria
    return galeria.preguntas(marca, tipo_idea, tema, n_video, estilo_anterior)


@mcp.tool()
def catalogo_reels(folder: str = "") -> dict:
    """Lista lo que puedes usar en make_reel: fondos animados, estilos de musica, tu libreria (music/, stock/), estado de Pexels."""
    import layers, musica, reel as _reel
    folder = _folder(folder)
    stock_files = []
    for d in _reel.STOCK_DIRS(folder):
        if os.path.isdir(d):
            stock_files += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(_reel.VID_EXT + _reel.IMG_EXT)]
    return {"fondos_animados": {k: list(v)[:4] for k, v in layers.ALIAS.items()}, "estilos_musica": musica.STYLES,
            "tu_musica": musica.list_library(folder), "tu_stock": stock_files,
            "stock_real": {"pixabay": "activo" if stock.get_pixabay_key() else "sin clave (gratis e inmediata: pixabay.com/api/docs, luego set_stock_key('pixabay', clave))",
                       "pexels": "activo" if stock.get_key() else "sin clave (pexels puede tener las claves nuevas pausadas)"},
            "sin_claves": "tus clips en stock/ o los fondos animados por codigo (olas, cerebro, estrellas, amanecer, particulas, ciudad, lluvia)",
            "voces": "make_reel con voice=true clona tu voz; voice=false = solo musica y texto"}


@mcp.tool()
def registrar_aprendizaje(error: str, regla: str, comprobacion: str = "", seccion: str = "General") -> dict:
    """Guarda en APRENDIZAJES.md un error que el usuario corrigio y la regla para que NO se repita. Llamala cada vez que te corrijan algo.
    error: que paso mal; regla: que hacer siempre; comprobacion: como verificar (opcional); seccion: Voz y pronunciacion | Guion y humor | Entrega | Audio | Seguridad y repo | General."""
    p = os.environ.get("SHORTFORGE_APRENDIZAJES") or os.path.join(HERE, "APRENDIZAJES.md")
    txt = open(p, encoding="utf-8").read() if os.path.exists(p) else "# Aprendizajes (errores que NO deben repetirse)\n"
    entry = f"- ERROR: {error.strip()}\n  REGLA: {regla.strip()}" + (f" Comprobacion: {comprobacion.strip()}" if comprobacion.strip() else "") + "\n"
    head = f"## {seccion.strip()}"
    parts = re.split(r"(?m)^(?=## )", txt)  # [titulo+intro, "## Sec ...", ...]
    for k, part in enumerate(parts):
        if part.startswith(head + "\n") or part.strip() == head:
            parts[k] = part.rstrip("\n") + "\n" + entry + "\n"
            break
    else:
        parts.append(f"{head}\n{entry}\n")
    txt = "".join(parts)
    open(p, "w", encoding="utf-8").write(txt)
    return {"ok": True, "archivo": p, "seccion": seccion}


@mcp.tool()
def inspeccionar_video(video: str, fotogramas: int = 12) -> dict:
    """Inspecciona un video LOCALMENTE (sin APIs ni claves) para que Claude lo 'vea' y 'escuche' con datos: hoja de fotogramas con tiempos (imagen),
    espectrograma del audio (imagen), transcripcion por palabra con tiempos (Whisper), ruidos raros entre frases, silencios largos, sonoridad (LUFS),
    picos/clipping y comprobacion del nombre de la marca. Devuelve rutas de imagenes: abrelas con Read y reporta lo que ves/oyes con tiempos.
    Usalo ANTES de entregar un video."""
    import inspeccion
    p = video if os.path.isabs(video) else os.path.join(os.getcwd(), video)
    return inspeccion.inspeccionar(p, fotogramas)


@mcp.tool()
def set_stock_key(provider: str, key: str) -> dict:
    """Guarda la clave GRATIS de un proveedor de stock: provider = "pixabay" (recomendado: clave inmediata en pixabay.com/api/docs) o "pexels"."""
    p = provider.strip().lower()
    if p not in ("pixabay", "pexels"):
        return {"error": "provider debe ser 'pixabay' o 'pexels'"}
    stock.save_provider_key(p, key)
    return {"ok": True, "nota": f"Listo: make_reel y make_short usaran videos reales de {p}. Sin clave siguen los fondos animados por codigo."}


@mcp.tool()
def set_pexels_key(key: str) -> dict:
    """Guarda tu clave GRATIS de Pexels (https://www.pexels.com/api/) para usar videos reales de stock en make_short."""
    stock.save_key(key)
    return {"ok": True, "nota": "Listo: make_short ahora mezcla videos de stock reales con las escenas generadas."}


@mcp.tool()
def buscar_stock(query: str, folder: str = "", n: int = 3) -> dict:
    """Descarga n videos verticales de stock (Pexels, libres de derechos) para 'query' (mejor en ingles) a folder/stock."""
    if not stock.get_key():
        return {"error": "Falta la clave gratis de Pexels: crea una en https://www.pexels.com/api/ y llama set_pexels_key(key)."}
    r = stock.search(query, os.path.join(_folder(folder), "stock"), n)
    return {"videos": r} if r else {"error": "Sin resultados o sin conexion."}


@mcp.tool()
def audio_check(video: str) -> dict:
    """Analiza el AUDIO de un video (LUFS, pico, silencios, recortes) y dice si cumple el objetivo para redes (-14 LUFS).
    Si falla: sube la voz con voice_lufs/baja music_volume (0.08-0.15) o sfx_volume (0.08-0.25; por defecto 0.15, suave) en make_short."""
    return qa.audio_check(video)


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
def _has_speech(path, language="es"):
    """True si el audio contiene voz hablada (una narracion, una grabacion): NO sirve como musica de fondo."""
    import tempfile
    try:
        fw = _ensure("faster_whisper", "faster-whisper")
        tmp = os.path.join(tempfile.gettempdir(), f"_sf_speech_{os.getpid()}.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-t", "30", "-ac", "1", "-ar", "16000", tmp], check=True)
        segs, _ = fw.WhisperModel("tiny", compute_type="int8").transcribe(tmp, language=language, word_timestamps=True, vad_filter=True)
        ws = [w for s_ in segs for w in s_.words if len(w.word.strip()) > 1 and w.probability > 0.45]
        os.remove(tmp)
        return len(ws) >= 6
    except Exception:
        return False


def _pick_music(cands, language="es"):
    """Primer audio de la carpeta que de verdad sea musica (descarta voces/narraciones). Devuelve (ruta, descartados)."""
    skipped = []
    for a in cands:
        if _has_speech(a, language):
            skipped.append(os.path.basename(a))
            continue
        return a, skipped
    return "", skipped


def _whisper_seed(media, words, language="es", model="small"):
    """Guarda en la cache de Whisper las palabras ya conocidas de `media` (p. ej. tras silenciar ruidos: mismas palabras, audio nuevo)."""
    try:
        import hashlib
        import json as _json
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", media, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True, check=True).stdout
        key = hashlib.sha1(raw + f"|{language}|{model}".encode()).hexdigest()
        cpath = os.path.join(os.path.expanduser("~"), ".shortforge", "whispercache", key + ".json")
        os.makedirs(os.path.dirname(cpath), exist_ok=True)
        _json.dump(words, open(cpath, "w"))
    except Exception:
        pass


def transcribe_words(media: str, language: str = "es", model: str = "small") -> list:
    """Tiempos por palabra con faster-whisper (local, gratis). Si falta, se instala automaticamente."""
    try:
        fw = _ensure("faster_whisper", "faster-whisper")
        import numpy as np  # se decodifica con ffmpeg: evita el fallo de PyAV ("metadata_errors") de algunas instalaciones
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", media, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True, check=True).stdout
        audio = np.frombuffer(raw, dtype=np.float32)
        import hashlib
        import json as _json
        key = hashlib.sha1(raw + f"|{language}|{model}".encode()).hexdigest()
        cpath = os.path.join(os.path.expanduser("~"), ".shortforge", "whispercache", key + ".json")
        if os.path.exists(cpath):  # mismo audio: no se vuelve a transcribir (compose + inspeccion lo pedian dos veces)
            return _json.load(open(cpath))
        if ("w", model) not in _TTS:
            _TTS[("w", model)] = fw.WhisperModel(model, compute_type="int8")
        segs, _ = _TTS[("w", model)].transcribe(audio, language=language, word_timestamps=True)
        res = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
        try:
            os.makedirs(os.path.dirname(cpath), exist_ok=True)
            _json.dump(res, open(cpath, "w"))
        except Exception:
            pass
        return res
    except Exception as e:  # sin whisper se estiman los tiempos
        return [{"error": str(e)[:300]}]


@mcp.tool()
def limpiar_voz(file: str, nivel: str = "normal", folder: str = "", name: str = "") -> dict:
    """Limpia una grabacion de voz (tu muestra, una narracion): quita ruido de fondo, zumbido, clics y siseo y
    recorta silencios de los extremos. nivel: suave | normal | fuerte. Guarda <nombre>_limpia.wav y devuelve su ruta.
    Util antes de clonar la voz: una muestra limpia da un clon mas limpio (generate_voice ya lo hace solo)."""
    folder = _folder(folder)
    src = file if os.path.isabs(file) else os.path.join(folder, file)
    if not os.path.exists(src):
        return {"error": f"No existe {src}"}
    dst = os.path.join(folder, name or (os.path.splitext(os.path.basename(src))[0] + "_limpia.wav"))
    engine.clean_voice(src, dst, nivel)
    return {"out": dst, "duracion": engine.probe(dst)["duration"], "nivel": nivel}


@mcp.tool()
def check_setup() -> dict:
    """Revisa que todo este listo (ffmpeg, subtitulos, voz, muestra) y dice como arreglar lo que falte."""
    import importlib.util as iu
    has = lambda m: iu.find_spec(m) is not None
    sample = next((p for p in (os.path.join(HERE, "voice", "muestra_grave.wav"), os.path.join(HERE, "voice", "muestra.wav"), os.path.join(HERE, "voice", "muestra.m4a"))
                   if os.path.exists(p)), None)
    r = {"ffmpeg": bool(shutil.which("ffmpeg")), "libass_subtitulos": "subtitles" in
         subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout,
         "faster_whisper": has("faster_whisper") or "se instala solo al usarlo",
         "stock_pexels": bool(stock.get_key()) or "opcional: set_pexels_key(clave gratis) para usar videos reales de stock",
         "voz_chatterbox": has("chatterbox"), "muestra_de_voz": sample or False}
    flt = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    r["limpieza_de_voz"] = all(f" {x} " in flt for x in ("afftdn", "deesser", "adeclick", "silenceremove"))
    r["cambio_de_tono"] = " rubberband " in flt or "asetrate (plan B, sin rubberband)"
    fix = []
    if not r["ffmpeg"]:
        fix.append("Instala ffmpeg (Windows: winget install Gyan.FFmpeg | Mac: brew install ffmpeg) y reabre la terminal.")
    if not r["voz_chatterbox"]:
        fix.append("Instala la voz: pip install chatterbox-tts (en el entorno de este MCP).")
    if not sample:
        fix.append("Copia tu muestra de voz (10-20 s) a voice/muestra.wav dentro del proyecto.")
    return {**r, "listo": not fix, "pendiente": fix}


def _patch_chatterbox():
    """Chatterbox fuerza el fin de la voz en cuanto repite 2 tokens seguidos (algo normal en una 'm' o 'o'
    sostenida), y por eso se comia el final ('kuramente punto co'). Aqui solo se corta si el texto ya
    termino y hay 6 repeticiones. Asi no se pierde nunca el final de una frase."""
    try:
        import inspect
        import textwrap
        from chatterbox.models.t3.inference import alignment_stream_analyzer as m
        cls = m.AlignmentStreamAnalyzer
        if getattr(cls, "_shortforge_patched", False):
            return True
        src = textwrap.dedent(inspect.getsource(cls.step))
        old = "len(set(self.generated_tokens[-2:])) == 1"
        if old not in src:
            return False
        src = src.replace(old, "self.complete and len(self.generated_tokens) >= 6 and len(set(self.generated_tokens[-6:])) == 1")
        ns = {}
        exec(src, m.__dict__, ns)
        cls.step = ns["step"]
        cls._shortforge_patched = True
        return True
    except Exception:
        return False


VOICE_EXT = (".wav", ".m4a", ".mp3", ".ogg", ".flac")


def _voice_samples():
    d = os.path.join(HERE, "voice")
    if not os.path.isdir(d):
        return []
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(VOICE_EXT) and not f.startswith("_")]


def _pick_voice_sample(folder, sample=""):
    """Elige la muestra de voz SIN adivinar: explicita > SHORTFORGE_VOICE > `Voz:` de marca.md > la unica que hay.
    Si hay varias y nadie eligio, devuelve error para PREGUNTAR al usuario (ver APRENDIZAJES.md)."""
    def res(p):
        if p and not os.path.isabs(p):
            for base in (folder, HERE):
                if os.path.exists(os.path.join(base, p)):
                    return os.path.join(base, p)
        return p
    sample = sample or os.environ.get("SHORTFORGE_VOICE", "")
    if sample:
        return res(sample), None
    for mp in (os.path.join(folder, "marca.md"), os.path.join(HERE, "marca.md")):
        if os.path.exists(mp):
            for line in open(mp, encoding="utf-8", errors="ignore"):
                m = re.match(r"\s*[-*]?\s*Voz\s*:\s*(\S+)", line, re.I)
                if m and os.path.exists(res(m.group(1))):
                    return res(m.group(1)), None
    vs = _voice_samples()
    if len(vs) == 1:
        return vs[0], None
    if len(vs) > 1:
        return "", {"error": "Hay varias voces y no se cual usar. PREGUNTA al usuario cual quiere (y fijala en marca.md con 'Voz: voice/archivo.wav' o con voice_sample).",
                    "voces": [os.path.relpath(v, HERE) for v in vs]}
    return "", None


def _trim_silence(w, sr, db=-30.0, margin=0.05):
    """Recorta el silencio inicial/final de una frase generada (el TTS deja 0.3-0.6 s de aire que alargaba cada pausa)."""
    import torch
    a = w.abs().max(dim=0).values
    pk = float(a.max()) if a.numel() else 0.0
    if pk <= 0:
        return w
    idx = torch.nonzero(a > pk * (10 ** (db / 20))).flatten()
    if idx.numel() == 0:
        return w
    m = int(margin * sr)
    w = w[:, max(int(idx[0]) - m, 0):min(int(idx[-1]) + m, w.shape[1])]
    # huecos largos DENTRO de la frase (el modelo a veces mete 1-2 s de aire): se acortan a 0.35 s
    a = w.abs().max(dim=0).values
    hop = int(0.01 * sr)
    n = a.numel() // hop
    if n < 3:
        return w
    fr = a[:n * hop].reshape(n, hop).max(dim=1).values > pk * (10 ** (db / 20))
    keep, i = [], 0
    while i < n:
        if fr[i]:
            keep.append((i * hop, (i + 1) * hop))
            i += 1
            continue
        j = i
        while j < n and not fr[j]:
            j += 1
        L = j - i
        keep.append((i * hop, (i + min(L, 35)) * hop))  # max 0.35 s
        i = j
    out = torch.cat([w[:, x:y] for x, y in keep] + [w[:, n * hop:]], dim=1)
    return out


_TTS = {}


def _tts_model():
    """Carga Chatterbox UNA vez por proceso (en un lote de videos ahorra 30-60 s por video)."""
    if "m" in _TTS:
        return _TTS["m"]
    import torch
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
    _patch_chatterbox()
    _TTS["m"] = model
    return model


def _cfm_steps():
    """Pasos del decodificador de voz (mitad del tiempo de la voz). 10 = calidad original; 5-6 = ~25 % mas rapido (opcional: SHORTFORGE_CFM_STEPS o voice_steps en la spec)."""
    try:
        n = int(os.environ.get("SHORTFORGE_CFM_STEPS", "10"))
    except ValueError:
        n = 10
    return max(3, min(n, 10))


def _apply_cfm_steps(model):
    n = _cfm_steps()
    if getattr(model.s3gen, "_orig_inference", None) is None:
        model.s3gen._orig_inference = model.s3gen.inference
    orig = model.s3gen._orig_inference
    if n >= 10:
        model.s3gen.inference = orig
    else:
        model.s3gen.inference = lambda *a, **k: orig(*a, **{**k, "n_cfm_timesteps": n})


def _chunk_cache(c, ref, language, ex, cfg):
    import hashlib
    h = hashlib.sha1(repr((c, language, round(ex, 3), round(cfg, 3), "chunk1", _cfm_steps())).encode())
    try:
        if ref and os.path.exists(ref):
            h.update(open(ref, "rb").read())
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), ".shortforge", "voicecache", "chunks", h.hexdigest() + ".pt")


_NUMW = set("cero uno una un dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno veintidos treinta cuarenta cincuenta sesenta setenta ochenta noventa cien ciento doscientos trescientos cuatrocientos quinientos mil primero segundo tercero cuarto quinto por ciento".split())
_MARCA = {"kuramente": "marca", "curamente": "marca", "concuramente": "marca", "incuramente": "marca", "bon": "marca", "bun": "marca", "von": "marca", "digital": "", "puntocom": "", "com": "", "punto": ""}


def _norm_words(t):
    import re
    import unicodedata
    t = unicodedata.normalize("NFD", (t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    out = []
    for w in re.findall(r"[a-z0-9]+", t):
        if w.isdigit() or w in _NUMW:
            continue  # Whisper escribe 14 y el texto dice catorce: no se comparan los numeros
        w = _MARCA.get(w, w)
        if w:
            out.append(w)
    return out


def _voz_similar(heard, text):
    """0..1: cuanto de lo que se OYO (Whisper) coincide con lo que se queria decir (detecta frases repetidas, palabras comidas o mal dichas)."""
    import difflib
    a, b = _norm_words(heard), _norm_words(text)
    if not b:
        return 1.0
    m = sum(blk.size for blk in difflib.SequenceMatcher(None, a, b).get_matching_blocks())
    sc = min(m / max(len(a), 1), m / len(b))
    bset = set(b)
    extras = [x for x in a[:3] + a[-3:] if x not in bset]
    if len(a) >= 4 and len(extras) >= 2:  # balbuceo al inicio o final del trozo ("Destomo va hasta que...")
        sc = min(sc, 0.8)
    return sc  # penaliza lo que sobra (frase repetida) y lo que falta (palabra comida)


def _chunk_sim(w, sr, text):
    """Transcribe el trozo de voz recien generado (Whisper 'small', cargado una vez) y lo compara con el texto. 1.0 si no se puede verificar."""
    if os.environ.get("SHORTFORGE_VERIFY", "1") == "0":
        return 1.0
    try:
        import torchaudio as ta
        fw = _ensure("faster_whisper", "faster-whisper")
        if ("w", "small") not in _TTS:
            _TTS[("w", "small")] = fw.WhisperModel("small", compute_type="int8")
        a16 = ta.functional.resample(w, sr, 16000).squeeze(0).numpy().astype("float32")
        segs, _ = _TTS[("w", "small")].transcribe(a16, language="es", word_timestamps=False)
        return _voz_similar(" ".join(sg.text for sg in segs), text)
    except Exception:
        return 1.0


def _voice_cache_path(text, ref, language, engine_name, clean_ref, clean_level, polish, ex, cfg, pause=0.22):
    import hashlib
    try:
        h = hashlib.sha1()
        h.update(repr((_tts_text(text, language), language, engine_name, clean_ref, clean_level, polish, round(ex, 3), round(cfg, 3), round(pause, 2), 'trim3', _cfm_steps())).encode())
        if ref and os.path.exists(ref):
            h.update(open(ref, "rb").read())
        return os.path.join(os.path.expanduser("~"), ".shortforge", "voicecache", h.hexdigest() + ".wav")
    except Exception:
        return None


_PRON = {"Bun Digital": "Bon Digital"}  # el usuario eligio "Bon Digital" (el TTS leia "Bun" como "Boom"); se cambia en marca.md con la linea Pronunciacion:


def _load_pron(folder):
    """Lee `Pronunciacion: Marca=como se dice; Otra=...` de marca.md (carpeta del proyecto o la de shortforge)."""
    global _PRON
    for p in (os.path.join(folder, "marca.md"), os.path.join(HERE, "marca.md")):
        if os.path.exists(p):
            for line in open(p, encoding="utf-8", errors="ignore"):
                m = re.match(r"\s*[-*]?\s*Pronunciaci[oó]n\s*:\s*(.+)", line, re.I)
                if m:
                    pr = {}
                    for part in m.group(1).split(";"):
                        if "=" in part:
                            a, b = part.split("=", 1)
                            pr[a.strip()] = b.strip()
                    if pr:
                        _PRON = {**_PRON, **pr}
                        return _PRON
    return _PRON


def _tts_text(text, language="es"):
    """Escribe como se pronuncia: dominios y simbolos que el TTS lee mal o se come."""
    t = re.sub(r"(?i)\bcalendly\b", "Calendli", text)  # asi lo dice un hispanohablante
    for a, b in _PRON.items():  # pronunciaciones de la ficha de marca (marca.md: "Pronunciacion: Bun Digital=Ban Digital")
        t = re.sub(r"(?i)\b" + r"\s*".join(map(re.escape, a.split())) + r"\b", b, t)
    t = re.sub(r"(?i),?\s*\bpunto\s*,?\s*com\b", " puntocom" if language == "es" else " dot com", t)  # "punto, com" escrito con comas hacia una pausa rara
    t = re.sub(r"\.com\b", " puntocom" if language == "es" else " dot com", t)  # una sola palabra, sin pausa
    t = re.sub(r"\.(net|org|io|app|es|mx|co)\b", lambda m: (" punto " if language == "es" else " dot ") + m.group(1), t)
    return t.replace("&", " y " if language == "es" else " and ").replace("%", " por ciento" if language == "es" else " percent")


def _end_drop(w, sr):
    """Caida (dB) del nivel justo antes de que la voz termine. Un final natural baja poco a poco (<20 dB);
    si el modelo corta en seco la ultima silaba, cae >26 dB en menos de 100 ms."""
    import torch
    x = w.reshape(-1).float()
    n = int(0.04 * sr)
    if x.numel() < 8 * n:
        return 0.0
    fr = x[: x.numel() // n * n].reshape(-1, n).pow(2).mean(1).sqrt().clamp_min(1e-6)
    db = 20 * torch.log10(fr)
    idx = (db > -36).nonzero().reshape(-1)
    if idx.numel() < 4:
        return 0.0
    e = int(idx[-1])
    prev = db[max(e - 3, 0): e]
    drop = 0.0
    if prev.numel() and float(prev.max()) >= -20:
        drop = float(prev.max() - db[e])  # cae por escalones en los ultimos 100 ms
    if float(db[e]) > -20:  # el ultimo tramo audible sigue fuerte y despues hay silencio o fin de archivo: corte seco
        nxt = float(db[e + 1]) if e + 1 < db.numel() else -120.0
        drop = max(drop, float(db[e]) - nxt)
    return drop


def _abrupt_end(w, sr):
    return _end_drop(w, sr) >= 26


def _voice_badness(w, sr, text):
    """0 = bien. Penaliza el final cortado en seco y el balbuceo (mucho mas audio del que pide el texto)."""
    bad = max(0.0, _end_drop(w, sr) - 25) / 26 + (1.0 if _end_drop(w, sr) >= 26 else 0.0)
    dur = w.shape[-1] / sr
    expect = max(2.0, len(text) / 10.5)  # una voz normal dice 12-16 letras por segundo
    if dur > expect:
        bad += 1.0 + (dur - expect) / expect
    return bad


def _split_long(piece, limit):
    """Parte un texto largo en trozos <= limit, preferentemente en comas/puntos y si no en espacios."""
    out = []
    while len(piece) > limit:
        cut = max(piece.rfind(", ", 0, limit), piece.rfind(". ", 0, limit), piece.rfind("; ", 0, limit))
        if cut < limit * 0.4:
            cut = piece.rfind(" ", 0, limit)
        if cut <= 0:
            cut = limit
        out.append(piece[:cut + 1].strip())
        piece = piece[cut + 1:].strip()
    if piece:
        out.append(piece)
    return out


def _chunks(text, limit=180, per_sentence=False):
    """Agrupa frases en trozos de <= limit caracteres para el TTS (los textos largos se parten sin cortar palabras).
    per_sentence=True: cada frase es su propio trozo (permite pausas dramaticas entre frases)."""
    out, cur = [], ""
    for s in _sentences(text) or [text]:
        if per_sentence and cur:
            out.append(cur)
            cur = ""
        for p in _split_long(s, limit):
            if cur and len(cur) + len(p) + 1 > limit:
                out.append(cur)
                cur = p
            else:
                cur = (cur + " " + p).strip()
    if cur:
        out.append(cur)
    return out


@mcp.tool()
def generate_voice(text: str, out: str = "", reference_voice: str = "", language: str = "es",
                   engine_name: str = "chatterbox", clean_reference: bool = True, clean_level: str = "normal",
                   polish: bool = True, exaggeration: float = 0.5, cfg_weight: float = 0.5, pause: float = 0.22) -> dict:
    """Genera voz clonando reference_voice (5-30 s de TU voz o con permiso).
    clean_reference=True limpia antes la muestra (ruido de fondo, clics, siseo, silencios): el clon sale mas limpio.
    polish=True pule la voz generada (quita ruido de fondo y colas tipo eco entre palabras).
    exaggeration (0.25 seco/deadpan ... 0.9 exagerado) y cfg_weight (0.2 pausado ... 0.6 rapido): actuacion de la voz. Los trozos
    que empiezan con "hus" (jadeo del meme) salen siempre exagerados.
    pause: segundos de silencio entre frases (0.22 normal; 0.6-0.8 para motivacional/pausado: cada frase se genera por separado).
    chatterbox: MIT, uso comercial OK. xtts: licencia no comercial. Sin muestra usa espeak-ng si existe."""
    out = out or os.path.join(os.getcwd(), "voz.wav")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    cache = _voice_cache_path(text, reference_voice, language, engine_name, clean_reference, clean_level, polish, exaggeration, cfg_weight, pause)
    if cache and os.path.exists(cache):  # misma frase + misma voz + mismos ajustes: no se vuelve a generar (ahorra minutos)
        shutil.copyfile(cache, out)
        return {"out": out, "duration": engine.probe(out)["duration"], "cache": True}
    if reference_voice and clean_reference and os.path.exists(reference_voice):
        try:
            cp = os.path.join(os.path.dirname(os.path.abspath(out)), "_muestra_limpia.wav")
            engine.clean_voice(reference_voice, cp, clean_level)
            if engine.probe(cp)["duration"] >= 3.0:  # si la limpieza dejo muy poco audio, se usa la original
                reference_voice = cp
        except Exception:
            pass
    try:
        if reference_voice and engine_name == "chatterbox":
            import torch
            import torchaudio as ta
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
            model = _tts_model()
            _apply_cfm_steps(model)
            text = _tts_text(text, language)
            chunks = _chunks(text, per_sentence=pause > 0.3)
            parts = []
            for k, c in enumerate(chunks):  # por trozos: los textos largos no se cortan ni pierden la voz
                if c[-1] not in ".!?…":
                    c += "."  # sin puntuacion final el modelo se come la ultima silaba
                ex = 0.9 if re.match(r"\W*(?i:hus+)\b", c) else exaggeration
                cp = _chunk_cache(c, reference_voice, language, ex, cfg_weight)
                best = None
                if os.path.exists(cp):  # misma frase, misma voz y ajustes: solo se regenera lo que cambio
                    try:
                        best = (torch.load(cp), 0)
                    except Exception:
                        best = None
                if best is None:
                    for attempt in range(4):  # reintenta con otra semilla si el final se corta o si el modelo balbucea de mas
                        torch.manual_seed(1234 + attempt * 17)
                        w = model.generate(c, language_id=language, audio_prompt_path=reference_voice,
                                           exaggeration=ex, cfg_weight=cfg_weight).reshape(1, -1).cpu()
                        score = _voice_badness(w, model.sr, c)
                        sim = _chunk_sim(w, model.sr, c) if score < 1.5 else 0.0  # verificacion automatica: lo que se oye = lo que se escribio
                        score += (1.0 - sim) * 4.0
                        if best is None or score < best[1]:
                            best = (w, score)
                        if score < 1 and sim >= 0.85:
                            break
                    try:
                        os.makedirs(os.path.dirname(cp), exist_ok=True)
                        torch.save(best[0], cp)
                    except Exception:
                        pass
                w = _trim_silence(best[0], model.sr)  # quita el silencio que deja el modelo: la pausa la controla `pause`
                nf = int(0.05 * model.sr)  # fundido de salida: nunca queda un corte seco
                w[:, -nf:] = w[:, -nf:] * torch.linspace(1, 0, nf)
                gap = 0.5 if k == len(chunks) - 1 else pause  # cola de silencio al final / pausa entre frases
                parts += [w, torch.zeros(1, int(gap * model.sr))]
            ta.save(out, torch.cat(parts, dim=1), model.sr)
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
    if polish:
        try:
            engine.polish_voice(out)
        except Exception:
            pass
    if cache and os.path.exists(out):
        try:
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            shutil.copyfile(out, cache)
        except Exception:
            pass
    return {"out": out, "duration": engine.probe(out)["duration"]}


@mcp.prompt()
def short(tema: str = "", estilo: str = "viral", modo: str = "auto") -> str:
    """Crea un short completo (con tus clips, sin clips o mixto)."""
    return (f"Usa el MCP shortforge. Tema: {tema or '(preguntame solo el tema)'}. Estilo: {estilo}. Modo: {modo}. "
            "Actua como director: 1) llama list_workspace; 2) delega el guion al subagente short-guionista "
            "(25-35 s, gancho en la primera frase) y define un titulo de maximo 8 palabras y una frase CTA corta; "
            "3) ejecuta make_short con esos parametros; 4) delega la revision a short-qa con 'previews' y 'qa'; "
            "5) aplica sus correcciones y repite (maximo 3 veces); 6) entregame la ruta y un resumen de 3 lineas.")


@mcp.prompt()
def short_sin_videos(tema: str = "", estilo: str = "pixel") -> str:
    """Crea un short SOLO con fondos animados y texto, sin necesitar videos."""
    return short(tema, estilo, "generado")


if __name__ == "__main__":
    mcp.run()
