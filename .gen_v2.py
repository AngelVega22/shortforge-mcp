import json
logo={"kind":"image","path":"logo_kuramente.png","x":0.5,"y":430,"w":860,"t0":0.2}
lab=lambda t,y,f=100,t0=0.3:{"kind":"label","x":0.5,"y":y,"text":t,"font":f,"t0":t0}
S=[
 {"anim":"pixel-game","spec":{"title":"SUPER AGENDA","cta":"","levels":[{"name":"NIVEL 1-1","enemy":"LIBRETA MOJADA"},{"name":"NIVEL 1-2","enemy":"EXCEL GIGANTE"},{"name":"NIVEL 1-3","enemy":"WHATSAPP 11PM"}]},"say":"¿Me reconoces? Así era mi agenda hace un año. Nivel uno: la libreta mojada. Nivel dos: el Excel gigante. Nivel tres: el WhatsApp de las once de la noche.","muestra":["chat","noche","papeles","agenda"]},
 {"estilo":"art","art":"espera","extras":["😴"],"say":"Tres jefes. Cero horas de sueño.","muestra":["noche"]},
 {"bg":{"proc":"sunrise"},"stick":{"actors":[],"props":[lab("NIVEL SUPERADO",420,110),lab("¡SUBÍ DE NIVEL!",600,90,0.8)]},"say":"Hasta que subí de nivel.","muestra":["personaje"]},
 {"estilo":"phone","image":"web/s_calendario.png","scroll_from":0.02,"scroll_to":0.45,"extras":["📅","🚀"],"say":"Con Kuramente tengo calendario visual, página pública y reservas en un solo lugar. Prueba catorce días gratis, sin tarjeta.","muestra":["agenda","calendario","reserva"]},
 {"bg":{"proc":"city"},"stick":{"actors":[],"props":[logo,lab("SÍGUENOS",700,110,0.6),lab("@kuramente.pe",840,90,0.9)]},"say":"Sígueme si tú también subiste de nivel.","muestra":["personaje"]},
]
spec={"briefing":{"idea": "Glow up: antes/después de la agenda", "estilo": "pixel_game", "momento": "El productor propone el momento clave (jefes de nivel y 'NIVEL SUPERADO')", "voz": "Tercera", "duracion": "30 s"},"name":"V2_glow_up_super_agenda.mp4","formato":"meme","trend":"Tell me baby do you recognize me glow up","tema":"glow up agenda libreta mojada excel gigante whatsapp once de la noche subir de nivel calendario","estilo":"pixel_game",
 "cover_title":"¿Me reconoces? Así era mi agenda","subtitles":True,"voice":True,"voice_sample":"voice/muestra_3.wav","music":"heroic age","music_volume":0.12,"voice_exaggeration":0.4,"voice_pause":0.35,
 "miniatura":{"lineas":[["¿ME","w"],["RECONOCES?","y"]],"fondo":"morado","cara":"happy","tarjeta":{"tipo":"stat","texto":"agenda","valor":"NIVEL UP","sube":True},"logo":"logo_kuramente.png"},
 "scenes":S}
json.dump({"folder":".","specs":[spec]},open("v2.json","w"),ensure_ascii=False,indent=1)
print(sum(len(s["say"].split()) for s in S))
