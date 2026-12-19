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
def est(estilo,say,muestra,sfx=None,**beat):
    return {"estilo":estilo,"say":say,"muestra":muestra,**beat,**({"sfx":sfx} if sfx else {})}
def top3d(cara="shock",anim="idle",camisa=(70,150,225),objs=None,cam=None):
    return {"mundo":{"cielo":"dia","suelo":"pasto","niebla":0.25,"camara":cam or {"desde":[0,3.0,9],"hacia":[0,2.6,0],"a_desde":[0,3.0,7.4]},"personajes":[{"x":0,"z":0.6,"camisa":list(camisa),"pelo":[60,40,30],"cara":cara,"anim":anim}],"objetos":objs or []}}
nota=lambda x,y,tx,c=(255,226,120),rot=-5,t0=0.3,**k:{"tipo":"nota","x":x,"y":y,"texto":tx,"color":list(c),"rot":rot,"t0":t0,**k}
blob=lambda x,y,c,cara,size=330,anim="bounce",label=None,t0=0.0:{"x":x,"y":y,"color":list(c),"cara":cara,"size":size,"anim":anim,"t0":t0,**({"label":label} if label else {})}
HUS=[[0.05,"hus"]]; JAD=[[0.0,"jadeo"]]; BOOM=[[0.0,"boom"]]
specs=[]
def spec(n,name,idea,estilo,momento,tema,cover,scenes,miniatura,music="sneaky snitch",formato="meme"):
    sc=" ".join(s["say"] for s in scenes)
    specs.append({"briefing":{"idea":idea,"estilo":estilo,"momento":momento,"voz":"Tercera","duracion":"20-25 s","guion_aprobado":True,"guion_version":"tanda"},
     "name":name,"formato":formato,"trend":"","tema":tema,"estilo":estilo,"marca":"kuramente","cover_title":cover,"subtitles":True,"voice":True,
     "voice_sample":"voice/muestra_3.wav","music":music,"music_volume":0.12,"voice_exaggeration":0.4,"voice_pause":0.3,"sfx_volume":0.22,
     "miniatura":{**miniatura,"logo":"logo_kuramente.png"},"scenes":scenes,"_guion":G[n]})
    assert sc.replace("  "," ").strip()==G[n].strip(), (n, sc)

# --- 2 (pixelroom): paciente a las 11 pm
spec(2,"V8_paciente_11pm.mp4","Imagínate: te escribe un paciente a las 11 pm","pixelroom","La barra de PACIENCIA baja con cada aviso nocturno y se recarga con la página que reserva sola",
 "paciente nuevo once de la noche celular vibra chat guia reservar hora dormir","Un paciente te escribe a las 11 pm",[
 est("pixelroom","Imagínate esto: son las once de la noche y un paciente nuevo te escribe.",["noche","chat","personaje"],JAD,hp=[100,90],hp_label="PACIENCIA",avisos=[{"t0":1.2,"texto":"¿Tiene hora?"}],cara="neutral"),
 est("pixelroom","Tu celular vibra, tú dudas, y él ya se durmió.",["chat","personaje"],hp=[90,45],hp_label="PACIENCIA",avisos=[{"t0":0.2,"texto":"¿Hola?"},{"t0":1.2,"texto":"¿Doctor?"}],cara="shock",anim="shake"),
 phone("s_reserva.png","Ahora tu página tiene un chat que lo guía paso a paso para reservar su hora.",["chat","reserva","agenda"],["💬","✅"],0.38,0.8),
 est("pixelroom","Tú sigues durmiendo. Eso hace Kuramente.",["noche","personaje"],hp=[45,100],hp_label="PACIENCIA",cara="happy",anim="jump"),
 est("pixelroom","Cuéntame: ¿a qué hora te escriben?",["chat","noche","personaje"],hp=[100,100],hp_label="PACIENCIA",cara="happy",props=[logo,lab("@kuramente.pe",640,90,0.6),lab("¿A QUÉ HORA TE ESCRIBEN?",760,64,0.2)])],
 {"lineas":[["TE ESCRIBEN","w"],["A LAS 11 PM","y"]],"escena_nueva":{"layout":"pixelroom","hp":[100,35],"hp_label":"PACIENCIA","cara":"shock","avisos":[{"t0":0.0,"texto":"¿Tiene hora?"}],"anim":"idle"},"tarjeta":{"tipo":"chat","lineas":["Hola doctor,","¿tiene hora?"]}},formato="humor")

# --- 3 (blobs): 17 pestañas
spec(3,"V9_17_pestanas_excel.mp4","Nadie. Absolutamente nadie... 17 pestañas de Excel","blobs","Notas tipo Excel que caen sobre el blob y vista previa para importar",
 "nadie absolutamente nadie diecisiete pestañas excel importar vista previa deshacer siete dias","Nadie... excepto tú con 17 pestañas de Excel",[
 est("blobs","Nadie. Absolutamente nadie. Excepto tú, con diecisiete pestañas de Excel abiertas.",["papeles","personaje"],BOOM,titulo="17 pestañas\nde Excel",blobs=[blob(0.5,0.66,(120,160,240),"shock",380,"shake","tú")],items=[nota(0.2,0.36,"Excel enero",(255,226,120),-8,0.3),nota(0.8,0.38,"Excel febrero",(255,170,190),6,0.6),nota(0.28,0.5,"Excel marzo",(170,230,190),4,0.9),nota(0.74,0.52,"Excel abril",(180,200,255),-6,1.2)]),
 est("blobs","Una por mes, otra por paciente, y ninguna encuentra nada.",["papeles","personaje"],titulo="¿Dónde está\nel dato?",blobs=[blob(0.5,0.66,(120,160,240),"think",360,"squish")],items=[nota(0.22,0.38,"Por mes",(255,226,120),-7,0.2),nota(0.78,0.4,"Por paciente",(255,170,190),7,0.6),nota(0.5,0.5,"¿?",(255,255,255),0,1.0,w=220,h=200)]),
 phone("importar.png","Con Kuramente importas ese Excel, ves una vista previa y, si algo sale mal, lo deshaces hasta siete días después.",["importar","vista_previa","deshacer","agenda"],["📊","↩️"],0.0,0.5),
 est("blobs","Prueba catorce días gratis, sin tarjeta.",["personaje"],fondo="menta",blobs=[blob(0.5,0.62,(110,200,150),"happy",360,"jump")],props=[logo,lab("SÍGUEME",760,100,0.5),lab("@kuramente.pe",880,86,0.9)])],
 {"lineas":[["NADIE...","w"],["EXCEPTO TÚ","y"],["17 PESTAÑAS","w"]],"escena_nueva":{"layout":"blobs","fondo":"crema","blobs":[blob(0.5,0.7,(120,160,240),"shock",460,"idle")],"items":[nota(0.2,0.55,"Excel enero",(255,226,120),-8,0),nota(0.8,0.58,"Excel marzo",(255,170,190),6,0,cae=False)]},"tarjeta":{"tipo":"stat","texto":"Excel","valor":"17 TABS"}})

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

# --- 4 (split): papelitos
spec(4,"V11_papelitos.mp4","Si todavía agendas en papelitos","split","Mundo 3D arriba con el psicólogo y abajo la tarjeta que numera los problemas del papel",
 "papelitos se pierden se mojan martes sin hora calendario mensual arrastrar cita","Si agendas en papelitos, tenemos un problema",[
 est("split","Si eres psicólogo y todavía agendas en papelitos, tenemos un problema.",["papeles","agenda","personaje"],JAD,top=top3d("shock","shock",objs=[{"tipo":"caja","x":-2.2,"z":0.2,"size":[0.9,0.9,0.9],"color":[255,226,120]},{"tipo":"caja","x":2.2,"z":0.4,"size":[0.9,0.9,0.9],"color":[255,170,190]}]),card={"titulo":"Agendar en\npapelitos","lineas":["Se pierde","Se moja","No dice la hora"],"numero":"!"}),
 est("split","Un papel se pierde, otro se moja, otro dice martes pero no dice a qué hora.",["papeles","agenda","personaje"],top=top3d("sad","idle"),card={"titulo":"Tu agenda de papel","lineas":["Uno se pierde","Otro se moja","Otro: ¿martes a qué hora?"],"numero":"3"}),
 phone("s_calendario.png","En Kuramente ves tu mes en un calendario y arrastras una cita para cambiarla de día.",["calendario","agenda"],["📅","🖱️"],0.02,0.45),
 est("split","Cero papelitos. Pruébalo gratis catorce días.",["papeles","personaje"],top=top3d("happy","jump"),card={"titulo":"CERO PAPELITOS","lineas":["14 días gratis"],"imagen":"logo_kuramente.png"})],
 {"lineas":[["¿AGENDAS EN","w"],["PAPELITOS?","y"]],"escena_nueva":{"layout":"split","top":top3d("sad","idle"),"card":{"titulo":"Agendar en\npapelitos","lineas":["Se pierde","Se moja"],"numero":"!"}},"tarjeta":{"tipo":"stat","texto":"papelitos","valor":"CERO"}})

# --- 5 (blobs): consentimiento informado
G[5]="Nadie te dice que el consentimiento informado no tiene que ser un Word perdido en tu computadora. Tienes que buscarlo, imprimirlo y rezar para que no se manche. En Kuramente vienen formularios gratis, como el consentimiento informado y la ficha de admisión. Guarda este video para tu próximo paciente nuevo."
spec(5,"V12_consentimiento_informado.mp4","Nadie te dice: el consentimiento informado no es un Word perdido","blobs","Notas con pasos absurdos (buscar, imprimir, rezar) y formularios gratis ya listos",
 "consentimiento informado word perdido buscar imprimir formularios gratis ficha de admision paciente nuevo","El consentimiento informado no es un Word perdido",[
 est("blobs","Nadie te dice que el consentimiento informado no tiene que ser un Word perdido en tu computadora.",["papeles","personaje"],BOOM,fondo="azul",titulo="¿Dónde está\nese Word?",blobs=[blob(0.5,0.66,(250,190,90),"think",360,"squish")],items=[nota(0.22,0.4,"consentimiento_final_v3.docx",(255,255,255),-6,0.3,w=380,h=300),nota(0.78,0.42,"consentimiento_NUEVO.docx",(255,255,255),6,0.7,w=380,h=300)]),
 est("blobs","Tienes que buscarlo, imprimirlo y rezar para que no se manche.",["papeles","personaje"],fondo="azul",titulo="Tu rutina",blobs=[blob(0.5,0.68,(250,190,90),"sad",340,"shake")],items=[nota(0.2,0.4,"1 Buscarlo",(255,226,120),-7,0.2),nota(0.5,0.34,"2 Imprimirlo",(255,170,190),0,0.7),nota(0.8,0.4,"3 Rezar",(170,230,190),7,1.2)]),
 phone("s_forms.png","En Kuramente vienen formularios gratis, como el consentimiento informado y la ficha de admisión.",["formularios","consentimiento","admision"],["📝","✅"],0.0,0.5),
 est("blobs","Guarda este video para tu próximo paciente nuevo.",["personaje"],fondo="menta",blobs=[blob(0.5,0.62,(110,200,150),"happy",360,"jump")],props=[logo,lab("SÍGUEME",760,100,0.5),lab("@kuramente.pe",880,86,0.9)])],
 {"lineas":[["EL CONSENTIMIENTO","w"],["NO ES UN WORD","y"],["PERDIDO","w"]],"escena_nueva":{"layout":"blobs","fondo":"azul","blobs":[blob(0.5,0.72,(250,190,90),"think",460,"idle")],"items":[nota(0.25,0.55,"consentimiento_v3.docx",(255,255,255),-6,0,w=380,cae=False)]},"tarjeta":{"tipo":"stat","texto":"formularios","valor":"GRATIS"}})

# --- 6 (pixelroom): una falta es plata perdida
spec(6,"V13_falta_es_plata_perdida.mp4","Nadie te dice que una falta es plata perdida","pixelroom","La barra TU PLATA baja con cada falta y sube cuando llevas las cuentas",
 "falta paciente plata perdida cuentas citas completadas ingresos gastos exportar excel contador","Una falta es plata perdida",[
 est("pixelroom","Nadie te dice que una falta es plata perdida. Si no llevas las cuentas, ni lo notas.",["cobros","dinero","agenda","personaje"],BOOM,hp=[100,55],hp_label="TU PLATA",avisos=[{"t0":0.3,"texto":"Faltó a su cita"},{"t0":1.6,"texto":"Faltó otra vez"}],cara="sad",anim="shake",noche=False),
 phone("s_finanzas.png","Kuramente suma solo las citas completadas, así ves cuánto entró de verdad y cuánto gastaste.",["finanzas","cobros","dinero"],["💰","📊"],0.0,0.5),
 est("pixelroom","Y lo exportas a Excel cuando tu contador lo pida. Cuéntame: ¿llevas tus cuentas?",["excel","cobros","dinero","personaje"],hp=[55,100],hp_label="TU PLATA",cara="happy",anim="jump",noche=False,props=[lab("EXPORTA A EXCEL",300,80,0.1),lab("¿LLEVAS TUS CUENTAS?",420,64,0.9),logo])],
 {"lineas":[["UNA FALTA ES","w"],["PLATA","y"],["PERDIDA","w"]],"escena_nueva":{"layout":"pixelroom","hp":[100,25],"hp_label":"TU PLATA","cara":"sad","noche":False,"avisos":[{"t0":0.0,"texto":"Faltó a su cita"}]},"tarjeta":{"tipo":"stat","texto":"ejemplo","valor":"-S/ 200","sube":False}})

# --- 8 (split): cobros a mano
spec(8,"V14_cobros_a_mano.mp4","Tienes que dejar de anotar tus cobros a mano","split","El mundo 3D arriba con el psicólogo desesperado y abajo la tarjeta que cuenta la cadena de errores",
 "dejar de anotar cobros a mano transferencia cuaderno se pierde no cuadra ingresos gastos excel","Deja de anotar tus cobros a mano",[
 est("split","Tienes que dejar de anotar tus cobros a mano. Un paciente te transfiere. Tú lo anotas en un cuaderno. El cuaderno se pierde, y a fin de mes no cuadra nada.",["cobros","papeles","dinero","personaje"],BOOM,top=top3d("shock","shock"),card={"titulo":"Cobros a mano","lineas":["Te transfieren","Lo anotas en un cuaderno","El cuaderno se pierde","A fin de mes no cuadra"],"numero":"!"}),
 est("split","En Kuramente registras tus ingresos y gastos en un solo lugar, y los exportas a Excel.",["excel","cobros","dinero","personaje"],top=top3d("happy","wave"),card={"titulo":"Un solo lugar","lineas":["Ingresos","Gastos","Exporta a Excel"],"numero":"1"}),
 est("split","Pruébalo catorce días gratis. Cuéntame: ¿cómo llevas tus cobros?",["cobros","dinero","personaje"],top=top3d("happy","talk"),card={"titulo":"¿CÓMO LLEVAS\nTUS COBROS?","lineas":[],"imagen":"logo_kuramente.png"})],
 {"lineas":[["DEJA DE ANOTAR","w"],["TUS COBROS","y"],["A MANO","w"]],"escena_nueva":{"layout":"split","top":top3d("shock","shock"),"card":{"titulo":"Cobros a mano","lineas":["Te transfieren","Lo anotas","Se pierde"],"numero":"!"}},"tarjeta":{"tipo":"stat","texto":"a fin de mes","valor":"NO CUADRA"}})

# --- 7 (blobs): eye trend
spec(7,"V15_eye_trend_consultorio.mp4","Eye trend: me escribieron / se canceló / me pagaron","blobs","Un blob con ojos enormes cambia de cara en cada situación (11 pm, cancelación, pago)",
 "eye trend ojos once de la noche cancela sesion cuatro pagan no sabes donde anotaste","Cuando te escriben a las 11 pm",[
 est("blobs","Cuando te escriben a las once de la noche.",["noche","chat","personaje"],JAD,fondo="azul",titulo="11:03 pm",blobs=[blob(0.5,0.62,(150,120,230),"shock",440,"shake")],items=[nota(0.25,0.38,"¿Tiene hora?",(255,255,255),-6,0.4)]),
 est("blobs","Cuando se cancela la sesión de las cuatro.",["agenda","personaje"],fondo="rosa",titulo="4:00 pm",blobs=[blob(0.5,0.62,(240,130,150),"sad",440,"squish")],items=[nota(0.75,0.38,"CANCELADA",(255,170,170),7,0.4)]),
 est("blobs","Cuando por fin te pagan y no sabes dónde lo anotaste.",["cobros","dinero","personaje"],titulo="¡Te pagaron!",blobs=[blob(0.5,0.62,(250,190,90),"think",440,"bounce")],items=[{"tipo":"moneda","x":0.2,"y":0.4,"texto":"S/","t0":0.3},{"tipo":"moneda","x":0.8,"y":0.45,"texto":"S/","t0":0.6},nota(0.5,0.84,"¿dónde lo anoté?",(255,255,255),-3,1.0)]),
 est("blobs","Todo eso cabe en un solo lugar. Se llama Kuramente.",["agenda","cobros","personaje"],fondo="menta",titulo="Todo en un lugar",blobs=[blob(0.5,0.62,(110,200,150),"happy",420,"jump")],props=[logo]),
 est("blobs","Pruébalo gratis catorce días.",["personaje"],fondo="menta",blobs=[blob(0.5,0.62,(110,200,150),"happy",360,"jump")],props=[logo,lab("SÍGUEME",760,100,0.5),lab("@kuramente.pe",880,86,0.9)])],
 {"lineas":[["¿TE ESCRIBEN","w"],["A LAS 11 PM?","y"]],"escena_nueva":{"layout":"blobs","fondo":"azul","blobs":[blob(0.5,0.72,(150,120,230),"shock",520,"idle")],"items":[nota(0.25,0.5,"¿Tiene hora?",(255,255,255),-6,0,cae=False)]},"tarjeta":{"tipo":"chat","lineas":["¿Tiene hora?","(11:03 pm)"]}})

# --- 9 (split): horarios por WhatsApp
spec(9,"V16_horarios_por_whatsapp.mp4","Tienes que dejar de pasar tus horarios por WhatsApp","split","La tarjeta lista los horarios sueltos mientras el psicólogo teclea y luego la página los reemplaza",
 "pasar horarios uno por uno mensajes sueltos plantillas link compartir reservar solo","Deja de pasar horarios por WhatsApp",[
 est("split","Tienes que dejar de pasar tus horarios por WhatsApp uno por uno.",["chat","agenda","personaje"],HUS,top=top3d("sad","talk"),card={"titulo":"Horarios por\nWhatsApp","lineas":["Lunes 4 pm","Martes 10 am","Jueves 6 pm","¿Tienes otro?"],"numero":"!"}),
 phone("s_pagina.png","En Kuramente armas tu página pública y eliges una de cinco plantillas, sin saber de diseño.",["pagina","agenda","reserva"],["🌐","✨"],0.0,0.5),
 est("split","Tu paciente entra, ve tus horarios y reserva solo. Tú solo compartes un link. Pruébalo gratis catorce días y cuéntame cómo te va.",["reserva","agenda","personaje"],top=top3d("happy","wave"),card={"titulo":"RESERVA SOLO\nUN SOLO LINK","lineas":[],"imagen":"logo_kuramente.png"})],
 {"lineas":[["DEJA DE PASAR","w"],["HORARIOS POR","y"],["WHATSAPP","w"]],"escena_nueva":{"layout":"split","top":top3d("sad","talk"),"card":{"titulo":"Horarios por\nWhatsApp","lineas":["Lunes 4 pm","¿Tienes otro?"],"numero":"!"}},"tarjeta":{"tipo":"chat","lineas":["Lunes 4 pm","¿Tienes otro?"]}})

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
json.dump({"folder":".","specs":[s for s in specs if s["name"][:3] in ("V8_","V9_")]},open("out_kura/fix1.json","w"),ensure_ascii=False,indent=1)
print([ (s["name"][:3],s["estilo"]) for s in specs], sum(len(sc["say"].split()) for s in specs for sc in s["scenes"]),"palabras")
