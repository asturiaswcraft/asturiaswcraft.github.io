"""Temáticas de los eventos para la nube de palabras de catalog.html.

Cada tema tiene una expresión regular que se busca en el título (pesa más) y en la
descripción del evento. Para añadir un tema nuevo basta con añadir una línea.
"""

from __future__ import annotations

import re

# (etiqueta, grupo, patrón). Los patrones no distinguen mayúsculas.
# El grupo decide el color de la etiqueta en la nube: ia, infra, codigo, proceso,
# negocio, personas, formatos o hacer.
TEMAS: list[tuple[str, str, str]] = [
    ("IA", "ia", r"\bIA\b|inteligencia artificial|\bLLM|copilot|\bagentes?\b|\bprompt"),
    ("DevOps", "infra", r"devops"),
    ("Platform Engineering", "infra", r"platform ?engineering|equipos de plataforma"),
    ("Kubernetes", "infra", r"kubernetes|\bk8s\b"),
    ("Cloud", "infra", r"\bcloud\b|\bclouds\b|\bAWS\b|\bnube\b"),
    ("Arquitectura", "codigo", r"arquitectur"),
    ("DDD", "codigo", r"bounded context|domain[- ]driven|\bDDD\b"),
    ("Agilidad", "proceso", r"\bágil|\bagile|scrum|iterativ|incremental"),
    ("Código limpio", "codigo", r"boy ?scout|refactori|clean code|código limpio|calidad del código"),
    ("Testing", "codigo", r"\btesting\b|\btests?\b|\bTDD\b"),
    ("Frameworks", "codigo", r"framework|migraci"),
    ("Videojuegos", "hacer", r"videojueg|mini ?juegos|\bgames?\b"),
    ("Hackathon", "hacer", r"hackat|space ?apps|\bNASA\b"),
    ("Emprendimiento", "negocio", r"emprend|startup"),
    ("Negocio", "negocio", r"ventaja competitiva|difícil de copiar|modelo de negocio"),
    ("Liderazgo", "negocio", r"\bCTO\b|liderazgo|\blíder"),
    ("Producto", "negocio", r"\bproducto\b|product manag"),
    ("Logística", "negocio", r"logístic"),
    ("Finanzas personales", "negocio", r"finanz|money 101|jubilaci"),
    ("Psicología", "personas", r"psicolog|burnout|salud mental|desgaste"),
    ("Hablar en público", "personas", r"hablar en público|chárlame|oratoria"),
    ("Soft skills", "personas", r"soft ?skills|comunicación"),
    ("Comunidad", "formatos", r"construyendo una comunidad|comunidades"),
    ("Networking", "formatos", r"speed networking|networking"),
    ("Open Space", "formatos", r"open ?space"),
    ("Lean Coffee", "formatos", r"lean coffee"),
    ("Fishbowl", "formatos", r"fishbowl"),
    ("Lightning talks", "formatos", r"lightning"),
    ("Retrospectivas", "proceso", r"retro(spectiva|hoot)"),
    ("Diseño de sistemas", "codigo", r"diseñ(ar|o) para|sistemas críticos|nuclear"),
    ("Open source", "hacer", r"open source|código abierto"),
]

PESO_TITULO = 3
PESO_DESCRIPCION = 1


def puntuar(eventos: list[tuple[str, str]]) -> list[tuple[str, int]]:
    """eventos: (título, descripción). Devuelve (tema, puntos) de mayor a menor."""
    puntos: dict[str, int] = {}
    for titulo, descripcion in eventos:
        # "Oviedo Emprende" es el nombre del espacio, no una temática
        descripcion = re.sub(r"oviedo ?emprende\S*", "", descripcion or "", flags=re.I)
        for etiqueta, _grupo, patron in TEMAS:
            if re.search(patron, titulo, re.I):
                puntos[etiqueta] = puntos.get(etiqueta, 0) + PESO_TITULO
            elif re.search(patron, descripcion or "", re.I):
                puntos[etiqueta] = puntos.get(etiqueta, 0) + PESO_DESCRIPCION
    return sorted(puntos.items(), key=lambda kv: (-kv[1], kv[0]))


GRUPO = {etiqueta: grupo for etiqueta, grupo, _ in TEMAS}
