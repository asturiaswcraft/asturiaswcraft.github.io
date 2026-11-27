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

## Seguidores de las redes

En la sección Enlaces se muestra cuánta gente sigue a ASC en Saraos, Telegram y Bluesky.
`scripts/redes.py` lee esas cifras públicas y las actualiza; lo ejecuta la misma Action semanal.
X y LinkedIn no publican sus cifras sin iniciar sesión: si se quieren mostrar, hay que añadir el
contador en `index.html` y poner el número a mano en `MANUALES` dentro del script.
