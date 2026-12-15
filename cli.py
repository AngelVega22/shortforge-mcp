"""CLI sin MCP:  python cli.py render examples/ejemplo.json
                python cli.py voz "texto" --ref voice/muestra.wav --out out/voz.wav"""
import argparse
import json
import os

import engine


def main():
    p = argparse.ArgumentParser(prog="shortforge")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="renderiza un timeline JSON")
    r.add_argument("timeline")
    sub.add_parser("check", help="comprueba ffmpeg, voz y dependencias")
    cmp_ = sub.add_parser("compose", help="monta un video desde un JSON de segmentos (para IAs sin MCP)")
    cmp_.add_argument("spec", help="JSON con {segments:[...], folder:..., name:..., script:..., ...}")
    rl = sub.add_parser("reel", help="reel declarativo (frases + fondos + musica + voz opcional) desde un JSON")
    rl.add_argument("spec")
    bt = sub.add_parser("batch", help="varios videos seguidos desde un JSON: {\"folder\":..., \"specs\":[...]}")
    bt.add_argument("plan")
    vv = sub.add_parser("ver", help="ve y escucha un video con Gemini y lo revisa (necesita GEMINI_API_KEY)")
    vv.add_argument("video")
    vv.add_argument("--pregunta", default="")
    sub.add_parser("catalogo", help="fondos, musica y libreria disponibles para reels")
    v = sub.add_parser("voz", help="genera voz (clona con --ref, XTTS-v2)")
    v.add_argument("texto", help="texto, o ruta a un .txt")
    v.add_argument("--ref", default="voice/muestra.wav" if os.path.exists("voice/muestra.wav") else "")
    v.add_argument("--lang", default="es")
    v.add_argument("--engine", default="chatterbox", choices=["chatterbox", "xtts"])
    v.add_argument("--out", default="out/voz.wav")
    a = p.parse_args()
    if a.cmd == "render":
        print(json.dumps(engine.render(json.load(open(a.timeline, encoding="utf-8"))), indent=2))
    elif a.cmd == "check":
        import server
        r = server.check_setup()
        print(json.dumps(r, indent=2, ensure_ascii=False))
    elif a.cmd == "reel":
        import server
        f = server.make_reel
        sp = json.load(open(a.spec, encoding="utf-8"))
        print(json.dumps(f(sp, os.path.dirname(os.path.abspath(a.spec))), indent=2, ensure_ascii=False, default=str)[:4000])
    elif a.cmd == "batch":
        import server
        pl = json.load(open(a.plan, encoding="utf-8"))
        print(json.dumps(server.batch_videos(pl["specs"], pl.get("folder", os.path.dirname(os.path.abspath(a.plan)))), indent=2, ensure_ascii=False, default=str))
    elif a.cmd == "ver":
        import gemini_video
        r = gemini_video.analizar(a.video, a.pregunta)
        print(r.get("respuesta") or json.dumps(r, ensure_ascii=False))
    elif a.cmd == "catalogo":
        import server
        print(json.dumps(server.catalogo_reels(), indent=2, ensure_ascii=False))
    elif a.cmd == "compose":
        import server
        print(json.dumps(server.compose_video(**json.load(open(a.spec, encoding="utf-8"))), indent=2, ensure_ascii=False)[:4000])
    else:
        import server
        if os.path.isfile(a.texto):
            a.texto = open(a.texto, encoding="utf-8").read()
        print(json.dumps(server.generate_voice(a.texto, a.out, a.ref, a.lang, a.engine), indent=2))


if __name__ == "__main__":
    main()
