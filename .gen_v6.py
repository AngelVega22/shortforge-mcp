import json
PUE=lambda **k:{"cielo":"noche","suelo":"calle","lluvia":True,"niebla":0.5,**k}
cartel={"tipo":"cartel","x":3.4,"z":-0.2,"texto":"PROHIBIDO\nCONTESTAR\nWHATSAPP","sub":"DESPUÉS DE LAS 9 · ORDEN N.º 1984","gira":-12}
edifs=[{"tipo":"edificio","x":-9,"z":-14,"size":[9,17,6]},{"tipo":"edificio","x":7,"z":-17,"size":[9,21,6],"color":[70,50,80]},{"tipo":"farol","x":-4,"z":-2},{"tipo":"farol","x":9,"z":-3}]
vec=lambda x,z,c,**k:{"x":x,"z":z,"camisa":c,"gorro":[28,28,30],"patron":"cuadros","color2":[max(0,c[0]-60),max(0,c[1]-60),max(0,c[2]-60)],**k}
mateo=lambda x=-0.6,z=1.0,**k:{"x":x,"z":z,"camisa":[70,150,225],"pelo":[60,40,30],"escala":1.0,**k}
S=[
 {"estilo":"mundo3d","say":"En este pueblo está prohibido contestar WhatsApp después de las nueve.","muestra":["noche","chat"],
  "mundo":PUE(camara={"desde":[0.5,2.8,15],"hacia":[1.5,2.6,0],"a_desde":[1.2,2.6,9.5]},personajes=[vec(-2.4,-0.5,[40,40,48]),vec(0.2,0.3,[240,140,50],anim="idle"),vec(-4.6,-1.6,[150,80,200])],objetos=[cartel]+edifs)},
 {"estilo":"mundo3d","say":"El alcalde lo firmó. Hasta puso un cartel.","muestra":["personaje"],
  "mundo":PUE(camara={"desde":[-1.5,2.6,8],"hacia":[1.2,2.8,0],"a_desde":[0.6,2.6,6.4]},personajes=[{"x":1.0,"z":0.6,"gira":-20,"camisa":[110,40,120],"gorro":[20,20,24],"cara":"happy","anim":"point"}],objetos=[cartel]+edifs)},
 {"estilo":"mundo3d","say":"A las once y cuarenta y siete, a Mateo, el psicólogo, le escribe un paciente nuevo: Doctor, ¿tiene hora?","muestra":["chat","noche"],
  "mundo":PUE(camara={"desde":[0.4,2.4,6.2],"hacia":[0,2.3,0],"a_desde":[0.2,2.5,5.0]},personajes=[mateo(0,0,cara="shock",anim="talk")],objetos=edifs),
  "props":[{"kind":"label","x":0.5,"y":260,"text":"11:47 PM","font":120,"t0":0.1},{"kind":"chat","x":0.5,"y":420,"lines":["Doctor, ¿tiene hora?"],"t0":2.2}]},
 {"estilo":"mundo3d","say":"Mateo mira el cartel.","muestra":["personaje"],
  "mundo":PUE(camara={"desde":[-4,2.6,7],"hacia":[0.8,2.6,0]},personajes=[mateo(-1.2,0.4,gira=-40,cara="neutral")],objetos=[cartel]+edifs)},
 {"estilo":"mundo3d","say":"Mira el celular.","muestra":["chat"],
  "mundo":PUE(camara={"desde":[0.3,2.5,6.2],"hacia":[0,2.3,0]},personajes=[mateo(0,0,cara="sad",anim="idle")],objetos=edifs),
  "props":[{"kind":"chat","x":0.5,"y":380,"lines":["Doctor, ¿tiene hora?","¿Hola?"],"t0":0.1}]},
 {"estilo":"mundo3d","say":"Mira el cartel otra vez.","muestra":["personaje"],
  "mundo":PUE(camara={"desde":[2,2.6,8],"hacia":[3.4,3.0,0],"a_desde":[3.0,2.8,5.4]},personajes=[mateo(1.0,2.0,gira=30,cara="sad")],objetos=[cartel]+edifs)},
 {"estilo":"mundo3d","say":"Y no contesta. A la mañana, el paciente ya reservó con otro psicólogo.","muestra":["reserva","personaje"],
  "mundo":{"cielo":"atardecer","suelo":"calle","niebla":0.4,"camara":{"desde":[-2,3.0,11],"hacia":[0,2.4,0],"a_desde":[0,3.0,8.5]},
   "personajes":[{"x":-5,"z":1,"camisa":[60,190,120],"camina_a":[5.5,0.2],"pelo":[40,30,24]},mateo(-0.6,2.6,cara="sad")],
   "objetos":[{"tipo":"casa","x":7.4,"z":-1,"color":[240,210,170]},{"tipo":"cartel","x":4.6,"z":-1.8,"texto":"OTRO\nPSICÓLOGO","gira":-10},{"tipo":"arbol","x":-8,"z":-3},{"tipo":"arbol","x":9.5,"z":-6}]+edifs[:2]},
  "props":[{"kind":"label","x":0.5,"y":300,"text":"RESERVÓ CON OTRO","font":96,"t0":0.8}]},
 {"estilo":"mundo3d","say":"Entonces Mateo puso una página con sus horarios. Ahora el paciente elige solo, y nadie rompe la ley.","muestra":["reserva","agenda"],
  "mundo":{"cielo":"dia","suelo":"pasto","niebla":0.25,"camara":{"desde":[1.5,3.0,12],"hacia":[0.5,3.2,0],"a_desde":[0.6,3.0,8.6]},
   "personajes":[mateo(-2.6,1.2,cara="happy",anim="wave"),{"x":2.2,"z":2.4,"gira":-25,"camisa":[60,190,120],"pelo":[40,30,24],"anim":"point","cara":"happy"}],
   "objetos":[{"tipo":"pantalla","x":0.4,"z":-1.4,"size":[3.4,5.2],"image":"web/s_pagina.png"},{"tipo":"arbol","x":-7,"z":-4},{"tipo":"arbol","x":8,"z":-5},{"tipo":"casa","x":-9,"z":-9},{"tipo":"casa","x":9,"z":-11}]}},
 {"estilo":"mundo3d","say":"Eso es Kuramente. Prueba catorce días gratis.","muestra":["personaje"],
  "mundo":{"cielo":"dia","suelo":"pasto","niebla":0.25,"camara":{"desde":[0,3.4,11],"hacia":[0,3.0,0],"a_desde":[0,3.0,8]},
   "personajes":[mateo(-1.6,0.8,cara="happy",anim="jump"),{"x":1.6,"z":0.8,"camisa":[60,190,120],"pelo":[40,30,24],"cara":"happy","anim":"wave"}],
   "objetos":[{"tipo":"arbol","x":-6,"z":-3},{"tipo":"arbol","x":7,"z":-4},{"tipo":"casa","x":-9,"z":-9},{"tipo":"casa","x":9,"z":-8}]},
  "props":[{"kind":"image","path":"logo_kuramente.png","x":0.5,"y":330,"w":760,"t0":0.2}]},
 {"estilo":"mundo3d","say":"Y cuéntame: ¿a qué hora te escriben a ti?","muestra":["noche","personaje"],
  "mundo":{"cielo":"noche","suelo":"calle","niebla":0.45,"camara":{"desde":[0,3.0,10],"hacia":[0,2.6,0],"a_desde":[0,2.8,7.5]},
   "personajes":[mateo(0,0.6,cara="happy",anim="talk")],"objetos":edifs},
  "props":[{"kind":"label","x":0.5,"y":300,"text":"¿A QUÉ HORA TE ESCRIBEN?","font":84,"t0":0.1},{"kind":"label","x":0.5,"y":430,"text":"@kuramente.pe","font":90,"t0":0.9}]},
]
spec={"briefing":{"idea":"Ley absurda: prohibido contestar a las 11 pm","estilo":"mundo3d","momento":"El equipo propone el momento clave (camara que avanza hacia el cartel absurdo y regla de tres con el cartel/celular)","voz":"Tercera","duracion":"30-40 s","guion_aprobado":True,"guion_version":"A"},
 "name":"V6_ley_de_las_nueve.mp4","formato":"historia","trend":"","tema":"ley absurda prohibido contestar whatsapp despues de las nueve mateo psicologo cartel alcalde paciente reserva con otro pagina horarios","estilo":"mundo3d","marca":"kuramente",
 "cover_title":"Prohibido contestar WhatsApp de noche","subtitles":True,"subs_palabra":True,"voice":True,"voice_sample":"voice/muestra_3.wav","music":"sneaky snitch","music_volume":0.12,"voice_exaggeration":0.4,"voice_pause":0.35,
 "miniatura":{"lineas":[["PROHIBIDO","w"],["CONTESTAR","y"],["DE NOCHE","w"]],"escena3d":{"mundo":PUE(camara={"desde":[0.3,3.0,8.6],"hacia":[0.7,3.6,0]},personajes=[mateo(-0.1,1.6,cara="shock",escala=1.15)],objetos=[cartel]+edifs)},"tarjeta":{"tipo":"chat","lineas":["Doctor, ¿tiene hora?","(visto)"]},"logo":"logo_kuramente.png"},
 "scenes":S}
json.dump({"folder":".","specs":[spec]},open("v6.json","w"),ensure_ascii=False,indent=1)
print(sum(len(s["say"].split()) for s in S),"palabras")
