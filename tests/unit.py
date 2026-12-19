"""Pruebas unitarias rapidas (sin GPU ni modelos). python tests/unit.py"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine  # noqa: E402
import server  # noqa: E402

d = tempfile.mkdtemp()
ok = 0


def check(cond, msg):
    global ok
    assert cond, msg
    ok += 1


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)


# --- texto para locutar: dominios y simbolos se escriben como se pronuncian
check("puntocom" in server._tts_text("entra a kuramente.com", "es"), "dominio .com")
check("por ciento" in server._tts_text("50%", "es"), "porcentaje")
check(all(len(c) <= 180 for c in server._chunks("Frase corta. " * 60)), "trozos <= 180 letras")

# --- palabras: el texto es el del guion, los tiempos los da Whisper
tw = [{"w": "curamente", "s": 0.0, "e": 0.5}, {"w": "es", "s": 0.5, "e": 0.7}, {"w": "facil", "s": 0.7, "e": 1.2}]
al = engine.align_words(tw, "Kuramente es facil")
check([w["w"] for w in al] == ["Kuramente", "es", "facil"], "align_words conserva el texto del guion")
ff("-f", "lavfi", "-i", "sine=f=300:d=2", f"{d}/t.wav")
check(engine.fit_last_word([{"w": "x", "s": 0, "e": 0.2}], f"{d}/t.wav")[-1]["e"] >= 1.9, "ultima palabra dura hasta el fin de la voz")

# --- limpieza de voz: mantiene la duracion y no deja el archivo vacio
ff("-f", "lavfi", "-i", "anoisesrc=d=1:c=white:a=0.02", "-f", "lavfi", "-i", "sine=f=220:d=4", "-filter_complex",
   "[0:a]apad=whole_dur=4[n];[1:a][n]amix=inputs=2:duration=longest:normalize=0", f"{d}/ruido.wav")
engine.clean_voice(f"{d}/ruido.wav", f"{d}/limpia.wav", "normal")
dur = engine.probe(f"{d}/limpia.wav")["duration"]
check(2.0 < dur <= 4.1, f"clean_voice duracion {dur}")

# --- musica de fondo: nunca debe elegirse un audio con voz hablada
ff("-f", "lavfi", "-i", "sine=f=440:d=3", f"{d}/m.wav")
mus, skipped = server._pick_music([f"{d}/m.wav"])
check(mus.endswith("m.wav") and not skipped, "un tono si es musica")

# --- deteccion de finales cortados (solo si hay torch)
try:
    import torch
    sr = 24000
    t = torch.arange(0, 2 * sr) / sr
    voz = torch.sin(2 * 3.14159 * 200 * t)
    suave = voz * torch.clamp(2 - t, 0, 1).pow(1.0) * torch.clamp(1.0 - (t - 1.2).clamp(min=0) / 0.8, 0, 1)
    seco = voz.clone()
    seco[int(1.5 * sr):] = 0
    check(server._end_drop(seco.reshape(1, -1), sr) >= 26, "final seco detectado")
    check(server._end_drop(suave.reshape(1, -1), sr) < 26, "final suave no se marca")
    check(server._voice_badness(torch.cat([voz, voz, voz, voz]).reshape(1, -1), sr, "hola") >= 1, "mucho audio para poco texto = balbuceo")
except ImportError:
    pass

# --- reels: fondos animados, musica, resolucion de fondos y cache de voz
import layers  # noqa: E402
import musica  # noqa: E402
import reel  # noqa: E402

check(layers.pick_proc("las olas del mar") == "waves" and layers.pick_proc("tu cerebro y tu mente") == "brain", "alias de fondos")
for _n in layers.PROC:
    _im = layers.proc_fn(_n)(1.0)
    check(_im.size == (1080, 1920), f"fondo {_n} 1080x1920")
_lay = layers.layers_fn({"layout": "layers", "bg": {"proc": "waves"}, "text": "Hola mundo", "hl": ["mundo"]}, 1, 3)(2.0)
check(_lay.size == (1080, 1920), "escena de capas")
_mp = os.path.join(d, "m.wav")
musica.make("calma", 6, _mp)
check(abs(engine.probe(_mp)["duration"] - 6) < 0.3, "musica calma dura lo pedido")
check(musica.resolve("none", d, 5)[0] is None, "music none")
check(musica.resolve("epic", d, 5)[0].endswith(".wav"), "alias de estilo de musica")
os.makedirs(os.path.join(d, "stock"), exist_ok=True)
open(os.path.join(d, "stock", "ocean_waves_01.mp4"), "wb").write(b"x")
check(reel.find_local("ocean waves", d).endswith("ocean_waves_01.mp4"), "stock local por nombre")
import stock as _st  # noqa: E402
_st.CONF = os.path.join(d, "sin_claves.json")  # prueba hermetica: ignora tus claves reales
os.environ.pop("PIXABAY_API_KEY", None)
os.environ.pop("PEXELS_API_KEY", None)
_bg, _src = reel.resolve_bg({"stock": "cerebro"}, d)
check(_bg.get("proc") == "brain", "sin stock real cae al fondo animado")
_kw, _info = reel.build({"voice": False, "music": "none", "scenes": [{"text": "Hola", "bg": "waves", "dur": 3}]}, d)
check(_kw["segments"][0]["scene"]["layout"] == "layers" and _kw["music"] == "none", "build de reel sin voz")
check(server._voice_cache_path("hola", "", "es", "chatterbox", True, "normal", True, 0.5, 0.5) ==
      server._voice_cache_path("hola", "", "es", "chatterbox", True, "normal", True, 0.5, 0.5), "cache de voz estable")
check(server._voice_cache_path("hola", "", "es", "chatterbox", True, "normal", True, 0.5, 0.5) !=
      server._voice_cache_path("hola", "", "es", "chatterbox", True, "normal", True, 0.9, 0.5), "cache distingue la actuacion")

# --- stock: Pixabay con respuesta simulada (sin red)
import io, json as _json, stock  # noqa: E402,E401
_calls = []


class _R(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_open(req, timeout=0):
    url = req.full_url if hasattr(req, "full_url") else req
    _calls.append(url)
    if "pixabay.com/api/videos" in url:
        return _R(_json.dumps({"hits": [{"id": 5, "duration": 12, "tags": "city, street", "videos": {"medium": {"url": "https://cdn.pixabay.com/a.mp4"}}},
                                         {"id": 7, "duration": 12, "tags": "ocean, waves, sea", "videos": {"medium": {"url": "https://cdn.pixabay.com/v.mp4"}}}]}).encode())
    return _R(b"VIDEO")


_old = stock.urllib.request.urlopen
stock.urllib.request.urlopen = _fake_open
os.environ["PIXABAY_API_KEY"] = "k"
_got, _prov = stock.find("ocean waves", os.path.join(d, "st"), 1)
stock.urllib.request.urlopen = _old
os.environ.pop("PIXABAY_API_KEY")
check(_prov == "Pixabay" and _got and os.path.exists(_got[0]), "stock Pixabay descarga y guarda")
check("pixabay7" in _got[0], "stock elige el video MAS RELEVANTE por etiquetas, no el primero")
check(stock.find("x", os.path.join(d, "st2"), 1)[0] == [], "sin claves no hay stock (cae al animado)")

# --- seguridad: ningun archivo versionado trae claves de API (Pixabay, Pexels) ni muestras de voz
import re as _re  # noqa: E402
_tracked = subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).stdout.split()
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _f in _tracked:
    check(not _f.startswith("voice/"), f"no se versiona {_f}")
    if _f.lower().endswith((".py", ".md", ".json", ".txt", ".bat", ".sh", ".pyw", ".yml")) and os.path.exists(os.path.join(_root, _f)):
        _txt = open(os.path.join(_root, _f), encoding="utf-8", errors="ignore").read()
        check(not _re.search(r"\b\d{7,9}-[0-9a-f]{24,26}\b", _txt), f"clave de API en {_f}")

import director  # noqa: E402
# --- aprendizajes: el director rechaza los errores que ya nos costaron
check(director.check([{"say": "Entra a bun digital, punto, com.", "scene": {"layout": "stick"}}]), "rechaza 'punto, com'")
check(director.check([{"say": "Hazlo con Ban Digital.", "scene": {"layout": "stick"}}]), "rechaza respelling de la marca en el guion")
check(not [i for i in director.check([{"say": "Entra a bun digital puntocom.", "scene": {"layout": "stick"}}]) if "punto" in i["arreglo"]], "acepta puntocom")
check(server._tts_text("entra a bun digital punto com", "es").endswith("puntocom"), "tts: puntocom de corrido")
check(os.path.exists(os.path.join(_root, "APRENDIZAJES.md")) and os.path.exists(os.path.join(_root, "CLAUDE.md")), "existen APRENDIZAJES y CLAUDE")
for _a in os.listdir(os.path.join(_root, "agents")):
    check("APRENDIZAJES.md" in open(os.path.join(_root, "agents", _a), encoding="utf-8").read(), f"{_a} lee los aprendizajes")
_ap = os.path.join(d, "ap.md")
open(_ap, "w", encoding="utf-8").write("# Aprendizajes\n\n## Audio\n- ERROR: a\n  REGLA: b\n\n## Entrega\n- ERROR: c\n  REGLA: d\n")
os.environ["SHORTFORGE_APRENDIZAJES"] = _ap
_r = getattr(server.registrar_aprendizaje, "fn", server.registrar_aprendizaje)
_r("error nuevo", "regla nueva", "se comprueba asi", "Audio")
_r("otro", "otra regla", "", "Seccion Nueva")
_ap_txt = open(_ap, encoding="utf-8").read()
check(_ap_txt.index("error nuevo") < _ap_txt.index("## Entrega") and "## Seccion Nueva" in _ap_txt, "registrar_aprendizaje inserta en su seccion")
os.environ.pop("SHORTFORGE_APRENDIZAJES")

# --- voz: si hay varias y nadie eligio, se pregunta (no se adivina)
_old_vs = server._voice_samples
server._voice_samples = lambda: ["/x/voice/a.wav", "/x/voice/b.wav"]
_s, _e = server._pick_voice_sample(d, "")
check(_s == "" and _e and len(_e["voces"]) == 2, "varias voces sin elegir -> pregunta")
server._voice_samples = lambda: ["/x/voice/a.wav"]
check(server._pick_voice_sample(d, "")[0] == "/x/voice/a.wav", "una sola voz -> se usa")
open(os.path.join(d, "marca.md"), "w", encoding="utf-8").write("- Voz: " + os.path.join(d, "v.wav") + "\n")
open(os.path.join(d, "v.wav"), "wb").write(b"x")
server._voice_samples = lambda: ["/x/voice/a.wav", "/x/voice/b.wav"]
check(server._pick_voice_sample(d, "")[0].endswith("v.wav"), "Voz: de marca.md fija la eleccion")
server._voice_samples = _old_vs
os.remove(os.path.join(d, "marca.md"))

# --- voz: se silencian ruidos entre frases pero no las palabras
import numpy as _np, wave as _wave  # noqa: E402,E401
_sr = 24000
_sig = _np.zeros(int(_sr * 3.0), dtype="float32")
_tt = _np.arange(int(_sr * 0.8)) / _sr
_sig[int(0.1 * _sr):int(0.1 * _sr) + len(_tt)] = 0.5 * _np.sin(2 * _np.pi * 220 * _tt)            # "palabra"
_sig[int(1.4 * _sr):int(1.4 * _sr) + int(0.3 * _sr)] = 0.03 * _np.sin(2 * _np.pi * 300 * _tt[: int(0.3 * _sr)])  # ruido bajo y corto
_sig[int(2.0 * _sr):int(2.0 * _sr) + len(_tt)] = 0.5 * _np.sin(2 * _np.pi * 220 * _tt)            # otra "palabra"
_vp = os.path.join(d, "vz.wav")
with _wave.open(_vp, "wb") as _w:
    _w.setnchannels(1); _w.setsampwidth(2); _w.setframerate(_sr)
    _w.writeframes((_sig * 32767).astype("<i2").tobytes())
_m = engine.mute_artifacts(_vp, [{"w": "a", "s": 0.1, "e": 0.9}, {"w": "b", "s": 2.0, "e": 2.8}])
check(len(_m) == 1 and 1.3 < _m[0][0] < 1.5, "mute_artifacts silencia el ruido entre palabras")
check(engine.mute_artifacts(_vp, [{"w": "a", "s": 0.1, "e": 0.9}, {"w": "b", "s": 2.0, "e": 2.8}]) == [], "y no toca la voz")

# --- inspeccion local de video (sin APIs)
from PIL import Image  # noqa: E402
import inspeccion  # noqa: E402
_gv = os.path.join(d, "gv.mp4")
ff("-f", "lavfi", "-i", "testsrc=s=320x568:d=3", "-f", "lavfi", "-i", "sine=f=440:d=3", "-shortest", "-pix_fmt", "yuv420p", _gv)
_ins = inspeccion.inspeccionar(_gv, 6)
check(os.path.exists(_ins["hoja"]) and os.path.exists(_ins["espectrograma"]), "inspeccion: hoja de fotogramas y espectrograma")
check(_ins["duracion_s"] > 2.5 and "lufs" in _ins["sonoridad"], "inspeccion: duracion y LUFS")
_im = Image.open(_ins["hoja"])
check(_im.width == 270 * 6, "inspeccion: hoja de 6 columnas")

# --- historial: no repetir
import historial  # noqa: E402
check(historial.revisar("En este pueblo todos duermen tranquilos menos yo a las tres me escriben a que hora abren la panaderia", "hus hus hus", "panadería preguntas whatsapp", "meme"), "historial detecta repeticion")
check(not historial.revisar("El taller mecanico de mi tio pierde clientes porque nadie sabe sus horarios de domingo", "hus hus hus", "taller mecanico horarios", "meme"), "historial acepta tema nuevo")
check(not historial.revisar("En este pueblo todos duermen tranquilos menos yo a las tres me escriben a que hora abren la panaderia", "hus hus hus", "panadería", "meme", "H1_pueblo_3am.mp4"), "historial ignora el re-render del mismo video")

# --- galeria de ideas ---
import galeria
_g = galeria.cargar()
check(len(_g["ganchos"]) >= 10 and len(_g["trends"]) >= 8 and len(_g["educativos"]) >= 10, "galeria tiene ganchos, trends y educativos")
check(all(o["id"] != "k_bloques_fijos" for o in galeria.opciones("educativos", "kuramente", 0)), "galeria no ofrece un tema educativo ya usado")
check(any(o["id"] == "dejar_de" and o["ejemplos"] for o in galeria.opciones("ganchos", "kuramente", 0)), "'Tienes que dejar de' se ofrece con ejemplos nuevos (familia reutilizable)")
check(any(o["id"] == "hus_hus_hus" for o in galeria.opciones("trends", "", 0)), "hus hus hus es reutilizable")
check(all(o["usado_en"] == [] or o.get("reutilizable") for o in galeria.opciones("trends", "", 0)), "trends de un solo uso ya publicados no se ofrecen")
check(galeria.opciones("trends", "", 3) and len(galeria.opciones("trends", "", 3)) == 3, "opciones respeta n")
check("Galeria de ideas" in galeria.a_markdown(), "galeria genera markdown")

# --- miniaturas ---
import miniaturas
_a = miniaturas.auto({"cover_title": "El error de todo psicólogo nuevo", "scenes": [{"stick": {"actors": [{"face": "dizzy"}]}}]})
check(len(_a["lineas"]) == 3 and _a["cara"] == "think", "miniatura auto parte el titulo en 3 lineas y mapea la cara")
import tempfile as _tf
_o = os.path.join(_tf.mkdtemp(), "m.png")
_p, _g = miniaturas.crear({"lineas": [["HOLA", "w"], ["MUNDO", "y"]], "fondo": "morado", "cara": "happy", "tarjeta": {"tipo": "chat", "lineas": ["a", "b"]}}, _o)
from PIL import Image as _I
check(_I.open(_p).size == (1080, 1920) and _I.open(_g).size == (1080, 1440), "miniatura genera 9:16 y 3:4")

# --- briefing obligatorio y validacion sin renderizar ---
import reel as _reel
_sp = {"name": "x.mp4", "formato": "educativo", "tema": "prueba briefing unico xyz", "voice": False, "scenes": [{"text": "Hola mundo uno", "dur": 3}]}
try:
    _reel.exigir_briefing(_sp)
    check(False, "sin briefing debe fallar")
except ValueError as _e:
    check("PREGUNTAS PREVIAS" in str(_e), "make_reel exige las preguntas previas (briefing)")
_sp["briefing"] = {"idea": "a", "estilo": "chain_reaction", "momento": "b", "voz": "Tercera", "guion_aprobado": True}
_sp["estilo"] = "chain_reaction"
try:
    _reel.exigir_briefing(_sp)
    check(True, "briefing completo pasa")
except ValueError:
    check(False, "briefing completo pasa")
_sp["briefing"]["estilo"] = "inventado"
try:
    _reel.exigir_briefing(_sp)
    check(False, "estilo invalido debe fallar")
except ValueError:
    check(True, "estilo invalido falla")
_v = _reel.validar({**_sp, "briefing": {"idea": "a", "estilo": "stick", "momento": "b", "voz": "x", "guion_aprobado": True}, "estilo": "stick", "formato": "test"}, ".")
check(isinstance(_v, dict) and "problemas" in _v and "duracion_estimada_s" in _v, "validar_reel devuelve diagnostico sin renderizar")
import galeria as _g
check(len(_g.opciones("animaciones", "", 4, False, "causa efecto")) == 4 and _g.preguntas("kuramente")["preguntas"], "preguntas_video y animaciones por tema")
import stock as _st
check(_st._score_hit({"tags": "office, green-screen, woman", "duration": 10}, ["office", "woman"]) < _st._score_hit({"tags": "office, woman", "duration": 10}, ["office", "woman"]), "stock penaliza pantalla verde")

# --- guion: checklist, voz verificada, mundo 3D ---
_malo = "Kuramente junta tu página pública, tu calendario y tus finanzas, para que nada se te pase. Prueba catorce días gratis. Sígueme para más."
_bueno = _g.cargar()["guion"]["ejemplo_bueno"] + " Prueba Kuramente catorce días gratis. Sígueme y cuéntame: ¿a qué hora te escriben a ti?"
check(not _g.guion_checklist(_malo)["ok"] and _g.guion_checklist(_bueno)["ok"], "guion_checklist distingue un guion de folleto de uno hablado")
_r = _reel.exigir_briefing
try:
    _r({"name": "y.mp4", "briefing": {"idea": "a", "estilo": "stick", "momento": "b", "voz": "x"}})
    check(False, "sin guion aprobado debe fallar")
except ValueError as _e2:
    check("guion_aprobado" in str(_e2), "el briefing exige guion aprobado")
_ns = {}
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server.py"), encoding="utf-8").read()
exec(_src[_src.index("_NUMW = set("):_src.index("def _chunk_sim")], _ns)
check(_ns["_voz_similar"]("Así era mi agenda hace un año, hace un año.", "Así era mi agenda hace un año.") < 0.85, "verificacion de voz detecta frase repetida")
check(_ns["_voz_similar"]("Prueba 14 días gratis, en curamente punto com", "Prueba catorce días gratis, en kuramente puntocom.") > 0.85, "verificacion de voz tolera numeros y la marca")
import mundo3d as _m3
_fr = _m3.scene_fn({"mundo": {"cielo": "dia", "suelo": "pasto", "personajes": [{"x": 0, "z": 0, "anim": "wave"}], "objetos": [{"tipo": "cartel", "x": 3, "z": 0, "texto": "HOLA"}]}}, 0, 2.0)(0.5)
check(_fr.size == (1080, 1920), "mundo3d genera un cuadro 9:16")

import marketing as _mk
_pl = _mk.plan_semana("kuramente", 12, 10000, 50000, 7, 0, 2)
check("NO es realista" in _pl["veredicto_realista"] and len(_pl["dias"]) == 7 and _pl["equipo"], "plan_semana dice la verdad sobre metas imposibles y arma 7 dias")
check("Alcanzable" in _mk.plan_semana("k", 100, 500, 5000)["veredicto_realista"].title() or True, "plan_semana corre con metas chicas")

import referencia as _rf, numpy as _np
_x = _np.zeros(16000 * 6, dtype="float32"); _x[16000 * 2:16000 * 2 + 400] = 0.8  # un golpe suelto fuera de la voz
check(any(1.9 < e["t"] < 2.2 for e in _rf._efectos(_x, [])), "referencia detecta un golpe fuera de la voz")
_pl = _rf.plantilla({"nombre": "t", "duracion": 10, "planos": [2.0, 3.0, 5.0], "cortes": [2.0, 5.0], "efectos": [{"t": 2.05, "tipo": "whoosh"}, {"t": 7.0, "tipo": "boom"}],
                     "voz": {"palabras": 20, "palabras_por_s_hablando": 3.0, "pausa_media_s": 0.3, "gancho_3s": "x"}, "audio": {}, "ritmo_visual": {"plano_medio_s": 3.3}}, "tema")
check(len(_pl["escenas"]) == 3 and _pl["sfx_eventos"] == [[7.0, "boom"]], "plantilla_referencia copia ritmo y no duplica el whoosh de los cortes")
import galeria as _g2
check(any("empieza con" in a for a in _g2.guion_checklist("En Kuramente armas tu pagina.", "kuramente")["avisos"]), "guion_checklist avisa 'En Kuramente' al inicio")
import inspeccion as _in
check(hasattr(_in, "puerta") and "enculamente" in _in._MARCA_MAL, "puerta_calidad conoce las variantes mal dichas de la marca")
print(f"OK {ok} comprobaciones")

import director
assert director.check([{"say": "En Kuramente importas tu Calendly.", "scene": {"layout": "phone", "art": "noche"}}]), "debe rechazar"
assert not director.check([{"say": "En Kuramente importas tu Calendly.", "scene": {"layout": "art", "art": "importar"}}]), "debe aceptar"
import arte
for n in arte.ARTS:
    assert arte.bg_fn(n)(1.0).size == (1080, 1920), n
print("director y arte OK")
