"""Selector ES/EN y enlaces hreflang compartidos por todas las páginas.

Cada página existe en castellano (raíz) y en inglés (carpeta en/). Las inglesas las genera
scripts/ingles.py a partir de las castellanas.
"""

from __future__ import annotations

DOMINIO = "https://asturiascrafters.com"

# clave: (fichero castellano, fichero inglés, ruta pública castellana, ruta pública inglesa)
PAGINAS = {
    "inicio": ("index.html", "index.html", "/", "/en/"),
    "catalogo": ("catalog.html", "catalog.html", "/catalog.html", "/en/catalog.html"),
    "stats": ("stats.html", "stats.html", "/stats", "/en/stats"),
    "conducta": ("codigo-de-conducta.html", "code-of-conduct.html",
                 "/codigo-de-conducta.html", "/en/code-of-conduct.html"),
}


def _enlace_local(fichero: str) -> str:
    return "./" if fichero == "index.html" else fichero


def selector(pagina: str, idioma: str = "es", banderas: bool = False) -> str:
    """Pastilla ES | EN. En castellano enlaza a en/…; en inglés, a ../…

    Con banderas=True muestra «Español» / «English» en vez de las letras (menú móvil de la portada)."""
    txt_es, txt_en = ("Español", "English") if banderas else ("ES", "EN")
    extra_es = ' aria-label="Español" title="Español"' if banderas else ""
    extra_en = ' aria-label="English" title="English"' if banderas else ""
    es, en, _, _ = PAGINAS[pagina]
    if idioma == "es":
        a_es = f'<a href="{_enlace_local(es)}" lang="es" aria-current="page"{extra_es}>{txt_es}</a>'
        a_en = f'<a href="en/{"" if en == "index.html" else en}" lang="en" hreflang="en"{extra_en}>{txt_en}</a>'
        etiqueta = "Idioma"
    else:
        a_es = f'<a href="../{"" if es == "index.html" else es}" lang="es" hreflang="es"{extra_es}>{txt_es}</a>'
        a_en = f'<a href="{_enlace_local(en)}" lang="en" aria-current="page"{extra_en}>{txt_en}</a>'
        etiqueta = "Language"
    clase = "lang lang--banderas" if banderas else "lang"
    return f'<nav class="{clase}" aria-label="{etiqueta}">{a_es}{a_en}</nav>'


def alternativos(pagina: str) -> str:
    """<link rel="alternate" hreflang> para que los buscadores relacionen ambas versiones."""
    _, _, ruta_es, ruta_en = PAGINAS[pagina]
    return (f'<link rel="alternate" hreflang="es" href="{DOMINIO}{ruta_es}">\n'
            f'  <link rel="alternate" hreflang="en" href="{DOMINIO}{ruta_en}">')
