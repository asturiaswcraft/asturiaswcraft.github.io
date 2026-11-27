"""Actualiza el número de seguidores de las redes en la sección Enlaces de index.html.

Cada contador es un <span class="link__count" data-red="..."> dentro de su tarjeta. Este
script lee el número público de cada red y reescribe solo ese span. Si una red falla, deja
el número que ya había. X y LinkedIn no muestran sus cifras sin iniciar sesión, así que no
se actualizan solas: si se quieren mostrar, se ponen a mano en MANUALES.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
INDEX = RAIZ / "index.html"
AGENTE = "Mozilla/5.0 (compatible; asturiascrafters.com)"

# Cifras puestas a mano para las redes sin dato público, p. ej. {"x": 250, "linkedin": 400}
MANUALES: dict[str, int] = {
    "linkedin": 535,  # actualizado a mano el 27 nov 2026
    "x": 188,  # actualizado a mano el 27 nov 2026
}


def texto(url: str) -> str:
    peticion = urllib.request.Request(url, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(peticion, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def saraos() -> int:
    pagina = texto("https://saraos.tech/@asturias-software-crafters").replace('\\"', '"')
    return int(re.search(r'"numberOfFollowers":(\d+)', pagina).group(1))


def telegram() -> int:
    pagina = texto("https://t.me/+F_0R2L0OowljMGY0")
    extra = re.search(r'<div class="tgme_page_extra">([^<]*)', pagina).group(1)
    return int(re.sub(r"\D", "", extra.split()[0] if extra.split()[0][0].isdigit() else extra))


def bluesky() -> int:
    datos = json.loads(texto(
        "https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor=asturiascrafters.com"))
    return int(datos["followersCount"])


LECTORES = {"saraos": saraos, "telegram": telegram, "bluesky": bluesky}


def main() -> int:
    html = INDEX.read_text(encoding="utf-8")
    cifras = dict(MANUALES)
    for red, leer in LECTORES.items():
        try:
            cifras[red] = leer()
        except Exception as exc:  # una red caída no debe romper las demás
            print(f"Aviso: no se pudo leer {red}: {exc}", file=sys.stderr)
    for red, n in cifras.items():
        patron = rf'(<span class="link__count" data-red="{red}"[^>]*><b>)[^<]*(</b>)'
        html, cambios = re.subn(patron, rf"\g<1>{n}\g<2>", html)
        print(f"{red}: {n}" + ("" if cambios else " (sin contador en la página)"))
    INDEX.write_text(html, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
