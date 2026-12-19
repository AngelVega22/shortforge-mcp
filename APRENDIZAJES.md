# Aprendizajes (errores que NO deben repetirse)
Lee esto ANTES de escribir un guion, generar voz, renderizar o entregar. Cada vez que el usuario corrija algo, se agrega aqui
(herramienta `registrar_aprendizaje`). Formato: ERROR -> REGLA -> como se comprueba.

## Voz y pronunciacion
- ERROR: el TTS leia "Bun Digital" como "Boom Digital" y lo arregle cambiando a "Ban Digital" SIN preguntar; el usuario no lo dice asi.
  REGLA: nunca inventes una respelling de la marca sin confirmarla con el usuario. La pronunciacion vive en `marca.md`
  (linea `Pronunciacion: Bun Digital=Bon Digital`) y la elige el usuario escuchando muestras (`out_*/pron/`). Decidido por el usuario: **Bon Digital**. Antes de dar un video por bueno, transcribe
  la voz (Whisper) y comprueba que el nombre de la marca sale como se quiere.
- ERROR: "entra a bun digital, punto, com" -> el TTS hacia pausas raras ("punto. com.").
  REGLA: el dominio se dice de corrido: "puntocom" (una palabra), sin comas ni puntos entre "punto" y "com". `_tts_text` lo normaliza y
  `director.check` rechaza guiones con "punto," en el texto hablado.
- ERROR: elegi la voz por mi cuenta (normal en 2 de 3 videos cuando el usuario queria la SEGUNDA, la grave) sin preguntar. REGLA: si hay mas de una muestra en `voice/`
  y el usuario no dijo cual, PREGUNTA antes de generar nada. El MCP lo exige: `_pick_voice_sample` devuelve error con la lista de voces si no esta definida
  (explicita `voice_sample`, `Voz:` en marca.md o una sola muestra). Cuando el usuario elija, fijala en `marca.md` (`Voz: voice/muestra_grave.wav`) por proyecto/formato.
  Si un video iba 'sin voz' y el usuario dice 'los 3 con la voz', se le agrega voz.

## Guion y humor
- ERROR: repeti trends y guiones que el usuario ya habia publicado (hus hus hus con panaderia otra vez, mismos temas, mismo gancho). REGLA: ANTES de escribir mira `historial_contenido.json`
  (todo lo ya hecho: formato, trend, tema, gancho, guion). Un tema/trend usado NO se repite; el trend puede volver solo con un tema totalmente distinto. El MCP lo exige:
  `historial.revisar` rechaza guiones parecidos, mismo gancho o trend+tema repetido (`make_reel`/`batch_videos`), y cada video nuevo queda registrado. Si el usuario publica algo mas, anadelo.
  Temas YA usados (no repetir): panaderia (Beto, tia, wifi, 3 a.m.), ferreteria (Don Raul), plátano/tostadora, pueblo de fiesta, 'me enojé tanto' (router, vecino), 'pero tambien soy', mito vs verdad,
  3 señales de secreto, Google local, 3 segundos, web vs SaaS, prompts de IA, frases (olas, cerebro, constancia).
- ERROR: humor aleatorio (tostadora, mudarse a Google, platano) sin relacion con el problema. REGLA: pasa por `short-critico`; cada golpe debe
  poder explicarse con "por que ESTO y no otra cosa?" y nacer del problema del publico.
- ERROR: copiar la palabra de un trend ("hus hus hus") sin su historia. REGLA: `short-tendencias` investiga el trend en fuentes reales y el
  guion sigue su formula (personaje, contraste, escalada, remate). Nunca describas un trend de memoria.
- ERROR: afirmar cosas que no se verificaron. REGLA: datos y cifras solo si estan en `marca.md`, en la web de la marca o con fuente; ficha de trend con fuentes.
  Si no escuchaste el audio o no viste el video completo, dilo; no digas "suena bien".

## Entrega
- ERROR: dejar los videos en una carpeta (`out_bun`) que el usuario no puede abrir. REGLA: SIEMPRE enviar al chat el video, la portada y el `_publicar.md`
  (SendUserFile); nunca solo una ruta. Cada resultado trae `publicar.ENTREGAR`.
- ERROR: hashtags y descripcion de otra marca (#kuramente en videos de Bun Digital). REGLA: `marca.md` en la carpeta del video con los hashtags correctos;
  revisa `_publicar.md` antes de enviar.

- ERROR: la voz de los motivacionales sonaba apurada al inicio y la musica de fondo no se sentia motivacional. REGLA: los motivacionales se generan PAUSADOS:
  `voice_pause` 0.6-0.8 (cada frase por separado), `voice_speed` 0.90-0.94, `voice_cfg` 0.3; y la musica `motivacional` lleva piano, cuerdas, bajo y bateria con un "drop"
  (no la lofi/calma). Si el usuario dice que algo suena apurado o flojo, ajusta eso y vuelve a transcribir los tiempos para comprobar las pausas.

- ERROR: para arreglar "voz apurada" cambie la actuacion de la voz (cfg 0.3 + rubberband 0.92) y el usuario noto que la voz era OTRA y "rara". REGLA: para corregir ritmo
  NO toques los ajustes que ya gustaron (exaggeration 0.5, cfg 0.5, velocidad 1.0, sin rubberband); usa solo `voice_pause` (pausas entre frases). Cambios de voz = pedirlos/avisarlos.
- ERROR: la musica sintetizada suena "fea" aunque la mezcle bien. REGLA: para motivacionales/datos usa pistas REALES del catalogo (`musica.TRACKS`: inspired, heroic age,
  crossing the chasm, dreams become real, impact moderato, carefree; Kevin MacLeod, CC BY 4.0, se descargan solas a `music/`) o la cancion del usuario. La sintetizada queda
  como respaldo. Con pista CC BY la atribucion se agrega sola a `_publicar.md`; pegala en la descripcion.
- ERROR: mensaje generico (frases tipo "constancia", "primer paso"). REGLA: los motivacionales cuentan una mini-historia concreta con personaje, detalle verificable y giro
  (Don Raul, la ferreteria, "el barrio termina en la esquina"); si la frase la podria publicar cualquier cuenta, se rechaza (short-critico).

- ERROR: "sonidos raros de fondo": el TTS deja respiros, balbuceos y glitches en los huecos entre frases (islas de audio bajas y cortas que no son palabras). REGLA: toda voz pasa por
  `engine.mute_artifacts` (silencia solo lo que Whisper no reconoce como palabra); revisa el espectrograma si el usuario oye algo raro.

- ERROR: dar videos por buenos sin haberlos escuchado (Claude no oye audio) y el usuario pidio NO agregar APIs externas. REGLA: todo video pasa por la inspeccion LOCAL
  (`inspeccionar_video` / campo `inspeccion`): hoja de fotogramas + espectrograma + transcripcion Whisper + ruidos + LUFS + marca. Abre las imagenes con Read y reporta con tiempos;
  lo que no se pueda medir ("suena bonito") se dice, no se afirma. Nunca agregues APIs/claves de terceros sin que el usuario las pida.

- ERROR: la hoja de fotogramas de la inspeccion mostraba un fotograma EQUIVOCADO cuando ffmpeg fallaba (reutilizaba el archivo temporal anterior) y casi doy por mala una escena que estaba bien.
  REGLA: una herramienta de revision tambien se verifica: si algo de la hoja no cuadra con la transcripcion/tiempos, extrae el fotograma a mano antes de concluir.
- ERROR: terminos en ingles (PageSpeed, kilobytes) salen mal en la voz. REGLA: en el texto hablado usa espanol ("la herramienta de Google que mide la velocidad") y deja el termino en ingles solo en pantalla.

- ERROR: un render se quedo colgado 50 minutos (procesos hijos dormidos): el pool de escenas usaba fork con torch ya cargado. REGLA: el pool usa 'spawn' y timeout de 15 min por escena; si un
  render supera ~10 min sin avanzar, revisa `ps` (CPU 0 %) y relanzalo en vez de seguir esperando.

## Stock
- ERROR: un reel con stock salio con fondos animados (la busqueda fallo por red) y casi lo entrego asi sin avisar. REGLA: revisa `reel.fondos[].fuente` del
  resultado; si dice AVISO/animado habiendo pedido stock real, reintenta antes de entregar o dilo claramente. `reel.resolve_bg` reintenta 2 veces.

- ERROR: el stock descargado de una busqueda anterior se reutilizaba para otra distinta (una estatua de Buda en "gota y piedra"). REGLA: lo descargado vive en `stock/_cache/`
  (nombre = busqueda exacta) y solo `stock/` (tu libreria) se busca por parecido; Pixabay se ordena por RELEVANCIA de etiquetas, no por el primer resultado, y
  `fondos[].fuente` muestra las etiquetas del clip elegido: revisalas antes de entregar.

## Audio
- ERROR: musica a 17 dB bajo la voz (no se oia) y efectos muy fuertes. REGLA: musica con voz `music_volume` 0.22-0.30 (~10 dB bajo la voz); sfx 0.08-0.15.
  Comprueba `voz_sobre_musica_db` del resultado.

## Seguridad y repo
- ERROR (evitado): claves de API en el repo. REGLA: claves en `~/.shortforge.json` o variables de entorno, nunca en archivos versionados;
  `tests/unit.py` falla si ve algo con forma de clave. Nunca subir `voice/` ni `.wav` con la voz del usuario.
- El usuario quiere todo en `main` (sin PR) cuando lo pide explicitamente.

- ERROR: los videos sonaban LENTOS ("asi nadie los va a ver"): voz a 2.87 palabras/s al hablar, pero 35 % del video eran pausas (voice_pause 0.45 + 0.3-0.6 s de silencio que el TTS deja en cada frase). REGLA: ritmo normal = >=2.3 palabras/s totales y <=25 % de pausas. `generate_voice` ahora recorta el silencio de cada frase (`_trim_silence`) y la pausa la fija solo `voice_pause`; usa 0.35 por defecto en reels (nunca >0.4 salvo motivacional contemplativo). No aceleres la voz con rubberband (suena rara): acorta pausas. `inspeccionar_video` avisa "Ritmo lento" si se pasa.

- REGLA (usuario): hay 3 voces en `voice/` (muestra.wav = la primera, muestra_grave.wav = la segunda grave, muestra_3.wav = la tercera, grabada el 15-dic). SIEMPRE preguntar con AskUserQuestion que voz usar CADA VEZ que se pide un video o tanda, aunque marca.md tenga `Voz:` (eso es solo un valor sugerido, no una respuesta). Solo se omite la pregunta si el usuario ya nombro la voz en ese mismo pedido. Nunca subir `voice/`.

- DATO: el logo oficial de Kuramente se saco de https://kuramente.com/logo.png (azul, fondo transparente). Va sobre una tarjeta blanca (`out_*/logo_kuramente.png`) porque azul sobre fondo oscuro no se lee. Usalo como imagen en la escena final de todo video de Kuramente (prop `image`, w 860) en vez del texto "KURAMENTE".

- OPTIMIZACION (el usuario pidio que los videos tarden menos): un re-render por cambiar UNA frase tardaba 10m50; ahora ~3m20. Que se hizo y que NO deshacer:
  1) cache de voz POR FRASE (`~/.shortforge/voicecache/chunks`): al editar el guion solo se regenera la frase cambiada; 2) modelo Chatterbox y Whisper se cargan UNA vez por proceso;
  3) Whisper con cache por audio (`~/.shortforge/whispercache`, se siembra tras mute_artifacts: antes transcribia 2-3 veces el mismo audio); 4) TTS con 3 reintentos (antes 6);
  5) stickman: `layer.reduce(SS)` en vez de LANCZOS y actores dibujados directo (0.26 -> 0.11 s por cuadro); 6) escenas largas primero en el pool; 7) hoja de fotogramas con `-ss` ANTES de `-i` (20 s -> 2 s);
  8) codificado final `faster`/crf 21. REGLA: para iterar sobre un video NO cambies parametros de voz (exaggeration, cfg, pause) ni la muestra: invalidan la cache. Un video NUEVO sigue gastando 4-6 min en la voz (CPU, 4 nucleos): no renderices dos a la vez.

- OPCION de velocidad de voz (NO activada por defecto, la voz original no se toca sin permiso): `voice_steps` en la spec (o env SHORTFORGE_CFM_STEPS) = pasos del decodificador de Chatterbox. 10 = original; 6 = ~23 % mas rapido; 4 = ~35 %. Misma transcripcion, distancia espectral pequena, pero NO se puede juzgar a oido sin el usuario: solo activar si el usuario lo aprueba tras escuchar la comparacion.
- TRUCO sin costo: usa EXACTAMENTE la misma frase de cierre/CTA en todos los videos de una marca (misma voz y parametros): la cache por frase la reutiliza y ahorra ~20 s por video.

- REGLA (usuario): "deberias preguntarme opciones de videos tambien". Antes de producir, SIEMPRE ofrece opciones con AskUserQuestion: tipo (gancho / trend viral / educativo / humor) -> 3-4 ideas de `opciones_video` (galeria) -> voz. Para ganchos hay muchas formulas ademas de "Tienes que dejar de..." (Nadie te dice que, El error que, Si eres X, 3 senales, POV, Ojala alguien me hubiera dicho, Cuanto te cuesta, etc.); para educativos ofrece temas de la galeria con su dato verificado; marca como "(VERIFICAR)" los que necesitan confirmar datos en la web de la marca. Mantén la galeria al dia (nuevas ideas/trends -> `galeria/galeria.json`).

- ANALISIS DE VISTAS (cuenta kuramente.pe, 10 seguidores, 8 posts a 18-dic): los videos con la portada = fotograma suelto SIN texto (23 a 142 vistas) rindieron menos que los de portada con titulo grande y gancho en pregunta ("¿Cuantos pacientes perdiste?" 193; "Tu consulta, sin papelitos" 150). Dentro de los stickman: humor relatable (K1 hus 142, K2 'Nadie' 133) > promo de funciones/referidos (R1 23, K3 importar 35, R2 75). Muestra pequena: no es concluyente, pero guia. REGLAS: 1) toda portada lleva TITULO grande (`cover_title`, se genera con portada limpia desde la 1a escena); 2) subtitulos quemados SIEMPRE (`"subtitles": true`; la mayoria mira sin sonido); 3) para ganar seguidores: gancho de problema/pregunta + valor guardable + cierre con "Sigueme" + pregunta para comentarios (+37 % comentarios segun Metricool), no pitch de producto; 4) marca solo al final.
- DATO: `reel.build` + `director.check(kw["segments"])` permiten validar un spec SIN renderizar (evita perder minutos con un rechazo del director). Hazlo antes de lanzar un lote.
- DATO: el sitio publico kuramente.com tiene la lista oficial de funciones (soluciones, FAQ, planes): usarla como fuente de verdad para guiones de Kuramente. Capturas en `out_kura/web/` (movil 430 px, hechas con Playwright); la app esta tras login: para pantallazos reales de la app pedirlos al usuario. Prop `shot` del stickman = pantallazo con scroll dentro de un marco de celular.

- REGLA (usuario): "falta un especialista en thumbnails ... que jale el ojo". Hay `miniaturas.py` + agente `short-miniaturas` (receta: titular gigante blanco/amarillo, cara enorme con emocion, tarjeta con un dato o chat, flecha roja, fondo saturado con brillo, logo chico). Las miniaturas sin esa receta (fotograma suelto, o titulo pequeno sobre el fotograma) NO se entregan. Ejemplos del usuario: caras exageradas + titulo en 2-3 lineas + metrica en tarjeta + flecha.

- REGLA (usuario): "esto de las preguntas deberia estar en el MCP + todas las mejoras para crear nuevos videos" y "cambia la animacion, es lo mismo para todo". HECHO EN EL MCP (no solo en reglas): `make_reel`/`batch_videos` exigen `briefing`; `preguntas_video` genera la serie de preguntas; `opciones_video('animaciones', tema=...)` sugiere estilos (menos usados primero); `validar_reel` revisa sin renderizar; `batch_videos` avisa si repites estilo; el historial guarda el `estilo`; el stock descarta pantallas verdes/siluetas; cada reel genera su miniatura; los videos `formato:"test"` no ensucian el historial. Los 5 estilos distintos probados en una tanda: chain-reaction, pixel-game, stock+texto cinetico, papercut, cross-section (+ phone mockup y art por escena).
- DATO: clips de stock: previsualiza SIEMPRE el primer fotograma (ffmpeg -ss 1) antes de usarlo; busquedas como 'smartphone night notification' devolvieron un bosque y 'therapist office conversation' una pantalla verde. Busquedas concretas ('woman looking at smartphone', 'doctor writing notes desk') funcionan.
- DATO: no encolar varios renders a la vez (la voz usa los 4 nucleos); el historial se ensucia con videos de prueba: usa `"formato":"test"`.

- DATO (animaciones): chain-reaction: etiquetas de MAX ~14 caracteres (largas se solapan: 'El paciente espera' salio 'El papera'); badge/labels: la fuente no trae glifos como ✔ (sale un cuadro 'NO GLYPH'): usa texto; papercut/otros motores que dibujan su propio texto: poner `"subtitles": false` o el subtitulo se encima; pixel-game agrega una pantalla de inicio (ritmo ~2.0 palabras/s, 32 % de pausas): usalo solo en una parte del video; TTS a veces repite una frase ('hace un ano, hace un ano'): re-escribe esa frase (cambia el texto: la cache por frase guarda tambien el glitch).

- REGLA (usuario, 19-dic): 3 problemas: (1) tarda demasiado; (2) "deberias darme como pregunta previa aprobar el guion tambien, tus guiones parecen hechos por un analfabeta"; (3) "necesito mas opciones de arte" (referencias: 3D de bloques tipo Roblox con carteles absurdos, mundos low-poly con objeto gigante, blobs planos con titulo a mano, cuarto pixel-art con barra de vida, 3D educativo con tarjeta, subtitulos de UNA palabra). HECHO: guion aprobado en el briefing + `brief_guion` + `guion_checklist`; verificacion automatica de la voz (Whisper por frase: reintenta si se repite/come palabras, ya no re-renderizo a mano); `tiempo_estimado_min` en `validar_reel`; estilo `mundo3d` y `subs_palabra`. PENDIENTE (ver galeria animaciones_faltan): blobs planos, cuarto pixel-art, 3D arriba + tarjeta abajo, sincronia de labios.
- LIMITE HONESTO DE VELOCIDAD: la voz clonada en CPU (4 nucleos) cuesta ~3.3 s por palabra nueva: un video de 35 s tarda ~6 min la 1a vez; en una maquina con GPU (el MCP usa cuda/mps solo) baja a segundos. Opciones: videos de 30 s, `voice_steps` 6 (-25 %, aprobar a oido), re-renders baratos gracias a la cache por frase.
- (mundo3d) Los ojos/boca de la cara se perdian de lado: el orden de dibujado (painter) los mandaba detras de la cara de la cabeza. Los quads de cara ahora llevan `sesgo` de profundidad. Revisar siempre un fotograma por escena antes de entregar (agente `short-calidad`).
