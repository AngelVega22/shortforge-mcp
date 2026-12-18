import json
logo={"kind":"image","path":"logo_kuramente.png","x":0.5,"y":430,"w":860,"t0":0.2}
lab=lambda t,y,f=100,t0=0.3:{"kind":"label","x":0.5,"y":y,"text":t,"font":f,"t0":t0}
S=[
 {"text":"3 SEÑALES de que tu agenda te cuesta pacientes","hl":["SEÑALES"],"bg":{"stock":"woman laptop office"},"text_pos":"center","say":"Tres señales de que tu agenda te está costando pacientes.","muestra":["agenda"]},
 {"text":"1. Contestas los MISMOS horarios una y otra vez","hl":["MISMOS"],"bg":{"stock":"man typing smartphone"},"text_pos":"center","say":"Uno: contestas los mismos horarios una y otra vez.","muestra":["agenda","chat"]},
 {"text":"2. No sabes CUÁNTO entró este mes","hl":["CUÁNTO"],"bg":{"stock":"calculator notebook desk"},"text_pos":"center","say":"Dos: no sabes cuánto entró este mes, sin abrir una hoja de cálculo.","muestra":["cobros","papeles"]},
 {"text":"3. Se te PASÓ contestar a un paciente nuevo","hl":["PASÓ"],"bg":{"stock":"woman looking at smartphone"},"text_pos":"center","say":"Tres: un paciente nuevo te escribió, y se te pasó contestar.","muestra":["chat","noche"]},
 {"text":"TODO en un solo lugar","hl":["TODO"],"bg":{"stock":"doctor writing notes desk"},"text_pos":"center","say":"Kuramente junta tu página pública, tu calendario y tus finanzas, para que nada se te pase. Prueba catorce días gratis, sin tarjeta.","muestra":["agenda","cobros","reserva"]},
 {"bg":{"proc":"sunrise"},"stick":{"actors":[],"props":[logo,lab("SÍGUENOS",700,110,0.6),lab("@kuramente.pe",840,90,0.9)]},"say":"Guarda este video y sígueme. ¿Cuántas señales cumples tú? Cuéntamelo en los comentarios.","muestra":["personaje"]},
]
spec={"briefing":{"idea": "3 señales de que tu agenda te cuesta pacientes", "estilo": "stock_cinetico", "momento": "Palabra clave en amarillo sobre el video", "voz": "Tercera", "duracion": "35 s"},"name":"V3_tres_senales_agenda.mp4","formato":"educativo","trend":"","tema":"tres senales agenda cuesta pacientes horarios finanzas paciente nuevo sin contestar","estilo":"stock_cinetico",
 "cover_title":"3 señales de que tu agenda te cuesta pacientes","subtitles":False,"voice":True,"voice_sample":"voice/muestra_3.wav","music":"dreams become real","music_volume":0.12,"voice_exaggeration":0.4,"voice_pause":0.35,
 "miniatura":{"lineas":[["3 SEÑALES","y"],["TU AGENDA TE","w"],["CUESTA PACIENTES","w"]],"fondo":"naranja","cara":"think","tarjeta":{"tipo":"stat","texto":"señales","valor":"3"},"logo":"logo_kuramente.png"},
 "scenes":S}
json.dump({"folder":".","specs":[spec]},open("v3.json","w"),ensure_ascii=False,indent=1)
print(sum(len(s["say"].split()) for s in S))
