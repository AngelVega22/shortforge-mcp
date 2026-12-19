import json
HAB=lambda **k:{"cielo":"noche","suelo":"piso","niebla":0.35,**k}
cama=[{"tipo":"caja","x":-2.4,"z":-1.2,"size":[3.2,0.7,2.2],"color":[90,120,200]},{"tipo":"caja","x":-3.6,"z":-1.2,"size":[0.5,1.4,2.2],"color":[110,80,60]},{"tipo":"caja","x":1.8,"z":-1.8,"size":[1.0,1.0,1.0],"color":[120,90,60]},{"tipo":"farol","x":2.6,"z":-1.8}]
mateo=lambda x=0.0,z=1.0,**k:{"x":x,"z":z,"camisa":[70,150,225],"pelo":[60,40,30],"escala":1.0,**k}
S=[
 {"estilo":"mundo3d","say":"Tienes que dejar de contestar a las tres de la mañana.","muestra":["noche","personaje"],
  "mundo":HAB(camara={"desde":[0.5,2.6,9.5],"hacia":[-0.5,1.8,0],"a_desde":[0.2,2.4,6.8]},personajes=[mateo(-1.4,-0.2,cara="sad",anim="idle")],objetos=cama),
  "props":[{"kind":"label","x":0.5,"y":300,"text":"3:00 AM","font":130,"t0":0.1}]},
 {"estilo":"mundo3d","say":"Mateo lo aprendió gritando.","muestra":["personaje"],
  "mundo":HAB(camara={"desde":[0.4,2.6,7.0],"hacia":[0,2.2,0],"a_desde":[0.2,2.5,5.6]},personajes=[mateo(0,0.6,cara="shock",anim="jump")],objetos=cama)},
 {"estilo":"mundo3d","say":"Su celular decía Escribiendo, y él ya pensaba en una urgencia.","muestra":["chat","personaje"],
  "mundo":HAB(camara={"desde":[0.3,2.6,6.6],"hacia":[0,2.2,0],"a_desde":[0.1,2.5,5.8]},personajes=[mateo(0,0.6,cara="shock",anim="shock")],objetos=cama),
  "props":[{"kind":"chat","x":0.5,"y":330,"lines":["Paciente nuevo","Escribiendo..."],"t0":0.1}]},
 {"estilo":"mundo3d","say":"Era un paciente pidiendo hora.","muestra":["chat"],
  "mundo":HAB(camara={"desde":[0.3,2.5,6.4],"hacia":[0,2.2,0]},personajes=[mateo(0,0.6,cara="sad",anim="idle")],objetos=cama),
  "props":[{"kind":"chat","x":0.5,"y":330,"lines":["Doctor, ¿tiene hora el jueves?"],"t0":0.1}]},
 {"estilo":"mundo3d","say":"Ahora Mateo tiene una página con horarios y la gente reserva sola.","muestra":["reserva","agenda"],
  "mundo":{"cielo":"dia","suelo":"pasto","niebla":0.25,"camara":{"desde":[1.5,3.0,12],"hacia":[0.5,3.2,0],"a_desde":[0.6,3.0,8.6]},
   "personajes":[mateo(-2.6,1.2,cara="happy",anim="wave"),{"x":2.2,"z":2.4,"gira":-25,"camisa":[60,190,120],"pelo":[40,30,24],"anim":"point","cara":"happy"}],
   "objetos":[{"tipo":"pantalla","x":0.4,"z":-1.4,"size":[3.4,5.2],"image":"web/s_pagina.png"},{"tipo":"arbol","x":-7,"z":-3},{"tipo":"arbol","x":8,"z":-4},{"tipo":"casa","x":6,"z":-6}]}},
 {"estilo":"mundo3d","say":"Cuéntame: ¿a qué hora te escriben a ti?","muestra":["noche","personaje"],
  "mundo":{"cielo":"noche","suelo":"piso","niebla":0.4,"camara":{"desde":[0,3.0,10],"hacia":[0,2.6,0],"a_desde":[0,2.8,7.5]},"personajes":[mateo(0,0.6,cara="happy",anim="talk")],"objetos":cama},
  "props":[{"kind":"label","x":0.5,"y":300,"text":"¿A QUÉ HORA TE ESCRIBEN?","font":84,"t0":0.1},{"kind":"label","x":0.5,"y":430,"text":"@kuramente.pe","font":90,"t0":0.9}]},
]
spec={"briefing":{"idea":"El paciente fantasma: Escribiendo a las 3 am","estilo":"mundo3d","momento":"Grito AAAH cuando Mateo ve el Escribiendo (susto + salto) y remate con la pagina de horarios","voz":"Tercera","duracion":"25 s","guion_aprobado":True,"guion_version":"C","nota":"El usuario pidio repetir estilo Roblox; cambia escenario (habitacion) y personajes."},
 "name":"V7_tienes_que_dejar_3am.mp4","formato":"historia","trend":"","tema":"paciente fantasma escribiendo madrugada susto grito habitacion dormir","estilo":"mundo3d","marca":"kuramente",
 "cover_title":"Deja de contestar a las 3 am","subtitles":True,"subs_palabra":True,"voice":True,"voice_sample":"voice/muestra_3.wav","music":"sneaky snitch","music_volume":0.12,"voice_exaggeration":0.4,"voice_pause":0.3,
 "sfx_volume":0.3,"sfx_eventos":[[3.8,"grito"]],
 "miniatura":{"lineas":[["DEJA DE","w"],["CONTESTAR","y"],["A LAS 3 AM","w"]],"escena3d":{"mundo":HAB(camara={"desde":[0.3,3.0,8.6],"hacia":[0.5,3.4,0]},personajes=[mateo(-0.2,1.6,cara="shock",escala=1.15)],objetos=cama)},"tarjeta":{"tipo":"chat","lineas":["Escribiendo...","(visto)"]},"logo":"logo_kuramente.png"},
 "scenes":S}
json.dump({"folder":".","specs":[spec]},open("out_kura/v7.json","w"),ensure_ascii=False,indent=1)
print(sum(len(s["say"].split()) for s in S),"palabras")
