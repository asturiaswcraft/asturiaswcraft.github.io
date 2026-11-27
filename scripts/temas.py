"""Temáticas de los eventos para la nube de palabras de carteles.html.

Cada tema tiene una expresión regular que se busca en el título (pesa más) y en la
descripción del evento. Para añadir un tema nuevo basta con añadir una línea.
"""

from __future__ import annotations

import re

# (etiqueta, patrón). Los patrones no distinguen mayúsculas.
TEMAS: list[tuple[str, str]] = [
    ("IA", r"\bIA\b|inteligencia artificial|\bLLM|copilot|\bagentes?\b|\bprompt"),
    ("DevOps", r"devops"),
    ("Platform Engineering", r"platform ?engineering|equipos de plataforma"),
    ("Kubernetes", r"kubernetes|\bk8s\b"),
    ("Cloud", r"\bcloud\b|\bclouds\b|\bAWS\b|\bnube\b"),
    ("Arquitectura", r"arquitectur"),
    ("DDD", r"bounded context|domain[- ]driven|\bDDD\b"),
    ("Agilidad", r"\bágil|\bagile|scrum|iterativ|incremental"),
    ("Código limpio", r"boy ?scout|refactori|clean code|código limpio|calidad del código"),
    ("Testing", r"\btesting\b|\btests?\b|\bTDD\b"),
    ("Frameworks", r"framework|migraci"),
    ("Videojuegos", r"videojueg|mini ?juegos|\bgames?\b"),
    ("Hackathon", r"hackat|space ?apps|\bNASA\b"),
    ("Emprendimiento", r"emprend|startup"),
    ("Negocio", r"ventaja competitiva|difícil de copiar|modelo de negocio"),
    ("Liderazgo", r"\bCTO\b|liderazgo|\blíder"),
    ("Producto", r"\bproducto\b|product manag"),
    ("Logística", r"logístic"),
    ("Finanzas personales", r"finanz|money 101|jubilaci"),
    ("Psicología", r"psicolog|burnout|salud mental|desgaste"),
    ("Hablar en público", r"hablar en público|chárlame|oratoria"),
    ("Soft skills", r"soft ?skills|comunicación"),
    ("Comunidad", r"construyendo una comunidad|comunidades"),
    ("Networking", r"speed networking|networking"),
    ("Open Space", r"open ?space"),
    ("Lean Coffee", r"lean coffee"),
    ("Fishbowl", r"fishbowl"),
    ("Lightning talks", r"lightning"),
    ("Retrospectivas", r"retro(spectiva|hoot)"),
    ("Diseño de sistemas", r"diseñ(ar|o) para|sistemas críticos|nuclear"),
    ("Open source", r"open source|código abierto"),
]

PESO_TITULO = 3
PESO_DESCRIPCION = 1


def puntuar(eventos: list[tuple[str, str]]) -> list[tuple[str, int]]:
    """eventos: (título, descripción). Devuelve (tema, puntos) de mayor a menor."""
    puntos: dict[str, int] = {}
    for titulo, descripcion in eventos:
        # "Oviedo Emprende" es el nombre del espacio, no una temática
        descripcion = re.sub(r"oviedo ?emprende\S*", "", descripcion or "", flags=re.I)
        for etiqueta, patron in TEMAS:
            if re.search(patron, titulo, re.I):
                puntos[etiqueta] = puntos.get(etiqueta, 0) + PESO_TITULO
            elif re.search(patron, descripcion or "", re.I):
                puntos[etiqueta] = puntos.get(etiqueta, 0) + PESO_DESCRIPCION
    return sorted(puntos.items(), key=lambda kv: (-kv[1], kv[0]))
