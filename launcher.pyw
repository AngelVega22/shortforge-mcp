"""Shortforge: ventana para crear shorts, animaciones y mezclas. Elige tipo, escribe la idea y pulsa Crear."""
import json
import os
import subprocess
import sys
import time
import tkinter as tk
from tkinter import filedialog, ttk

BG, FG, ACC, CARD, MUTED, LINE = "#12141f", "#e8eaf6", "#ff3d81", "#1d2033", "#9aa3c7", "#2f3556"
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
root.geometry("720x820")
root.minsize(720, 780)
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


HERE = os.path.dirname(os.path.abspath(__file__))
PY_SERVER = sys.executable if os.path.basename(sys.executable).lower().startswith("python") else "python"
for _v in (".venv311", ".venv"):  # el python del entorno del proyecto, si existe
    _p = os.path.join(HERE, _v, "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")
    if os.path.exists(_p):
        PY_SERVER = _p
        break
MCP_JSON = json.dumps({"mcpServers": {"shortforge": {"command": PY_SERVER, "args": [os.path.join(HERE, "server.py")]}}}, indent=2)

folder = tk.StringVar(value=sys.argv[1] if len(sys.argv) > 1 else cfg.get("folder", ""))
tipo = tk.StringVar(value=next((k for k, v in TIPOS.items() if v[0] == cfg.get("tipo")), list(TIPOS)[0]))
estilo = tk.StringVar(value=next((k for k, v in ESTILOS.items() if v == cfg.get("estilo")), list(ESTILOS)[0]))
voz = tk.BooleanVar(value=cfg.get("voz", True))
publicar = tk.BooleanVar(value=cfg.get("publicar", True))
motor = tk.StringVar(value=cfg.get("motor", "Claude Code (se abre solo)"))
dur = tk.StringVar(value=str(cfg.get("dur", 30)))
cta = tk.StringVar(value=cfg.get("cta", ""))
status = tk.StringVar(value="Elige el tipo, escribe tu idea y pulsa Crear.")
resultado = {"path": None, "t0": 0.0, "thumb": None}

st.configure("TNotebook", background=BG, borderwidth=0)
st.configure("TNotebook.Tab", background=CARD, foreground=MUTED, padding=(18, 8), borderwidth=0, font=("Segoe UI", 10, "bold"))
st.map("TNotebook.Tab", background=[("selected", ACC)], foreground=[("selected", "#ffffff")])
st.configure("Card.TFrame", background=CARD)
st.configure("Card.TLabel", background=CARD, foreground=FG)
st.configure("CardS.TLabel", background=CARD, foreground=MUTED)
st.configure("Step.TLabel", background=ACC, foreground="#ffffff", font=("Segoe UI", 10, "bold"), padding=(8, 2))

top = ttk.Frame(root)
top.pack(fill="x", padx=22, pady=(16, 6))
ttk.Label(top, text="Shortforge", style="H.TLabel").pack(side="left")
ttk.Label(top, text="  Reels, TikTok y Shorts con tu voz", style="S.TLabel").pack(side="left", pady=(8, 0))
nb = ttk.Notebook(root)
nb.pack(fill="both", expand=True, padx=14, pady=(4, 0))
t1, t2, t3 = (ttk.Frame(nb) for _ in range(3))
nb.add(t1, text="  1  Crear  ")
nb.add(t2, text="  2  Conectar IA  ")
nb.add(t3, text="  3  Ayuda  ")


def etiqueta(parent, n, txt):
    r = ttk.Frame(parent)
    r.pack(anchor="w", padx=8, pady=(12, 3))
    ttk.Label(r, text=str(n), style="Step.TLabel").pack(side="left")
    ttk.Label(r, text="  " + txt).pack(side="left")


# ---------------------------------------------------------------- pestana CREAR
etiqueta(t1, 1, "¿Qué quieres crear?")
ttk.Combobox(t1, textvariable=tipo, values=list(TIPOS), state="readonly", width=64).pack(anchor="w", padx=8)
etiqueta(t1, 2, "Carpeta (tus videos o donde guardar el resultado)")
fr = ttk.Frame(t1)
fr.pack(fill="x", padx=8)
ttk.Entry(fr, textvariable=folder).pack(side="left", fill="x", expand=True)
ttk.Button(fr, text="Elegir…", command=lambda: folder.set(filedialog.askdirectory() or folder.get())).pack(side="left", padx=(8, 0))
etiqueta(t1, 3, "Tu idea (qué quieres contar o mostrar)")
idea = tk.Text(t1, height=4, bg=CARD, fg=FG, insertbackground=FG, relief="flat", font=("Segoe UI", 11), wrap="word", padx=10, pady=8,
               highlightthickness=1, highlightbackground=LINE, highlightcolor=ACC)
idea.pack(fill="x", padx=8)
idea.insert("1.0", cfg.get("idea", ""))
idea.focus_set()
etiqueta(t1, 4, "Ajustes")
row = ttk.Frame(t1)
row.pack(fill="x", padx=8)
ttk.Label(row, text="Estilo", style="S.TLabel").grid(row=0, column=0, sticky="w")
ttk.Label(row, text="Duración (s)", style="S.TLabel").grid(row=0, column=1, sticky="w", padx=(16, 0))
ttk.Label(row, text="Frase final (opcional)", style="S.TLabel").grid(row=0, column=2, sticky="w", padx=(16, 0))
ttk.Combobox(row, textvariable=estilo, values=list(ESTILOS), state="readonly", width=20).grid(row=1, column=0, sticky="w")
ttk.Combobox(row, textvariable=dur, values=["15", "20", "30", "45", "60"], width=6).grid(row=1, column=1, sticky="w", padx=(16, 0))
ttk.Entry(row, textvariable=cta, width=26).grid(row=1, column=2, sticky="w", padx=(16, 0))
ck = ttk.Frame(t1)
ck.pack(fill="x", padx=8, pady=(8, 0))
ttk.Checkbutton(ck, text="Con mi voz clonada", variable=voz).pack(side="left")
ttk.Checkbutton(ck, text="Portada + descripción + hashtags", variable=publicar).pack(side="left", padx=(18, 0))
etiqueta(t1, 5, "¿Con qué IA?")
ttk.Combobox(t1, textvariable=motor, values=["Claude Code (se abre solo)", "Otra IA (copiar instrucciones)"], state="readonly", width=34).pack(anchor="w", padx=8)


def armar_prompt():
    f = folder.get().strip().strip('"')
    k, instruccion = TIPOS[tipo.get()]
    tema = idea.get("1.0", "end").strip().replace('"', "'") or "elige tú un tema según el contenido"
    guardar(folder=f, tipo=k, estilo=ESTILOS[estilo.get()], voz=voz.get(), dur=dur.get(), cta=cta.get(), idea=tema,
            publicar=publicar.get(), motor=motor.get())
    extra = (f" Estilo: {ESTILOS[estilo.get()]}. Duración objetivo: {dur.get()} s."
             f" {'Narra con mi voz clonada (escribe el guion).' if voz.get() else 'Sin voz: solo texto y música (narrate=false).'}"
             f"{' Frase final: ' + cta.get().replace(chr(34), chr(39)) + '.' if cta.get().strip() else ''}")
    flujo = ("Antes de generar, pasa el guion y el guion visual por el subagente short-director (lo que se dice debe verse en pantalla)."
             + (" Al terminar, usa short-publicador: portada, descripción y hashtags." if publicar.get() else ""))
    return (f"{instruccion} Idea: {tema}.{extra} {flujo} Haz TODO el flujo sin preguntarme nada: guion, voz, creación, "
            "revisión de calidad con los fotogramas y entrega. Responde al final con la ruta del archivo.").replace('"', "'")


def crear():
    f = folder.get().strip().strip('"')
    if not os.path.isdir(f):
        status.set("Elige una carpeta válida.")
        return
    prompt = armar_prompt()
    resultado.update(path=None, t0=time.time())
    if motor.get().startswith("Otra"):
        root.clipboard_clear()
        root.clipboard_append(prompt)
        status.set("Instrucciones copiadas. Pégalas en tu IA (con shortforge conectado, pestaña 2) y esta ventana avisa al terminar.")
        btn_ver.state(["disabled"])
        vigilar(f)
        return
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


def miniatura(p):
    """Un fotograma del resultado dentro de la ventana (si ffmpeg esta disponible)."""
    try:
        png = os.path.join(os.path.dirname(p), "_miniatura.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.5", "-i", p, "-frames:v", "1", "-vf", "scale=-1:150", png],
                       check=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        resultado["thumb"] = tk.PhotoImage(file=png)
        thumb.configure(image=resultado["thumb"])
    except Exception:
        pass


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
            extra = ""
            pub = p[:-4] + "_publicar.md"
            if os.path.exists(pub):
                extra = "  Descripción y portada: " + os.path.basename(pub)
            status.set("¡Listo! " + os.path.basename(p) + extra)
            miniatura(p)
            root.bell()
            root.lift()
            root.attributes("-topmost", True)
            root.after(1500, lambda: root.attributes("-topmost", False))
            btn_ver.state(["!disabled"])
            btn_pub.state(["!disabled"] if os.path.exists(pub) else ["disabled"])
            return
    root.after(2000, lambda: vigilar(f))


ttk.Button(t1, text="✨  Crear", style="Go.TButton", command=crear).pack(pady=(18, 6), ipadx=50)
res = ttk.Frame(t1)
res.pack(pady=(4, 0))
thumb = ttk.Label(res)
thumb.pack(side="left", padx=(0, 12))
bf = ttk.Frame(res)
bf.pack(side="left")
btn_ver = ttk.Button(bf, text="▶  Ver video", command=lambda: abrir(resultado["path"]))
btn_ver.pack(fill="x", pady=2)
btn_ver.state(["disabled"])
btn_pub = ttk.Button(bf, text="📋  Descripción y hashtags", command=lambda: abrir(resultado["path"][:-4] + "_publicar.md"))
btn_pub.pack(fill="x", pady=2)
btn_pub.state(["disabled"])
ttk.Button(bf, text="📂  Abrir carpeta", command=lambda: abrir(folder.get())).pack(fill="x", pady=2)
ttk.Label(t1, textvariable=status, style="S.TLabel", wraplength=640).pack(anchor="w", padx=12, pady=(8, 0))

# ---------------------------------------------------------------- pestana CONECTAR IA
ttk.Label(t2, text="Shortforge es un servidor MCP: cualquier IA que hable MCP puede usarlo.", style="S.TLabel", wraplength=650).pack(anchor="w", padx=12, pady=(14, 6))
etiqueta(t2, "A", "Claude Code (recomendado)")


def conectar_claude():
    try:
        r = subprocess.run(["claude", "mcp", "add", "shortforge", "--scope", "user", "--", PY_SERVER, os.path.join(HERE, "server.py")],
                           capture_output=True, text=True, timeout=60, shell=(os.name == "nt"))
        con.set("Conectado." if r.returncode == 0 else "No se pudo: " + (r.stderr or r.stdout).strip()[:200])
    except Exception as e:
        con.set(f"No se encontró 'claude' (instálalo primero): {e}")


con = tk.StringVar(value="Un clic, una sola vez.")
ttk.Button(t2, text="Conectar a Claude Code", command=conectar_claude).pack(anchor="w", padx=12)
ttk.Label(t2, textvariable=con, style="S.TLabel", wraplength=650).pack(anchor="w", padx=12, pady=(4, 0))
etiqueta(t2, "B", "Otra IA o editor (Claude Desktop, Cursor, Cline, Gemini CLI…)")
ttk.Label(t2, text="Pega esto en el archivo de configuración MCP de tu herramienta:", style="S.TLabel").pack(anchor="w", padx=12)
cfgbox = tk.Text(t2, height=9, bg=CARD, fg="#a8e6cf", relief="flat", font=("Consolas", 10), padx=10, pady=8, wrap="none")
cfgbox.pack(fill="x", padx=12, pady=(4, 4))
cfgbox.insert("1.0", MCP_JSON)
cfgbox.configure(state="disabled")


def copiar_cfg():
    root.clipboard_clear()
    root.clipboard_append(MCP_JSON)
    con.set("Configuración copiada.")


ttk.Button(t2, text="Copiar configuración", command=copiar_cfg).pack(anchor="w", padx=12)
etiqueta(t2, "C", "Sin MCP")
ttk.Label(t2, text="Usa «Otra IA (copiar instrucciones)» en la pestaña Crear, o la línea de comandos: python cli.py compose spec.json", style="S.TLabel", wraplength=650).pack(anchor="w", padx=12)
etiqueta(t2, "D", "Comprobar que todo está listo")
chk = tk.StringVar(value="")


def comprobar():
    try:
        r = subprocess.run([PY_SERVER, os.path.join(HERE, "cli.py"), "check"], capture_output=True, text=True, timeout=120)
        chk.set((r.stdout or r.stderr).strip()[-600:])
    except Exception as e:
        chk.set(str(e))


ttk.Button(t2, text="Comprobar instalación", command=comprobar).pack(anchor="w", padx=12)
ttk.Label(t2, textvariable=chk, style="S.TLabel", wraplength=650, justify="left").pack(anchor="w", padx=12, pady=(4, 0))

# ---------------------------------------------------------------- pestana AYUDA
AYUDA = ("Cómo funciona\n"
         "1. Eliges qué crear, la carpeta y escribes tu idea.\n"
         "2. Se abre Claude Code (o copias las instrucciones a otra IA) y trabaja solo: guion, voz, escenas, revisión.\n"
         "3. El director creativo revisa que lo que se dice se vea en pantalla.\n"
         "4. Recibes el video, la portada y la descripción con hashtags.\n\n"
         "Tu voz\nPon una muestra de 6-30 s en la carpeta voice/ (nunca se sube a internet). Usa solo tu propia voz o una con permiso.\n\n"
         "Subir a Instagram\nEn Meta Business Suite elige «Reel», no «Publicación». Sube la portada desde «Editar portada».\n\n"
         "Atajos\nCtrl+Enter crea el video.")
tk.Label(t3, text=AYUDA, bg=BG, fg=FG, justify="left", anchor="nw", wraplength=650, font=("Segoe UI", 10)).pack(fill="both", padx=14, pady=14)

root.bind("<Control-Return>", lambda _e: crear())
if os.environ.get("SHORTFORGE_SHOT"):  # para documentacion: abre la pestana pedida
    nb.select(int(os.environ["SHORTFORGE_SHOT"]))
root.mainloop()
