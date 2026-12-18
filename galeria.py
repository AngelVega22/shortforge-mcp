"""Galeria de ideas: ganchos, trends y temas educativos para OFRECER al usuario antes de producir.

`opciones(tipo, marca, n)` devuelve las ideas de galeria/galeria.json que AUN NO se usaron (segun historial_contenido.json),
con ejemplos listos para la marca. Asi el usuario elige en vez de que yo decida solo, y nunca se repite.
tipo: "ganchos" | "trends" | "educativos"."""
import json
import os

import historial as H

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "galeria", "galeria.json")
TIPOS = ("ganchos", "trends", "educativos", "animaciones")


def cargar():
    return json.load(open(PATH, encoding="utf-8"))


def _usado_en(tipo, item):
    """Ids del historial que ya usaron este item (por prefijo de gancho, nombre de trend o palabras clave del tema)."""
    usados = []
    for h in H.cargar():
        if tipo == "ganchos":
            g = H._norm(h.get("gancho", "") or h.get("guion", ""))
            if any(g.startswith(H._norm(p)) for p in item.get("prefijos", [])):
                usados.append(h["id"])
        elif tipo == "trends":
            t = H._norm(h.get("trend") or "")
            if t and any(H._norm(a) in t or t in H._norm(a) for a in item.get("alias", [])):
                usados.append(h["id"])
        else:
            tema = H._keys(h.get("tema", "") + " " + h.get("gancho", ""))
            claves = {H._norm(c) for c in item.get("claves", [])}
            if len(tema & claves) >= 2:
                usados.append(h["id"])
    return usados


def _estilos_usados():
    from collections import Counter
    return Counter((h.get("estilo") or "stick") for h in H.cargar())


def opciones_animacion(tema="", n=4, evitar=()):
    """Estilos de animacion ordenados por: calzan con el tema (tags) y MENOS usados hasta ahora (variedad). `evitar` = estilos recientes."""
    usados = _estilos_usados()
    tk = H._keys(tema)
    sc = []
    for it in cargar().get("animaciones", []):
        if it["id"] in evitar:
            continue
        tags = {H._norm(t) for t in it.get("tags", [])}
        sc.append((len(tk & tags) * 2 - usados.get(it["id"], 0) * 0.3, it))
    sc.sort(key=lambda x: -x[0])
    out = []
    for s_, it in sc[:n]:
        d = dict(it)
        d["usado_en"] = usados.get(it["id"], 0)
        out.append(d)
    return out


def opciones(tipo, marca="", n=4, incluir_usados=False, tema=""):
    """Ideas de la galeria (sin repetir lo ya publicado). Devuelve lista de dicts."""
    if tipo not in TIPOS:
        raise ValueError(f"tipo debe ser uno de {TIPOS}")
    if tipo == "animaciones":
        return opciones_animacion(tema, n or 99)
    out = []
    for it in cargar()[tipo]:
        if tipo == "educativos" and marca and it.get("marca") != marca:
            continue
        usados = _usado_en(tipo, it)
        reut = bool(it.get("reutilizable"))
        if usados and not reut and not incluir_usados:
            continue  # idea de un solo uso ya publicada
        d = dict(it)
        d["usado_en"] = usados
        if tipo == "ganchos":
            ej = it.get("ejemplos", {})
            lst = ej.get(marca) or sum(ej.values(), [])
            if reut and usados:  # familia reutilizable (p. ej. 'Tienes que dejar de'): solo ejemplos con tema nuevo
                prev = set()
                for h in H.cargar():
                    if h["id"] in usados:
                        prev |= H._keys(h.get("tema", "") + " " + h.get("gancho", ""))
                lst = [e for e in lst if len(H._keys(e) & prev) < 3]
            d["ejemplos"] = lst[:3]
        if reut:
            d["nota"] = "Familia reutilizable: se puede repetir con un TEMA distinto (ver usado_en para no repetir tema)."
        out.append(d)
    return out[:n] if n else out


def preguntas(marca="", tipo_idea="ganchos", tema="", n_video=1, estilo_anterior=""):
    """Serie de preguntas que se lanzan ANTES de cada video (para AskUserQuestion, max 4). Idea -> animacion -> que hace la animacion -> voz/extras.
    Las opciones de animacion priorizan el tema y NO repiten el estilo del video anterior (variedad)."""
    idea = opciones(tipo_idea, marca, 4)
    ideas = []
    for o in idea:
        label = (o.get("ejemplos") or [o.get("nombre")])[0] if tipo_idea == "ganchos" else o.get("nombre")
        ideas.append({"label": label[:60], "description": o.get("plantilla") or o.get("descripcion") or o.get("dato", "")})
    anim = opciones_animacion(tema, 4, evitar=(estilo_anterior,) if estilo_anterior else ())
    animq = [{"label": a["nombre"][:60], "description": a["cuando"], "id": a["id"], "usado_en": a["usado_en"]} for a in anim]
    moments = []
    for a in anim[:1]:
        moments = [{"label": m[:60], "description": m} for m in a["momentos"]]
    return {"video": n_video, "preguntas": [
        {"header": "Idea", "pregunta": "¿Qué idea quieres para este video?", "opciones": ideas},
        {"header": "Animación", "pregunta": "¿Con qué estilo de animación? (variado, distinto al anterior)", "opciones": animq},
        {"header": "Qué hace", "pregunta": "¿Qué debe HACER la animación? (depende del estilo elegido: ver `momentos` de cada estilo)", "opciones": moments or [{"label": "Que lo decida el productor", "description": "Sugerir yo el momento clave"}]},
        {"header": "Voz y extras", "pregunta": "¿Con qué voz, duración y música?", "opciones": [{"label": "Tercera, 35 s", "description": "voice/muestra_3.wav"}, {"label": "Grave, 35 s", "description": "voice/muestra_grave.wav"}, {"label": "Primera, 35 s", "description": "voice/muestra.wav"}]}],
        "regla": "Lanza estas preguntas con AskUserQuestion ANTES de cada video; si el usuario ya contesto algo, no lo repitas. Tras elegir el estilo, pregunta/sugiere el 'momentos' de ESE estilo."}


def a_markdown():
    """Genera galeria/GALERIA.md legible (ganchos, trends y temas por marca, con lo ya usado marcado)."""
    G = cargar()
    L = ["# Galeria de ideas (generada por `python galeria.py`)", "", G.get("nota", ""), "", f"_Actualizada: {G.get('actualizado')}_", ""]
    L += ["## Consejos para el gancho", ""] + [f"- {c}" for c in G.get("consejos_gancho", [])] + ["", "Fuentes: " + ", ".join(G.get("fuentes", [])), ""]
    L += ["## Ganchos", ""]
    for it in G["ganchos"]:
        u = _usado_en("ganchos", it)
        L.append(f"- **{it['nombre']}** — `{it['plantilla']}`" + (f"  _(usado en {len(u)} video(s){'; reutilizable con otro tema' if it.get('reutilizable') else ''})_" if u else ""))
        for m, ex in it.get("ejemplos", {}).items():
            L.append(f"  - {m}: " + " / ".join(f'"{e}"' for e in ex[:3]))
    L += ["", "## Trends", ""]
    for it in G["trends"]:
        u = _usado_en("trends", it)
        L.append(f"- **{it['nombre']}** — {it.get('estado', '')}" + (f"  _(usado en {len(u)} video(s))_" if u else ""))
        L.append(f"  - Que es: {it['descripcion']}")
        L.append(f"  - Como adaptarlo: {it['adaptacion']}")
    L += ["", "## Estilos de animacion (variar entre videos)", ""]
    for a in G.get("animaciones", []):
        L.append(f"- **{a['nombre']}** (`{a['id']}`) — {a['cuando']}")
        L.append(f"  - Momentos sugeridos: " + " / ".join(a.get("momentos", [])))
    L += ["", "Lo que falta construir: " + "; ".join(G.get("animaciones_faltan", [])), ""]
    for marca in ("kuramente", "bundigital"):
        L += ["", f"## Educativos: {marca}", ""]
        for it in G["educativos"]:
            if it["marca"] == marca:
                u = _usado_en("educativos", it)
                L.append(f"- **{it['nombre']}**" + (f"  _(ya usado: {', '.join(u[:3])})_" if u else "") + f"\n  - Dato: {it['dato']}")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    open(os.path.join(HERE, "galeria", "GALERIA.md"), "w", encoding="utf-8").write(a_markdown())
    print("galeria/GALERIA.md actualizado")
