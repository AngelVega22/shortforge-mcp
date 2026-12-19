# Plan para eliminar los errores recurrentes (shortforge-mcp)

Errores que se repitieron en esta tanda y su causa real, con la barrera que los corta.

| # | Error recurrente | Causa real | Barrera (quién la aplica) | Estado |
|---|---|---|---|---|
| 1 | Sonidos raros / balbuceo en la voz ("Destomo va", "TEM, hasta", ruido al final) | El TTS genera ruido en bordes de trozos; Whisper por porcentaje lo deja pasar; el aviso de `inspeccionar` se leyó pero no bloqueó | (a) verificación de bordes por trozo (hecha); (b) fundido de salida de 0,5 s en TODO video (hecho, `engine.py`); (c) `puerta_calidad`: cualquier "ruido entre frases" o marca mal dicha bloquea la entrega | hecho |
| 2 | La marca sale mal dicha ("Encuramente", "Enculamente", "Concuramente") | "En/Con Kuramente" se funde en una sola palabra | Guion: nunca abrir frase con "En/Con Kuramente"; `guion_checklist` avisa; `puerta_calidad` busca esas variantes en la transcripción | hecho |
| 3 | La imagen no muestra lo que dice la voz (captura equivocada, texto cortado, solapes) | Capturas elegidas "de memoria"; sin inventario | `out_kura/web/INDEX.json`: qué muestra cada captura; `validar_reel` rechaza una captura si el tag `muestra` no está en su índice; textos de enemigos/etiquetas con tope de ancho | hecho (índice) |
| 4 | Repetir animaciones/temas y decir "es nuevo" sin comprobarlo | Reutilicé motores viejos y no comparé con el historial antes de afirmar | Regla: no afirmo "no repite" sin correr `validar_reel`; el estilo nuevo se registra en `galeria` con `usado_en`; la tanda se valida completa ANTES de proponerla | hecho |
| 5 | Entregar sin revisar (V8 con aviso de ruido) | Revisión manual y apurada | `short-calidad` + `puerta_calidad` son el único camino a `SendUserFile`; si falla, se corrige y se re-renderiza solo lo afectado | hecho |
| 6 | Tardar demasiado / trabajo perdido | (a) la máquina de la sesión se reinicia al quedar inactiva y mata los renders; (b) borré salidas recién hechas; (c) re-renders completos por arreglos que eran solo de audio | (a) no terminar el turno con un render en curso y guardar estado en `tanda_estado.json` para reanudar; (b) nunca borrar salidas: renombrar a `_viejo/`; (c) arreglos de audio con post-proceso (`.postfade.sh`, segundos) en vez de re-render | parcial |
| 7 | Preguntas sueltas en el chat en vez de AskUserQuestion | Costumbre | Regla de CLAUDE.md: toda decisión del usuario va por AskUserQuestion | ya en reglas |
| 8 | Cambiar el guion aprobado sin decirlo | Arreglos de pronunciación | Todo cambio de texto tras la aprobación se avisa en el mensaje de entrega con el antes/después | regla |

## Cómo se comprueba que funciona
1. `python cli.py puerta video.mp4` devuelve `ok:false` con la lista de fallos si hay ruido entre frases, marca mal dicha, ritmo < 2,2 pal/s o pausas > 25 %.
2. `tests/unit.py` cubre `puerta_calidad` y el índice de capturas.
3. Cada tanda empieza con `validar_reel` de TODOS los specs y termina con `puerta` de todos los videos; solo entonces se entrega.

## Lo que no puedo prometer
- No puedo oír el audio: la puerta usa transcripción, niveles y ruido entre frases. Lo que Whisper no detecte puede pasar.
- El render sigue siendo lento por la voz en CPU (sin GPU). Estas barreras evitan repetirlo, no lo aceleran.
