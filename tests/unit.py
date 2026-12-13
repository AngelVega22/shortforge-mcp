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
check("punto com" in server._tts_text("entra a kuramente.com", "es"), "dominio .com")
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
print(f"OK {ok} comprobaciones")

import director
assert director.check([{"say": "En Kuramente importas tu Calendly.", "scene": {"layout": "phone", "art": "noche"}}]), "debe rechazar"
assert not director.check([{"say": "En Kuramente importas tu Calendly.", "scene": {"layout": "art", "art": "importar"}}]), "debe aceptar"
import arte
for n in arte.ARTS:
    assert arte.bg_fn(n)(1.0).size == (1080, 1920), n
print("director y arte OK")
