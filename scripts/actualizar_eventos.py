#!/usr/bin/env python3
"""Actualiza la sección "Últimos eventos" de index.html con los eventos de Saraos.

- Lee la página de la comunidad en saraos.tech y la de cada evento.
- Se queda con los 4 eventos más recientes (los próximos incluidos).
- Descarga los carteles a assets/eventos/ (redimensionados a webp si hay Pillow).
- Reescribe el bloque entre <!-- EVENTOS:INICIO --> y <!-- EVENTOS:FIN -->
  con los eventos ya celebrados.
- Si hay un evento próximo, rellena el bloque entre <!-- PROXIMO:INICIO -->
  y <!-- PROXIMO:FIN --> con su sección (y dos <template>: el aviso del mes siguiente y su tarjeta
  para Últimos eventos, que la portada usa sola cuando termina, sin esperar a la Action); si no, pone ese aviso difuminado de 'Detalles muy pronto'.

Si algo falla al leer Saraos, termina con error sin tocar ningún fichero.
Solo usa la librería estándar; Pillow es opcional.
"""

from __future__ import annotations

import html
import io
import re
import textwrap
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = "https://saraos.tech"
COMUNIDAD = "/@asturias-software-crafters"
LISTADOS = [COMUNIDAD, COMUNIDAD + "/events"]
# Fechas ya decididas de eventos que aún no están publicados en Saraos: salen en el aviso de
# "Próximo evento" en vez de "Viernes por confirmar". Las pasadas se ignoran.
# Cada fecha lleva su ciudad ("" si aún no se sabe).
FECHAS_CONFIRMADAS = {date(2027, 1, 22): "Oviedo"}
SELLO_CONFIRMADA = (
    '<svg class="teaser__confirmada" viewBox="0 0 180 60" role="img" aria-label="Fecha confirmada">'
    '<rect x="2" y="2" width="176" height="56" fill="none" stroke="currentColor" stroke-width="3"/>'
    '<path d="M16 31l9 9 17-20" fill="none" stroke="currentColor" stroke-width="6"/>'
    '<text x="54" y="27">Fecha</text><text x="54" y="46">confirmada</text></svg>'
)
NUM_EVENTOS = 4
MIN_EVENTOS = 2
ANCHO_CARTEL = 1600
UA = "Mozilla/5.0 (compatible; asc-web-eventos/1.0)"

RAIZ = Path(__file__).resolve().parent.parent
INDEX = RAIZ / "index.html"
DIR_CARTELES = RAIZ / "assets" / "eventos"
INICIO, FIN = "<!-- EVENTOS:INICIO -->", "<!-- EVENTOS:FIN -->"
P_INICIO, P_FIN = "<!-- PROXIMO:INICIO -->", "<!-- PROXIMO:FIN -->"
MADRID = ZoneInfo("Europe/Madrid")
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
                "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
# Respaldo por código postal si la dirección no trae la ciudad
CP_CIUDAD = {"330": "Oviedo", "332": "Gijón", "334": "Avilés"}


@dataclass
class Evento:
    url: str
    titulo: str
    fecha: date
    ciudad: str
    cartel_url: str
    cartel_fichero: str = ""
    inicio: datetime | None = None  # hora local de Madrid
    fin: datetime | None = None
    lugar: str = ""
    direccion: str = ""


def descargar(url: str, intentos: int = 4) -> tuple[bytes, str]:
    """Descarga con pausa entre peticiones y reintentos si el servidor falla."""
    for n in range(intentos):
        time.sleep(1.5 if n == 0 else 15 * n)  # amables con Saraos
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-ES,es;q=0.9"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read(), r.headers.get("Content-Type", "")
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            codigo = getattr(exc, "code", None)
            if codigo and codigo < 500 and codigo != 429:
                raise
            print(f"Aviso: {url} falló ({exc}); reintento {n + 1}/{intentos - 1}", file=sys.stderr)
    raise RuntimeError(f"No se pudo descargar {url} tras {intentos} intentos")


def texto(url: str) -> str:
    datos, _ = descargar(url)
    return datos.decode("utf-8", "replace")


def lineas_visibles(pagina: str) -> list[str]:
    sin_scripts = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", pagina, flags=re.S)
    plano = html.unescape(re.sub(r"<[^>]+>", "\n", sin_scripts))
    return [l.strip() for l in plano.split("\n") if l.strip()]


def meta(pagina: str, prop: str) -> str:
    m = re.search(rf'property="{re.escape(prop)}" content="([^"]*)"', pagina)
    return html.unescape(m.group(1)) if m else ""


def limpiar_titulo(titulo: str) -> str:
    # "{ASC} - noviembre: Título [Charla]" -> "Título"
    if ":" in titulo and re.match(r"^\s*(\{ASC\}|Asturias Software Crafters)", titulo):
        titulo = titulo.split(":", 1)[1]
    anterior = None
    while anterior != titulo:
        anterior = titulo
        titulo = re.sub(r"\s*(\[[^\]]*\]|\([^)]*\))\s*$", "", titulo).strip()
    return re.sub(r"\s+", " ", titulo)


def inferir_fecha(dia: int, mes: int, anio: int | None, hoy: date) -> date:
    if anio:
        return date(anio, mes, dia)
    # Saraos no muestra el año: elegimos el que deja la fecha entre
    # 300 días antes y 120 días después de hoy.
    for a in (hoy.year, hoy.year - 1, hoy.year + 1):
        f = date(a, mes, dia)
        if hoy - timedelta(days=300) <= f <= hoy + timedelta(days=120):
            return f
    return date(hoy.year, mes, dia)


def ciudad_de(direccion: str, lugar: str) -> str:
    for c in ("Gijón", "Oviedo", "Avilés", "Mieres", "Langreo", "Siero"):
        if c.lower() in (direccion + " " + lugar).lower():
            return c
    m = re.search(r"\b(\d{5})\s+([^,]+)", direccion)
    if m:
        return m.group(2).strip()
    m = re.search(r"\b(\d{3})\d{2}\b", direccion)
    if m and m.group(1) in CP_CIUDAD:
        return CP_CIUDAD[m.group(1)]
    return "Asturias"


def datos_exactos(pagina: str, slug: str) -> tuple[datetime | None, datetime | None]:
    """Saraos incrusta en la página el inicio y fin exactos (UTC) del evento."""
    plano = pagina.replace('\\"', '"')
    k = plano.find(f'"slug":"{slug}"')
    if k < 0:
        return None, None
    ini = max(0, k - 3000)
    zona = plano[ini: k + 3000]
    def leer(campo: str) -> datetime | None:
        # el más cercano al slug: la página trae también datos de otros eventos
        ms = list(re.finditer(rf'"{campo}":"(20\d\d-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d+)?)?Z)"', zona))
        if not ms:
            return None
        m = min(ms, key=lambda m: abs(ini + m.start() - k))
        return datetime.fromisoformat(m.group(1).replace("Z", "+00:00")).astimezone(MADRID)
    return leer("startAt"), leer("endAt")


def tras_etiqueta(lineas: list[str], etiquetas: tuple[str, ...], desde: int = 0) -> int:
    """Posición de la línea que sigue a la etiqueta. Saraos la pone en español o en inglés."""
    for i in range(desde, len(lineas)):
        if lineas[i] in etiquetas:
            return i + 1
    raise ValueError(f"No encuentro {' / '.join(etiquetas)} en la página")


def leer_evento(ruta: str, hoy: date) -> Evento:
    url = BASE + ruta
    pagina = texto(url)
    lineas = lineas_visibles(pagina)

    i = tras_etiqueta(lineas, ("¿Cuándo?", "When?"))
    inicio, fin = datos_exactos(pagina, ruta.rsplit("-", 1)[-1])
    if inicio:
        fecha = inicio.date()  # con año, sin tener que deducirlo
    else:
        m = re.search(r"(\d{1,2}) de ([a-záéíóú]+)(?: de (\d{4}))?", lineas[i].lower())
        if not m or m.group(2) not in MESES:
            raise ValueError(f"No entiendo la fecha de {url}: {lineas[i]!r}")
        fecha = inferir_fecha(int(m.group(1)), MESES[m.group(2)], int(m.group(3)) if m.group(3) else None, hoy)

    j = tras_etiqueta(lineas, ("¿Dónde?", "Where?"), i)
    lugar, direccion = lineas[j], lineas[j + 1]

    titulo = limpiar_titulo(meta(pagina, "og:title"))
    if not titulo:
        raise ValueError(f"Evento sin título: {url}")

    cartel = meta(pagina, "og:image")
    if "/featured-image" not in cartel:
        # Sin imagen destacada: probamos con la primera imagen de la descripción
        for src in re.findall(r'<img[^>]+src="([^"]+)"', pagina):
            if "/avatar" not in src and not src.startswith("data:"):
                cartel = html.unescape(src)
                break
    if cartel.startswith("/"):
        cartel = BASE + cartel

    return Evento(url, titulo, fecha, ciudad_de(direccion, lugar), cartel,
                  inicio=inicio, fin=fin, lugar=lugar, direccion=direccion)


def guardar_cartel(ev: Evento) -> None:
    datos, tipo = descargar(ev.cartel_url)
    base = ev.fecha.isoformat()
    try:
        from PIL import Image  # opcional

        img = Image.open(io.BytesIO(datos)).convert("RGB")
        if img.width > ANCHO_CARTEL:
            img = img.resize((ANCHO_CARTEL, round(img.height * ANCHO_CARTEL / img.width)), Image.LANCZOS)
        salida = io.BytesIO()
        img.save(salida, "WEBP", quality=80)
        datos, ext = salida.getvalue(), "webp"
    except ImportError:
        ext = {"image/webp": "webp", "image/png": "png", "image/jpeg": "jpg"}.get(tipo.split(";")[0], "jpg")
    ev.cartel_fichero = f"{base}.{ext}"
    ev._datos = datos  # se escribe al final, solo si todo ha ido bien


def tarjeta(ev: Evento, hoy: date) -> str:
    fecha = f"{ev.fecha.day} {MESES_CORTOS[ev.fecha.month - 1]} {ev.fecha.year}"
    prefijo = "Próximo: " if ev.fecha >= hoy else ""
    e = html.escape
    return (
        f'        <a class="event" href="{e(ev.url)}" target="_blank" rel="noopener">\n'
        f'          <img src="assets/eventos/{e(ev.cartel_fichero)}" alt="Cartel: {e(ev.titulo)}" loading="lazy" width="1600" height="900">\n'
        f'          <div class="event__body">\n'
        f'            <p class="event__meta">{prefijo}{fecha}, en {e(ev.ciudad)}</p>\n'
        f'            <h3>{e(ev.titulo)}</h3>\n'
        f'          </div>\n'
        f'        </a>\n'
    )


def seccion_proximo(ev: Evento) -> str:
    e = html.escape
    f = ev.inicio or datetime.combine(ev.fecha, datetime.min.time(), MADRID)
    cuando = f"{DIAS[f.weekday()].capitalize()} {f.day} de {MESES_LARGOS[f.month - 1]}"
    if ev.inicio:
        cuando += (f", de {ev.inicio:%H:%M} a {ev.fin:%H:%M}" if ev.fin else f", a las {ev.inicio:%H:%M}")
    fin_iso = (ev.fin or ev.inicio or f).isoformat()
    return (
        f'    <section class="section next-event" id="proximo" data-fin="{e(fin_iso)}">\n'
        f'      <h2 class="section__title"><span class="brace">{{</span>Próximo evento<span class="brace">}}</span></h2>\n'
        f'      <article class="next-event__card">\n'
        f'        <a class="next-event__poster" href="{e(ev.url)}" target="_blank" rel="noopener">\n'
        f'          <img src="assets/eventos/{e(ev.cartel_fichero)}" alt="Cartel: {e(ev.titulo)}" width="1600" height="900">\n'
        f'        </a>\n'
        f'        <div class="next-event__body">\n'
        f'          <h3 class="next-event__title">{e(ev.titulo)}</h3>\n'
        f'          <p class="next-event__info"><span>{e(cuando)}</span></p>\n'
        f'          <p class="next-event__info"><span>{e(ev.lugar or ev.ciudad)}'
        + (f'<small>{e(ev.direccion)}</small>' if ev.direccion else '') + '</span></p>\n'
        f'          <a class="button" href="{e(ev.url)}" target="_blank" rel="noopener">Apúntate en <span class="saraos-logo">saraos.tech</span></a>\n'
        f'        </div>\n'
        f'      </article>\n'
        f'    </section>\n'
    )


def mes_siguiente(f: date) -> date:
    """El evento siguiente es el mes que viene; en julio y agosto no hay, se salta a septiembre."""
    anio, mes = (f.year + 1, 1) if f.month == 12 else (f.year, f.month + 1)
    return date(anio, 9 if mes in (7, 8) else mes, 1)


def fecha_confirmada(ultimo: date, hoy: date) -> date | None:
    """La primera fecha confirmada posterior al último evento conocido y que no haya pasado."""
    return min((f for f in FECHAS_CONFIRMADAS if f > ultimo and f >= hoy), default=None)


def seccion_teaser(mes: date, comodin: bool = False, confirmada: date | None = None) -> str:
    """'Próximo evento' sin fecha aún: cartel y datos difuminados con un 'Detalles muy pronto'.

    Con comodin=True va dentro de un <template> que el navegador usa en cuanto termina el evento
    anunciado (la Action solo pasa los lunes)."""
    if confirmada:
        mes = confirmada
    nombre = MESES_LARGOS[mes.month - 1]
    if confirmada:
        cuando = f'<span aria-hidden="true">📆</span><span>{confirmada.day} de {nombre}</span>'
    else:
        cuando = (f'<span><span class="teaser__mes">{nombre.capitalize()} de {mes.year}</span>'
                  f'<small>Viernes por confirmar</small></span>')
    ciudad = FECHAS_CONFIRMADAS.get(confirmada, "")
    if ciudad:
        donde = f'<span aria-hidden="true">📍</span><span>{ciudad}</span>'
    else:
        donde = ('<span><span class="teaser__borroso" aria-hidden="true">Gijón u Oviedo, Asturias</span>'
                 '<span class="visually-hidden">Lugar por confirmar</span></span>')
    boton = (f'<a class="button" href="{BASE}{COMUNIDAD}" target="_blank" rel="noopener">'
             f'Síguenos en <span class="saraos-logo">saraos.tech</span></a>')
    if confirmada:
        boton = f'<div class="teaser__pie">{boton}{SELLO_CONFIRMADA}</div>'
    seccion = (
        f'<section class="section next-event next-event--teaser" id="proximo">\n'
        f'  <h2 class="section__title"><span class="brace">{{</span>Próximo evento<span class="brace">}}</span></h2>\n'
        f'  <article class="next-event__card">\n'
        f'    <div class="next-event__poster teaser__poster">\n'
        f'      <div class="teaser__falso" aria-hidden="true"><strong>{{ASC}} - {nombre}</strong><span></span><span></span><span></span><i></i></div>\n'
        f'      <span class="teaser__sello">Detalles muy pronto</span>\n'
        f'    </div>\n'
        f'    <div class="next-event__body">\n'
        f'      <h3 class="next-event__title"><span class="teaser__borroso" aria-hidden="true">Una charla que no te puedes perder</span>'
        f'<span class="visually-hidden">Detalles muy pronto</span></h3>\n'
        f'      <p class="next-event__info">{donde}</p>\n'
        f'      <p class="next-event__info">{cuando}</p>\n'
        f'      {boton}\n'
        f'    </div>\n'
        f'  </article>\n'
        f'</section>\n'
    )
    if comodin:
        seccion = '<template id="proximo-teaser">\n' + textwrap.indent(seccion, "  ") + '</template>\n'
    return textwrap.indent(seccion, "    ")


def reemplazar(texto_html: str, ini: str, fin: str, contenido: str, sangria: str) -> str:
    if ini not in texto_html or fin not in texto_html:
        raise ValueError(f"Faltan los marcadores {ini} / {fin} en index.html")
    a, resto = texto_html.split(ini, 1)
    _, b = resto.split(fin, 1)
    return a + ini + "\n" + contenido + sangria + fin + b


def main() -> int:
    hoy = datetime.now(ZoneInfo("Europe/Madrid")).date()

    rutas: list[str] = []
    for listado in LISTADOS:
        for r in re.findall(rf'href="({re.escape(COMUNIDAD)}/events/[^"/?#]+)"', texto(BASE + listado)):
            if r not in rutas:
                rutas.append(r)
    if not rutas:
        print("No se encontraron eventos en Saraos; no se cambia nada.", file=sys.stderr)
        return 1

    eventos = []
    for r in rutas[: NUM_EVENTOS * 3]:
        try:
            eventos.append(leer_evento(r, hoy))
        except Exception as exc:  # un evento raro no debe tumbar el resto
            print(f"Aviso: se omite {r}: {exc}", file=sys.stderr)
    ahora = datetime.now(MADRID)
    def ya_paso(ev: Evento) -> bool:
        if ev.fin:
            return ev.fin < ahora
        return ev.fecha < hoy
    futuros = sorted((ev for ev in eventos if not ya_paso(ev)), key=lambda ev: ev.fecha)
    proximo = futuros[0] if futuros else None
    eventos = sorted((ev for ev in eventos if ya_paso(ev)), key=lambda ev: ev.fecha, reverse=True)
    eventos = eventos[:NUM_EVENTOS]
    if len(eventos) < MIN_EVENTOS:
        print(f"Solo se leyeron {len(eventos)} eventos; no se cambia nada.", file=sys.stderr)
        return 1

    todos = eventos + ([proximo] if proximo else [])
    for ev in todos:
        guardar_cartel(ev)

    index = INDEX.read_text(encoding="utf-8")
    nuevo = reemplazar(index, INICIO, FIN, "".join(tarjeta(ev, hoy) for ev in eventos), "        ")
    if proximo:
        # Al terminar, la portada usa estas plantillas: el aviso del mes siguiente y la tarjeta del
        # evento para ponerla la primera en Últimos eventos (date.max: sin el prefijo "Próximo")
        bloque = (seccion_proximo(proximo) + seccion_teaser(mes_siguiente(proximo.fecha), comodin=True,
                                                               confirmada=fecha_confirmada(proximo.fecha, hoy))
                  + '    <template id="proximo-tarjeta">\n' + tarjeta(proximo, date.max) + '    </template>\n')
    else:
        bloque = seccion_teaser(mes_siguiente(max(hoy, eventos[0].fecha)),
                                confirmada=fecha_confirmada(eventos[0].fecha, hoy))
    nuevo = reemplazar(nuevo, P_INICIO, P_FIN, bloque, "    ")

    # Escribimos solo al final, cuando todo ha ido bien
    DIR_CARTELES.mkdir(parents=True, exist_ok=True)
    usados = {ev.cartel_fichero for ev in todos}
    for ev in todos:
        destino = DIR_CARTELES / ev.cartel_fichero
        if not destino.exists() or destino.read_bytes() != ev._datos:
            destino.write_bytes(ev._datos)
    for f in DIR_CARTELES.iterdir():
        if f.is_file() and f.name not in usados:
            f.unlink()
    if nuevo != index:
        INDEX.write_text(nuevo, encoding="utf-8")

    if proximo:
        print(f"PRÓXIMO {proximo.inicio or proximo.fecha} · {proximo.lugar} · {proximo.titulo} -> {proximo.cartel_fichero}")
    for ev in eventos:
        print(f"{ev.fecha} · {ev.ciudad} · {ev.titulo} -> {ev.cartel_fichero}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"Error: {exc}. No se ha cambiado nada.", file=sys.stderr)
        sys.exit(1)
