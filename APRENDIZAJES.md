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
- ERROR: la misma voz para todo. REGLA: los motivacionales usan la voz mas grave (`voice/muestra_grave.wav`, `voice_sample` del spec);
  trends/memes y datos la voz normal. Las muestras viven en `voice/` y NUNCA se suben a git.

## Guion y humor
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

## Stock
- ERROR: un reel con stock salio con fondos animados (la busqueda fallo por red) y casi lo entrego asi sin avisar. REGLA: revisa `reel.fondos[].fuente` del
  resultado; si dice AVISO/animado habiendo pedido stock real, reintenta antes de entregar o dilo claramente. `reel.resolve_bg` reintenta 2 veces.

## Audio
- ERROR: musica a 17 dB bajo la voz (no se oia) y efectos muy fuertes. REGLA: musica con voz `music_volume` 0.22-0.30 (~10 dB bajo la voz); sfx 0.08-0.15.
  Comprueba `voz_sobre_musica_db` del resultado.

## Seguridad y repo
- ERROR (evitado): claves de API en el repo. REGLA: claves en `~/.shortforge.json` o variables de entorno, nunca en archivos versionados;
  `tests/unit.py` falla si ve algo con forma de clave. Nunca subir `voice/` ni `.wav` con la voz del usuario.
- El usuario quiere todo en `main` (sin PR) cuando lo pide explicitamente.
