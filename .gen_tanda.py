import json, sys
sys.path.insert(0, "/tmp/claude-0/s/128813940155/scratchpad")
from guiones10 import G
lab=lambda t,y,f=100,t0=0.3:{"kind":"label","x":0.5,"y":y,"text":t,"font":f,"t0":t0}
logo={"kind":"image","path":"logo_kuramente.png","x":0.5,"y":430,"w":860,"t0":0.2}
chat=lambda lines,y=420,t0=0.2:{"kind":"chat","x":0.5,"y":y,"lines":lines,"t0":t0}
st=lambda items,hl=None:{"kind":"steps","x":0.5,"y":480,"items":items,"hl":hl,"t0":0.2}
fl=lambda items,y=560:{"kind":"flow","x":0.5,"y":y,"items":items,"t0":0.2}
def cierre(say, muestra=None, bg="sunrise", extra=None):
    return {"bg":{"proc":bg},"stick":{"actors":[],"props":[logo,lab("SÍGUEME",700,110,0.6),lab("@kuramente.pe",840,90,0.9)]+(extra or [])},"say":say,"muestra":["personaje"]+(muestra or [])}
phone=lambda img,say,muestra,extras=None,a=0.0,b=0.5,sfx=None:{"estilo":"phone","image":"web/"+img,"scroll_from":a,"scroll_to":b,"extras":extras or ["📅","✅"],"say":say,"muestra":muestra,**({"sfx":sfx} if sfx else {})}
def stk(actors,props,say,muestra,bg="city",sfx=None):
    return {"bg":{"proc":bg},"stick":{"actors":actors,"props":props},"say":say,"muestra":muestra,**({"sfx":sfx} if sfx else {})}
A=lambda x,act="idle",face="happy",**k:{"x":x,"act":act,"face":face,**k}
PUE=lambda **k:{"cielo":"dia","suelo":"pasto","niebla":0.25,**k}
edif=[{"tipo":"arbol","x":-7,"z":-3},{"tipo":"arbol","x":8,"z":-4},{"tipo":"casa","x":6,"z":-6},{"tipo":"casa","x":-8,"z":-7}]
ps=lambda x,z,c,**k:{"x":x,"z":z,"camisa":c,"pelo":[40,30,24],"escala":1.0,**k}
def m3(say,mundo,muestra,props=None,sfx=None):
    return {"estilo":"mundo3d","say":say,"muestra":muestra,"mundo":mundo,**({"props":props} if props else {}),**({"sfx":sfx} if sfx else {})}
HUS=[[0.05,"hus"]]; JAD=[[0.0,"jadeo"]]; BOOM=[[0.0,"boom"]]
specs=[]
def spec(n,name,idea,estilo,momento,tema,cover,scenes,miniatura,music="sneaky snitch",formato="meme"):
    sc=" ".join(s["say"] for s in scenes)
    specs.append({"briefing":{"idea":idea,"estilo":estilo,"momento":momento,"voz":"Tercera","duracion":"20-25 s","guion_aprobado":True,"guion_version":"tanda"},
     "name":name,"formato":formato,"trend":"","tema":tema,"estilo":estilo,"marca":"kuramente","cover_title":cover,"subtitles":True,"voice":True,
     "voice_sample":"voice/muestra_3.wav","music":music,"music_volume":0.12,"voice_exaggeration":0.4,"voice_pause":0.3,"sfx_volume":0.22,
     "miniatura":{**miniatura,"logo":"logo_kuramente.png"},"scenes":scenes,"_guion":G[n]})
    assert sc.replace("  "," ").strip()==G[n].strip(), (n, sc)

# --- 2 (phone): paciente a las 11 pm
spec(2,"V8_paciente_11pm.mp4","Imagínate: te escribe un paciente a las 11 pm","phone_mockup","Susto al ver el mensaje y chat guiado que reserva solo",
 "paciente nuevo once de la noche celular vibra chat guia reservar hora dormir","Un paciente te escribe a las 11 pm",[
 {"estilo":"art","art":"noche","extras":["📱"],"say":"Imagínate esto: son las once de la noche y un paciente nuevo te escribe.","muestra":["noche","chat"],"sfx":JAD},
 stk([A(0.5,"phone","shock")],[chat(["Hola doctor,","¿tiene hora?"])],"Tu celular vibra, tú dudas, y él ya se durmió.",["chat","personaje"]),
 phone("s_asistente.png","Ahora tu página tiene un chat que lo guía paso a paso para reservar su hora.",["chat","reserva","agenda"],["💬","✅"],0.0,0.4),
 {"estilo":"art","art":"noche","extras":["😴"],"say":"Tú sigues durmiendo. Eso hace Kuramente.","muestra":["noche"]},
 cierre("Cuéntame: ¿a qué hora te escriben?",["chat","noche"],extra=[lab("¿A QUÉ HORA TE ESCRIBEN?",1000,70,0.2)])],
 {"lineas":[["TE ESCRIBEN","w"],["A LAS 11 PM","y"]],"fondo":"navy","cara":"shock","tarjeta":{"tipo":"chat","lineas":["Hola doctor,","¿tiene hora?"]}},formato="humor")

# --- 3 (pixel game): 17 pestañas
spec(3,"V9_17_pestanas_excel.mp4","Nadie. Absolutamente nadie... 17 pestañas de Excel","pixel_game","Jefes de nivel: pestañas de Excel y vista previa para importar",
 "nadie absolutamente nadie diecisiete pestañas excel importar vista previa deshacer siete dias","Nadie... excepto tú con 17 pestañas de Excel",[
 {"anim":"pixel-game","spec":{"title":"17 PESTAÑAS","cta":"","levels":[{"name":"NIVEL 1","enemy":"EXCEL POR MES"},{"name":"NIVEL 2","enemy":"EXCEL POR PACIENTE"},{"name":"NIVEL 3","enemy":"NADA SE ENCUENTRA"}]},
  "say":"Nadie. Absolutamente nadie. Excepto tú, con diecisiete pestañas de Excel abiertas. Una por mes, otra por paciente, y ninguna encuentra nada.","muestra":["papeles","agenda","personaje"],"sfx":BOOM},
 phone("importar.png","Con Kuramente importas ese Excel, ves una vista previa y, si algo sale mal, lo deshaces hasta siete días después.",["importar","vista_previa","deshacer","agenda"],["📊","↩️"],0.0,0.5),
 cierre("Prueba catorce días gratis, sin tarjeta.")],
 {"lineas":[["NADIE...","w"],["EXCEPTO TÚ","y"],["17 PESTAÑAS","w"]],"fondo":"morado","cara":"think","tarjeta":{"tipo":"stat","texto":"Excel","valor":"17 TABS"}})

# --- 1 (mundo3d): hus hus
spec(1,"V10_hus_psicologa_pueblo.mp4","Hus hus: la psicóloga del pueblo","mundo3d","Cortes rápidos con 'hus': dos pacientes llegan a la misma hora y la página ordena todo",
 "hus hus psicologa pueblo cuaderno dos pacientes misma hora pagina horarios libres","Hus hus: la psicóloga del pueblo",[
 m3("Hus, hus. En este pueblo vive una psicóloga que anota las citas en un cuaderno.",PUE(camara={"desde":[0.5,3.2,12],"hacia":[0.5,2.6,0],"a_desde":[0.3,3.0,8.8]},personajes=[ps(0,0.6,[150,80,200],cara="happy",anim="idle")],objetos=[{"tipo":"caja","x":1.6,"z":0.2,"size":[1.0,0.8,0.7],"color":[240,220,120]}]+edif),["personaje"],sfx=HUS),
 m3("Hus. Dos pacientes llegan a la misma hora.",PUE(camara={"desde":[0,3.0,11],"hacia":[0,2.6,0],"a_desde":[0,3.0,8.2]},personajes=[ps(0.6,0.6,[150,80,200],cara="shock",anim="shock"),ps(-6,1.0,[60,190,120],camina_a=[-1.6,0.6]),ps(6,1.0,[240,140,50],camina_a=[2.4,0.6])],objetos=edif),["personaje"],sfx=HUS),
 m3("Hus. Se arma el lío.",PUE(camara={"desde":[0,2.6,8.5],"hacia":[0,2.4,0],"a_desde":[0,2.6,6.6]},personajes=[ps(0,0.6,[150,80,200],cara="shock",anim="jump"),ps(-1.8,0.6,[60,190,120],cara="angry",anim="point"),ps(1.8,0.6,[240,140,50],cara="angry",anim="point")],objetos=edif),["personaje"],sfx=HUS),
 m3("Un día ella puso una página con sus horarios libres.",PUE(camara={"desde":[1.5,3.0,12],"hacia":[0.5,3.2,0],"a_desde":[0.6,3.0,8.6]},personajes=[ps(-2.6,1.2,[150,80,200],cara="happy",anim="wave")],objetos=[{"tipo":"pantalla","x":0.4,"z":-1.4,"size":[3.4,5.2],"image":"web/s_pagina.png"}]+edif),["agenda","reserva"]),
 m3("Hus. Cada paciente elige su hora y nadie choca. Se llama Kuramente.",PUE(camara={"desde":[0,3.0,11],"hacia":[0,2.8,0],"a_desde":[0,3.0,8.4]},personajes=[ps(-2.4,0.8,[150,80,200],cara="happy",anim="wave"),ps(0,1.0,[60,190,120],cara="happy",anim="jump"),ps(2.4,0.8,[240,140,50],cara="happy",anim="wave")],objetos=edif),["reserva","agenda","personaje"],props=[{"kind":"image","path":"logo_kuramente.png","x":0.5,"y":380,"w":800,"t0":1.2}],sfx=HUS),
 m3("Cuéntame: ¿tú cómo anotas tus citas?",PUE(camara={"desde":[0,3.0,10],"hacia":[0,2.8,0]},personajes=[ps(0,0.8,[150,80,200],cara="happy",anim="talk")],objetos=edif),["personaje"],props=[lab("¿CÓMO ANOTAS TUS CITAS?",300,84,0.1),lab("@kuramente.pe",430,90,0.9)])],
 {"lineas":[["HUS HUS","w"],["LA PSICÓLOGA","y"],["DEL PUEBLO","w"]],"escena3d":{"mundo":PUE(camara={"desde":[0.3,3.0,8.6],"hacia":[0.5,4.3,0]},personajes=[ps(0,1.4,[150,80,200],cara="shock",escala=1.15)],objetos=edif)},"tarjeta":{"tipo":"chat","lineas":["Doble cita","a las 4 pm"]}})

# --- 4 (papercut): papelitos
spec(4,"V11_papelitos.mp4","Si todavía agendas en papelitos","papercut","Capas de papel: papelitos que se pierden y calendario que se arrastra",
 "papelitos se pierden se mojan martes sin hora calendario mensual arrastrar cita","Si agendas en papelitos, tenemos un problema",[
 {"estilo":"art","art":"papeles","extras":["📝"],"say":"Si eres psicólogo y todavía agendas en papelitos, tenemos un problema.","muestra":["papeles","agenda"],"sfx":JAD},
 {"anim":"papercut","spec":{"title":"Papelitos","captions":["Un papel se pierde","Otro se moja","Otro dice martes, ¿a qué hora?"],"cta":""},"say":"Un papel se pierde, otro se moja, otro dice martes pero no dice a qué hora.","muestra":["papeles","agenda"],"subtitles":False},
 phone("s_calendario.png","En Kuramente ves tu mes en un calendario y arrastras una cita para cambiarla de día.",["calendario","agenda"],["📅","🖱️"],0.02,0.45),
 cierre("Cero papelitos. Pruébalo gratis catorce días.",["papeles"],extra=[lab("CERO PAPELITOS",1000,80,0.2)])],
 {"lineas":[["¿AGENDAS EN","w"],["PAPELITOS?","y"]],"fondo":"amarillo","cara":"sad","tarjeta":{"tipo":"stat","texto":"papelitos","valor":"CERO"}})

# --- 5 (stick): consentimiento informado (reemplaza antes/ahora, que repetia V2)
G[5]="Nadie te dice que el consentimiento informado no tiene que ser un Word perdido en tu computadora. Tienes que buscarlo, imprimirlo y rezar para que no se manche. En Kuramente vienen formularios gratis, como el consentimiento informado y la ficha de admisión. Guarda este video para tu próximo paciente nuevo."
spec(5,"V12_consentimiento_informado.mp4","Nadie te dice: el consentimiento informado no es un Word perdido","stick","Pasos absurdos (buscar, imprimir, rezar) y formularios gratis ya listos",
 "consentimiento informado word perdido buscar imprimir formularios gratis ficha de admision paciente nuevo","El consentimiento informado no es un Word perdido",[
 stk([A(0.5,"facepalm","think")],[lab("¿DÓNDE ESTÁ",330,110,0.1),lab("EL WORD?",470,130,0.5)],"Nadie te dice que el consentimiento informado no tiene que ser un Word perdido en tu computadora.",["papeles","personaje"],bg="city",sfx=BOOM),
 stk([A(0.5,"cry","sad")],[st(["Buscarlo","Imprimirlo","Rezar para que no se manche"])],"Tienes que buscarlo, imprimirlo y rezar para que no se manche.",["papeles","personaje"],bg="city"),
 phone("s_forms.png","En Kuramente vienen formularios gratis, como el consentimiento informado y la ficha de admisión.",["formularios","consentimiento","admision"],["📝","✅"],0.0,0.5),
 cierre("Guarda este video para tu próximo paciente nuevo.")],
 {"lineas":[["EL CONSENTIMIENTO","w"],["NO ES UN WORD","y"],["PERDIDO","w"]],"fondo":"azul","cara":"think","tarjeta":{"tipo":"stat","texto":"formularios","valor":"GRATIS"}})

# --- 6 (money-split): una falta es plata perdida
spec(6,"V13_falta_es_plata_perdida.mp4","Nadie te dice que una falta es plata perdida","money_split","Barra de ejemplo que se reparte: sesiones completadas vs faltas",
 "falta paciente plata perdida cuentas citas completadas ingresos gastos exportar excel contador","Una falta es plata perdida",[
 {"anim":"money-split","spec":{"title":"EJEMPLO: 20 sesiones de S/ 100","total":2000,"currency":"S/ ","parts":[{"name":"Sesiones completadas","pct":90},{"name":"Faltas","pct":10}]},
  "say":"Nadie te dice que una falta es plata perdida. Si no llevas las cuentas, ni lo notas.","muestra":["cobros","dinero","agenda"],"sfx":BOOM},
 phone("s_finanzas.png","Kuramente suma solo las citas completadas, así ves cuánto entró de verdad y cuánto gastaste.",["finanzas","cobros","dinero"],["💰","📊"],0.0,0.5),
 cierre("Y lo exportas a Excel cuando tu contador lo pida. Cuéntame: ¿llevas tus cuentas?",["excel","cobros","dinero"],extra=[lab("EXPORTA A EXCEL",1000,80,0.1),lab("¿LLEVAS TUS CUENTAS?",1110,66,0.9)])],
 {"lineas":[["UNA FALTA ES","w"],["PLATA","y"],["PERDIDA","w"]],"fondo":"rojo","cara":"sad","tarjeta":{"tipo":"stat","texto":"ejemplo","valor":"-S/ 200","sube":False}})

# --- 8 (chain reaction): cobros a mano
spec(8,"V14_cobros_a_mano.mp4","Tienes que dejar de anotar tus cobros a mano","chain_reaction","Fichas de dominó: transferencia, cuaderno, se pierde, no cuadra",
 "dejar de anotar cobros a mano transferencia cuaderno se pierde no cuadra ingresos gastos excel","Deja de anotar tus cobros a mano",[
 {"anim":"chain-reaction","spec":{"title":"Cobros a mano","result":"No cuadra nada","cta":"","steps":[{"label":"Te transfieren","kind":"domino"},{"label":"Lo anotas","kind":"ball"},{"label":"Se pierde","kind":"lever"}]},
  "say":"Tienes que dejar de anotar tus cobros a mano. Un paciente te transfiere. Tú lo anotas en un cuaderno. El cuaderno se pierde, y a fin de mes no cuadra nada.","muestra":["cobros","papeles","dinero"],"sfx":BOOM,"subtitles":False},
 stk([A(0.3,"wave","happy")],[fl(["Ingresos y gastos","Un solo lugar","Exporta a Excel"])],"En Kuramente registras tus ingresos y gastos en un solo lugar, y los exportas a Excel.",["excel","cobros","dinero","personaje"],bg="city"),
 cierre("Pruébalo catorce días gratis. Cuéntame: ¿cómo llevas tus cobros?",["cobros","dinero"],extra=[lab("¿CÓMO LLEVAS TUS COBROS?",1000,66,0.2)])],
 {"lineas":[["DEJA DE ANOTAR","w"],["TUS COBROS","y"],["A MANO","w"]],"fondo":"verde","cara":"angry","tarjeta":{"tipo":"stat","texto":"a fin de mes","valor":"NO CUADRA"}})

# --- 7 (stick): eye trend
spec(7,"V15_eye_trend_consultorio.mp4","Eye trend: me escribieron / se canceló / me pagaron","stick","Los ojos del stickman cambian con cada situación (11 pm, cancelación, pago)",
 "eye trend ojos once de la noche cancela sesion cuatro pagan no sabes donde anotaste","Cuando te escriben a las 11 pm",[
 stk([A(0.5,"phone","shock")],[chat(["¿Doctor, tiene hora?","(11:03 pm)"])],"Cuando te escriben a las once de la noche.",["noche","chat","personaje"],bg="city",sfx=JAD),
 stk([A(0.5,"cry","sad")],[lab("SESIÓN DE LAS 4",330,96,0.1),lab("CANCELADA",470,120,0.5)],"Cuando se cancela la sesión de las cuatro.",["agenda","personaje"],bg="city"),
 stk([A(0.5,"facepalm","think")],[lab("TE PAGARON",330,110,0.1),lab("¿Y DÓNDE LO ANOTASTE?",480,80,0.7)],"Cuando por fin te pagan y no sabes dónde lo anotaste.",["cobros","dinero","personaje"],bg="city"),
 stk([A(0.5,"wave","happy")],[logo,lab("TODO EN UN LUGAR",640,92,0.5)],"Todo eso cabe en un solo lugar. Se llama Kuramente.",["agenda","cobros","personaje"],bg="sunrise"),
 cierre("Pruébalo gratis catorce días.")],
 {"lineas":[["¿TE ESCRIBEN","w"],["A LAS 11 PM?","y"]],"fondo":"morado","cara":"shock","tarjeta":{"tipo":"chat","lineas":["¿Tiene hora?","(11:03 pm)"]}})

# --- 9 (phone): horarios por WhatsApp
spec(9,"V16_horarios_por_whatsapp.mp4","Tienes que dejar de pasar tus horarios por WhatsApp","phone_mockup","Chat que se llena de horarios sueltos y página pública que lo reemplaza",
 "pasar horarios uno por uno mensajes sueltos plantillas link compartir reservar solo","Deja de pasar horarios por WhatsApp",[
 stk([A(0.5,"type","tired")],[chat(["Lunes 4 pm","Martes 10 am","Jueves 6 pm","¿Tienes otro?"],360)],"Tienes que dejar de pasar tus horarios por WhatsApp uno por uno.",["chat","agenda","personaje"],bg="city",sfx=HUS),
 phone("s_pagina.png","En Kuramente armas tu página pública y eliges una de cinco plantillas, sin saber de diseño.",["pagina","agenda","reserva"],["🌐","✨"],0.0,0.5),
 cierre("Tu paciente entra, ve tus horarios y reserva solo. Tú solo compartes un link. Pruébalo gratis catorce días y cuéntame cómo te va.",["reserva","agenda"],extra=[lab("RESERVA SOLO",1000,80,0.2)])],
 {"lineas":[["DEJA DE PASAR","w"],["HORARIOS POR","y"],["WHATSAPP","w"]],"fondo":"azul","cara":"angry","tarjeta":{"tipo":"chat","lineas":["Lunes 4 pm","¿Tienes otro?"]}})

# --- 10 (mundo3d): resumen del año
M=lambda mes,say,mundo,mu,sub=None,**k: m3(say,mundo,mu,props=[lab(mes,300,110,0.1)]+([lab(sub,430,70,0.4)] if sub else []),**k)
spec(10,"V17_resumen_del_ano.mp4","Resumen del año de un consultorio","mundo3d","Cuatro estaciones del año en cuatro planos (libreta, Excel, página, todo ordenado)",
 "resumen anual consultorio estaciones enero marzo agosto diciembre navidad oferta veinticinco","Resumen del año de un consultorio",[
 M("ENERO","Resumen del año de un consultorio. Enero: libreta y WhatsApp.",{"cielo":"dia","suelo":"pasto","niebla":0.25,"camara":{"desde":[0,3.0,11],"hacia":[0,2.6,0],"a_desde":[0,3.0,8.4]},"personajes":[ps(0,0.8,[70,150,225],cara="sad",anim="idle")],"objetos":edif},["personaje","chat","papeles"],sub="LIBRETA Y WHATSAPP",sfx=JAD),
 M("MARZO","Marzo: Excel con diecisiete pestañas.",{"cielo":"atardecer","suelo":"calle","niebla":0.4,"camara":{"desde":[0,3.0,11],"hacia":[0,2.6,0],"a_desde":[0,3.0,8.4]},"personajes":[ps(0,0.8,[70,150,225],cara="shock",anim="shock")],"objetos":edif},["papeles","personaje"]),
 M("AGOSTO","Agosto: una página con horarios, y los pacientes reservan solos.",PUE(camara={"desde":[1.5,3.0,12],"hacia":[0.5,3.2,0],"a_desde":[0.6,3.0,8.6]},personajes=[ps(-2.6,1.2,[70,150,225],cara="happy",anim="wave"),ps(2.2,2.4,[60,190,120],cara="happy",anim="point",gira=-25)],objetos=[{"tipo":"pantalla","x":0.4,"z":-1.4,"size":[3.4,5.2],"image":"web/s_pagina.png"}]+edif),["agenda","reserva"]),
 M("DICIEMBRE","Diciembre: todo ordenado en Kuramente, y hay oferta de Navidad hasta el veinticinco.",{"cielo":"nieve","suelo":"nieve","nieve":True,"niebla":0.3,"camara":{"desde":[0,3.0,11],"hacia":[0,2.6,0],"a_desde":[0,3.0,8.4]},"personajes":[ps(0,0.8,[70,150,225],cara="happy",anim="jump")],"objetos":[{"tipo":"arbol","x":-5,"z":-3},{"tipo":"arbol","x":6,"z":-4},{"tipo":"casa","x":-8,"z":-7}]},["agenda","cobros","personaje"],sfx=JAD),
 m3("Cuéntame: ¿cómo cierra el tuyo?",{"cielo":"nieve","suelo":"nieve","nieve":True,"niebla":0.3,"camara":{"desde":[0,3.0,10],"hacia":[0,2.8,0]},"personajes":[ps(0,0.8,[70,150,225],cara="happy",anim="talk")],"objetos":[{"tipo":"arbol","x":-5,"z":-3},{"tipo":"arbol","x":6,"z":-4}]},["personaje"],props=[lab("¿CÓMO CIERRA EL TUYO?",300,84,0.1),lab("@kuramente.pe",430,90,0.9)])],
 {"lineas":[["RESUMEN DEL","w"],["AÑO DE UN","y"],["CONSULTORIO","w"]],"escena3d":{"mundo":{"cielo":"nieve","suelo":"nieve","nieve":True,"niebla":0.3,"camara":{"desde":[0.3,3.0,8.6],"hacia":[0.5,4.3,0]},"personajes":[ps(0,1.4,[70,150,225],cara="happy",escala=1.15)],"objetos":[{"tipo":"arbol","x":-5,"z":-3},{"tipo":"arbol","x":6,"z":-4}]}},"tarjeta":{"tipo":"stat","texto":"Navidad","valor":"OFERTA"}})

# orden de entrega: nunca el mismo estilo seguidos (V7 fue mundo3d)
for s in specs: s.pop("_guion",None)
json.dump({"folder":".","specs":specs},open("out_kura/tanda.json","w"),ensure_ascii=False,indent=1)
print([ (s["name"][:3],s["estilo"]) for s in specs], sum(len(sc["say"].split()) for s in specs for sc in s["scenes"]),"palabras")
