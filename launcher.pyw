"""Shortforge: ventana para crear shorts, animaciones y mezclas. Elige tipo, escribe la idea y pulsa Crear."""
import json
import os
import subprocess
import sys
import time
import tkinter as tk
from tkinter import filedialog, ttk

BG, FG, ACC, CARD = "#12141f", "#e8eaf6", "#ff3d81", "#1d2033"
PERMISOS = ["--allowedTools", "mcp__shortforge", "Read", "Task"]
CFG = os.path.join(os.path.expanduser("~"), ".shortforge.json")
TIPOS = {
    "Con mis videos (efectos + voz + subtítulos)": ("clips", "Usa make_short con mode='clips' con los videos de esta carpeta."),
    "Sin videos (fondos animados + texto)": ("generado", "Usa make_short con mode='generado': no hay videos, todo se genera."),
    "Mixto (mis videos + escenas generadas)": ("mixto", "Usa make_short con mode='mixto' alternando mis videos con escenas generadas."),
    "Animación: reparto de dinero": ("money-split", "Usa make_animation kind='money-split'. Arma tú el spec (total, moneda y partes con porcentajes que sumen 100) a partir de mi idea."),
    "Animación: reacción en cadena": ("chain-reaction", "Usa make_animation kind='chain-reaction'. Arma tú el spec (4-6 pasos con kind domino/ball/lever/gear/button, y result) a partir de mi idea."),
    "Animación: juego pixel-art": ("pixel-game", "Usa make_animation kind='pixel-game'. Arma tú el spec (title, 2-3 levels con name y enemy en MAYÚSCULAS cortas, cta) a partir de mi idea."),
    "Animación: corte transversal": ("cross-section", "Usa make_animation kind='cross-section'. Arma tú el spec (title, layers con name/note/color/share) a partir de mi idea."),
    "Animación: personaje 3D (Zack D. Films)": ("zack-d-films", "Usa make_animation kind='zack-d-films'. Arma tú el spec (title, color, scenes con caption y action walk/run/jump/surprised/dance/fall/sad) a partir de mi idea."),
    "Animación: papel recortado": ("papercut", "Usa make_animation kind='papercut'. Arma tú el spec (title, 3-4 captions cortas y cta) a partir de mi idea."),
    "Combinar mis videos + animación": ("compose", "Usa compose_video: decide tú los segmentos (mis clips, una animación de las disponibles y escenas gen) y el orden."),
}
ESTILOS = {"Viral (dinámico)": "viral", "Cinematográfico": "cinematic", "Limpio": "limpio", "Pixel retro": "pixel", "Neón": "neon"}
SALIDAS = ("short_", "animacion_", "mezcla_")


def cargar():
    try:
        return json.load(open(CFG, encoding="utf-8"))
    except Exception:
        return {}


def guardar(**kw):
    d = cargar()
    d.update(kw)
    json.dump(d, open(CFG, "w", encoding="utf-8"))


def abrir(p):
    if os.path.exists(p):
        subprocess.Popen(["open", p]) if sys.platform == "darwin" else os.startfile(p)


cfg = cargar()
root = tk.Tk()
root.title("Shortforge")
root.geometry("680x720")
root.minsize(680, 720)
root.configure(bg=BG)
st = ttk.Style()
st.theme_use("clam")
st.configure(".", background=BG, foreground=FG, fieldbackground=CARD, font=("Segoe UI", 10))
st.configure("TLabel", background=BG, foreground=FG)
st.configure("H.TLabel", font=("Segoe UI", 18, "bold"), foreground="#ffffff")
st.configure("S.TLabel", foreground="#9aa3c7")
st.configure("TEntry", fieldbackground=CARD, foreground=FG, insertcolor=FG, bordercolor="#3a4066", lightcolor=CARD, darkcolor=CARD)
st.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=FG, arrowcolor=FG,
             selectbackground=CARD, selectforeground=FG, bordercolor="#3a4066", lightcolor=CARD, darkcolor=CARD)
st.map("TCombobox", fieldbackground=[("readonly", CARD), ("focus", CARD)], foreground=[("readonly", FG), ("focus", FG)],
       selectbackground=[("readonly", CARD), ("focus", CARD)], selectforeground=[("readonly", FG), ("focus", FG)],
       background=[("readonly", CARD), ("active", "#2a2f4d")], arrowcolor=[("readonly", FG)])
root.option_add("*TCombobox*Listbox.background", CARD)
root.option_add("*TCombobox*Listbox.foreground", FG)
root.option_add("*TCombobox*Listbox.selectBackground", ACC)
root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 10))
st.configure("TCheckbutton", background=BG, foreground=FG)
st.configure("TButton", background=CARD, foreground=FG, padding=6, borderwidth=0)
st.map("TButton", background=[("active", "#2a2f4d")])
st.configure("Go.TButton", background=ACC, foreground="#ffffff", font=("Segoe UI", 12, "bold"), padding=10)
st.map("Go.TButton", background=[("active", "#ff5c98")])

folder = tk.StringVar(value=sys.argv[1] if len(sys.argv) > 1 else cfg.get("folder", ""))
tipo = tk.StringVar(value=next((k for k, v in TIPOS.items() if v[0] == cfg.get("tipo")), list(TIPOS)[0]))
estilo = tk.StringVar(value=next((k for k, v in ESTILOS.items() if v == cfg.get("estilo")), list(ESTILOS)[0]))
voz = tk.BooleanVar(value=cfg.get("voz", True))
dur = tk.StringVar(value=str(cfg.get("dur", 30)))
cta = tk.StringVar(value=cfg.get("cta", ""))
status = tk.StringVar(value="Elige el tipo, escribe tu idea y pulsa Crear.")
resultado = {"path": None, "t0": 0.0}

pad = {"padx": 22}
ttk.Label(root, text="Shortforge", style="H.TLabel").pack(anchor="w", padx=22, pady=(18, 0))
ttk.Label(root, text="Shorts, animaciones y mezclas para Reels, TikTok y Shorts", style="S.TLabel").pack(anchor="w", **pad)

ttk.Label(root, text="¿Qué quieres crear?").pack(anchor="w", padx=22, pady=(14, 2))
ttk.Combobox(root, textvariable=tipo, values=list(TIPOS), state="readonly", width=60).pack(anchor="w", **pad)

ttk.Label(root, text="Carpeta (con tus videos, o donde guardar el resultado)").pack(anchor="w", padx=22, pady=(12, 2))
fr = ttk.Frame(root)
fr.pack(fill="x", **pad)
ttk.Entry(fr, textvariable=folder).pack(side="left", fill="x", expand=True)
ttk.Button(fr, text="Elegir…", command=lambda: folder.set(filedialog.askdirectory() or folder.get())).pack(side="left", padx=(8, 0))

ttk.Label(root, text="Tu idea (qué quieres contar o mostrar)").pack(anchor="w", padx=22, pady=(12, 2))
idea = tk.Text(root, height=4, bg=CARD, fg=FG, insertbackground=FG, relief="flat", font=("Segoe UI", 11), wrap="word", padx=8, pady=6)
idea.pack(fill="x", **pad)
idea.insert("1.0", cfg.get("idea", ""))
idea.focus_set()

row = ttk.Frame(root)
row.pack(fill="x", padx=22, pady=(12, 0))
ttk.Label(row, text="Estilo").grid(row=0, column=0, sticky="w")
ttk.Label(row, text="Duración (s)").grid(row=0, column=1, sticky="w", padx=(16, 0))
ttk.Combobox(row, textvariable=estilo, values=list(ESTILOS), state="readonly", width=20).grid(row=1, column=0, sticky="w")
ttk.Combobox(row, textvariable=dur, values=["15", "20", "30", "45", "60"], width=6).grid(row=1, column=1, sticky="w", padx=(16, 0))
ttk.Checkbutton(row, text="Con mi voz clonada", variable=voz).grid(row=1, column=2, padx=(16, 0))

ttk.Label(root, text="Frase final (opcional), ej. «Sígueme para más»").pack(anchor="w", padx=22, pady=(12, 2))
ttk.Entry(root, textvariable=cta).pack(fill="x", **pad)


def crear():
    f = folder.get().strip().strip('"')
    if not os.path.isdir(f):
        status.set("Elige una carpeta válida.")
        return
    k, instruccion = TIPOS[tipo.get()]
    tema = idea.get("1.0", "end").strip().replace('"', "'") or "elige tú un tema según el contenido"
    guardar(folder=f, tipo=k, estilo=ESTILOS[estilo.get()], voz=voz.get(), dur=dur.get(), cta=cta.get(), idea=tema)
    extra = (f" Estilo: {ESTILOS[estilo.get()]}. Duración objetivo: {dur.get()} s."
             f" {'Narra con mi voz clonada (escribe el guion).' if voz.get() else 'Sin voz: solo texto y música (narrate=false).'}"
             f"{' Frase final: ' + cta.get().replace(chr(34), chr(39)) + '.' if cta.get().strip() else ''}")
    prompt = (f"{instruccion} Idea: {tema}.{extra} Haz TODO el flujo sin preguntarme nada: guion, voz, creación, "
              "revisión de calidad con los fotogramas y entrega. Responde al final con la ruta del archivo.").replace('"', "'")
    resultado.update(path=None, t0=time.time())
    if sys.platform == "darwin":
        import shlex
        sh = f"cd {shlex.quote(f)} && claude {shlex.quote(prompt)} " + " ".join(PERMISOS)
        sh = sh.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.Popen(["osascript", "-e", f'tell application "Terminal" to do script "{sh}"', "-e", 'tell application "Terminal" to activate'])
    else:
        subprocess.Popen(f'cmd /k claude "{prompt}" ' + " ".join(PERMISOS), cwd=f, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    status.set("Claude Code está trabajando… esta ventana te avisa cuando el video esté listo.")
    btn_ver.state(["disabled"])
    vigilar(f)


def vigilar(f):
    try:
        nuevos = [os.path.join(f, n) for n in os.listdir(f)  # cualquier mp4 nuevo (excepto temporales "_...")
                  if n.lower().endswith(".mp4") and not n.startswith("_") and os.path.getmtime(os.path.join(f, n)) > resultado["t0"]]
    except OSError:
        nuevos = []
    if nuevos:
        p = max(nuevos, key=os.path.getmtime)
        if time.time() - os.path.getmtime(p) > 4:  # ya termino de escribirse
            resultado["path"] = p
            status.set("¡Listo! " + os.path.basename(p) + "  (pulsa «Ver video»)")
            root.bell()
            root.lift()
            root.attributes("-topmost", True)
            root.after(1500, lambda: root.attributes("-topmost", False))
            btn_ver.state(["!disabled"])
            return
    root.after(2000, lambda: vigilar(f))


ttk.Button(root, text="Crear", style="Go.TButton", command=crear).pack(pady=(18, 6), ipadx=40)
bf = ttk.Frame(root)
bf.pack()
btn_ver = ttk.Button(bf, text="▶ Ver video", command=lambda: abrir(resultado["path"]))
btn_ver.pack(side="left", padx=4)
btn_ver.state(["disabled"])
ttk.Button(bf, text="Abrir carpeta", command=lambda: abrir(folder.get())).pack(side="left", padx=4)
ttk.Label(root, textvariable=status, style="S.TLabel", wraplength=590).pack(anchor="w", padx=22, pady=(10, 0))
root.bind("<Control-Return>", lambda _e: crear())
root.mainloop()
