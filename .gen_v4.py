import json
logo={"kind":"image","path":"logo_kuramente.png","x":0.5,"y":430,"w":860,"t0":0.2}
lab=lambda t,y,f=100,t0=0.3:{"kind":"label","x":0.5,"y":y,"text":t,"font":f,"t0":t0}
st=lambda items:{"kind":"steps","x":0.5,"y":480,"items":items,"hl":None,"t0":0.2}
S=[
 {"estilo":"art","art":"recepcion","extras":["🗂️","❓"],"say":"Tu centro tiene varios profesionales, y cada uno agenda por su cuenta. ¿Quién tiene el horario libre? Nadie sabe.","muestra":["recepcion","personaje","agenda"]},
 {"anim":"papercut","spec":{"title":"Un equipo, un solo lugar","captions":["Un equipo","Cada profesional con su horario","Todo en un solo lugar"],"cta":""},"say":"Imagina a todo tu equipo en un solo lugar: cada profesional con su horario y su propio precio, y tú, como coordinador, viendo todo.","muestra":["agenda","personaje"]},
 {"bg":{"proc":"city"},"stick":{"actors":[],"props":[st(["Profesionales adicionales,\nroles y permisos","El paciente elige con\nquién reservar","Finanzas e ingresos\npor profesional"])]},"say":"Con el plan Studio sumas profesionales con roles y permisos. El paciente elige con quién reservar. Y las finanzas del centro muestran los ingresos por profesional.","muestra":["reserva","cobros","agenda"]},
 {"estilo":"phone","image":"web/s_reserva.png","scroll_from":0,"scroll_to":0.5,"extras":["👥","✅"],"say":"Es parte de Kuramente. Empieza con catorce días de Starter gratis, sin tarjeta, y pasa a Studio cuando tu equipo lo necesite.","muestra":["reserva","agenda"]},
 {"bg":{"proc":"sunrise"},"stick":{"actors":[],"props":[logo,lab("SÍGUENOS",700,110,0.6),lab("@kuramente.pe",840,90,0.9)]},"say":"Sígueme para más. ¿Cuántos profesionales tiene tu centro? Cuéntamelo en los comentarios.","muestra":["personaje"]},
]
spec={"briefing":{"idea": "Plan Studio para centros con equipo", "estilo": "papercut", "momento": "El productor propone el momento clave (escena de papel que crece)", "voz": "Tercera", "duracion": "50 s"},"name":"V4_plan_studio_equipo.mp4","formato":"educativo","trend":"","tema":"plan studio centros equipo profesionales roles permisos paciente elige con quien reservar ingresos por profesional","estilo":"papercut",
 "cover_title":"Tu centro con equipo necesita esto","subtitles":True,"voice":True,"voice_sample":"voice/muestra_3.wav","music":"bossa antigua","music_volume":0.12,"voice_exaggeration":0.4,"voice_pause":0.35,
 "miniatura":{"lineas":[["TU CENTRO","w"],["CON EQUIPO","y"],["NECESITA ESTO","w"]],"fondo":"verde","cara":"think","tarjeta":{"tipo":"stat","texto":"plan","valor":"STUDIO"},"logo":"logo_kuramente.png"},
 "scenes":S}
json.dump({"folder":".","specs":[spec]},open("v4.json","w"),ensure_ascii=False,indent=1)
print(sum(len(s["say"].split()) for s in S))
