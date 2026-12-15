---
name: ver-video
description: Ve Y ESCUCHA un video (imagen, audio, texto en pantalla) con Gemini para revisarlo antes de entregarlo. Usar cuando el usuario pida "ver el video", "revisa el video", "escucha el audio", "hay ruidos raros", o antes de entregar cualquier video generado con shortforge.
---
# Ver videos con Gemini
Claude no puede escuchar audio ni ver video completo; Gemini si. Usa la herramienta MCP `analizar_video(video)` (o `python cli.py ver video.mp4`).

1. Llama `analizar_video(video="ruta.mp4")` sin pregunta: hace la revision completa (voz, ruidos, pronunciacion de la marca, ritmo, musica, imagen, mensaje, gancho y cierre).
2. Para algo puntual pasa `pregunta="¿hay ruidos entre 0:20 y 0:30?"`.
3. Aplica los cambios que pida y vuelve a revisar (maximo 2 vueltas). Reporta al usuario lo que Gemini OIGO y VIO, con tiempos, y marca lo que no se pudo comprobar.
4. Si devuelve error de clave: la clave gratis se crea en https://aistudio.google.com/apikey y se guarda con `set_gemini_key` (queda en `~/.shortforge.json`, nunca en el repo) o en la variable `GEMINI_API_KEY`.

Regla: Gemini es un revisor, no la verdad absoluta; si discrepa con medidas objetivas (LUFS, espectrograma, Whisper), dilo y decide con datos.
