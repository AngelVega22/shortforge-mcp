"""Publicar: portada (thumbnail) y paquete de redes (descripcion, hashtags) para cada video.

Instagram/Facebook eligen la miniatura solos (suele salir lavada o a medio animar), asi que generamos
una portada propia: el fotograma mas vistoso, oscurecido un poco y con el titulo en grande, dentro de la
zona segura (el centro 3:4 se ve tambien en la cuadricula del perfil)."""
import os
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import animations as A
import engine

W, H = 1080, 1920


def _frames(video, n=14):
    d = engine.probe(video)["duration"]
    out = []
    tmp = tempfile.mkdtemp()
    for k in range(n):
        t = 0.9 + (max(d * 0.85, 2) - 0.9) * k / max(n - 1, 1)
        p = os.path.join(tmp, f"f{k}.png")
        engine.frame(video, round(t, 2), p)
        out.append((t, p))
    return out


def _score(img, extra_pen=0.0):
    """Prefiere fotogramas con contraste y color, sin blanco quemado ni negro."""
    a = np.asarray(img.convert("RGB").resize((108, 192)), dtype=np.float32)
    lum = a.mean(axis=2)
    sat = (a.max(axis=2) - a.min(axis=2)).mean()
    burnt = (lum > 240).mean()
    dark = (lum < 20).mean()
    return lum.std() * 0.6 + sat * 0.4 - burnt * 120 - dark * 80 - extra_pen


def best_frame(video, t=None):
    if t is not None:
        p = os.path.join(tempfile.mkdtemp(), "f.png")
        engine.frame(video, float(t), p)
        return Image.open(p).convert("RGB")
    best = max(_frames(video), key=lambda x: _score(Image.open(x[1]), x[0] * 1.2))  # prefiere el arranque
    return Image.open(best[1]).convert("RGB")


def _wrap(dr, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if dr.textlength(trial, font=f) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def make_cover(video, out_png, title="", t=None, accent=(255, 138, 101)):
    """Portada 1080x1920 (+ version _grid 1080x1440 del centro). Devuelve las rutas."""
    img = best_frame(video, t).resize((W, H), Image.LANCZOS)
    # el fotograma trae subtitulos y barra de progreso quemados: recorta la barra (zoom 8%) y tapa la franja de subtitulos
    z = 1.08
    img = img.crop((int(W * (1 - 1 / z) / 2), 40, int(W * (1 + 1 / z) / 2), 40 + int(H / z))).resize((W, H), Image.LANCZOS)
    img = Image.blend(img, Image.new("RGB", (W, H), (10, 20, 45)), 0.18)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    for y in range(1300, H):
        gd.line([(0, y), (W, y)], fill=(10, 20, 45, min(255, int((y - 1300) * 1.6))))
    img = Image.alpha_composite(img.convert("RGBA"), g).convert("RGB")
    if title:
        dr = ImageDraw.Draw(img)
        size = 120
        while size > 64:
            f = A.font(size)
            lines = _wrap(dr, title.upper(), f, 900)
            if len(lines) <= 4:
                break
            size -= 8
        lh = int(size * 1.12)
        y0 = H // 2 - len(lines) * lh // 2 - 40
        band = Image.new("RGBA", (W, len(lines) * lh + 90), (10, 20, 45, 150)).filter(ImageFilter.GaussianBlur(2))
        img.paste(band, (0, y0 - 45), band)
        for i, ln in enumerate(lines):
            x = (W - dr.textlength(ln, font=f)) / 2
            dr.text((x, y0 + i * lh), ln, font=f, fill=(255, 255, 255), stroke_width=6, stroke_fill=(10, 20, 45))
        dr.rectangle([W // 2 - 90, y0 + len(lines) * lh + 18, W // 2 + 90, y0 + len(lines) * lh + 30], fill=accent)
    img.save(out_png)
    grid = out_png[:-4] + "_grid.png"
    img.crop((0, (H - 1440) // 2, W, (H - 1440) // 2 + 1440)).save(grid)
    return out_png, grid


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def brand_tags(folder):
    """Hashtags de la marca: linea 'Hashtags:' en marca.md de la carpeta o en examples/marca_*.md."""
    here = os.path.dirname(__file__)
    cands = [os.path.join(folder, "marca.md")] + [os.path.join(here, "examples", f)
                                                  for f in sorted(os.listdir(os.path.join(here, "examples"))) if f.startswith("marca_")]
    for p in cands:
        if os.path.isfile(p):
            m = re.search(r"(?im)^\s*[-*]?\s*hashtags?\s*:\s*(.+)$", open(p, encoding="utf-8").read())
            if m:
                return re.findall(r"#\w+", m.group(1))
    return []


def draft_pack(narration, title="", tags=None, cta=""):
    """Borrador automatico (el subagente short-publicador lo reescribe mejor)."""
    ss = _sentences(narration) or [title or "Nuevo video"]
    hook = ss[0]
    body = " ".join(ss[1:-1][:3])
    last = cta or (ss[-1] if len(ss) > 1 else "")
    caption = "\n\n".join(x for x in (hook, body, last) if x)
    tags = list(dict.fromkeys((tags or []) + ["#reels", "#parati"]))[:12]
    return {"caption": caption, "hashtags": tags}


def build(video, folder, title="", narration="", caption="", hashtags=None, cta="", cover_t=None):
    base = os.path.splitext(os.path.basename(video))[0]
    cover, grid = make_cover(video, os.path.join(folder, f"{base}_portada.png"), title, cover_t)
    tags = hashtags or brand_tags(folder)
    d = draft_pack(narration, title, tags, cta)
    caption = caption or d["caption"]
    tags = hashtags or d["hashtags"]
    md = os.path.join(folder, f"{base}_publicar.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write(f"# Publicar: {base}\n\n## Descripcion (copiar y pegar)\n\n{caption}\n\n{' '.join(tags)}\n\n"
                f"## Portada\n- {os.path.basename(cover)} (9:16, para Reels)\n- {os.path.basename(grid)} (3:4, como se ve en tu perfil)\n\n"
                "## Como subirlo (importante)\n- Meta Business Suite: elige **Reel** (Crear reel), NO 'Publicacion'. "
                "Una publicacion de feed solo acepta 4:5 a 16:9 y da 'Wrong aspect ratio' con un video 9:16.\n"
                "- En el reel: Editar portada > Subir desde el dispositivo > la portada PNG.\n"
                "- Si Meta muestra la vista previa lavada, es solo su vista previa del Feed; la portada propia manda.\n")
    return {"portada": cover, "portada_grid": grid, "archivo": md, "descripcion": caption, "hashtags": tags}
