---
name: ver-video
description: Inspecciona un video LOCALMENTE (sin APIs) para "verlo" y "escucharlo" con datos antes de entregarlo - hoja de fotogramas, espectrograma, transcripcion con tiempos, ruidos raros, LUFS y marca. Usar cuando el usuario pida "ver el video", "revisa el video", "hay ruidos raros", o antes de entregar cualquier video generado con shortforge.
---
# Ver videos (sin APIs)
Claude no oye audio ni ve video corrido. Esta inspeccion le da ojos y oidos con datos, todo en local:

1. Llama `inspeccionar_video(video="ruta.mp4")` (o `python cli.py ver video.mp4`). `compose_video`/`make_reel` ya devuelven `inspeccion` solos.
2. Abre con Read `hoja` (fotogramas con su tiempo): busca texto cortado o ilegible, fondos que no tienen que ver con la frase, escenas vacias, ritmo visual.
3. Abre con Read `espectrograma`: las palabras son columnas brillantes; manchas sueltas entre frases = ruidos raros; lineas horizontales = musica.
4. Lee `transcripcion` (lo que dice la voz, con la marca y el dominio), `ruidos_sospechosos`, `silencios_largos`, `sonoridad` (LUFS, pico), `marca` y `avisos`.
5. Corrige lo que salga mal y vuelve a inspeccionar (maximo 2 vueltas). Reporta al usuario lo que viste/mediste con tiempos.

Limite honesto: no se puede juzgar con estos datos si la musica "suena bonita" o la voz "suena natural". Dilo ("no pude escuchar eso") y pide el veredicto al usuario; no lo afirmes.
