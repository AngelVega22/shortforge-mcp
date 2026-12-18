import json
fl=lambda items,y=470:{"kind":"flow","x":0.5,"y":y,"items":items,"t0":0.1}
logo={"kind":"image","path":"logo_kuramente.png","x":0.5,"y":430,"w":860,"t0":0.2}
lab=lambda t,y,f=100,t0=0.3:{"kind":"label","x":0.5,"y":y,"text":t,"font":f,"t0":t0}
S=[
 {"estilo":"art","art":"noche","extras":["💬","🌙"],"say":"¿Cuánto te cuesta realmente una cita perdida?","muestra":["chat","noche"]},
 {"anim":"chain-reaction","spec":{"title":"Todo empieza con un mensaje","result":"Cita perdida","cta":"","steps":[{"label":"Mensaje sin responder","kind":"domino"},{"label":"El paciente espera","kind":"ball"},{"label":"Reserva con otro","kind":"lever"}]},"say":"Todo empieza con un mensaje sin responder. El paciente espera un rato, se cansa, y reserva con otro profesional. Una cita perdida.","muestra":["chat","reserva"]},
 {"estilo":"art","art":"reloj","extras":["⏰"],"say":"Y no es solo esa sesión. Es el paciente que habría seguido contigo.","muestra":["reloj","personaje"]},
 {"bg":{"proc":"city"},"stick":{"actors":[],"props":[fl(["El paciente abre tu página","Ve tus horarios","Reserva sin escribirte"],560)]},"say":"Cuando tus horarios están visibles y se reserva sin escribirte, ese mensaje ya no se pierde.","muestra":["reserva","chat"]},
 {"estilo":"phone","image":"web/s_pagina.png","scroll_from":0,"scroll_to":0.4,"extras":["📅","✅"],"say":"Eso es Kuramente: tu página pública con tus horarios y el asistente de reservas. Prueba catorce días gratis, sin tarjeta.","muestra":["reserva","agenda"]},
 {"bg":{"proc":"sunrise"},"stick":{"actors":[],"props":[logo,lab("SÍGUENOS",700,110,0.6),lab("@kuramente.pe",840,90,0.9)]},"say":"Sígueme para más ideas para tu consulta.","muestra":["personaje"]},
]
spec={"briefing":{"idea": "Cuánto te cuesta una cita perdida", "estilo": "chain_reaction", "momento": "El productor propone el momento clave (la ficha de dominó que arrastra todo hasta 'cita perdida')", "voz": "Tercera", "duracion": "35 s"},"name":"V1_cuanto_cuesta_cita_perdida.mp4","formato":"educativo","trend":"","tema":"cuanto te cuesta una cita perdida mensaje sin responder paciente reserva con otro","estilo":"chain_reaction",
 "cover_title":"¿Cuánto te cuesta una cita perdida?","subtitles":True,"voice":True,"voice_sample":"voice/muestra_3.wav","music":"impact moderato","music_volume":0.12,"voice_exaggeration":0.4,"voice_pause":0.35,
 "miniatura":{"lineas":[["¿CUÁNTO TE CUESTA","w"],["UNA CITA","y"],["PERDIDA?","w"]],"fondo":"rojo","cara":"shock","tarjeta":{"tipo":"chat","lineas":["¿Tienes horarios?","(visto)"]},"logo":"logo_kuramente.png"},
 "scenes":S}
json.dump({"folder":".","specs":[spec]},open("v1.json","w"),ensure_ascii=False,indent=1)
print(sum(len(s["say"].split()) for s in S))
