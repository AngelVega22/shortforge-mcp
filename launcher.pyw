"""Ventana sencilla de Shortforge: elige carpeta, escribe el tema, pulsa Crear."""
import os
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, ttk

ESTILOS = {"Viral (dinámico)": "viral", "Cinematográfico": "cinematic", "Limpio": "limpio"}
PERMISOS = ["--allowedTools", "mcp__shortforge", "Read", "Task"]
CFG = os.path.join(os.path.expanduser("~"), ".shortforge.json")


def cargar():
    try:
        import json
        return json.load(open(CFG, encoding="utf-8"))
    except Exception:
        return {}


def guardar(**kw):
    import json
    d = cargar()
    d.update(kw)
    json.dump(d, open(CFG, "w", encoding="utf-8"))


def crear(folder, tema, estilo, root):
    folder = folder.strip().strip('"')
    if not os.path.isdir(folder):
        status.set("Elige una carpeta válida con tus videos.")
        return
    guardar(folder=folder, estilo=estilo)
    tema = tema.strip().replace('"', "'")
    prompt = (f"Usa el MCP shortforge en esta carpeta. Tema del short: {tema or 'elige tú un tema según los clips'}. "
              f"Estilo: {estilo}. Haz todo el flujo del prompt /short sin preguntarme nada más: "
              "guion, voz con mi muestra, subtítulos, revisión de calidad y entrega.").replace('"', "'")
    if sys.platform == "darwin":  # macOS: abre Terminal
        import shlex
        sh = f"cd {shlex.quote(folder)} && claude {shlex.quote(prompt)} " + " ".join(PERMISOS)
        sh = sh.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.Popen(["osascript", "-e", f'tell application "Terminal" to do script "{sh}"',
                          "-e", 'tell application "Terminal" to activate'])
    else:
        cmd = f'cmd /k claude "{prompt}" ' + " ".join(PERMISOS)
        subprocess.Popen(cmd, cwd=folder, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    status.set("Listo: se abrió Claude Code. El video aparecerá en tu carpeta como short_01.mp4")


def abrir(p):
    if os.path.isdir(p):
        subprocess.Popen(["open", p]) if sys.platform == "darwin" else os.startfile(p)


root = tk.Tk()
root.title("Shortforge — crear short")
root.geometry("560x330")
root.resizable(False, False)
pad = {"padx": 16, "pady": 6}
_cfg = cargar()
folder_var = tk.StringVar(value=sys.argv[1] if len(sys.argv) > 1 else _cfg.get("folder", ""))
tema_var = tk.StringVar()
estilo_var = tk.StringVar(value=next((k for k, v in ESTILOS.items() if v == _cfg.get("estilo")), list(ESTILOS)[0]))
status = tk.StringVar(value="1) Carpeta con tus clips   2) Tema   3) Crear")

ttk.Label(root, text="Carpeta con tus videos").pack(anchor="w", **pad)
fr = ttk.Frame(root)
fr.pack(fill="x", padx=16)
ttk.Entry(fr, textvariable=folder_var).pack(side="left", fill="x", expand=True)
ttk.Button(fr, text="Elegir…", command=lambda: folder_var.set(filedialog.askdirectory() or folder_var.get())).pack(side="left", padx=6)
ttk.Label(root, text="¿De qué trata el video? (una frase)").pack(anchor="w", **pad)
e = ttk.Entry(root, textvariable=tema_var, font=("Segoe UI", 11))
e.pack(fill="x", padx=16)
e.focus_set()
ttk.Label(root, text="Estilo").pack(anchor="w", **pad)
ttk.Combobox(root, textvariable=estilo_var, values=list(ESTILOS), state="readonly").pack(anchor="w", padx=16)
ttk.Button(root, text="Crear short", command=lambda: crear(folder_var.get(), tema_var.get(), ESTILOS[estilo_var.get()], root)).pack(pady=14, ipadx=24, ipady=6)
ttk.Button(root, text="Abrir carpeta", command=lambda: abrir(folder_var.get())).pack(anchor="e", padx=16)
ttk.Label(root, textvariable=status, foreground="#555").pack(anchor="w", padx=16)
root.bind("<Return>", lambda _e: crear(folder_var.get(), tema_var.get(), ESTILOS[estilo_var.get()], root))
root.mainloop()
