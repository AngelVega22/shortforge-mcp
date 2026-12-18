"""Videos de stock GRATIS de uso comercial, con varios proveedores (se prueban en orden hasta encontrar):
  - Pixabay  (clave gratis e inmediata en https://pixabay.com/api/docs/ ; variable PIXABAY_API_KEY o set_stock_key)
  - Pexels   (clave gratis en https://www.pexels.com/api/ ; a veces pausan las claves nuevas; variable PEXELS_API_KEY)
Sin ninguna clave: tus clips en stock/ o los fondos animados por codigo (olas, cerebro, estrellas...)."""
import json
import os
import re
import urllib.parse
import urllib.request

CONF = os.path.join(os.path.expanduser("~"), ".shortforge.json")


def get_key():
    k = os.environ.get("PEXELS_API_KEY", "")
    if not k and os.path.exists(CONF):
        try:
            k = json.load(open(CONF, encoding="utf-8")).get("pexels_key", "")
        except Exception:
            pass
    return k.strip()


def save_key(key):
    conf = {}
    if os.path.exists(CONF):
        try:
            conf = json.load(open(CONF, encoding="utf-8"))
        except Exception:
            conf = {}
    conf["pexels_key"] = key.strip()
    json.dump(conf, open(CONF, "w", encoding="utf-8"))


def search(query, folder, n=1, min_dur=3):
    """Descarga hasta n videos verticales para 'query'. Devuelve lista de rutas (vacia si no hay clave/red)."""
    key = get_key()
    if not key or not query.strip():
        return []
    os.makedirs(folder, exist_ok=True)
    url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
        {"query": query, "orientation": "portrait", "size": "medium", "per_page": 8})
    try:
        req = urllib.request.Request(url, headers={"Authorization": key, "User-Agent": "shortforge"})
        data = json.load(urllib.request.urlopen(req, timeout=20))
    except Exception:
        return []
    out = []
    for v in data.get("videos", []):
        if v.get("duration", 0) < min_dur:
            continue
        files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("height", 0) >= f.get("width", 1)]
        if not files:
            continue
        f = min(files, key=lambda f: abs(f["width"] - 1080))
        name = re.sub(r"\W+", "_", query.lower())[:30] + f"_{v['id']}.mp4"
        path = os.path.join(folder, name)
        try:
            if not os.path.exists(path):
                req = urllib.request.Request(f["link"], headers={"User-Agent": "shortforge"})
                with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as fh:
                    fh.write(r.read())
            out.append(path)
        except Exception:
            continue
        if len(out) >= n:
            break
    return out


# ---------------------------------------------------------------- Pixabay
def get_pixabay_key():
    k = os.environ.get("PIXABAY_API_KEY", "")
    if not k and os.path.exists(CONF):
        try:
            k = json.load(open(CONF, encoding="utf-8")).get("pixabay_key", "")
        except Exception:
            pass
    return k.strip()


def save_provider_key(provider, key):
    conf = {}
    if os.path.exists(CONF):
        try:
            conf = json.load(open(CONF, encoding="utf-8"))
        except Exception:
            conf = {}
    conf[f"{provider}_key"] = key.strip()
    json.dump(conf, open(CONF, "w", encoding="utf-8"))


def _score_hit(hit, toks):
    """Relevancia de un video de Pixabay: palabras de la busqueda presentes en sus etiquetas (+ duracion util)."""
    tags = [t.strip().lower() for t in str(hit.get("tags", "")).split(",")]
    blob = " ".join(tags)
    sc = sum(2 for t in toks if t in tags) + sum(1 for t in toks if t in blob)
    for bad in ("green-screen", "greenscreen", "chroma-key", "chroma", "silhouette", "cartoon", "animation", "3d render"):  # clips que no sirven de fondo
        if bad in blob and bad not in toks:
            sc -= 8
    d = hit.get("duration", 0)
    return sc + (0.5 if 6 <= d <= 40 else 0)


def search_pixabay(query, folder, n=1, min_dur=3):
    """Descarga hasta n videos de Pixabay (licencia Pixabay: uso comercial libre, sin atribucion), eligiendo los MAS RELEVANTES
    por etiquetas (no solo el primero). Guarda <video>.json con id y etiquetas. Lista vacia si no hay clave/red."""
    key = get_pixabay_key()
    if not key or not query.strip():
        return []
    os.makedirs(folder, exist_ok=True)
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": key, "q": query, "per_page": 24, "safesearch": "true"})
    try:
        data = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "shortforge"}), timeout=20))
    except Exception:
        return []
    toks = [t for t in re.split(r"\W+", query.lower()) if len(t) > 2]
    hits = [h for h in data.get("hits", []) if h.get("duration", 0) >= min_dur]
    hits.sort(key=lambda h: -_score_hit(h, toks))
    out = []
    for v in hits:
        vids = v.get("videos", {})
        f = vids.get("medium") or vids.get("large") or vids.get("small")  # medium = 720-1080p; large puede ser 4K (pesado)
        if not f or not f.get("url"):
            continue
        path = os.path.join(folder, re.sub(r"\W+", "_", query.lower())[:30] + f"_pixabay{v.get('id', 0)}.mp4")
        try:
            if not os.path.exists(path):
                with urllib.request.urlopen(urllib.request.Request(f["url"], headers={"User-Agent": "shortforge"}), timeout=90) as r, open(path, "wb") as fh:
                    fh.write(r.read())
            json.dump({"id": v.get("id"), "tags": v.get("tags"), "query": query, "score": _score_hit(v, toks)}, open(path + ".json", "w", encoding="utf-8"))
            out.append(path)
        except Exception:
            continue
        if len(out) >= n:
            break
    return out


def find(query, folder, n=1, min_dur=3):
    """Prueba cada proveedor con clave (Pixabay, Pexels) y devuelve (rutas, nombre_del_proveedor)."""
    for name, fn in (("Pixabay", search_pixabay), ("Pexels", search)):
        got = fn(query, folder, n, min_dur)
        if got:
            return got, name
    return [], ""
