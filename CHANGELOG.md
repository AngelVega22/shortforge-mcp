# Cambios

## Voz y audio
- La muestra de voz se limpia sola antes de clonar (ruido, clics, siseo, silencios) y hay una herramienta `limpiar_voz`.
- La voz de la mezcla pasa por un filtro suave anti-ruido y anti-siseo.
- `voice_pitch` / `voice_speed` cambian el tono y la velocidad de la voz conservando el timbre.
- La voz generada se revisa por trozos: si el final se corta en seco o el modelo balbucea de mas, se reintenta con otra semilla.
- Los trozos de texto para el TTS se parten sin cortar palabras (antes muchas frases cortas seguidas se fusionaban en un trozo gigante).
- Dominios y simbolos se escriben como se pronuncian ("kuramente punto com").
- La ultima palabra del subtitulo dura hasta que termina la voz.
- Ya no se usa como musica de fondo un audio de la carpeta que contenga voz hablada (causaba oir dos voces a la vez).

## Video
- Nuevas animaciones: `cross-section` (corte transversal) y `zack-d-films` (persona animada, personalizable con `personaje`).
- `compose_video` acepta segmentos `scene` y `say`: cada escena dura lo que tarda su frase en la voz real.
- Videos mas livianos (maximo 6 Mbps).

## Guion
- `short-guionista` reescrito: estructuras, reglas de gancho, plan de escenas y ficha de marca (`examples/marca_kuramente.md`).

## Calidad
- `tests/unit.py` y GitHub Actions (`.github/workflows/test.yml`).

## Sin publicar
- Limpieza de voz con RNNoise (`clean_voice`, `polish_voice`): menos ruido de fondo y eco en la voz clonada.
- `arte.py`: fondos ilustrados (`noche`, `papeles`, `paisaje`) usables con `layout: "art"` o `art` en escenas phone/logo.
- `publicar.py` + herramienta `publicar_video`: portada propia (9:16 y 3:4), descripcion, hashtags e instrucciones de subida; se genera sola tras cada video (`publicar` en la respuesta, archivo `*_publicar.md`). Subagente `short-publicador`.
- Sin destello blanco en el primer fotograma (salia como miniatura lavada).
- Subagente `short-director` (director creativo) y `director.py`: regla 'lo que dices es lo que se ve'; `compose_video` rechaza guiones visuales incoherentes antes de generar la voz.
- Artes de UI para explicar la migracion: `importar`, `vista_previa`, `deshacer`.
- README: tutorial paso a paso con imagenes, uso con otras IAs/clientes MCP y sin MCP; `cli.py check` y `cli.py compose`.
- Ventana (launcher): pestanas Crear / Conectar IA / Ayuda, miniatura del resultado, boton de descripcion, opcion 'Otra IA'.
- Regla viral del director: problema primero, la marca solo en las ultimas 2 escenas (director.py la aplica).
- Artes del problema con paleta propia: chat, fuga, reloj, recepcion, espera (para que cada escena se vea distinta).
- Subagente `short-tendencias` (valida trends vigentes y que el guion respete su formula) + ficha `examples/tendencias/huss_huss_huss.md`; `short-guionista` con modo trend (historia con personaje, escalada y remate).
- Escenas stickman 2D (`stickman.py`), efecto `hus`, `sfx` por segmento, `voice_exaggeration`/`voice_cfg`, Whisper por ffmpeg (subtitulos sincronizados), entrega obligatoria de archivos al chat.
- Subagente `short-critico` (critico de guion/humor: logica comica, reconocible, escalada, giro, callback) y orden de revision guionista -> critico -> tendencias -> director.
- Reel de 1 minuto (guia en `short-guionista`), musica de fondo sintetizada (`scenes.groove`) mezclada baja, objetos stickman nuevos (letrero, telefono con cable, palomas, pan, flecha, gorro de chef).
- `make_reel`, `batch_videos`, `catalogo_reels` (+ `cli.py reel|batch|catalogo`): reels declarativos con fondos de stock (Pexels/propios) o animados por codigo (olas, cerebro, estrellas, amanecer, particulas, ciudad, lluvia), frase animada, stickman encima, musica a elegir (sintetizada o tuya) y voz opcional.
- `musica.py`: estilos motivacional, epica, calma, lofi (ademas de upbeat/dark). `layers.py`: capas de fondo + texto.
- Cache de voz (misma frase y ajustes no se regenera). `compose_video`: `subtitles`, `music="none"`, muestra de voz por defecto tambien en la sincronia por frase.
- Subagente `short-productor` (tanda diaria de 3 videos, calendario), formatos nuevos en `short-guionista`, direccion de stock/musica en `short-director`.
- Stock con varios proveedores: Pixabay (nuevo, `set_stock_key`) y Pexels; sin claves, clips propios o fondos animados.
- `inspeccionar_video` / `cli.py ver` + skill `ver-video` + `inspeccion.py`: inspeccion LOCAL de cada video (hoja de fotogramas, espectrograma, transcripcion, ruidos, LUFS, marca), automatica en `compose_video`/`make_reel`. Sin APIs externas.
- `historial.py` + `historial_contenido.json`: el MCP rechaza guiones/ganchos/trend+tema repetidos y registra cada video nuevo. Props stickman: cuaderno de citas. Pistas: sneaky snitch, wallpaper, bossa antigua.
