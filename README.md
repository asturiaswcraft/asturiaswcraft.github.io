# {ASC} Asturias Software Crafters

Web de la comunidad: https://asturiascrafters.com (dominio propio, configurado en el fichero `CNAME`; https://asturiaswcraft.github.io redirige aquí)

Es HTML y CSS estático, sin paso de compilación. GitHub Pages publica la rama `main` tal cual.

## Probar en local

```bash
python3 -m http.server 8095
```

y abrir http://localhost:8095

## Eventos automáticos

La sección "Últimos eventos" se actualiza sola cada lunes con la GitHub Action
`.github/workflows/eventos.yml`, que ejecuta `scripts/actualizar_eventos.py`:

- Lee los eventos de la comunidad en Saraos y se queda con los 4 más recientes.
- Descarga los carteles a `assets/eventos/` y reescribe el bloque entre
  `<!-- EVENTOS:INICIO -->` y `<!-- EVENTOS:FIN -->` de `index.html`.
- Si hay un evento próximo, genera también la sección "Próximo evento" (entre
  `<!-- PROXIMO:INICIO -->` y `<!-- PROXIMO:FIN -->`). La página la oculta sola en
  cuanto el evento termina, aunque la Action todavía no haya vuelto a pasar.
- Si Saraos falla o cambia su estructura, no toca nada (el error se ve en Actions).

Para lanzarlo a mano (por ejemplo, justo después de publicar un evento):
pestaña **Actions** → "Actualizar eventos desde Saraos" → **Run workflow**.

En local:

```bash
pip install pillow   # opcional, para redimensionar carteles
python3 scripts/actualizar_eventos.py
```

No edites a mano el bloque entre los marcadores: se sobrescribe en cada ejecución.

## Caché del CSS

GitHub Pages deja que los navegadores guarden `styles.css` un rato. Cada vez que cambies
el CSS, cambia también la versión del enlace en `index.html`
(`<link rel="stylesheet" href="styles.css?v=AAAA-MM-DD">`), para que los móviles
descarguen el nuevo y no mezclen HTML nuevo con CSS antiguo.

## Página de carteles

`catalog.html` reúne todos los carteles por temporadas (de septiembre a junio). La genera
`scripts/carteles.py` con la API pública de Saraos y la actualiza la misma Action semanal.
Las copias para la web van en `assets/carteles/`. La nube de temáticas de arriba se calcula con
la lista de `scripts/temas.py`: para añadir un tema basta con añadir una línea con su nombre y su patrón. Para guardar además los originales a tamaño
completo, ordenados por temporada, fuera del repositorio:

```bash
python3 scripts/carteles.py --originales ../asc-carteles
```

## Código de conducta

`codigo-de-conducta.html` (enlazada desde la tarjeta "Comunidad" de la portada) recoge el código de
conducta publicado en https://saraos.tech/@asturias-software-crafters/community. Es una página
estática: si se cambia el código en Saraos, hay que actualizarla a mano. Es una adaptación del
Berlin Code of Conduct (CC BY-SA 4.0), así que la atribución del final debe mantenerse.

## Estadísticas

`stats.html` (https://asturiascrafters.com/stats) muestra la comunidad en números (eventos, inscripciones, ponentes, patrocinio,
eventos ASC y redes). La genera `scripts/estadisticas.py` con la API de Saraos y las cifras públicas
de Telegram, Bluesky y eventos.wiki, y la actualiza la Action semanal.

Lo que no tiene dato público se mantiene a mano en el propio script:

- `PONENTES`: añadir cada ponente nuevo. `PONENTES_SIN_CARTEL`: los que no salen con nombre en los carteles.
- `MANUALES`: seguidores de LinkedIn y X.
- `SIN_PATROCINIO`: eventos sin patrocinador; el resto cuenta como patrocinado.
- `INSCRIPCION_FUERA`: eventos cuya inscripción no se hizo en Saraos (no cuentan en medias ni récords).
- `INSCRITOS_MANUALES`: cifras de inscritos corregidas a mano.

Los eventos ASC (sin ponente) son los de la lista `ASC_EVENT` de `scripts/carteles.py`, la misma que
pone la pegatina {ASC} en el catálogo.

## Versión en inglés

La web está también en inglés en `en/` (https://asturiascrafters.com/en/). Esas páginas no se
editan a mano: las genera `scripts/ingles.py` a partir de las castellanas, ajustando rutas,
idioma y selector ES/EN, y traduciendo los textos con las tablas del propio script. Los títulos
de los eventos se quedan en castellano (los eventos son en castellano).

Cada vez que cambies un texto en castellano, actualiza su traducción en `scripts/ingles.py` y
ejecuta:

```bash
python3 scripts/ingles.py
```

El script avisa si alguna traducción ya no encuentra su texto. La Action semanal lo ejecuta al
final, así que eventos, carteles y estadísticas llegan solos a la versión inglesa.

El selector ES/EN (`scripts/idiomas.py`) está en la barra de arriba de las subpáginas y, en la
portada, abajo a la derecha de la cabecera (escritorio) y como última opción del menú, con
banderas (móvil).
