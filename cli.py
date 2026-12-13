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
