"""Genera stats.html con los números de la comunidad.

Lee de la API pública de Saraos los eventos ya celebrados y sus inscripciones, y de las
páginas públicas de Telegram y Bluesky sus seguidores. Lo que no tiene dato público
(ponentes, LinkedIn, X) se mantiene a mano en las listas de abajo.

Las inscripciones son las personas que se apuntan en Saraos ("voy"), no las que acaban
viniendo: la página lo dice así para no inflar los números.

Lo ejecuta la Action semanal. En local:  python3 scripts/estadisticas.py
"""

from __future__ import annotations

import html
import json
import re
import sys
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from actualizar_eventos import BASE, COMUNIDAD, MADRID, ciudad_de, texto  # noqa: E402
from carteles import API, ASC_EVENT, MESES_CORTOS, gracias, limpiar, temporada  # noqa: E402
from idiomas import alternativos, selector  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PAGINA = RAIZ / "stats.html"

# Ponentes de los eventos ya celebrados, sacados de los carteles. Al terminar un evento
# con ponente nuevo, añadir aquí su nombre (una persona cuenta una vez aunque repita).
PONENTES: list[str] = [
    "Azahara Fernández", "Rafael de Castro", "Alexis Hernández", "Ramiro Álvarez",
    "Marcos Fermín Lobo", "Salva Pérez", "Fabrizio Di Napoli", "Toño de la Torre",
    "Juan Valdés Gayo", "Vlad Cortac", "Juan Ignacio Bousquet", "Samuel Guerrero",
    "Ivan Arrizabalaga", "Iñaki Quesada Inclán", "David García Lorigados",
    "Sara Menéndez Fernández", "Guillermo Vigil Rodríguez", "Chema Menéndez Valdés",
    "Ana García Sánchez", "Sergio Mosquera",
]

# Ponentes que no salen con nombre en los carteles (lightning talks, Dev Days…): se suman
# a la lista de arriba
PONENTES_SIN_CARTEL = 1

# Seguidores de redes sin dato público: actualizar a mano de vez en cuando
MANUALES = {"linkedin": 539, "x": 205}

# Inscripciones corregidas a mano cuando Saraos se queda corto (p. ej. gente apuntada en
# otra lista). Se usan en lugar del dato de Saraos para ese evento.
INSCRITOS_MANUALES: dict[str, int] = {
    "09mp6y4hym462chq4dt1j": 54,  # Kubernetes para el desarrollo de software (31 ene 2025)
}

# Eventos celebrados SIN patrocinio ("Colabora:" vacío en el cartel). El resto cuenta como
# patrocinado, así que si un evento nuevo no tiene patrocinio hay que añadirlo aquí.
SIN_PATROCINIO = {
    "72j2e4l1gxmo55slrgtx6",  # Construyendo una comunidad (12 abr 2024)
    "yta30sdxot79a612ggtqh",  # ¿Cambio de proyecto o framework? (28 jun 2024)
    "foyyx1uttv9cht42udydd",  # Boy scouting (28 feb 2025)
    "n5buazqjm8xq97xymg1sp",  # La escapada inesperada: Cabify Logistics (23 ene 2026)
    "5r3klwcx8cnkp7hzycodk",  # Lean Coffee (27 mar 2026)
}

# Eventos cuya inscripción se hizo fuera de Saraos: no cuentan para medias ni récords
INSCRIPCION_FUERA = {
    "ah4jc32ixadc8v9feu1l1",  # OpenSpace con Luce Gijón
    "vctvka8fhiid6mzx3uvyh",  # Tercer Talent Networking Event
}


def eventos_pasados() -> list[dict]:
    ahora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    out, skip = [], 0
    while True:
        q = urllib.parse.urlencode({"before": ahora, "skip": skip, "take": 50})
        datos = json.loads(texto(f"{API}?{q}"))
        out += datos["data"]
        if not datos.get("meta", {}).get("hasMore"):
            break
        skip += len(datos["data"])
    return out


def seguidores_saraos() -> int:
    pagina = texto(BASE + COMUNIDAD).replace('\\"', '"')
    return int(re.search(r'"numberOfFollowers":(\d+)', pagina).group(1))


def seguidores_telegram() -> int:
    extra = re.search(r'<div class="tgme_page_extra">([^<]*)', texto("https://t.me/+F_0R2L0OowljMGY0")).group(1)
    return int(re.sub(r"\D", "", extra.split(" ")[0]))


def seguidores_bluesky() -> int:
    datos = json.loads(texto(
        "https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor=asturiascrafters.com"))
    return int(datos["followersCount"])


EVENTOS_WIKI = "https://eventos.wiki/organizations/asturias-software-crafters"


def seguidores_eventoswiki() -> int:
    return int(re.search(r">\s*([\d.]+)\s*seguidor", texto(EVENTOS_WIKI + "/events")).group(1).replace(".", ""))


def leer_redes() -> dict[str, int | None]:
    redes: dict[str, int | None] = {}
    for red, leer in (("saraos", seguidores_saraos), ("telegram", seguidores_telegram),
                      ("bluesky", seguidores_bluesky), ("eventoswiki", seguidores_eventoswiki)):
        try:
            redes[red] = leer()
        except Exception as exc:  # una red caída no debe impedir generar la página
            print(f"Aviso: no se pudo leer {red}: {exc}", file=sys.stderr)
            redes[red] = None
    redes.update(MANUALES)
    return redes


def calcular(eventos: list[dict]) -> dict:
    filas = []
    personas: set[str] = set()
    for ev in eventos:
        inicio = datetime.fromisoformat(ev["startAt"].replace("Z", "+00:00")).astimezone(MADRID)
        si = [a for a in ev.get("attendances") or [] if a.get("rsvp") == "YES"]
        personas.update(a["user"]["uuid"] for a in si)
        lugar = ev.get("place") or {}
        filas.append({
            "slug": ev["slug"], "titulo": limpiar(ev["title"]), "inicio": inicio,
            "inscritos": INSCRITOS_MANUALES.get(ev["slug"], len(si)), "cuenta": ev["slug"] not in INSCRIPCION_FUERA,
            "ciudad": ciudad_de(lugar.get("address") or "", lugar.get("name") or "") if lugar else "Online",
        })
    filas.sort(key=lambda f: f["inicio"])
    validas = [f for f in filas if f["cuenta"]]
    record = max(validas, key=lambda f: f["inscritos"])
    por_temp: dict[int, list[int]] = defaultdict(list)  # inscritos de los eventos que cuentan
    total_temp: Counter = Counter()  # todos los eventos de la temporada
    etiqueta: dict[int, str] = {}
    for f in filas:
        n, et = temporada(f["inicio"])
        total_temp[n] += 1
        etiqueta[n] = et
        if f["cuenta"]:
            por_temp[n].append(f["inscritos"])
    return {
        "eventos": len(filas),
        "inscripciones": sum(f["inscritos"] for f in validas),
        "personas": len(personas),
        "media": round(sum(f["inscritos"] for f in validas) / len(validas)),
        "record": record,
        "primero": filas[0]["inicio"],
        "temporadas": sorted(por_temp),
        "por_temporada": [(n, etiqueta[n], round(sum(v) / len(v)), total_temp[n]) for n, v in sorted(por_temp.items())],
        "ciudades": Counter(f["ciudad"] for f in filas).most_common(),
        "ponentes": len(set(PONENTES)) + PONENTES_SIN_CARTEL,
        "patrocinados": sum(1 for f in filas if f["slug"] not in SIN_PATROCINIO),
        "asc": [f for f in filas if f["slug"] in ASC_EVENT],
        "serie": [(temporada(f["inicio"])[0], f) for f in validas],
    }


# Perfil de cada red: al pulsar la tarjeta se abre
ENLACES_REDES = {
    "linkedin": "https://linkedin.com/company/asturiaswcraft",
    "x": "https://x.com/asturiaswcraft",
    "saraos": f"{BASE}{COMUNIDAD}",
    "telegram": "https://t.me/+F_0R2L0OowljMGY0",
    "bluesky": "https://bsky.app/profile/asturiascrafters.com",
    "eventoswiki": EVENTOS_WIKI + "/events",
}


def marca_de_agua(red: str) -> str:
    """Logo de la red como marca de agua: los mismos iconos que la sección Enlaces de la portada."""
    if red == "eventoswiki":
        return '<span class="red-stat__marca" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg></span>'
    portada = (RAIZ / "index.html").read_text(encoding="utf-8")
    m = re.search(rf'link__emoji--{red}" aria-hidden="true">(<svg.*?</svg>)', portada)
    if not m:
        return ""
    svg = re.sub(r' width="\d+" height="\d+"', "", m.group(1))
    return f'<span class="red-stat__marca" aria-hidden="true">{svg}</span>'


def grafica(d: dict) -> str:
    """Columnas de inscripciones por evento, agrupadas por temporada, con la media y el récord."""
    e = html.escape
    tope = max(f["inscritos"] for _, f in d["serie"])
    paso = 20 if tope > 40 else 10
    ymax = -(-tope // paso) * paso
    pct = lambda v: f"{v / ymax * 100:.2f}%"  # noqa: E731
    rejilla = "".join(f'<span class="evchart__grid" style="bottom: {pct(v)}"><span>{v}</span></span>'
                      for v in range(0, ymax + 1, paso))
    grupos: dict[int, list[dict]] = defaultdict(list)
    for n, f in d["serie"]:
        grupos[n].append(f)
    rec = d["record"]["slug"]
    cols = []
    for n, fs in sorted(grupos.items()):
        barras = "".join(
            f'<span class="evchart__col{" evchart__col--record" if f["slug"] == rec else ""}" tabindex="0" '
            f'style="height: {pct(f["inscritos"])}" '
            f'aria-label="{e(f["titulo"])}, {f["inicio"].day} {MESES_CORTOS[f["inicio"].month - 1]} {f["inicio"].year}: {f["inscritos"]}" '
            f'data-t="{e(f["titulo"])}" data-f="{f["inicio"].day} {MESES_CORTOS[f["inicio"].month - 1]} {f["inicio"].year}" '
            f'data-n="{f["inscritos"]}">'
            + (f'<b class="evchart__rec">{f["inscritos"]}</b>' if f["slug"] == rec else "") + '</span>'
            for f in fs)
        cols.append(f'<div class="evchart__temp" style="flex: {len(fs)}"><div class="evchart__cols">{barras}</div>'
                    f'<span class="evchart__lbl"><span class="llave" aria-hidden="true"><i class="llave__ext"></i><i class="llave__linea"></i>'
                    f'<i class="llave__pico"></i><i class="llave__linea"></i><i class="llave__ext llave__ext--d"></i></span>T{n}</span></div>')
    return (f'      <figure class="evchart">\n'
            f'        <div class="evchart__plot">{rejilla}'
            f'<span class="evchart__media" style="bottom: {pct(d["media"])}"><span>Media: {d["media"]} personas</span></span>'
            f'<div class="evchart__temps">{"".join(cols)}</div></div>\n'
            f'      </figure>\n')


COLORES_CIUDAD = {"Gijón": "var(--blue)", "Oviedo": "var(--yellow)"}


def donut(d: dict) -> str:
    """Reparto de eventos por ciudad: anillo con conic-gradient y leyenda con cifras."""
    e = html.escape
    total = sum(k for _, k in d["ciudades"])
    tramos, leyenda, acum = [], [], 0.0
    for ciudad, k in d["ciudades"]:
        color = COLORES_CIUDAD.get(ciudad, "var(--muted)")
        ini, fin = acum, acum + k / total * 360
        tramos.append(f"{color} {ini + .8:.1f}deg {fin - .8:.1f}deg, var(--card) {fin - .8:.1f}deg {fin + .8:.1f}deg")
        acum = fin
        leyenda.append(f'<li><span class="donut__punto" style="background: {color}"></span>'
                       f'<strong>{e(ciudad)}</strong><span class="donut__cifra">{k}<small> ({round(k / total * 100)}%)</small></span></li>')
    return (f'      <figure class="donut">\n'
            f'        <div class="donut__anillo" role="img" aria-label="{", ".join(f"{e(c)} {k}" for c, k in d["ciudades"])}" '
            f'style="background: conic-gradient(var(--card) 0deg .8deg, {", ".join(tramos)})">'
            f'<span class="donut__centro">{total}<small>eventos</small></span></div>\n'
            f'        <ul class="donut__leyenda">{"".join(leyenda)}</ul>\n'
            f'      </figure>\n')


def fmt(n: int | None) -> str:
    return "—" if n is None else f"{n:,}".replace(",", ".")


def pagina(d: dict, redes: dict[str, int | None], css_v: str) -> str:
    e = html.escape
    rec = d["record"]
    rec_fecha = f"{MESES_CORTOS[rec['inicio'].month - 1]} {rec['inicio'].year}"
    desde = f"{MESES_CORTOS[d['primero'].month - 1]} {d['primero'].year}"
    total_redes = sum(v for v in redes.values() if v)
    maximo = max(m for _, _, m, _ in d["por_temporada"]) or 1

    def cifra(valor: str, texto_: str, extra: str = "", clase: str = "") -> str:
        return (f'        <li class="stat{clase}"><span class="stat__num">{valor}</span>'
                f'<span class="stat__txt">{texto_}</span>'
                + (f'<span class="stat__extra">{extra}</span>' if extra else "") + "</li>\n")

    actual = temporada(datetime.now(MADRID))[0]
    barras = "".join(
        f'        <li class="bar{" bar--actual" if n == actual else ""}"><span class="bar__label">T{n}<small>{e(et)}</small>'
        + ('<span class="bar__actual">en curso</span>' if n == actual else '') + '</span>'
        f'<span class="bar__track"><span class="bar__fill" style="width: {round(m / maximo * 100)}%"></span></span>'
        f'<span class="bar__value">{m}<small> en {k} eventos</small></span></li>\n'
        for n, et, m, k in d["por_temporada"])
    ciudades = " y ".join(f"{k} en {e(c)}" for c, k in d["ciudades"])
    redes_li = "".join(
        f'        <li class="red-stat red-stat--{clave}">{marca_de_agua(clave)}<span class="red-stat__num">{fmt(redes.get(clave))}</span>'
        f'<a class="red-stat__txt" href="{ENLACES_REDES[clave]}" target="_blank" rel="noopener">{nombre}</a></li>\n'
        for clave, nombre in (("linkedin", "LinkedIn"), ("x", "X"), ("saraos", "Saraos"),
                              ("telegram", "Telegram"), ("bluesky", "Bluesky"), ("eventoswiki", "eventos.wiki")))
    hoy = datetime.now(MADRID)
    return f'''<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Estadísticas · ASC</title>
  <meta name="description" content="Asturias Software Crafters en números: eventos, inscripciones, ponentes y redes.">
  <link rel="canonical" href="https://asturiascrafters.com/stats">
  {alternativos('stats')}
  <link rel="icon" href="assets/logo.png" type="image/png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Nunito+Sans:opsz,wght@6..12,400;6..12,600;6..12,800;6..12,900&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css?v={css_v}">
</head>
<body class="archive">
  <!-- Generado por scripts/estadisticas.py: no editar a mano -->
  <header class="archive__top">
    <a class="archive__home" href="./">← Volver</a>
    {selector('stats')}
  </header>

  <main>
    <section class="section stats" aria-labelledby="stats-titulo">
      <h1 class="section__title" id="stats-titulo"><span class="brace">{{</span>ASC en números<span class="brace">}}</span></h1>

      <ul class="stats__grid">
{cifra(fmt(d["eventos"]), "eventos celebrados", ciudades)}{cifra(fmt(len(d["temporadas"])), "temporadas", f"desde {desde}")}{cifra(fmt(d["ponentes"]), "ponentes", "han subido a contar algo")}{cifra(fmt(d["media"]), "personas inscritas de media", "por evento", " stat--destacado")}{cifra(fmt(d["patrocinados"]), "eventos patrocinados", f"de {d['eventos']}, con apoyo de empresas e instituciones")}{cifra(fmt(len(d["asc"])), "eventos ASC", "sin ponente: lean coffee, lightning talks, open space…", " stat--asc")}{cifra(fmt(d["personas"]), "personas distintas", "se han apuntado alguna vez")}{cifra(fmt(rec["inscritos"]), "récord de inscripciones", f"{e(rec['titulo'])} ({rec_fecha})")}      </ul>

      <h2 class="stats__sub">Inscripciones de media</h2>
      <ul class="bars">
{barras}      </ul>

      <h2 class="stats__sub">Inscripciones por evento</h2>
{grafica(d)}
      <h2 class="stats__sub">Eventos por ciudad</h2>
{donut(d)}      <p class="stats__nota">Datos de <a href="{BASE}{COMUNIDAD}" target="_blank" rel="noopener">Saraos.tech</a>, actualizados el {hoy.day} {MESES_CORTOS[hoy.month - 1]} {hoy.year}. Las inscripciones son quienes se apuntan al evento, no quienes acaban viniendo. No cuentan los eventos con inscripción fuera de Saraos.</p>

      <h2 class="stats__sub">En redes <small>{fmt(total_redes)} en total</small></h2>
      <ul class="redes-stats">
{redes_li}      </ul>

    </section>

{gracias()}  </main>

  <footer class="footer">
    <img src="assets/logo-horizontal.png" alt="Asturias Software Crafters" class="footer__logo" width="730" height="245">
    <p>{{ASC}} © {hoy.year}</p>
    <p class="footer__cookies">Esta web no usa cookies.</p>
  </footer>
</body>
</html>
'''


def main() -> int:
    eventos = eventos_pasados()
    if not eventos:
        print("Saraos no devolvió eventos: no se toca la página.", file=sys.stderr)
        return 1
    datos = calcular(eventos)
    redes = leer_redes()
    css_v = re.search(r'styles\.css\?v=([^"]+)"', (RAIZ / "index.html").read_text(encoding="utf-8")).group(1)
    PAGINA.write_text(pagina(datos, redes, css_v), encoding="utf-8")
    print(f"{datos['eventos']} eventos · media {datos['media']} · {datos['personas']} personas · "
          f"{datos['ponentes']} ponentes · redes {redes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
