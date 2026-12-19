"""Direccion de arte automatica: regla "lo que dices es lo que se ve".

Cada segmento con `say` se compara con lo que muestra. Si la frase habla de migrar/importar y la pantalla
muestra una captura cualquiera, el video confunde: se detecta ANTES de gastar minutos generando la voz.
Un segmento declara lo que muestra con su arte (`art`), su animacion o el campo `muestra`."""
import re
import unicodedata

# (patron en la frase, conceptos visuales aceptados)
REGLAS = [
    (r"\b(migr|importa|importar|traer? (tus|todo)|historial)", {"importar", "vista_previa", "deshacer"}),
    (r"\b(vista previa|confirmar|revisas?\b)", {"vista_previa", "importar"}),
    (r"\b(deshac|revert|marcha atras|siete dias|7 dias)", {"deshacer"}),
    (r"\b(calendly|google calendar|google sheets|excel)", {"importar", "papeles", "vista_previa", "excel"}),
    (r"\b(noche|desvel)", {"noche", "chat", "reloj"}),
    (r"\b(madrugada)", {"noche", "chat", "reloj", "sunrise", "dawn", "amanecer", "stars"}),
    (r"\b(whatsapp|mensajes?|papelitos?|anotad|escriben?)", {"noche", "papeles", "chat"}),
    (r"\b(yape|plin|cobr|pagos?\b|comprobante)", {"cobros", "pagos", "noche", "papeles"}),
    (r"\b(agenda|calendario|reserva)", {"agenda", "reserva", "calendario", "phone"}),
    (r"\b(mente despejada|respira|tranquil|por fin)", {"paisaje", "personaje"}),
]


def _norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def tags(seg):
    t = set()
    sc = seg.get("scene") or {}
    for v in (sc.get("art"), sc.get("layout"), seg.get("anim"), seg.get("gen") and "gen"):
        if v:
            t.add(str(v))
    bgv = sc.get("bg")
    if isinstance(bgv, dict) and bgv.get("proc"):
        t.add(bgv["proc"])
    m = seg.get("muestra") or sc.get("muestra") or []
    t.update([m] if isinstance(m, str) else m)
    return t


def check(segments):
    """Devuelve lista de problemas (vacia = coherente)."""
    issues = []
    for i, sg in enumerate(segments):
        say = sg.get("say")
        if not say:
            continue
        txt = _norm(say)
        have = tags(sg)
        hits = [(p, ok) for p, ok in REGLAS if re.search(p, txt)]
        hits = [(p, ok) for p, ok in hits if not (have & ok)]
        if hits:
            need = sorted(set().union(*[ok for _, ok in hits]))
            issues.append({"segmento": i + 1, "frase": say, "muestra": sorted(have),
                           "arreglo": f"la frase habla de algo que no se ve: usa un arte/escena de {need} o declara 'muestra' si la imagen lo enseña de verdad"})
    # texto hablado: errores que ya nos costaron (ver APRENDIZAJES.md)
    for i, sg in enumerate(segments):
        say = sg.get("say") or ""
        if re.search(r"(?i)punto\s*[,.]\s*com\b", say):
            issues.append({"segmento": i + 1, "frase": say, "muestra": [], "arreglo": "el dominio se dice de corrido, sin comas ni puntos: 'bun digital puntocom' (el TTS hace pausas raras con 'punto, com')"})
        if re.search(r"(?i)\b(ban|boom|bon)\s+digital\b", say):
            issues.append({"segmento": i + 1, "frase": say, "muestra": [], "arreglo": "escribe la marca como es ('Bun Digital'); la pronunciacion se define en marca.md (Pronunciacion:), no en el guion"})
    # el producto va al final: nada de vender antes de que el problema duela
    n = len(segments)
    marca = re.compile(r"\bkuramente\b")
    for i, sg in enumerate(segments[: max(n - 2, 0)]):
        if sg.get("say") and marca.search(_norm(sg["say"])):
            issues.append({"segmento": i + 1, "frase": sg["say"], "muestra": [],
                           "arreglo": "regla del director: habla del PROBLEMA primero; la marca solo en las ultimas 2 escenas"})
    return issues
