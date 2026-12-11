"""Prueba de humo: genera medios sinteticos y renderiza un short. python tests/smoke.py"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine  # noqa: E402

d = tempfile.mkdtemp()
def ff(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)
ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:d=4:r=30", "-c:v", "libx264", f"{d}/a.mp4")
ff("-f", "lavfi", "-i", "mandelbrot=s=1280x720:r=30", "-t", "4", "-c:v", "libx264", f"{d}/b.mp4")
ff("-f", "lavfi", "-i", "sine=f=200:d=7", f"{d}/voz.wav")
ff("-f", "lavfi", "-i", "sine=f=440:d=10", f"{d}/m.mp3")
r = engine.render({"clips": [{"path": f"{d}/a.mp4", "zoom": "punch", "grade": "punchy"},
                             {"path": f"{d}/b.mp4", "fit": "blur", "zoom": "in", "grade": "cinematic"}],
                   "transition": "slideup", "voice": f"{d}/voz.wav", "music": f"{d}/m.mp3",
                   "script": "Prueba de subtitulos animados palabra por palabra.",
                   "texts": [{"text": "TITULO", "start": 0.2, "end": 2, "anim": "pop"}],
                   "out": f"{d}/out.mp4"})
assert (r["width"], r["height"]) == (1080, 1920) and 7 < r["duration"] < 8, r
print("OK", r)
