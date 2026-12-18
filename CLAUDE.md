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
