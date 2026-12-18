import json
logo={"kind":"image","path":"logo_kuramente.png","x":0.5,"y":430,"w":860,"t0":0.2}
lab=lambda t,y,f=100,t0=0.3:{"kind":"label","x":0.5,"y":y,"text":t,"font":f,"t0":t0}
S=[
 {"bg":{"proc":"stars"},"stick":{"actors":[],"props":[lab("¿ERES COLEGIADO?",420,110),lab("NO BASTA CON DECIRLO",600,70,0.8)]},"say":"¿Cómo sabe un paciente que tú eres un psicólogo colegiado? No basta con decirlo.","muestra":["personaje"]},
 {"anim":"cross-section","spec":{"title":"Por dentro de la insignia","subtitle":"cómo se verifica","layers":[{"name":"Tu perfil","note":"servicios y datos","color":"#8EC5FF","share":1},{"name":"Validación de un admin","note":"tu colegiatura","color":"#FFD166","share":1},{"name":"Insignia Verificado","note":"si todo está bien","color":"#7BE0A0","share":1}]},"say":"Por dentro, funciona así: primero, tu perfil. Luego, un administrador valida tu colegiatura. Y si todo está bien, recibes la insignia Verificado.","muestra":["personaje"]},
 {"bg":{"proc":"sunrise"},"stick":{"actors":[],"props":[{"kind":"badge","x":0.5,"y":560,"text":"✔","sub":"VERIFICADO","font":200,"t0":0.2},lab("COLEGIADO",900,90,0.7)]},"say":"Es una señal de confianza para quien busca apoyo y llega con muchas pestañas abiertas.","muestra":["personaje"]},
 {"estilo":"phone","image":"web/s_como.png","scroll_from":0,"scroll_to":0.5,"extras":["✅","🎓"],"say":"La insignia es parte de Kuramente. Si eres psicólogo, tus catorce días de prueba empiezan cuando se aprueba tu colegiatura.","muestra":["agenda","reserva"]},
 {"bg":{"proc":"city"},"stick":{"actors":[],"props":[logo,lab("SÍGUENOS",700,110,0.6),lab("@kuramente.pe",840,90,0.9)]},"say":"Sígueme para más. ¿Eres psicólogo colegiado? Cuéntamelo en los comentarios.","muestra":["personaje"]},
]
spec={"briefing":{"idea": "Insignia Verificado para colegiados", "estilo": "cross_section", "momento": "Revelar capas", "voz": "Tercera", "duracion": "35 s"},"name":"V5_insignia_verificado.mp4","formato":"educativo","trend":"","tema":"insignia verificado psicologos colegiados colegiatura revision admin confianza","estilo":"cross_section",
 "cover_title":"¿Eres colegiado? No basta con decirlo","subtitles":True,"voice":True,"voice_sample":"voice/muestra_3.wav","music":"crossing the chasm","music_volume":0.12,"voice_exaggeration":0.4,"voice_pause":0.35,
 "miniatura":{"lineas":[["¿ERES","w"],["COLEGIADO?","y"]],"fondo":"azul","cara":"happy","tarjeta":{"tipo":"stat","texto":"insignia","valor":"VERIFICADO"},"logo":"logo_kuramente.png"},
 "scenes":S}
json.dump({"folder":".","specs":[spec]},open("v5.json","w"),ensure_ascii=False,indent=1)
print(sum(len(s["say"].split()) for s in S))
