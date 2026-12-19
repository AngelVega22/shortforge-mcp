"""Equipo de marketing: plan de crecimiento realista (seguidores y vistas) para una cuenta pequena.

plan_semana() NO promete resultados: calcula cuantas vistas y cuanto gasto exigiria una meta con supuestos explicitos y propone el plan diario."""
import math

# Supuestos (EDITABLES y a validar con Instagram Insights): % de espectadores que terminan siguiendo la cuenta tras ver un reel
CONVERSION = {"pesimista": 0.002, "normal": 0.006, "optimista": 0.015}
COSTO_SEGUIDOR_USD = {"bajo": 0.15, "medio": 0.40, "alto": 1.00}  # pauta pagada: rango tipico a VALIDAR con una prueba de US$20


def plan_semana(marca="kuramente", seguidores=12, meta_seguidores=10000, meta_vistas=50000, dias=7, presupuesto_usd=0, videos_por_dia=2):
    nec = max(meta_seguidores - seguidores, 0)
    escen = {k: {"vistas_necesarias": int(nec / v), "reels_necesarios_a_50k": math.ceil(nec / v / 50000)} for k, v in CONVERSION.items()}
    paid = {k: round(nec * v, 0) for k, v in COSTO_SEGUIDOR_USD.items()}
    organico_reels = dias * videos_por_dia
    realista_seg = {k: int(meta_vistas * v) for k, v in CONVERSION.items()}  # lo que dejaria UN reel de meta_vistas
    meta_ok = nec <= 600
    veredicto = ("La meta es alcanzable con contenido + alianzas." if meta_ok else
                 f"Llegar a {meta_seguidores:,} seguidores en {dias} dias desde {seguidores} NO es realista solo con contenido organico: "
                 f"con {CONVERSION['normal'] * 100:.1f} % de conversion harian falta ~{escen['normal']['vistas_necesarias']:,} vistas (~{escen['normal']['reels_necesarios_a_50k']} reels de 50 mil). "
                 f"Lo realista: 1 reel de {meta_vistas:,} vistas deja ~{realista_seg['pesimista']}-{realista_seg['optimista']} seguidores. Para acelerar hay que sumar alianzas y pauta (US${paid['bajo']:,.0f}-{paid['alto']:,.0f} para toda la meta, rango a validar).")
    pilares = [
        {"pilar": "Historia absurda con personajes (3D de bloques)", "objetivo": "COMPARTIDOS y alcance a no seguidores", "por_dia": "1", "gancho": "ley/cartel/objeto absurdo + giro"},
        {"pilar": "Lista guardable para psicologos", "objetivo": "GUARDADOS y confianza", "por_dia": "1", "gancho": "El error de... / 3 senales de... / Ojala me hubieran dicho"},
        {"pilar": "Humor relatable (stickman/pixel/trend)", "objetivo": "COMENTARIOS y seguidores", "por_dia": "0-1", "gancho": "trend vigente adaptado"}]
    dia = [{"dia": i + 1, "publicar": ["19:00-21:00 Lima: reel principal", "13:00 Lima: segundo reel"][:videos_por_dia],
            "tareas": ["15 min antes: responder y fijar comentario con pregunta", "30 min despues: comentar en 10 cuentas de psicologos/colegios/universidades (comentarios utiles, no spam)",
                       "Historias: encuesta o caja de preguntas con el tema del reel", "Revisar Insights a las 24 h: retencion 3 s, vistas, compartidos, seguidores ganados"]} for i in range(dias)]
    return {"marca": marca, "punto_de_partida": {"seguidores": seguidores}, "meta": {"seguidores": meta_seguidores, "vistas": meta_vistas, "dias": dias},
            "veredicto_realista": veredicto, "escenarios_organicos": escen, "pauta_estimada_usd_para_meta_completa": paid,
            "una_meta_realista": {"seguidores_en_la_semana": "150-600 con 2 reels/dia + alianzas", "vistas": "1 reel de 50k es posible pero no controlable (varianza alta); apunta a que el 20 % de los reels pase 10k"},
            "pilares": pilares, "cadencia": f"{videos_por_dia} reels/dia x {dias} dias = {organico_reels} reels (mismo video tambien en TikTok, Facebook y Shorts)",
            "dias": dia, "presupuesto_usd": presupuesto_usd,
            "pauta": ("Con presupuesto: US$5-10/dia impulsando SOLO los 2 reels con mas retencion; publico psicologos/terapeutas/coaches de Peru; meta 'visitas al perfil'/'seguidores'; prueba de US$20 para medir costo por seguidor antes de escalar."
                      if presupuesto_usd else "Sin presupuesto: prioriza alianzas y comentarios; sugiere una prueba de pauta de US$20 para medir costo por seguidor."),
            "prohibido": ["comprar seguidores/vistas/likes o bots", "comentarios falsos o testimonios inventados", "datos o historias reales de pacientes", "promesas clinicas o de ingresos"],
            "equipo": ["short-estratega-crecimiento", "short-analista-metricas", "short-copy-hooks", "short-community-manager", "short-alianzas", "short-pauta"]}
