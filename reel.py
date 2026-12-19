import json
"""make_reel: un reel declarativo (frases + fondos de stock/codigo + musica + voz opcional + stickman encima).

spec = {
  "name": "reel_01.mp4",
  "voice": true | false,                  # con voz clonada o sin voz
  "music": "motivacional" | "epica" | "calma" | "lofi" | "upbeat" | "dark" | "mi_cancion.mp3" | "none",
  "music_volume": 0.14, "voice_pitch": 0, "voice_speed": 1.0, "voice_exaggeration": 0.5, "voice_cfg": 0.5,
  "subtitles": null,                      # null = automatico (subtitulos si hay voz y las escenas no traen texto)
  "cta": "", "title": "",
  "scenes": [
    {"text": "Cada ola te enseña a levantarte", "hl": ["ola"], "bg": "ocean waves",   # o {"stock": ".."} {"proc": "waves"} {"video": ".."} {"image": ".."}
     "say": "…", "dur": 5, "text_pos": "center|upper|lower", "stick": {"actors": [...], "props": [...]}}
  ]}
"""
import os
import re

import layers
import musica

HERE = os.path.dirname(os.path.abspath(__file__))
VID_EXT = (".mp4", ".mov", ".webm", ".mkv")
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")
STOCK_DIRS = lambda folder: [os.path.join(folder, "stock"), os.path.join(HERE, "stock"), os.path.join(os.path.expanduser("~"), ".shortforge", "stock")]


def _tokens(q):
    import re
    import unicodedata
    q = unicodedata.normalize("NFD", (q or "").lower())
    q = "".join(c for c in q if unicodedata.category(c) != "Mn")
    return [t for t in re.split(r"\W+", q) if len(t) > 2]


def find_local(query, folder):
    toks = _tokens(query)
    if not toks:
        return None
    best, score = None, 0
    for d in STOCK_DIRS(folder):
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.lower().endswith(VID_EXT + IMG_EXT):
                s = sum(t in " ".join(_tokens(f)) for t in toks)
                if s > score:
                    best, score = os.path.join(d, f), s
    return best if score >= max(1, -(-len(toks) * 3 // 5)) else None  # al menos ~60 % de las palabras (evita clips equivocados)


def resolve_bg(bg, folder, text=""):
    """-> (dict de fondo para layers, fuente en texto). Orden: ruta/clave explicita -> libreria local -> Pexels -> animado por codigo."""
    if bg is None:
        return {"proc": layers.pick_proc(text)}, "animado por codigo (auto)"
    if isinstance(bg, str):
        bg = {"stock": bg}
    if "proc" in bg:
        return {"proc": bg["proc"]}, "animado por codigo"
    for k in ("video", "image"):
        if k in bg:
            p = bg[k] if os.path.isabs(bg[k]) else os.path.join(folder, bg[k])
            if os.path.isfile(p):
                return {k: p, **({"start": bg["start"]} if "start" in bg else {})}, "tu archivo"
            return {"proc": layers.pick_proc(p + " " + text)}, f"no existe {bg[k]}; animado por codigo"
    q = bg.get("stock", "")
    hit = find_local(q, folder)  # solo TU libreria (stock/); lo descargado va a stock/_cache y no se confunde con ella
    if hit:
        return ({"video": hit} if hit.lower().endswith(VID_EXT) else {"image": hit}), "libreria local"
    try:
        import stock
        got, prov = stock.find(q, os.path.join(folder, "stock", "_cache"), 1, min_dur=4)
        if not got and (stock.get_pixabay_key() or stock.get_key()):  # hay clave: reintenta (fallos de red pasajeros)
            import time
            for wait in (2, 5):
                time.sleep(wait)
                got, prov = stock.find(q, os.path.join(folder, "stock", "_cache"), 1, min_dur=4)
                if got:
                    break
        if got:
            tags = ""
            try:
                import json as _j
                tags = _j.load(open(got[0] + ".json", encoding="utf-8")).get("tags", "")
            except Exception:
                pass
            return {"video": got[0]}, f"{prov} (stock real){' - etiquetas: ' + tags if tags else ''}"
        if stock.get_pixabay_key() or stock.get_key():
            return {"proc": layers.pick_proc(q + " " + text)}, "AVISO: animado por codigo; la busqueda de stock fallo pese a tener clave (red?). Reintenta"
    except Exception:
        pass
    return {"proc": layers.pick_proc(q + " " + text)}, "animado por codigo (sin clave de Pixabay/Pexels o sin red)"


def _auto_cover_title(scenes, spec):
    """Titulo grande para la PORTADA (no se quema en el video): la portada sin texto no dice de que va el video en la cuadricula del perfil
    (las portadas con titulo grande tuvieron mas vistas). Usa la primera frase de la primera escena, max 8 palabras."""
    t = (scenes[0].get("say") or scenes[0].get("text") or spec.get("name", "")) if scenes else ""
    first = re.split(r"(?<=[.!?:])\s", t.strip())[0].strip(" .!?:")
    w = first.split()
    return " ".join(w[:8]) + ("..." if len(w) > 8 else "")


def build(spec, folder):
    """Convierte el spec en los argumentos de compose_video. Devuelve (kwargs, informe)."""
    scenes_in = spec.get("scenes") or []
    if not scenes_in:
        raise ValueError("El reel necesita 'scenes'.")
    voice = bool(spec.get("voice", False))
    # NO REPETIR: guion, gancho, trend+tema o tema de un video ya hecho/publicado (historial_contenido.json). "repetir": true lo permite.
    if not spec.get("repetir"):
        import historial
        guion = " ".join((s.get("say") or s.get("text") or "") for s in scenes_in)
        probs = historial.revisar(guion, spec.get("trend"), spec.get("tema", ""), spec.get("formato", ""), spec.get("name", ""))
        if probs:
            raise ValueError("Repite contenido ya usado: " + "; ".join(probs[:4]) + ". Cambia de tema/guion (o 'repetir': true si es a proposito).")
    any_text = any(s.get("text") for s in scenes_in)
    segs, fuentes = [], []
    for i, sc in enumerate(scenes_in):
        bg, fuente = resolve_bg(sc.get("bg"), folder, sc.get("text", "") + " " + sc.get("say", ""))
        beat = {"layout": "layers", "bg": bg}
        for k in ("text", "hl", "text_pos", "text_size", "author", "dark", "stick", "per_word", "text_t0"):
            if k in sc:
                beat[k] = sc[k]
        if beat.get("stick"):  # rutas relativas de imagenes (logo) respecto a la carpeta del proyecto
            for p in beat["stick"].get("props", []):
                if p.get("kind") == "image" and p.get("path") and not os.path.isabs(p["path"]):
                    p["path"] = os.path.join(folder, p["path"])
        if voice and "per_word" not in beat:
            beat["per_word"] = 0.17  # con voz el texto aparece mas rapido para ir al ritmo de la locucion
        seg = {"scene": beat}
        est = sc.get("estilo")  # variedad de animacion: cada escena puede usar otro motor
        if sc.get("anim"):  # animacion ilustrada completa (chain-reaction, pixel-game, papercut, cross-section, money-split, zack-d-films)
            seg = {"anim": sc["anim"], "spec": dict(sc.get("spec") or {})}
        elif est in ("blobs", "pixelroom", "split"):
            beat = {k: v for k, v in sc.items() if k not in ("say", "muestra", "estilo", "sfx", "text")}
            beat["layout"] = est
            beat["props"] = [dict(p) for p in sc.get("props", [])]
            beat["_folder"] = folder
            for p in beat["props"]:
                for kk in ("path", "image"):
                    if p.get(kk) and not os.path.isabs(p[kk]):
                        p[kk] = os.path.join(folder, p[kk])
            seg = {"scene": beat}
        elif est == "mundo3d" or sc.get("layout") == "mundo3d":
            beat = {"layout": "mundo3d", "mundo": sc.get("mundo", {}), "props": [dict(p) for p in sc.get("props", [])], "label": sc.get("label")}
            for p in beat["props"]:
                for kk in ("path", "image"):
                    if p.get(kk) and not os.path.isabs(p[kk]):
                        p[kk] = os.path.join(folder, p[kk])
            for o in beat["mundo"].get("objetos", []):
                if o.get("image") and not os.path.isabs(o["image"]):
                    o["image"] = os.path.join(folder, o["image"])
            seg = {"scene": beat}
        elif est in ("art", "phone") or sc.get("layout") in ("art", "phone"):
            lay = sc.get("layout") or est
            beat = {"layout": lay}
            for k in ("art", "image", "scroll_from", "scroll_to", "extras", "text", "hl", "bg"):
                if k in sc and k != "bg":
                    beat[k] = sc[k]
            if beat.get("image") and not os.path.isabs(beat["image"]):
                beat["image"] = os.path.join(folder, beat["image"])
            seg = {"scene": beat}
        if voice:
            say = sc.get("say") or sc.get("text")
            if not say:
                raise ValueError(f"Escena {i + 1}: con voz necesita 'say' o 'text'.")
            seg["say"] = say
        else:
            seg["dur"] = float(sc.get("dur", 4.5))
        tag = bg.get("proc")
        if tag:
            seg["muestra"] = tag
        elif isinstance(sc.get("bg"), (str, dict)):  # fondo de stock: lo que muestra es lo que dice su busqueda (palabras clave)
            q = sc["bg"] if isinstance(sc["bg"], str) else (sc["bg"].get("stock") or "")
            if q:
                seg["muestra"] = _tokens(q) + q.lower().split()
        if sc.get("muestra"):  # el autor declara lo que la imagen ensena de verdad (p. ej. dinero/cobros en un stickman)
            extra = sc["muestra"] if isinstance(sc["muestra"], list) else [sc["muestra"]]
            seg["muestra"] = (seg.get("muestra") if isinstance(seg.get("muestra"), list) else [seg["muestra"]] if seg.get("muestra") else []) + extra
        if sc.get("sfx"):
            seg["sfx"] = sc["sfx"]
        segs.append(seg)
        fuentes.append({"escena": i + 1, "fondo": bg.get("proc") or os.path.basename(bg.get("video") or bg.get("image", "")), "fuente": fuente})
    subs = spec.get("subtitles")
    if subs is None:
        subs = voice and not any_text
    est = sum(float(s.get("dur", 4.5)) for s in scenes_in) if not voice else sum(len((s.get("say") or s.get("text") or "").split()) for s in scenes_in) / 2.3
    mus_path, mus_info = musica.resolve(spec.get("music", "motivacional"), folder, est + 6)
    if spec.get("voice_steps"):  # opcional: voz ~25 % mas rapida a costa de algo de calidad (5-6); por defecto 10 = original
        os.environ["SHORTFORGE_CFM_STEPS"] = str(int(spec["voice_steps"]))
    kw = dict(segments=segs, folder=folder, name=spec.get("name", "reel_01.mp4"), style=spec.get("style", "viral"),
              music=mus_path or "none", music_volume=float(spec.get("music_volume", 0.5 if not voice else 0.25)),
              cta=spec.get("cta", ""), title=spec.get("title", ""), cover_title=spec.get("cover_title") or _auto_cover_title(scenes_in, spec), subtitles=bool(subs),
              voice_pitch=float(spec.get("voice_pitch", 0)), voice_speed=float(spec.get("voice_speed", 1.0)),
              voice_exaggeration=float(spec.get("voice_exaggeration", 0.5)), voice_cfg=float(spec.get("voice_cfg", 0.5)),
              voice_pause=float(spec.get("voice_pause", 0.22)),
              sfx_volume=float(spec.get("sfx_volume", 0.08)))
    if spec.get("subs_palabra"):  # subtitulos de UNA palabra grande a la vez (como los reels virales de referencia)
        kw["caption_style"] = {"words_per_line": 1, "size": 150, "y": 1330, **(spec.get("caption_style") or {})}
    elif spec.get("caption_style"):
        kw["caption_style"] = spec["caption_style"]
    if spec.get("sfx_eventos"):  # [[segundos, "grito"|"jadeo"|"hus"|"boom"|...]] mezclados con el volumen sfx_volume
        kw["sfx_events"] = [tuple(e) for e in spec["sfx_eventos"]]
    if spec.get("voice_sample"):
        kw["voice_sample"] = spec["voice_sample"]
    if spec.get("voice_file"):
        kw["voice_file"] = spec["voice_file"]
    if not voice:
        kw["narrate"] = False
    return kw, {"musica": mus_info, "fondos": fuentes, "voz": voice, "subtitulos_auto": bool(subs)}


def portada_limpia(spec, out_png, title):
    """Portada propia (1080x1920 + _grid 3:4): fondo y personaje de la 1a escena SIN utileria + titulo grande arriba.
    Las portadas con titulo grande tuvieron mas vistas que un fotograma suelto, y un fotograma con texto de fondo no se lee."""
    from PIL import Image, ImageDraw
    import animations as A
    import publicar
    import scenes
    sc = spec["scenes"][0]
    st = sc.get("stick")
    if not st or not st.get("actors") or not title:
        return None
    beat = {"layout": "layers", "bg": sc["bg"], "stick": {"actors": st["actors"], "props": []}, "text": "", "dur": 6.0, "hl": []}
    img = scenes.media_fn(beat, spec.get("style", "viral"), 0, 6.0)(1.4).convert("RGB")
    img = Image.blend(img, Image.new("RGB", img.size, (10, 20, 45)), 0.22)
    dr = ImageDraw.Draw(img)
    W, H = img.size
    size = 132
    while size > 70:
        f = A.font(size)
        lines = publicar._wrap(dr, title.upper(), f, 940)
        if len(lines) <= 3:
            break
        size -= 8
    lh = int(size * 1.12)
    y0 = 280
    band = Image.new("RGBA", (W, len(lines) * lh + 110), (10, 20, 45, 170))
    img.paste(band, (0, y0 - 55), band)
    for i, ln in enumerate(lines):
        x = (W - dr.textlength(ln, font=f)) / 2
        dr.text((x, y0 + i * lh), ln, font=f, fill=(255, 255, 255), stroke_width=7, stroke_fill=(10, 20, 45))
    dr.rectangle([W // 2 - 100, y0 + len(lines) * lh + 24, W // 2 + 100, y0 + len(lines) * lh + 38], fill=(255, 214, 0))
    img.save(out_png)
    img.crop((0, (H - 1440) // 2, W, (H - 1440) // 2 + 1440)).save(out_png[:-4] + "_grid.png")
    return out_png


BRIEFING_CLAVES = ("idea", "estilo", "momento", "voz", "guion_aprobado")


def exigir_briefing(spec):
    """El MCP NO produce un video sin las respuestas previas del usuario (idea, estilo de animacion, que hace la animacion, voz).
    spec["briefing"] = {"idea":..., "estilo": <id de galeria/animaciones>, "momento":..., "voz":..., "duracion":...}. Se omite solo con
    "sin_briefing": true (re-render de un video ya aprobado) o formato "test". Lanza ValueError con las preguntas a hacer."""
    if spec.get("sin_briefing") or spec.get("formato") == "test":
        return
    import galeria
    b = spec.get("briefing") or {}
    faltan = [k for k in BRIEFING_CLAVES if not str(b.get(k, "")).strip()]
    ids = {a["id"] for a in galeria.cargar().get("animaciones", [])}
    if not faltan and b["estilo"] not in ids:
        faltan.append(f"estilo valido ({', '.join(sorted(ids))})")
    if not faltan and spec.get("estilo") and spec["estilo"] != b["estilo"]:
        faltan.append("estilo del spec distinto al elegido en el briefing")
    if not faltan and b.get("guion_aprobado") not in (True, "si", "sí", "aprobado"):
        faltan.append("guion_aprobado (el usuario debe APROBAR el guion completo; usa brief_guion + guion_checklist y muestralo)")
    if faltan:
        q = galeria.preguntas(spec.get("marca", ""), "ganchos", spec.get("tema", ""), 1, "")
        raise ValueError("FALTAN LAS PREGUNTAS PREVIAS al usuario: " + ", ".join(faltan) +
                         ". Llama preguntas_video(marca, tipo_idea, tema), lanzalas con AskUserQuestion (idea -> estilo de animacion -> que hace -> voz/duracion) "
                         "y pasa las respuestas en spec['briefing'] y spec['estilo']. Preguntas sugeridas: " +
                         " | ".join(p["pregunta"] for p in q["preguntas"]))


def validar(spec, folder):
    """Valida un spec SIN renderizar (segundos): briefing, historial, director, fondos de stock (descarta clips con pantalla verde, siluetas,
    animaciones) y duracion estimada. Devuelve {ok, problemas, avisos, fondos, palabras, duracion_estimada_s, estilo}."""
    import director
    out = {"ok": True, "problemas": [], "avisos": []}
    try:
        exigir_briefing(spec)
    except ValueError as e:
        out["problemas"].append(str(e))
    try:  # inventario de capturas: la captura debe mostrar lo que la voz dice
        idx = json.load(open(os.path.join(folder, "web", "INDEX.json"), encoding="utf-8")).get("capturas", {})
        for i_, sc_ in enumerate(spec.get("scenes", [])):
            im_ = os.path.basename(sc_.get("image") or "")
            if sc_.get("estilo") == "phone" and im_ in idx:
                falta = [m for m in (sc_.get("muestra") or []) if m not in idx[im_] and m not in ("personaje", "noche")]
                if falta:
                    out["problemas"].append(f"escena {i_ + 1}: la captura {im_} no muestra {falta} (segun web/INDEX.json: {idx[im_]}). Usa otra captura.")
            elif sc_.get("estilo") == "phone" and im_ and im_ not in idx:
                out["avisos"].append(f"escena {i_ + 1}: la captura {im_} no esta en web/INDEX.json; agregala con lo que muestra")
    except FileNotFoundError:
        pass
    except Exception:
        pass
    try:
        kw, info = build(spec, folder)
    except Exception as e:
        out["problemas"].append(str(e))
        out["ok"] = False
        return out
    for p in director.check(kw["segments"]):
        out["problemas"].append(f"escena {p['segmento']}: {p['frase'][:60]} -> {p['arreglo']}")
    malos = ("green-screen", "greenscreen", "chroma", "silhouette", "cartoon", "animation")
    for f in info.get("fondos", []):
        if any(m in str(f.get("fuente", "")).lower() for m in malos):
            out["avisos"].append(f"escena {f['escena']}: el clip de stock parece pantalla verde/silueta/animacion; cambia la busqueda ({f['fondo']})")
        if "animado por codigo (auto)" in str(f.get("fuente", "")) and spec.get("estilo") == "stock_cinetico":
            out["avisos"].append(f"escena {f['escena']}: pidio video real y cayo a fondo animado (sin clave/red o sin resultados)")
    palabras = sum(len((s.get("say") or s.get("text") or "").split()) for s in spec.get("scenes", []))
    try:
        import galeria
        guion = " ".join((s.get("say") or s.get("text") or "") for s in spec.get("scenes", []))
        ck = galeria.guion_checklist(guion, "Kuramente" if "kura" in (spec.get("tema", "") + spec.get("name", "")).lower() or spec.get("marca") == "kuramente" else spec.get("marca", "Bun Digital"))
        out["guion"] = ck
        if not ck["ok"]:
            out["avisos"].append(f"guion {ck['puntaje']}/100: " + " | ".join(ck["avisos"][:3]))
    except Exception:
        pass
    try:  # tiempo estimado: voz (solo frases que NO estan en cache) + render + codificado
        import server as _sv
        txt = _sv._tts_text(" ".join((s.get("say") or s.get("text") or "") for s in spec.get("scenes", [])), "es")
        ref = spec.get("voice_sample") or ""
        lim = os.path.join(folder, "_muestra_limpia.wav")  # la voz se clona desde la muestra ya limpiada: la cache usa ESE archivo
        ref = lim if os.path.exists(lim) else (ref if os.path.isabs(ref) or not ref else os.path.join(HERE, ref))
        ex = float(spec.get("voice_exaggeration", 0.5))
        falta = 0
        for c in _sv._chunks(txt, per_sentence=float(spec.get("voice_pause", 0.22)) > 0.3):
            c = c if c[-1:] in ".!?…" else c + "."
            exx = 0.9 if re.match(r"\W*(?i:hus+)\b", c) else ex
            if not os.path.exists(_sv._chunk_cache(c, ref, "es", exx, float(spec.get("voice_cfg", 0.5)))):
                falta += len(c.split())
        dur_v = sum(len((s.get("say") or s.get("text") or "").split()) for s in spec.get("scenes", [])) / 2.4
        out["tiempo_estimado_min"] = round((falta * 3.3 + dur_v * 1.7 + 70) / 60, 1)
        out["palabras_de_voz_nuevas"] = falta
    except Exception:
        pass
    out.update({"fondos": info.get("fondos"), "palabras": palabras, "duracion_estimada_s": round(palabras / 2.4 + 2),
                "estilo": spec.get("estilo", "stick")})
    out["ok"] = not out["problemas"]
    return out
