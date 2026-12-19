"""Motor de edicion para Reels (9:16) basado solo en ffmpeg. Gratis, sin APIs."""
import json
import os
import re
import subprocess
import tempfile

W, H, FPS = 1080, 1920, 30

GRADES = {
    "none": "",
    "warm": "eq=saturation=1.15:contrast=1.05,colorbalance=rs=.06:bs=-.06",
    "cool": "eq=saturation=1.05:contrast=1.05,colorbalance=rs=-.05:bs=.07",
    "punchy": "eq=saturation=1.35:contrast=1.15:brightness=0.02,unsharp=5:5:0.8",
    "cinematic": "eq=saturation=0.9:contrast=1.15,colorbalance=rs=.05:bs=.05:gs=-.02,vignette=PI/5",
    "bw": "hue=s=0,eq=contrast=1.2",
    "pixel": "scale=iw/8:ih/8:flags=neighbor,scale=iw*8:ih*8:flags=neighbor,eq=saturation=1.4:contrast=1.2",
    "neon": "eq=saturation=1.5:contrast=1.15:brightness=-0.03,colorbalance=rs=.08:bs=.12:gs=-.05",
}


def run(cmd, cwd=None):
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if p.returncode != 0:
        raise RuntimeError("ffmpeg fallo:\n" + p.stderr[-2000:])
    return p.stdout


def probe(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
               "-of", "json", path])
    d = json.loads(out)
    vs = [s for s in d["streams"] if s["codec_type"] == "video"]
    return {"duration": float(d["format"]["duration"]),
            "width": vs[0]["width"] if vs else None, "height": vs[0]["height"] if vs else None,
            "has_video": bool(vs), "has_audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def normalize_clip(clip, out):
    """Clip -> 1080x1920@30, con recorte, velocidad, zoom punch y color grade."""
    src = clip["path"]
    info = probe(src)
    start = float(clip.get("start", 0))
    end = float(clip.get("end", info["duration"]))
    speed = float(clip.get("speed", 1.0))
    dur = (end - start) / speed
    fit = clip.get("fit", "cover")  # cover = recorta | blur = fondo difuminado
    if fit == "blur":
        base = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"boxblur=30:5[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2")
    else:
        base = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    hold = float(clip.get("hold", 0))  # congela el ultimo fotograma si falta duracion
    dur += hold
    chain = [f"setpts=(PTS-STARTPTS)/{speed}" + (f",tpad=stop_mode=clone:stop_duration={hold:.3f}" if hold > 0 else ""),
             base, f"fps={FPS}"]
    zoom = clip.get("zoom")  # "in" | "out" | "punch"
    if zoom:
        k = 0.10
        if zoom == "in":
            z = f"1+{k}*t/{dur:.3f}"
        elif zoom == "out":
            z = f"1+{k}-{k}*t/{dur:.3f}"
        else:  # punch: golpe de zoom rapido al inicio que se relaja
            z = f"1+{k}*exp(-6*t)"
        chain.append(f"scale=w='trunc({W}*({z})/2)*2':h='trunc({H}*({z})/2)*2':eval=frame,crop={W}:{H}")
    g = GRADES.get(clip.get("grade", "none"), "")
    if g:
        chain.append(g)
    chain.append("format=yuv420p,setsar=1")
    # el filtro 'blur' usa split+overlay, por eso va como filter_complex
    fc = ",".join(chain[:1]) + "," + chain[1] + "," + ",".join(chain[2:]) if fit != "blur" else \
        chain[0] + "," + chain[1] + "," + ",".join(chain[2:])
    run(["ffmpeg", "-y", "-ss", str(start), "-t", str(end - start), "-i", src, "-an",
         "-filter_complex", f"[0:v]{fc}[v]", "-map", "[v]", "-r", str(FPS),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out])
    return dur


def join_clips(files, durs, transition, tdur, out):
    if len(files) == 1:
        run(["ffmpeg", "-y", "-i", files[0], "-c", "copy", out])
        return sum(durs)
    inputs = []
    for f in files:
        inputs += ["-i", f]
    parts, last, acc = [], "[0:v]", durs[0]
    for i in range(1, len(files)):
        off = acc - tdur
        tag = f"[x{i}]"
        tr = transition[(i - 1) % len(transition)] if isinstance(transition, (list, tuple)) else transition
        parts.append(f"{last}[{i}:v]xfade=transition={tr}:duration={tdur}:offset={off:.3f}{tag}")
        last, acc = tag, acc + durs[i] - tdur
    run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(parts), "-map", last,
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out])
    return acc



# ---------------- escenas generativas (sin clips) ----------------
THEMES = {
    "sunset": [("0x1a0b2e", "0xff3d81", "0xffb347"), ("0x0f0c29", "0x7b2ff7", "0xf107a3")],
    "aurora": [("0x0b132b", "0x1c7c8c", "0x5bc0be"), ("0x1b0f3a", "0xff3d81", "0x1de9b6")],
    "pixel": [("0x0f0c29", "0x302b63", "0xff6a00"), ("0x1a1a2e", "0x16213e", "0x00c97a")],
    "neon": [("0x05010f", "0x3a0ca3", "0xf72585"), ("0x000814", "0x00b4d8", "0xb5179e")],
    "mono": [("0x111111", "0x2b2b2b", "0x444444"), ("0x0d1117", "0x1f2a37", "0x2f4156")],
}


def gen_clip(theme, dur, idx, out):
    """Fondo disenado 1080x1920 (manchas de color moviles, grano, motivo por estilo)."""
    import animations
    return animations.bg_clip(theme, dur, idx, out)


def _poly(kind, r):
    if kind == "square":
        return f"m 0 0 l {2 * r} 0 {2 * r} {2 * r} 0 {2 * r}"
    p = [(1, 0), (1.7, .3), (2, 1), (1.7, 1.7), (1, 2), (.3, 1.7), (0, 1), (.3, .3)]
    pts = " ".join(f"{int(x * r)} {int(y * r)}" for x, y in p)
    return f"m {int(p[0][0] * r)} {int(p[0][1] * r)} l {pts}"


def deco_events(theme, ranges, color="FFFFFF", seed=7):
    """Particulas flotantes (ASS) dentro de los rangos de tiempo dados."""
    import random
    rnd, ev = random.Random(seed), []
    kind = "square" if theme in ("pixel", "neon") else "circle"
    for a, b in ranges:
        for _ in range(max(3, int((b - a) * 2.2))):
            st = rnd.uniform(a, max(a, b - 1.2))
            en = min(b, st + rnd.uniform(2.5, 5.0))
            r = rnd.randint(8, 24)
            x, y = rnd.randint(40, W - 80), rnd.randint(int(H * .35), H - 100)
            dx, dy = rnd.randint(-80, 80), rnd.randint(250, 650)
            blur = 0 if kind == "square" else 9
            ev.append(f"Dialogue: 0,{_t(st)},{_t(en)},Cap,,0,0,0,,{{\\an7\\p1\\bord0\\shad0\\1c&H{color}&\\alpha&HC8&\\blur{blur}"
                      f"\\move({x},{y},{x + dx},{y - dy})\\fad(400,400)}}{_poly(kind, r)}{{\\p0}}")
    return ev


def progress_event(total, color):
    ms = int(total * 1000)
    return (f"Dialogue: 3,{_t(0)},{_t(total)},Cap,,0,0,0,,{{\\an7\\pos(0,0)\\p1\\1c&H{color}&\\fscx0\\t(0,{ms},\\fscx100)}}"
            f"m 0 0 l {W} 0 {W} 12 0 12{{\\p0}}")


# ---------------- subtitulos / textos (ASS) ----------------

def _t(s):
    h, r = divmod(max(s, 0), 3600)
    m, r = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{r:05.2f}"


def _esc(s):
    return s.replace("\\", "").replace("{", "(").replace("}", ")")


SAFE_W = 860  # ancho util (px) dentro de 1080, con margen para la interfaz de Reels/TikTok


def text_w(t, size):
    """Ancho estimado (px) de un texto en negrita tipo Inter."""
    w = 0.0
    for ch in t:
        if ch == " ":
            w += 0.30
        elif ch.isupper() or ch.isdigit():
            w += 0.70
        elif ch in ".,;:!\u00a1\u00bf?'\"":
            w += 0.32
        else:
            w += 0.58
    return w * size


def wrap_fit(text, size0, min_size=56, max_lines=3, max_w=SAFE_W):
    """Parte el texto en lineas y reduce la letra hasta que quepa en pantalla."""
    words, size = text.split(), size0
    while True:
        lines, cur = [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if cur and text_w(t, size) > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = t
        lines.append(cur)
        fits = all(text_w(l, size) <= max_w for l in lines) and len(lines) <= max_lines
        if fits or size <= min_size:
            return lines, size, fits
        size -= 4


def build_ass(words, texts, style, warnings=None):
    warnings = warnings if warnings is not None else []
    hi = "".join(style.get("highlight", "FFD400")[i:i + 2] for i in (4, 2, 0))  # RRGGBB -> BBGGRR
    size = style.get("size", 84)
    font = style.get("font", "Inter")
    pos_y = style.get("y", 1350)
    upper = style.get("upper", True)
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,"
        "Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,"
        "MarginV,Encoding",
        f"Style: Cap,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1",
        f"Style: Title,{font},{style.get('title_size', 110)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,8,4,5,70,70,0,1",
        "", "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text",
    ]
    show = lambda x: (_esc(x["w"]).upper() if upper else _esc(x["w"]))
    n = int(style.get("words_per_line", 3))
    groups, cur = [], []
    for w in words:
        trial = cur + [w]
        if cur and (len(trial) > n or text_w(" ".join(show(x) for x in trial), size) * 1.08 > SAFE_W):
            groups.append(cur)
            cur = [w]
        else:
            cur = trial
    if cur:
        groups.append(cur)
    for grp in groups:
        inr = any(a <= grp[0]["s"] < b for a, b in style.get("center_ranges", []))
        gy = H // 2 if inr else pos_y
        base = int(size * 1.5) if inr else size
        width = text_w(" ".join(show(x) for x in grp), base) * 1.08
        gsize = base if width <= SAFE_W else int(base * SAFE_W / width)
        fs = f"\\fs{gsize}" if gsize != size else ""
        for i, w in enumerate(grp):
            s = w["s"]
            e = grp[i + 1]["s"] if i + 1 < len(grp) else w["e"]
            txt = []
            for j, x in enumerate(grp):
                if j == i:
                    txt.append(f"{{\\c&H{hi}&\\fscx115\\fscy115}}{show(x)}{{\\c&HFFFFFF&\\fscx100\\fscy100}}")
                else:
                    txt.append(show(x))
            pop = "{\\fscx80\\fscy80\\t(0,90,\\fscx100\\fscy100)" + fs + "}"
            lines.append(f"Dialogue: 1,{_t(s)},{_t(e)},Cap,,0,0,0,,{{\\pos({W // 2},{gy})}}{pop}" + " ".join(txt))
    if style.get("gen_ranges"):
        lines += deco_events(style.get("theme", "sunset"), style["gen_ranges"], hi)
    if style.get("progress", True) and style.get("total"):
        lines.append(progress_event(style["total"], hi))
    pos = {"top": 290, "center": H // 2, "bottom": 1500}
    for t in texts:
        y = pos.get(t.get("position", "top"), 290)
        anim = t.get("anim", "pop")
        tl, ts, fits = wrap_fit(t["text"], style.get("title_size", 110))
        if not fits:
            warnings.append(f"El titulo '{t['text'][:40]}...' es demasiado largo; acortalo.")
        body = "\\N".join(_esc(l) for l in tl)
        fx = {"pop": "{\\fscx40\\fscy40\\t(0,180,\\fscx100\\fscy100)\\fad(0,150)",
              "fade": "{\\fad(250,250)",
              "slide": f"{{\\move({W // 2},{y + 120},{W // 2},{y},0,250)\\fad(150,150)"}[anim] + f"\\fs{ts}}}"
        p = "" if anim == "slide" else f"{{\\pos({W // 2},{y})}}"
        lines.append(f"Dialogue: 2,{_t(t['start'])},{_t(t['end'])},Title,,0,0,0,,{p}{fx}{body}")
    return "\n".join(lines) + "\n"


RNN_URL = "https://raw.githubusercontent.com/GregorR/rnnoise-models/master/somnolent-hogwash-2018-09-01/sh.rnnn"


def rnnoise_model():
    """Modelo RNNoise (reduccion de ruido para voz, ~300 KB). Se baja una vez a ~/.shortforge/models. None si no hay red."""
    p = os.path.join(os.path.expanduser("~"), ".shortforge", "models", "rnnoise_sh.rnnn")
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        return p
    try:
        import urllib.request
        os.makedirs(os.path.dirname(p), exist_ok=True)
        urllib.request.urlretrieve(RNN_URL, p)
        return p if os.path.getsize(p) > 1000 else None
    except Exception:
        return None


def _ffpath(p):
    """Ruta valida dentro de un filtro de ffmpeg (Windows: barras normales y ':' escapado)."""
    return p.replace("\\", "/").replace(":", "\\:")


def _denoise(mix=0.9, nr=12):
    m = rnnoise_model()
    return f"arnndn=m='{_ffpath(m)}':mix={mix}" if m else f"afftdn=nr={nr}:nf=-42"


GATE = "agate=threshold=0.012:ratio=3:attack=5:release=140:range=0.1"  # corta el ruido y las colas de eco entre palabras


def clean_voice(src, dst, level="normal"):
    """Limpia una grabacion de voz (tu muestra): quita ruido de fondo, zumbido, clics y siseo y recorta silencios de los extremos.
    level: suave | normal | fuerte."""
    mix, nr = {"suave": (0.6, 8), "normal": (0.9, 12), "fuerte": (1.0, 20)}.get(level, (0.9, 12))
    chain = (f"highpass=f=80,lowpass=f=12000,adeclick,{_denoise(mix, nr)},deesser=i=0.3:m=0.5:f=0.5,"
             "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.15,"
             "areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.2,areverse")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", chain, "-ar", "24000", "-ac", "1", dst])
    return dst


def polish_voice(path):
    """Pulido de la voz GENERADA: quita el siseo/ruido de fondo y las colas tipo eco entre palabras (compuerta) y el siseo de las 's'."""
    tmp = path + ".pol.wav"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-af",
         f"highpass=f=85,{_denoise(0.6, 8)},{GATE},deesser=i=0.3:m=0.5:f=0.5", "-ar", "24000", "-ac", "1", tmp])
    os.replace(tmp, path)
    return path


def find_artifacts(path, words, margin=0.15, rel_db=-14.0, max_dur=1.2, mute=False):
    """Encuentra (y con mute=True silencia) los ruidos raros que el TTS deja ENTRE frases (respiros, 'mmm', balbuceos, glitches): islas de audio cortas y bajas
    que no coinciden con ninguna palabra reconocida por Whisper. Devuelve la lista de (inicio, fin, nivel_dB) silenciadas."""
    import numpy as np
    import wave
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "24000", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.float32).copy()
    sr = 24000
    n = int(0.02 * sr)
    k = len(a) // n
    if k < 10:
        return []
    db = 20 * np.log10(np.sqrt((a[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-7)
    peak = float(np.percentile(db, 98))
    act = db > peak - 45
    isl, i = [], 0
    while i < k:
        if act[i]:
            j = i
            while j < k and act[j]:
                j += 1
            isl.append([i * 0.02, j * 0.02, float(db[i:j].max())])
            i = j
        else:
            i += 1
    merged = []
    for s, e_, l in isl:  # une islas separadas por menos de 0.12 s (una misma emision)
        if merged and s - merged[-1][1] < 0.12:
            merged[-1][1], merged[-1][2] = e_, max(merged[-1][2], l)
        else:
            merged.append([s, e_, l])
    spans = [(w["s"] - margin, w["e"] + margin) for w in (words or []) if "s" in w]
    muted = []
    for s, e_, l in merged:
        overlaps = any(s < we and e_ > ws for ws, we in spans)
        if not overlaps and (e_ - s) < max_dur and l < peak + rel_db:
            i0, i1 = max(int(s * sr) - int(0.02 * sr), 0), min(int(e_ * sr) + int(0.03 * sr), len(a))
            fade = int(0.02 * sr)
            if mute:
                a[i0:i1] = 0.0
                a[max(i0 - fade, 0):i0] *= np.linspace(1, 0, min(fade, i0)) if i0 > 0 else 1
            muted.append((round(s, 2), round(e_, 2), round(l - peak, 1)))
    if muted and mute:
        tmp = path + ".clean.wav"
        with wave.open(tmp, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
        os.replace(tmp, path)
    return muted


def mute_artifacts(path, words, margin=0.15, rel_db=-14.0, max_dur=1.2):
    """Silencia los ruidos raros del TTS entre frases (ver find_artifacts). Devuelve lo silenciado."""
    return find_artifacts(path, words, margin, rel_db, max_dur, mute=True)


def speech_end(path):
    """Segundo en que termina la ultima voz audible (ignora el silencio final)."""
    import re as _re
    d = probe(path)["duration"]
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "silencedetect=n=-42dB:d=0.25", "-f", "null", "-"], capture_output=True, text=True)
    st = [float(x) for x in _re.findall(r"silence_start: ([0-9.]+)", r.stderr)]
    return min(st[-1], d) if st and st[-1] > d - 1.5 else d


def fit_last_word(words, path):
    """La ultima palabra dura hasta que de verdad termina la voz (Whisper suele acortarla)."""
    if words:
        words[-1]["e"] = round(max(words[-1]["e"], speech_end(path)), 3)
    return words


def align_words(tw, script):
    """Usa los TIEMPOS de Whisper pero el TEXTO del guion (asi 'Kuramente' no sale 'Curamente')."""
    import difflib
    import unicodedata
    norm = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if c.isalnum())
    toks = script.split()
    if not tw or not toks:
        return tw
    a, b = [norm(x["w"]) for x in tw], [norm(t) for t in toks]
    out = [None] * len(toks)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            out[blk.b + k] = (tw[blk.a + k]["s"], tw[blk.a + k]["e"])
    # huecos: se reparte el tiempo entre el ultimo fin conocido y el siguiente inicio conocido
    i = 0
    while i < len(out):
        if out[i] is None:
            j = i
            while j < len(out) and out[j] is None:
                j += 1
            t0 = out[i - 1][1] if i > 0 else tw[0]["s"]
            t1 = out[j][0] if j < len(out) else tw[-1]["e"]
            t1 = max(t1, t0 + 0.12 * (j - i))
            step = (t1 - t0) / (j - i)
            for k in range(i, j):
                out[k] = (t0 + step * (k - i), t0 + step * (k - i + 1))
            i = j
        else:
            i += 1
    return [{"w": t, "s": round(s, 3), "e": round(e_, 3)} for t, (s, e_) in zip(toks, out)]


def estimate_words(text, duration, lead=0.05):
    """Tiempos aproximados por palabra (proporcional a letras) cuando no hay Whisper."""
    toks = text.split()
    weights = [max(len(t.strip('.,;:!?¡¿')), 2) + (4 if t[-1] in ".,;:!?" else 0) for t in toks]
    total, t0, out = sum(weights), lead, []
    span = duration - lead
    for tok, w in zip(toks, weights):
        d = span * w / total
        out.append({"w": tok, "s": round(t0, 3), "e": round(t0 + d, 3)})
        t0 += d
    return out


def render(spec):
    """Renderiza un reel completo a partir de un timeline JSON."""
    out = os.path.abspath(spec.get("out", "out/reel.mp4"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="reel_")
    files, durs = [], []
    jobs = {}
    for i, c in enumerate(spec["clips"]):
        f = os.path.join(tmp, f"c{i}.mp4")
        files.append(f)
        if "scene" in c:
            jobs[i] = (c["scene"], c.get("theme", "sunset"), float(c["dur"]), int(c.get("idx", i)), f)
    done = {}
    if len(jobs) > 1:  # las escenas son independientes: se renderizan en paralelo
        try:
            from concurrent.futures import ProcessPoolExecutor
            import multiprocessing
            import scenes
            # 'spawn' y no 'fork': con torch cargado (la voz) el fork dejaba los procesos colgados para siempre; y con limite de tiempo por seguridad
            with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 2, len(jobs)), mp_context=multiprocessing.get_context("spawn")) as ex:
                futs = {i: ex.submit(scenes.render_scene, *a) for i, a in sorted(jobs.items(), key=lambda kv: -kv[1][2])}  # las mas largas primero: reparte mejor entre los 4 procesos
                done = {i: fu.result(timeout=900) for i, fu in futs.items()}
        except Exception:
            done = {}
    for i, c in enumerate(spec["clips"]):
        f = files[i]
        if i in done:
            durs.append(done[i])
        elif "scene" in c:
            import scenes
            durs.append(scenes.render_scene(*jobs[i]))
        elif "gen" in c:
            durs.append(gen_clip(c["gen"], float(c["dur"]), int(c.get("idx", i)), f))
        else:
            durs.append(normalize_clip(c, f))
    joined = os.path.join(tmp, "joined.mp4")
    total = join_clips(files, durs, spec.get("transition", "fade"), float(spec.get("transition_dur", 0.25)), joined)

    voice, music = spec.get("voice"), spec.get("music")
    voice = os.path.abspath(voice) if voice else None
    music = os.path.abspath(music) if music else None
    vdur = probe(voice)["duration"] if voice else None
    words = spec.get("words")
    if not words and spec.get("script") and vdur:
        words = estimate_words(spec["script"], vdur)
    warnings = []
    cs = dict(spec.get("caption_style", {}))
    cs.setdefault("total", total)
    ass = build_ass(words or [], spec.get("texts", []), cs, warnings)
    ass_path = os.path.join(tmp, "subs.ass")
    open(ass_path, "w", encoding="utf-8").write(ass)

    vf = "subtitles=subs.ass"  # ruta relativa: evita problemas con C:\\ y ":" en Windows
    cmd = ["ffmpeg", "-y", "-i", joined]
    # SFX: whoosh en cada corte + eventos extra (pop / ding) del llamador
    sfx_path = None
    if spec.get("sfx", True):
        import scenes
        ev, acc = [], 0.0
        for k, dd in enumerate(durs[:-1]):
            acc += dd - float(spec.get("transition_dur", 0.25))
            ev.append((max(acc - 0.05, 0), "whoosh"))
        ev += [tuple(e) for e in spec.get("sfx_events", [])]
        if ev:
            sfx_path = scenes.sfx_track(ev, total, os.path.join(tmp, "sfx.wav"))
    idx, vi, mi, si = 1, None, None, None
    if voice:
        cmd += ["-i", voice]
        vi, idx = idx, idx + 1
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
        mi, idx = idx, idx + 1
    if sfx_path:
        cmd += ["-i", sfx_path]
        si = idx
    ch, mix = [], []
    import math
    mv = max(float(spec.get("music_volume", 0.15)), 0.01)
    voice_lufs = float(spec.get("voice_lufs", -14))
    # el fondo se fija en LUFS reales: con voz ~14 dB por debajo de ella; sin voz mas presente
    bed = (-28 + 20 * math.log10(mv / 0.15)) if voice else (-15 + 20 * math.log10(mv / 0.5))
    bed = min(bed, voice_lufs - 6 if voice else -11)
    sfx_v = float(spec.get("sfx_volume", 0.15))
    if voice:  # limpia graves, comprime y da presencia: voz mas clara y fuerte
        ch.append(f"[{vi}:a]apad=pad_dur=2.5,highpass=f=70,acompressor=threshold=-21dB:ratio=3:attack=5:release=90:makeup=4,"
                  f"equalizer=f=3200:t=q:w=1:g=2,loudnorm=I={voice_lufs}:TP=-2:LRA=7,atrim=0:{vdur + 0.6:.2f},apad[vo]")
        mix.append("[vo]")
    if music:
        fade = f"afade=t=out:st={max(total - 1, 0):.3f}:d=1"
        # se rellena con silencio antes de loudnorm porque este filtro se come el final del audio
        base = (f"[{mi}:a]atrim=0:{total + 1:.2f},asetpts=PTS-STARTPTS,apad=whole_dur={total + 4:.2f},"
                f"loudnorm=I={bed:.1f}:TP=-3:LRA=7,atrim=0:{total + 0.5:.2f},{fade}")
        ch.append(base + "[md]")  # sin sidechain: el fondo ya va ~14 dB por debajo de la voz y no se corta al acabar esta
        mix.append("[md]")
    if sfx_path:
        ch.append(f"[{si}:a]volume={sfx_v}[sf]")
        mix.append("[sf]")
    afc = ""
    if mix:
        body = (mix[0] + "anull") if len(mix) == 1 else "".join(mix) + f"amix=inputs={len(mix)}:duration=longest:normalize=0"
        # voz y sidechain se rellenan con silencio (apad): el fondo y los efectos no se cortan cuando acaba la voz
        glue = "" if voice else ",acompressor=threshold=-20dB:ratio=4:attack=3:release=60:makeup=3"  # sin voz: doma los golpes del bombo para poder subir el volumen
        afc = ";".join(ch + [f"{body},atrim=0:{total:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={max(total - 1.0, 0):.3f}:d=0.35{glue}[a]"])
    audio_report = {"voz_lufs": voice_lufs if voice else None, "musica_fondo_lufs": round(bed, 1) if music else None,
                    "voz_sobre_musica_db": round(voice_lufs - bed, 1) if (voice and music) else None,
                    "sfx_pico_db": round(20 * math.log10(max(sfx_v * 0.9, 1e-4)), 1) if sfx_path else None}
    final_af = None
    if afc:  # normalizacion de sonoridad en DOS pasadas: mezcla -> medir -> ajuste lineal exacto a -14 LUFS
        mix_wav = os.path.join(tmp, "mix.wav")
        run(cmd + ["-filter_complex", afc, "-map", "[a]", "-vn", "-t", f"{total:.3f}", "-ar", "48000", mix_wav], cwd=tmp)
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", mix_wav, "-af",
                            "loudnorm=I=-14:TP=-2:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
        import json as _json
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
        try:
            d = _json.loads(m.group(0))
            ok = float(d["input_i"]) > -70
        except Exception:
            ok = False
        final_af = ("loudnorm=I=-14:TP=-2:LRA=9" + (f":measured_I={d['input_i']}:measured_LRA={d['input_lra']}:measured_TP={d['input_tp']}"
                    f":measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true" if ok else "") +
                    ",alimiter=limit=0.72:level=0")
    cmd = ["ffmpeg", "-y", "-i", joined] + (["-i", mix_wav] if final_af else [])
    fc = f"[0:v]{vf}[v]" + (f";[1:a]{final_af}[a]" if final_af else "")
    cmd += ["-filter_complex", fc, "-map", "[v]"]
    if final_af:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "faster", "-crf", "21", "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", out]
    run(cmd, cwd=tmp)
    return {"out": out, "duration": round(total, 2), "warnings": warnings, "audio": audio_report,
            **{k: v for k, v in probe(out).items() if k in ("width", "height")}}


def frame(video, t, out):
    run(["ffmpeg", "-y", "-ss", str(t), "-i", video, "-frames:v", "1", out])
    return out
