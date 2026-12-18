"""Historial de contenido: NO repetir temas, trends ni guiones ya usados/publicados.

historial_contenido.json guarda cada video (formato, trend, tema, gancho, guion). `revisar()` rechaza un guion nuevo si:
  - repite un TREND con el mismo TEMA (o con un tema que comparte palabras clave),
  - su gancho (primeras palabras) o sus frases (4-gramas) se parecen a algo ya hecho,
  - su tema repite uno ya usado en el mismo formato.
Se ignora con "repetir": true en el spec. `registrar()` agrega el video nuevo al historial."""
import json
import os
import re
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "historial_contenido.json")
STOP = set("de la el en y a que los las un una por con para es se lo al del su mi tu me yo no como mas pero si ya hay".split())


def _norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _words(s):
    return [w for w in re.split(r"\W+", _norm(s)) if w]


def _grams(s, n=4):
    w = _words(s)
    return {" ".join(w[i:i + n]) for i in range(max(len(w) - n + 1, 0))}


def _keys(s):
    return {w for w in _words(s) if w not in STOP and len(w) > 3}


def cargar():
    try:
        return json.load(open(PATH, encoding="utf-8"))
    except Exception:
        return []


def revisar(guion, trend=None, tema="", formato="", ignorar=""):
    """Devuelve lista de problemas (vacia = original)."""
    probs = []
    H = cargar()
    g = _grams(guion)
    hook = " ".join(_words(guion)[:6])
    tk = _keys(tema)
    for h in H:
        if ignorar and h.get("id") in (ignorar, os.path.basename(ignorar)):
            continue  # re-render del mismo video
        sim = len(g & _grams(h.get("guion", ""))) / max(min(len(g), len(_grams(h.get("guion", "")))), 1) if g else 0
        if sim >= 0.2:
            probs.append(f"guion parecido a '{h['id']}' ({round(sim * 100)} % de frases iguales)")
        if hook and hook == " ".join(_words(h.get("gancho", ""))[:6]):
            probs.append(f"mismo gancho que '{h['id']}'")
        if trend and h.get("trend") and _norm(trend) == _norm(h["trend"]):
            hk = _keys(h.get("tema", ""))
            comun = tk & hk
            if len(comun) >= 2 or (tk and tk <= hk):
                probs.append(f"el trend '{trend}' ya se hizo con el tema '{h['tema']}' (palabras comunes: {sorted(comun)})")
        elif tema and formato and h.get("formato") == formato and tk and len(tk & _keys(h.get("tema", ""))) >= 3:
            probs.append(f"el tema se parece al de '{h['id']}' ({h['tema']})")
    return sorted(set(probs))


def temas_usados():
    return sorted({(h.get("trend") or h.get("formato", ""), h.get("tema", "")) for h in cargar()})


def registrar(id_, formato, trend, tema, guion, estilo="stick"):
    H = cargar()
    if any(h["id"] == id_ for h in H):
        H = [h for h in H if h["id"] != id_]
    H.append({"id": id_, "formato": formato, "trend": trend, "tema": tema, "gancho": " ".join((guion or "").split()[:12]), "guion": guion, "estilo": estilo})
    json.dump(H, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
