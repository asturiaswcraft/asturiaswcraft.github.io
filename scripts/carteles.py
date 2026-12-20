#!/usr/bin/env python3
"""Genera catalog.html: todos los carteles de los eventos de Saraos, por temporadas.

- Lee los eventos pasados con la API pública de Saraos y los próximos desde la
  página de la comunidad.
- El cartel es la imagen destacada del evento o, si no tiene, la primera imagen
  de su descripción (imgur, adjuntos de GitHub...).
- Guarda copias ligeras en assets/carteles/ y reescribe catalog.html.
- Con --originales CARPETA guarda además los carteles a tamaño original,
  ordenados por temporada (para archivarlos fuera del repositorio).

Si algo falla al leer Saraos, termina con error sin tocar ningún fichero.
"""

from __future__ import annotations

import argparse
import html
import io
import json
import re
import sys
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from actualizar_eventos import (  # noqa: E402
    BASE, COMUNIDAD, MADRID, MESES_CORTOS, ciudad_de, descargar, leer_evento, texto,
)
from temas import GRUPO, puntuar  # noqa: E402
from idiomas import alternativos, selector  # noqa: E402

COMUNIDAD_ID = "e8c89547-f3d3-4e86-abe3-24da616e1f50"
API = f"{BASE}/api/communities/{COMUNIDAD_ID}/events"
ANCHO_WEB = 1000
PRIMERA_TEMPORADA = 2023  # la temporada 1 empezó en 2023-24

RAIZ = Path(__file__).resolve().parent.parent
PAGINA = RAIZ / "catalog.html"
DIR_WEB = RAIZ / "assets" / "carteles"

# Eventos sin ponente (formatos de comunidad) que llevan la pegatina "ASC · Community event"
# en el catálogo. Se identifican por el final de su enlace en Saraos (…/events/<código>).
# Para añadir uno, pega aquí su código.
ASC_EVENT: set[str] = {
    "usn6naix9tmye8oro0o9z",  # Dev Days Oviedo + Fishbowl (16 oct 2026)
    "5r3klwcx8cnkp7hzycodk",  # Lean Coffee (27 mar 2026)
    "ykgfjy3jkq2zw6lsovwb6",  # Lightning talks (19 dic 2025)
    "ah4jc32ixadc8v9feu1l1",  # OpenSpace con Luce Gijón (17 oct 2025)
    "ueoc7sfta08uzbptte89n",  # Retrohoot (20 jun 2025)
    "0a758plphk7sbh5um3nrl",  # Speed networking (20 dic 2024)
    "soekn3zcypk2wxe2nse0m",  # Mayo, Meet & Tech (24 may 2024)
    "72j2e4l1gxmo55slrgtx6",  # Construyendo una comunidad (12 abr 2024)
}

# Encuadre de los carteles que no son 16:9 y se recortan en la tarjeta (object-position).
# Por defecto se centran; "50% 100%" enseña la parte de abajo, "50% 0%" la de arriba.
ENCUADRE: dict[str, str] = {
    "ah4jc32ixadc8v9feu1l1": "50% 100%",  # OpenSpace con Luce Gijón: logos de participantes abajo
}


@dataclass
class Cartel:
    url_evento: str
    titulo: str
    inicio: datetime
    ciudad: str
    imagen: str
    proximo: bool = False
    fin: datetime | None = None
    descripcion: str = ""
    fichero: str = ""
    datos_web: bytes = b""
    datos_orig: bytes = b""
    ext_orig: str = ""


def temporada(f: datetime) -> tuple[int, str]:
    """Las temporadas van de septiembre a junio."""
    inicio = f.year if f.month >= 9 else f.year - 1
    return inicio - PRIMERA_TEMPORADA + 1, f"{inicio}–{str(inicio + 1)[-2:]}"


def limpiar(titulo: str) -> str:
    t = re.sub(r"\s+", " ", titulo).strip()
    # "{ASC} - noviembre: Título" / "Asturias Software Crafters – Febrero – Título"
    t2 = re.sub(r"^(\{ASC\}|Asturias Software Crafters)\s*[-–:]\s*[A-Za-záéíóúñ]+\s*[-–:]?\s*", "", t, flags=re.I)
    anterior = None
    while anterior != t2:
        anterior = t2
        t2 = re.sub(r"\s*(\[[^\]]*\]|\([^)]*\))\s*$", "", t2).strip()
    t2 = t2.strip(' "“”-–:')
    if t2:
        return t2
    # Sin título propio ("… - Mayo (MEET & TECH)"): nos quedamos con mes y formato
    resto = re.sub(r"^(\{ASC\}|Asturias Software Crafters)\s*[-–:]\s*", "", t, flags=re.I)
    return re.sub(r"\s*\[[^\]]*\]\s*$", "", resto).strip() or t


def imagen_de(ev: dict) -> str:
    img = ev.get("featuredImageUrl") or ""
    if img:
        return urllib.parse.urljoin(BASE, img)
    m = re.search(r"!\[[^\]]*\]\((https?://[^)\s]+)\)", ev.get("description") or "")
    return m.group(1) if m else ""


def eventos_pasados() -> list[Cartel]:
    ahora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    out, skip = [], 0
    while True:
        q = urllib.parse.urlencode({"before": ahora, "skip": skip, "take": 50})
        datos = json.loads(texto(f"{API}?{q}"))
        for ev in datos["data"]:
            inicio = datetime.fromisoformat(ev["startAt"].replace("Z", "+00:00")).astimezone(MADRID)
            lugar = ev.get("place") or {}
            out.append(Cartel(
                url_evento=f"{BASE}{COMUNIDAD}/events/{ev['slug']}",
                titulo=limpiar(ev["title"]),
                inicio=inicio,
                ciudad=ciudad_de(lugar.get("address") or "", lugar.get("name") or "") if lugar else "Online",
                imagen=imagen_de(ev),
                descripcion=ev.get("description") or "",
            ))
        if not datos.get("meta", {}).get("hasMore"):
            break
        skip += len(datos["data"])
    return out


def eventos_proximos() -> list[Cartel]:
    ahora = datetime.now(MADRID)
    out = []
    rutas = list(dict.fromkeys(re.findall(rf'href="({re.escape(COMUNIDAD)}/events/[^"/?#]+)"', texto(BASE + COMUNIDAD))))
    for r in rutas[:4]:
        try:
            ev = leer_evento(r, ahora.date())
        except Exception as exc:
            print(f"Aviso: se omite {r}: {exc}", file=sys.stderr)
            continue
        if ev.inicio and (ev.fin or ev.inicio) > ahora:
            out.append(Cartel(ev.url, ev.titulo, ev.inicio, ev.ciudad, ev.cartel_url, proximo=True,
                              fin=ev.fin or ev.inicio))
    return out


def preparar_imagen(c: Cartel) -> None:
    if not c.imagen:
        return
    datos, tipo = descargar(c.imagen)
    c.datos_orig = datos
    c.ext_orig = {"image/webp": "webp", "image/png": "png", "image/jpeg": "jpg", "image/gif": "gif"}.get(tipo.split(";")[0], "jpg")
    c.fichero = f"{c.inicio:%Y-%m-%d}.webp"
    try:
        from PIL import Image

        img = Image.open(io.BytesIO(datos)).convert("RGB")
        if img.width > ANCHO_WEB:
            img = img.resize((ANCHO_WEB, round(img.height * ANCHO_WEB / img.width)), Image.LANCZOS)
        salida = io.BytesIO()
        img.save(salida, "WEBP", quality=82)
        c.datos_web = salida.getvalue()
    except ImportError:
        c.fichero = f"{c.inicio:%Y-%m-%d}.{c.ext_orig}"
        c.datos_web = datos


def sello(codigo: str) -> str:
    """Pegatina rectangular "ASC · Community event" a caballo entre el cartel y el texto."""
    return (
        '            <span class="poster__sello"><span class="pegatina">'
        '<strong><span class="pegatina__llave">{</span>ASC<span class="pegatina__llave">}</span></strong>'
        '<small>Community event</small></span></span>\n'
    )


def tarjeta(c: Cartel) -> str:
    e = html.escape
    fecha = f"{c.inicio.day} {MESES_CORTOS[c.inicio.month - 1]} {c.inicio.year}"
    meta = f"{fecha}, en {c.ciudad}"
    if c.fichero:
        encuadre = ENCUADRE.get(c.url_evento.rsplit("/", 1)[-1])
        estilo = f' style="object-position: {e(encuadre)}"' if encuadre else ""
        imagen = f'<img src="assets/carteles/{e(c.fichero)}" alt="Cartel: {e(c.titulo)}" loading="lazy" width="1000" height="563"{estilo}>'
    else:
        imagen = '<span class="poster__vacio"><img src="assets/logo.png" alt="" width="96" height="96"></span>'
    return (
        f'          <li><a class="poster{" poster--proximo" if c.proximo else ""}"'
        + (f' data-fin="{c.fin.isoformat()}"' if c.proximo and c.fin else '')
        + f' href="{e(c.url_evento)}" target="_blank" rel="noopener">\n'
        f'            {imagen}\n'
        + ('            <span class="poster__band poster__band--proximo">Próximo evento</span>\n' if c.proximo else '')
        + (sello(c.url_evento.rsplit("/", 1)[-1]) if c.url_evento.rsplit("/", 1)[-1] in ASC_EVENT else '')
        + f'            <span class="poster__body"><span class="poster__meta">{e(meta)}</span>'
        f'<span class="poster__title">{e(c.titulo)}</span></span>\n'
        f'          </a></li>\n'
    )


def nube(carteles: list[Cartel]) -> str:
    temas = puntuar([(c.titulo, c.descripcion) for c in carteles])
    if not temas:
        return ""
    maximo = temas[0][1]
    palabras = ""
    # orden alfabético: así los tamaños quedan mezclados, como una nube
    for i, (tema, puntos) in enumerate(sorted(temas, key=lambda kv: kv[0].lower())):
        nivel = 1 + round(4 * (puntos - 1) / max(1, maximo - 1))  # 1..5
        palabras += f'<li class="topic topic--{nivel} topic--{GRUPO.get(tema, "formatos")}">{html.escape(tema)}</li>'
    return (
        '    <section class="section topics-wrap" aria-labelledby="temas-titulo">\n'
        '      <div class="topics-box">\n'
        '        <h2 class="topics-box__title" id="temas-titulo">¿De qué hablamos?</h2>\n'
        f'        <ul class="topics">{palabras}</ul>\n'
        '      </div>\n'
        '    </section>\n\n'
    )


def gracias() -> str:
    """Cierre de la página con los logos de colaboradores, copiados de la portada
    (sección "Colaboran") para no mantenerlos en dos sitios."""
    portada = (RAIZ / "index.html").read_text(encoding="utf-8")
    bloque = portada[portada.index('id="colaboran"'):]
    bloque = bloque[:bloque.index("</section>")]
    # Un logo puede ir en <picture> con otra versión para móvil: aquí vale el <img> de escritorio
    actuales = re.findall(r'<div class="partner">(?:<picture>(?:<source[^>]+>)*)?(<img[^>]+>)(?:</picture>)?</div>', bloque)
    pasados = re.findall(r'<li>(<a class="past-partner".*?</a>)</li>', bloque)
    logos = [f'<span class="past-partner">{img}</span>' for img in actuales] + pasados
    items = "".join(f"\n        <li>{l}</li>" for l in logos)
    return (
        '    <section class="section thanks" aria-labelledby="gracias-titulo">\n'
        '      <h2 class="thanks__title" id="gracias-titulo">¡Gracias a todos!</h2>\n'
        '      <p class="thanks__text">A quienes venís, a quienes os animáis a contar algo y a quienes '
        'nos abrís las puertas. Sin vosotros no habría comunidad.</p>\n'
        f'      <ul class="past-partners thanks__logos">{items}\n      </ul>\n'
        '    </section>\n\n'
    )


def pagina(carteles: list[Cartel], css_v: str) -> str:
    por_temp: dict[int, list[Cartel]] = {}
    etiquetas: dict[int, str] = {}
    for c in carteles:
        n, etiqueta = temporada(c.inicio)
        por_temp.setdefault(n, []).append(c)
        etiquetas[n] = etiqueta
    nav = "".join(f'<a href="#temporada-{n}">T{n}</a>' for n in sorted(por_temp, reverse=True))
    # En móvil, las temporadas van en un desplegable en vez de en pastillas
    desplegable = (
        '<select class="archive__select" aria-label="Ir a una temporada" '
        'onchange="if (this.value) location.hash = this.value">'
        '<option value="" selected disabled>Temporadas</option>'
        + "".join(f'<option value="#temporada-{n}">Temporada {n} ({etiquetas[n]})</option>'
                  for n in sorted(por_temp, reverse=True))
        + '</select>'
    )
    secciones = ""
    for n in sorted(por_temp, reverse=True):
        lista = sorted(por_temp[n], key=lambda c: c.inicio, reverse=True)
        secciones += (
            f'    <section class="section season" id="temporada-{n}">\n'
            f'      <h2 class="section__title season__title"><span class="season__name"><span class="brace">{{</span>Temporada {n}<span class="brace">}}</span></span>'
            f' <span class="season__years">{len(lista)} evento{"s" if len(lista) != 1 else ""} en {etiquetas[n]}</span></h2>\n'
            f'      <ul class="posters">\n{"".join(tarjeta(c) for c in lista)}      </ul>\n'
            f'    </section>\n\n'
        )
    return f'''<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Catalog · ASC</title>
  <meta name="description" content="Todos los carteles de los eventos de Asturias Software Crafters, temporada a temporada.">
  <link rel="canonical" href="https://asturiascrafters.com/catalog.html">
  {alternativos('catalogo')}
  <link rel="icon" href="assets/logo.png" type="image/png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Nunito+Sans:opsz,wght@6..12,400;6..12,600;6..12,800;6..12,900&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css?v={css_v}">
</head>
<body class="archive">
  <!-- Generado por scripts/carteles.py: no editar a mano -->
  <header class="archive__top">
    <a class="archive__home" href="./">← Volver</a>
    <nav class="archive__nav" aria-label="Temporadas">{nav}</nav>
    {desplegable}
    {selector('catalogo')}
  </header>

  <main>
    <h1 class="visually-hidden">Carteles de Asturias Software Crafters</h1>

{nube(carteles)}{secciones}{gracias()}  </main>

  <a class="fab-idea" href="https://go.asturiascrafters.com/c4t" target="_blank" rel="noopener" aria-label="Call For Things: propón tu idea" title="Call For Things">CFT</a>

  <footer class="footer">
    <img src="assets/logo-horizontal.png" alt="Asturias Software Crafters" class="footer__logo" width="730" height="245">
    <p>{{ASC}} © {datetime.now(MADRID).year}</p>
    <p class="footer__cookies">Esta web no usa cookies.</p>
  </footer>
  <script>
    // Cuando el evento termina, el cartel deja de anunciarse como "Próximo evento"
    // aunque la Action semanal todavía no haya regenerado la página.
    document.querySelectorAll('.poster--proximo[data-fin]').forEach((cartel) => {{
      const quitar = () => {{
        cartel.classList.remove('poster--proximo');
        cartel.querySelector('.poster__band--proximo')?.remove();
      }};
      const queda = Date.parse(cartel.dataset.fin) - Date.now();
      if (!(queda > 0)) quitar();
      else if (queda < 2 ** 31 - 1) setTimeout(quitar, queda);
    }});
  </script>
</body>
</html>
'''


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--originales", type=Path, help="carpeta donde guardar los carteles a tamaño original")
    args = ap.parse_args()

    carteles = eventos_pasados() + eventos_proximos()
    vistos, unicos = set(), []
    for c in carteles:
        clave = c.inicio.date()
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(c)
    if len(unicos) < 5:
        print(f"Solo se leyeron {len(unicos)} eventos; no se cambia nada.", file=sys.stderr)
        return 1

    for c in unicos:
        try:
            preparar_imagen(c)
        except Exception as exc:  # un cartel roto no debe tumbar el resto
            print(f"Aviso: sin cartel para {c.inicio:%Y-%m-%d}: {exc}", file=sys.stderr)

    css_v = re.search(r'styles\.css\?v=([^"]+)"', (RAIZ / "index.html").read_text(encoding="utf-8"))
    nuevo = pagina(unicos, css_v.group(1) if css_v else "1")

    # Escribir solo al final
    DIR_WEB.mkdir(parents=True, exist_ok=True)
    usados = {c.fichero for c in unicos if c.fichero}
    for c in unicos:
        if c.fichero:
            destino = DIR_WEB / c.fichero
            if not destino.exists() or destino.read_bytes() != c.datos_web:
                destino.write_bytes(c.datos_web)
    for f in DIR_WEB.iterdir():
        if f.is_file() and f.name not in usados:
            f.unlink()
    if not PAGINA.exists() or PAGINA.read_text(encoding="utf-8") != nuevo:
        PAGINA.write_text(nuevo, encoding="utf-8")

    if args.originales:
        for c in unicos:
            if not c.datos_orig:
                continue
            n, etiqueta = temporada(c.inicio)
            carpeta = args.originales / f"Temporada {n} ({etiqueta})"
            carpeta.mkdir(parents=True, exist_ok=True)
            nombre = re.sub(r'[\\/:*?"<>|]', "", c.titulo)[:80].strip()
            (carpeta / f"{c.inicio:%Y-%m-%d} - {nombre}.{c.ext_orig}").write_bytes(c.datos_orig)

    for c in sorted(unicos, key=lambda c: c.inicio):
        n, _ = temporada(c.inicio)
        print(f"T{n} {c.inicio:%Y-%m-%d} {'(próximo) ' if c.proximo else ''}{c.titulo[:60]} -> {c.fichero or 'SIN CARTEL'}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"Error: {exc}. No se ha cambiado nada.", file=sys.stderr)
        sys.exit(1)
