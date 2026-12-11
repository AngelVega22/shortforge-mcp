"""Videos de stock GRATIS (Pexels, licencia libre para uso comercial). Requiere una clave gratuita:
https://www.pexels.com/api/  (registro de 1 minuto). Se guarda con la herramienta set_pexels_key o en la variable PEXELS_API_KEY."""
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
