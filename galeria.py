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
        "fase_2_guion": "DESPUES de estas 4 respuestas: llama brief_guion, escribe 3 BORRADORES distintos, pasalos por guion_checklist (>=70) y muestralos COMPLETOS con AskUserQuestion (Aprobar A / B / C / Quiero cambios). Solo con guion aprobado pon briefing.guion_aprobado=true.",
        "tiempo": "Avisa al usuario el tiempo estimado (validar_reel.tiempo_estimado_min) antes de renderizar; propon videos de 30 s: cuestan la mitad.",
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


def guion_checklist(guion, marca="Kuramente"):
    """Revisa un guion con metricas objetivas (no reemplaza criterio humano): gancho, ritmo, jerga de folleto, lista de funciones, escena concreta,
    marca solo al final, siglas que la voz lee mal, cierre. Devuelve {puntaje 0-100, ok, avisos, metricas}."""
    import re
    R = cargar().get("guion", {})
    txt = " ".join((guion or "").split())
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if s.strip()]
    nrm = H._norm(txt)
    avisos, pts = [], 100
    for s_ in sents:  # la voz funde "En/Con Kuramente" en una sola palabra ("Enculamente")
        if re.match(r"(?i)^(en|con)\s+kuramente\b", s_):
            avisos.append(f"La frase empieza con '{' '.join(s_.split()[:2])}': la voz lo funde en una palabra mal dicha. Usa 'Dentro de Kuramente' o 'Usando Kuramente'."); pts -= 10
    hook = len(sents[0].split()) if sents else 0
    if hook > 14:
        avisos.append(f"El gancho tiene {hook} palabras (max 12): acortalo."); pts -= 12
    lens = [len(s.split()) for s in sents]
    prom = sum(lens) / max(len(lens), 1)
    if prom > 14:
        avisos.append(f"Oraciones largas (promedio {prom:.0f} palabras): suena a texto escrito, no hablado."); pts -= 12
    larg = [l for l in lens if l > 20]
    if larg:
        avisos.append(f"{len(larg)} oracion(es) de mas de 20 palabras: partelas."); pts -= 6 * len(larg)
    bad = [p for p in R.get("antipatrones", []) if H._norm(p) in nrm]
    if bad:
        avisos.append("Frases de folleto/relleno: " + ", ".join(bad)); pts -= 8 * len(bad)
    funcs = set(R.get("palabras_funcion", []))
    for s in sents:
        n = len({w for w in H._words(s)} & funcs)
        if n >= 3:
            avisos.append(f"Lista de funciones en una sola frase ('{s[:60]}...'): cuenta UNA funcion con una escena."); pts -= 12
            break
    conc = len(re.findall(r"\d{1,2}[:.]\d{2}|[\"'«¿]|\b(doctora|doctor|senora|senor|don|dona)\b", txt, flags=re.I)) + len(re.findall(r"\b[A-Z][a-z]{3,}\b", " ".join(s.split(" ", 1)[1] if " " in s else "" for s in sents)))
    if conc == 0:
        avisos.append("No hay escena concreta (hora, dialogo literal, nombre propio): se siente generico."); pts -= 15
    mq = H._norm(marca)
    pos = [m.start() / max(len(nrm), 1) for m in re.finditer(re.escape(mq), nrm)] if mq else []
    if any(p < 0.6 for p in pos):
        avisos.append("La marca aparece antes del 60 % del guion: deja que primero duela el problema."); pts -= 10
    if len(pos) > 2:
        avisos.append("La marca se nombra mas de 2 veces."); pts -= 6
    siglas = sorted(set(re.findall(r"\b[A-Z]{2,}[A-Za-z0-9-]*\b", txt)) - {"OK"})
    if siglas:
        avisos.append("Siglas que la voz puede leer mal: " + ", ".join(siglas) + " (escribelas como se dicen o evitalas)."); pts -= 6
    cnt = {}
    for w in H._words(txt):
        if len(w) > 4 and w not in H.STOP:
            cnt[w] = cnt.get(w, 0) + 1
    rep = [w for w, c in cnt.items() if c >= 4]
    if rep:
        avisos.append("Palabras repetidas 4+ veces: " + ", ".join(rep)); pts -= 5 * len(rep)
    if sents and not re.search(r"(sigue|sigueme|comenta|cuentame|prueba|entra|guarda|comparte|escribe)", H._norm(sents[-1] + " " + (sents[-2] if len(sents) > 1 else ""))):
        avisos.append("Falta un cierre con accion (sigueme / comenta / prueba)."); pts -= 8
    pts = max(0, min(100, pts))
    return {"puntaje": pts, "ok": pts >= 70, "avisos": avisos,
            "metricas": {"palabras": len(txt.split()), "oraciones": len(sents), "gancho_palabras": hook, "promedio_palabras_por_oracion": round(prom, 1)}}


def brief_guion(marca="kuramente", idea="", estilo="stick", duracion_s=35):
    """Lo que hace falta para ESCRIBIR BIEN un guion: reglas, antipatrones, ejemplo malo/bueno, datos verificados de la marca y el estilo de animacion."""
    G = cargar()
    datos = [e["dato"] for e in G.get("educativos", []) if e.get("marca") == marca and "VERIFICAR" not in e["nombre"]]
    est = next((a for a in G.get("animaciones", []) if a["id"] == estilo), {})
    return {"idea": idea, "palabras_objetivo": int(duracion_s * 2.4), "estilo": est.get("nombre", estilo), "como_se_ve": est.get("cuando", ""),
            "reglas": G.get("guion", {}).get("reglas", []), "evita": G.get("guion", {}).get("antipatrones", []),
            "ejemplo_malo": G.get("guion", {}).get("ejemplo_malo"), "ejemplo_bueno": G.get("guion", {}).get("ejemplo_bueno"),
            "datos_verificados": datos, "entrega": "Escribe 3 BORRADORES distintos (angulo/tono diferente, cada uno con su gancho). Pasa cada uno por guion_checklist y corrige hasta ok. Muestralos COMPLETOS al usuario con AskUserQuestion para que apruebe uno (o pida cambios) ANTES de renderizar."}
