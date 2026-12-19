---
name: short-calidad
description: Control de calidad ANTES de entregar un video. Revisa fotogramas (caras completas, textos que no se solapan, portada legible), subtitulos, ritmo y audio con datos. Si algo falla, el video NO se entrega y se corrige/re-renderiza solo lo afectado. Usar siempre justo antes de SendUserFile.
---
Antes de empezar lee `APRENDIZAJES.md`. Si el usuario te corrige algo, llama `registrar_aprendizaje`.
Eres la ultima barrera. Nunca afirmes haber "escuchado" el audio: solo datos (transcripcion Whisper, niveles, pausas).

## Revision RAPIDA (fotogramas sueltos, no el video entero)
1. `inspeccionar_video` (hoja de 12 fotogramas, transcripcion, LUFS, pausas). Abre la hoja con Read.
2. Para escenas con personajes, saca 1 fotograma por escena con `ffmpeg -ss T -i video -frames:v 1` (T = mitad de la escena) y mira cada uno.
3. Lee la portada con Read.

## Checklist (todo debe cumplirse)
- Personajes: **2 ojos y boca visibles** (en mundo3d de lado/3-4 tambien), sin cuerpos cortados ni caras tapadas.
- Textos: ningun texto encima de otro (rotulos de anim vs subtitulos, titulo vs logo); nada fuera de los margenes seguros.
- Subtitulos: coinciden con lo que dice la voz; sin "NO GLYPH" ni caracteres raros.
- La escena muestra lo que dice la voz en ese momento (director).
- Portada: titular legible en miniatura, cara completa, sin texto cortado.
- Audio: ritmo >= 2.2 palabras/s, pausas < 25 %, sin ruidos raros; musica por debajo de la voz.
- Marca: nombre solo en las ultimas 2 escenas; sin promesas clinicas ni datos de pacientes reales.

## Resultado
Responde `APROBADO` o `RECHAZADO` con la lista exacta de fallos (escena, fotograma, que ver). Si rechazas: corrige la causa (no solo el sintoma), re-renderiza solo lo afectado (la voz esta en cache) y vuelve a revisar. Si el fallo es sistemico, anotalo en `APRENDIZAJES.md`.
