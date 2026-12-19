# shortforge-mcp - reglas del proyecto
- Habla en espanol con el usuario.
- Lee `APRENDIZAJES.md` al empezar cualquier trabajo y respetalo; cuando el usuario corrija un error, llama `registrar_aprendizaje`
  (o agrega la entrada a mano) en la misma sesion para que no se repita.
- Nunca subas `voice/`, `.wav` con voces ni claves (`~/.shortforge.json`). No crees PRs salvo que lo pidan.
- Entrega SIEMPRE los videos en el chat (SendUserFile): video + portada + `_publicar.md`.
- Python con `mcp<2`. Pruebas: `python tests/unit.py`.
- Flujo de guion: short-guionista -> short-critico -> (short-tendencias) -> short-director; tanda diaria con short-productor.
- Commits terminan con `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Antes de escribir un guion mira `historial_contenido.json`: NO repitas temas, trends, ganchos ni guiones ya usados/publicados.
- Hay 3 voces en `voice/` (muestra, muestra_grave, muestra_3). PREGUNTA al usuario que voz usar cada vez que te pida un video o tanda (aunque marca.md tenga `Voz:`), salvo que la nombre en ese pedido.
- ANTES de escribir un guion ofrece OPCIONES con AskUserQuestion (no elijas tu solo): 1) tipo de video (gancho tipo "Tienes que dejar de...", trend viral, educativo o humor/historia); 2) 3-4 ideas concretas sacadas de `opciones_video(tipo, marca)` (galeria en `galeria/`: solo lo que aun no se uso); 3) la voz. Si el usuario ya nombro el gancho/tema/voz, no se lo repitas.
- `galeria/galeria.json` es la galeria de ganchos, trends y temas educativos por marca. Al terminar un video nuevo se registra en `historial_contenido.json` y deja de ofrecerse. `short-tendencias` refresca los trends desde https://virlo.ai/trends. Regenera la vista legible con `python galeria.py` (galeria/GALERIA.md).
- Miniaturas: el agente `short-miniaturas` y `miniaturas.py` generan portadas con titular gigante + cara + tarjeta + flecha. Toda portada nueva pasa por ahi (automatico en make_reel) y se revisa con Read antes de entregar.
- Calidad: ANTES de SendUserFile pasa el agente `short-calidad` (fotogramas sueltos: caras con 2 ojos, textos sin solaparse, portada legible, ritmo). Si falla, no se entrega: se corrige y re-renderiza solo lo afectado.
- Marketing: gerente `short-gerente-marketing` + equipo (estratega, benchmarking, seo-social, copy, community, alianzas, pauta, analista). Playbook en `marketing/PLAYBOOK.md`, benchmark en `marketing/BENCHMARK.md`. Sin seguidores comprados, bots, comentarios falsos ni promesas clinicas.
- EL MCP EXIGE LAS PREGUNTAS: `make_reel`/`batch_videos` devuelven error si el spec no trae `briefing` (idea, estilo, momento, voz) y `estilo` (id de galeria/animaciones). Flujo por CADA video (tambien el prompt MCP `nuevo_video`): `preguntas_video` -> AskUserQuestion (idea -> estilo de animacion distinto al anterior -> que debe HACER la animacion, sugiriendo momentos -> voz/duracion) -> guion -> `validar_reel` (sin renderizar) hasta ok -> `make_reel` -> `inspeccionar_video` -> entregar video + portada + _publicar.md. Nunca repitas el estilo de animacion del video anterior; sugiere cosas.
- Estilos por escena en `make_reel`: `anim` (chain-reaction, pixel-game, cross-section, papercut, money-split, zack-d-films), `estilo:"phone"` (pantallazo con scroll), `estilo:"art"`, stock + texto cinetico, stickman+graficos. Catalogo y lo que falta construir: `galeria/GALERIA.md`.
- GUION APROBADO ES PARTE DEL BRIEFING: tras las 4 preguntas (idea, estilo, que hace, voz) llama `brief_guion`, escribe 3 borradores, validalos con `guion_checklist` (>=70) y muestralos COMPLETOS al usuario con AskUserQuestion; `briefing.guion_aprobado=true` solo si aprobo uno. Guiones hablados, concretos, sin lenguaje de folleto (ver `galeria/galeria.json` > `guion`).
- Estilo `mundo3d` (bloques tipo Roblox, `mundo3d.py`) y `subs_palabra:true` (subtitulo de una palabra) vienen de las referencias del usuario (`galeria` > `referencias`). `validar_reel` devuelve `tiempo_estimado_min`: avisalo antes de renderizar.
