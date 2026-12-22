"""Genera la versión en inglés de la web (carpeta en/) a partir de las páginas en castellano.

Las páginas castellanas son la fuente: este script las copia a en/, ajusta rutas, idioma y
selector ES/EN, y traduce los textos con las tablas de abajo. Así, todo lo que actualizan
los demás scripts (eventos, carteles, estadísticas) llega solo a la versión inglesa.

Si se cambia un texto en castellano, hay que cambiar también su traducción aquí: el script
avisa de las traducciones que ya no encuentra en la página para que no se queden atrás.

Lo ejecuta la Action semanal después de los demás scripts. En local:  python3 scripts/ingles.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from idiomas import DOMINIO, PAGINAS, selector  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "en"

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DIAS = {"Lunes": "Monday", "Martes": "Tuesday", "Miércoles": "Wednesday", "Jueves": "Thursday",
        "Viernes": "Friday", "Sábado": "Saturday", "Domingo": "Sunday"}

# ───────────────────────── Textos comunes a varias páginas ─────────────────────────
COMUNES = [
    ("← Volver", "← Back"),
    ("Esta web no usa cookies.", "This site uses no cookies."),
    ("Lugar por confirmar", "Venue TBC"),
    ("Gijón u Oviedo, Asturias", "Gijón or Oviedo, Asturias"),
    ("<small>Viernes por confirmar</small>", "<small>Friday, date TBC</small>"),
    ("asturiascrafters [arroba] gmail.com", "asturiascrafters [at] gmail.com"),
    ('alt="Ayuntamiento de Gijón"', 'alt="Gijón City Council"'),
    ("Cartel: ", "Poster: "),
    (">Próximo evento<", ">Upcoming event<"),
    ("¡Gracias a todos!", "Thank you all!"),
    ("A quienes venís, a quienes os animáis a contar algo y a quienes nos abrís las puertas. "
     "Sin vosotros no habría comunidad.",
     "To those of you who come along, to those of you who are keen to share something and to those "
     "of you who open your doors to us. Without you, there would be no community."),
    ('alt="Ayuntamiento de Oviedo"', 'alt="Oviedo City Council"'),
    ('alt="Talud de la Ería, espacio coworking"', 'alt="Talud de la Ería, co-working space"'),
    ('alt="Ayuntamiento de Gijón, Servicio de Relaciones Ciudadanas, CMI Ateneo de La Calzada"',
     'alt="Gijón City Council, Citizen Relations Service, CMI Ateneo de La Calzada"'),
]

# ───────────────────────── Portada ─────────────────────────
INICIO = [
    # Aviso de 'Próximo evento' sin fecha (scripts/actualizar_eventos.py, seccion_teaser)
    ("Detalles muy pronto", "Details coming soon"),
    ("Una charla que no te puedes perder", "A talk you won't want to miss"),
    ('Síguenos en <span class="saraos-logo">', 'Follow us on <span class="saraos-logo">'),
    ("Nuestra misión es generar un punto de encuentro para aprender y estar en comunidad alrededor de la tecnología.",
     "Our mission is to create a meeting place for learning and building a community centred around technology."),
    ("ASC: Tu comunidad en Asturias", "ASC: Your community in Asturias"),
    ('aria-label="¿Tienes algo que contar? Call for things abierto"', 'aria-label="Got something to share? Call for things open"'),
    ("¿Tienes algo que contar?", "Got something to share?"),
    ("Logo de Asturias Software Crafters: lanzar confeti", "Asturias Software Crafters logo: throw confetti"),
    ("Nuestra misión es generar un punto de encuentro, en el formato que sea, para aprender y estar en comunidad alrededor de la tecnología.",
     "Our mission is to create a meeting place, in whatever format, to learn and build a community centred around technology."),
    ("Gijón/Oviedo · Asturias</li>", "Gijón/Oviedo · Asturias, Spain</li>"),
    ("Un viernes al mes", "One Friday a month"),
    ("De septiembre a junio", "From September to June"),
    ('aria-label="Secciones"', 'aria-label="Sections"'),
    ("Abrir menú", "Open menu"),
    ("Cerrar menú", "Close menu"),
    ('>Qué hacemos</a>', '>What we do</a>'),
    ('>Enlaces</a>', '>Links</a>'),
    ('>Eventos</a>', '>Events</a>'),
    ('>Equipo</a>', '>Team</a>'),
    ('>Colaboradores</a>', '>Partners</a>'),
    (">Propón tu idea<", ">Suggest your idea<"),
    ('Apúntate en <span class="saraos-logo">', 'Sign up on <span class="saraos-logo">'),
    ("Qué hacemos<span", "What we do<span"),
    ('title="Ver todos los carteles">Charlas<', 'title="See all the posters">Talks<'),
    ("Temas variados", "All kinds of topics"),
    ("No hace falta ser experto: si te has peleado con algo y has aprendido, ya tienes charla. "
     "Código, IA, producto, personas… la tecnología está en (casi) todo.",
     "You don't need to be an expert: if you've struggled with something and learnt from it, "
     "you've got a talk. Code, AI, product, people… technology is in (almost) everything."),
    ("<h3>Talleres</h3>", "<h3>Workshops</h3>"),
    ("Trae portátil", "Bring your laptop"),
    ("Sesiones prácticas para probar herramientas y técnicas nuevas con las manos en el teclado.",
     "Hands-on sessions to try out new tools and techniques with your fingers on the keyboard."),
    ("<h3>Dinámicas</h3>", "<h3>Group activities</h3>"),
    ("Participativo", "Participatory"),
    ("Open spaces, debates y otros formatos en los que cualquiera puede sentarse y dar su opinión.",
     "Open spaces, debates and other formats where anyone can sit down and have their say."),
    ('title="Ver el código de conducta">Comunidad<', 'title="Read the code of conduct">Community<'),
    ('href="codigo-de-conducta.html"', 'href="code-of-conduct.html"'),
    ("Espacio seguro", "Safe space"),
    ("Un sitio donde pasar un buen rato, conocer gente del sector y alargar la conversación con algo de cenar.",
     "A place to have a good time, meet people from the sector and keep the conversation going over a bite to eat."),
    ("Enlaces<span", "Links<span"),
    ("Eventos en Saraos.Tech", "Events on Saraos.Tech"),
    ("Apúntate al próximo", "Sign up for the next one"),
    ("Canal de Telegram", "Telegram channel"),
    ("Avisos, ofertas de empleo, salidas a otros eventos…", "Announcements, job vacancies, trips to other events…"),
    ("Últimos eventos", "Latest events"),
    ("La localización exacta puede cambiar en cada evento: echa un vistazo a cada convocatoria para saber dónde nos vemos.",
     "The exact location may vary for each event: check each event listing to find out where we're meeting."),
    ("Ver todos los eventos →", "View all events →"),
    ("Equipo actual", "Current team"),
    ("En pausa", "On a break"),
    ("Formamos parte de", "We're part of"),
    ("La red de personas que dinamizamos comunidades tech de habla hispana",
     "The network of people who drive Spanish-speaking tech communities"),
    ("Colaboran<span", "Partners<span"),
    ("Quiero%20colaborar%20con%20ASC", "I%27d%20like%20to%20collaborate%20with%20ASC"),
    ("¿Tu empresa o institución quiere echar una mano? Escríbenos a", "Would your company or organisation like to lend a hand? Write to us at"),
    ("También han colaborado", "They've also supported us"),
    ("Conferencias amigas", "Partner conferences"),
    ("Una charla, un taller, una dinámica o algo que todavía no tiene nombre. Aunque nos llamemos "
     "<em>Software Crafters</em>, no nos cerramos a nada: si te apetece compartirlo, aquí tiene sitio.",
     "A talk, a workshop, an activity or something that hasn't been named yet. Although we're called "
     "<em>Software Crafters</em>, we're open to anything: if you fancy sharing it, there's a place for "
     "it here."),
    ("Asturias Software Crafters: saludar", "Asturias Software Crafters: say hello"),
    ("¡Hola!</span>", "Hello!</span>"),
    ("¡Hola! <button", "Hello! <button"),
    ('aria-label="Saludar"', 'aria-label="Say hello"'),
]

# ───────────────────────── Catálogo ─────────────────────────
CATALOGO = [
    ("Todos los carteles de los eventos de Asturias Software Crafters, temporada a temporada.",
     "All the posters for Asturias Software Crafters events, season by season."),
    ('aria-label="Temporadas"', 'aria-label="Seasons"'),
    ('aria-label="Ir a una temporada"', 'aria-label="Go to a season"'),
    ('disabled>Temporadas</option>', 'disabled>Seasons</option>'),
    ("Carteles de Asturias Software Crafters", "Asturias Software Crafters posters"),
    ("¿De qué hablamos?", "What do we talk about?"),
    ("Call For Things: propón tu idea", "Call For Things: suggest your idea"),
]
TEMAS = {
    "Agilidad": "Agile", "Arquitectura": "Architecture", "Código limpio": "Clean code",
    "Diseño de sistemas": "System design", "Emprendimiento": "Entrepreneurship",
    "Finanzas personales": "Personal finance", "Hablar en público": "Public speaking",
    "IA": "AI", "Liderazgo": "Leadership", "Negocio": "Business", "Psicología": "Psychology",
    "Retrospectivas": "Retrospectives", "Videojuegos": "Video games", "Comunidad": "Community",
    "Producto": "Product", "Logística": "Logistics",
}

# ───────────────────────── Estadísticas ─────────────────────────
STATS = [
    ("<title>Estadísticas · ASC</title>", "<title>Stats · ASC</title>"),
    ("Asturias Software Crafters en números: eventos, inscripciones, ponentes y redes.",
     "Asturias Software Crafters in figures: events, registrations, speakers and social media."),
    ("ASC en números", "ASC in figures"),
    (">eventos celebrados<", ">events held<"),
    (">temporadas<", ">seasons<"),
    (">ponentes<", ">speakers<"),
    ("han subido a contar algo", "have taken to the stage to speak"),
    ("personas inscritas de media", "registered attendees on average"),
    (">por evento<", ">per event<"),
    (">eventos patrocinados<", ">sponsored events<"),
    (">eventos ASC<", ">ASC events<"),
    ("sin ponente: lean coffee, lightning talks, open space…", "without a speaker: lean coffee, lightning talks, open space…"),
    (">personas distintas<", ">unique attendees<"),
    ("se han apuntado alguna vez", "who have registered at least once"),
    ("récord de inscripciones", "record number of registrations"),
    ("Inscripciones de media</h2>", "Average registrations</h2>"),
    ("Eventos por ciudad</h2>", "Events by city</h2>"),
    ("<small>eventos</small></span></div>", "<small>events</small></span></div>"),
    ("Inscripciones por evento</h2>", "Registrations per event</h2>"),
    (' personas</span>', ' people</span>'),
    ('<span>Media: ', '<span>Average: '),
    (">en curso<", ">in progress<"),
    ("En redes", "On social media"),
    (" en total</small>", " in total</small>"),
    ("Datos de <a", "Data from <a"),
    (", actualizados el ", ", updated on "),
    ("Las inscripciones son quienes se apuntan al evento, no quienes acaban viniendo. "
     "No cuentan los eventos con inscripción fuera de Saraos.",
     "Registrations refer to those who sign up for the event, not those who actually attend. "
     "Events with registration outside of Saraos are not included."),
]

# ───────────────────────── Código de conducta ─────────────────────────
CONDUCTA = [
    ("<title>Código de conducta · ASC</title>", "<title>Code of conduct · ASC</title>"),
    ("Código de conducta de Asturias Software Crafters: un espacio amigable, seguro y acogedor para todas las personas.",
     "Asturias Software Crafters Code of Conduct: a friendly, safe and welcoming space for everyone."),
    ("Código de conducta<span", "Code of conduct<span"),
    ("Queremos que cualquiera se sienta a gusto en ASC, tanto en los eventos como en nuestros canales. "
     "Estas son las normas que nos hemos propuesto cumplir y que esperamos que las personas cumplan al "
     "acudir o participar en alguno de nuestros eventos o canales.",
     "We want everyone to feel at ease at ASC, both at events and on our channels. These are the rules "
     "we have set out to follow and which we expect people to adhere to when attending or participating "
     "in any of our events or channels."),
    ("<h2>Nuestro propósito</h2>", "<h2>Our purpose</h2>"),
    ("Un objetivo principal de <strong>Asturias Software Crafters</strong> es ser inclusivos para la mayor "
     "cantidad de personas, con la mayor variedad de orígenes y conocimientos posibles. Como tal, nos "
     "comprometemos a ofrecer un ambiente amigable, seguro y acogedor para todas las personas, sin importar "
     "género, orientación sexual, discapacidad, etnia, estado socio-económico, religión, nivel de "
     "experiencia, nacionalidad, apariencia física, identidad y expresión de género.",
     "A primary goal of <strong>Asturias Software Crafters</strong> is to be inclusive to the largest number "
     "of people, with the most varied and diverse backgrounds possible. As such, we are committed to providing "
     "a friendly, safe and welcoming environment for all, regardless of gender, sexual orientation, disability, "
     "ethnicity, socio-economic status, religion, level of experience, nationality, physical appearance, "
     "gender identity and expression."),
    ("Este Código de Conducta expresa nuestras expectativas con respecto a quienes participan de nuestra "
     "comunidad, así como también las consecuencias de comportamientos inaceptables.",
     "This Code of Conduct outlines our expectations for all those who participate in our community, as well "
     "as the consequences for unacceptable behaviour."),
    ("Invitamos a todos los que participan de nuestros eventos a ayudarnos a crear experiencias seguras y "
     "positivas para todos.",
     "We invite everyone who takes part in our events to help us create safe and positive experiences for everyone."),
    ("<h2>Ciudadanía de Código/Cultura/Tecnología abierta</h2>", "<h2>Open source/culture/tech citizenship</h2>"),
    ("Un objetivo suplementario de este Código de Conducta es incrementar la ciudadanía de código, cultura y "
     "tecnología abierta, incentivando a sus participantes a reconocer y fortalecer las relaciones entre "
     "nuestras acciones y sus efectos en nuestra comunidad.",
     "A supplemental goal of this Code of Conduct is to increase open source, culture and tech citizenship by "
     "encouraging participants to recognise and strengthen the relationships between our actions and their "
     "effects on our community."),
    ("Las comunidades son espejo de las sociedades en las cuales existen y las acciones positivas son "
     "esenciales para contrarrestar las diversas formas de desigualdad y abuso de poder que existen en una sociedad.",
     "Communities mirror the societies in which they exist, and positive action is essential to counteract the "
     "many forms of inequality and abuses of power that exist in society."),
    ("Si ves a alguien haciendo un esfuerzo extra por asegurarse de que nuestra comunidad es acogedora, "
     "amistosa e incentiva a todos los que participan en ella a contribuir de manera completa, nos gustaría saberlo.",
     "If you see someone making an extra effort to ensure our community is welcoming, friendly and encourages "
     "all participants to contribute to the fullest extent, we want to know."),
    ("<h2>Comportamiento esperado</h2>", "<h2>Expected behaviour</h2>"),
    ("Participa de un modo auténtico y activo. Al hacerlo contribuyes a la salud y longevidad de esta comunidad.",
     "Participate in an authentic and active way. In doing so, you contribute to the health and longevity of this community."),
    ("Ejercita la consideración y el respeto en tu discurso y en tus acciones.",
     "Exercise consideration and respect in your speech and actions."),
    ("Intenta colaborar para evitar conflictos.", "Attempt collaboration before conflict."),
    ("Abstente de discursos o comportamientos despectivos, discriminatorios o abusivos.",
     "Refrain from demeaning, discriminatory or harassing behaviour and speech."),
    ("Sé consciente de tu entorno y de los demás participantes. Alerta a los organizadores de la comunidad si "
     "notas alguna situación peligrosa, alguien sufriendo una situación comprometedora o violaciones de este "
     "Código de Conducta, incluso si parecieran poco importantes.",
     "Be mindful of your surroundings and of your fellow participants. Alert community organisers if you notice "
     "a dangerous situation, someone in distress, or violations of this Code of Conduct, even if they seem minor."),
    ("<h2>Comportamiento inaceptable</h2>", "<h2>Unacceptable behaviour</h2>"),
    ("Comportamientos inaceptables incluyen: discursos o acciones intimidantes, acosadores, abusivos, "
     "discriminatorios, despectivos o degradantes. El alcance incluye a todos los participantes de nuestra "
     "comunidad online en todos los eventos y comunicaciones personales llevadas a cabo en el contexto de las "
     "actividades de nuestra comunidad. Los lugares en donde se lleven a cabo eventos de la comunidad pueden ser "
     "compartidos con gente ajena a la misma; por favor, sé respetuoso hacia las autoridades de dichos lugares.",
     "Unacceptable behaviours include: intimidating, harassing, abusive, discriminatory, derogatory or demeaning "
     "speech or actions. This applies to all community participants, online and at all events and one-to-one "
     "communications carried out in the context of community activities. Community event venues may be shared "
     "with people outside the community; please be respectful towards those in charge of those venues."),
    ("Acoso incluye: daño o perjuicio verbal o escrito relacionado con género, orientación sexual, raza, "
     "religión, discapacidad; uso inapropiado de imágenes de desnudez; intimidación deliberada, acecho o "
     "persecución; fotografías o grabaciones abusivas; interrupción sostenida de presentaciones u otros eventos; "
     "contacto físico inapropiado y atención sexual no deseada.",
     "Harassment includes: harmful or prejudicial verbal or written comments related to gender, sexual "
     "orientation, race, religion or disability; inappropriate use of nudity in public spaces; deliberate "
     "intimidation, stalking or following; harassing photography or recording; sustained disruption of talks or "
     "other events; inappropriate physical contact and unwelcome sexual attention."),
    ("<h2>Consecuencias del comportamiento inaceptable</h2>", "<h2>Consequences of unacceptable behaviour</h2>"),
    ("No serán tolerados los comportamientos inaceptables de parte de cualquier miembro de la comunidad, "
     "incluidos patrocinadores y aquellos con autoridad para tomar decisiones. Se espera de todos los miembros "
     "el inmediato cumplimiento al solicitársele suspender comportamientos inaceptables.",
     "Unacceptable behaviour from any community member, including sponsors and those with decision-making "
     "authority, will not be tolerated. Anyone asked to stop unacceptable behaviour is expected to comply immediately."),
    ("Si un miembro incurre en comportamientos inaceptables, los organizadores de la comunidad pueden "
     "sancionarlo de cualquier forma que se considere apropiada, incluyendo la suspensión temporal o permanente "
     "de su participación en la comunidad, sin previo aviso.",
     "If a community member engages in unacceptable behaviour, the community organisers may take any action "
     "they deem appropriate, up to and including a temporary ban or permanent expulsion from the community "
     "without warning."),
    ("<h2>Si eres testigo o víctima de comportamiento inaceptable</h2>",
     "<h2>If you witness or are subject to unacceptable behaviour</h2>"),
    ("Si eres víctima o testigo de comportamiento inaceptable, o tienes cualquier otra preocupación o problema, "
     "por favor notifícalo a un organizador de la comunidad tan pronto como sea posible en ",
     "If you are subject to or witness unacceptable behaviour, or have any other concerns, please notify a "
     "community organiser as soon as possible at "),
    ("Además, los organizadores de la comunidad se encuentran disponibles para ayudar a los miembros a "
     "contactar a las fuerzas policiales locales o, de lo contrario, para ayudar a sentirse seguros a aquellos "
     "que hayan sido víctimas de comportamiento inaceptable. En el contexto de eventos presenciales, los "
     "organizadores también proveerán escolta a las personas que hayan sufrido dichas experiencias.",
     "Additionally, community organisers are available to help community members engage with local law "
     "enforcement or otherwise help those experiencing unacceptable behaviour feel safe. In the context of "
     "in-person events, organisers will also provide escorts as desired by the person experiencing distress."),
    ("Todas las quejas serán revisadas e investigadas, generando un resultado apropiado a las circunstancias. "
     "Las personas en la organización están obligadas a mantener confidencialidad de la persona que reportó el incidente.",
     "All complaints will be reviewed and investigated and will result in a response that is deemed necessary "
     "and appropriate to the circumstances. Organisers are obliged to keep the identity of the person reporting "
     "the incident confidential."),
    ("<h2>Desagravios</h2>", "<h2>Addressing grievances</h2>"),
    ("Si sientes que has sido falsa o injustamente acusado de violar este Código de Conducta, se te sugiere "
     "notificar a uno de los organizadores del evento con una descripción concisa del agravio. El mismo será "
     "contemplado y resuelto de acuerdo a las políticas existentes.",
     "If you feel you have been falsely or unfairly accused of violating this Code of Conduct, you should notify "
     "one of the event organisers with a concise description of your grievance. Your grievance will be handled "
     "in accordance with our existing governing policies."),
    ("<h2>Alcance</h2>", "<h2>Scope</h2>"),
    ("Se espera que todos los participantes de la comunidad se atengan a este Código de Conducta en todos los "
     "lugares de encuentro de la comunidad —online o en persona— así como en todas las comunicaciones uno a uno "
     "relacionadas con actividades de la comunidad.",
     "We expect all community participants to abide by this Code of Conduct in all community venues, online and "
     "in person, as well as in all one-to-one communications pertaining to community business."),
    ("Este código de conducta aplica tanto a eventos de la comunidad como a otros espacios públicos donde una "
     "persona esté en representación de la comunidad. Ejemplos de esto incluyen el uso de la cuenta oficial de "
     "correo electrónico, publicaciones a través de las redes sociales oficiales, o presentaciones con personas "
     "designadas en eventos online u offline.",
     "This code of conduct applies both within community events and in public spaces when an individual is "
     "representing the community. Examples include using the official email address, posting via the official "
     "social media accounts, or acting as a designated representative at an online or offline event."),
    ("<h2>Atribución</h2>", "<h2>Attribution</h2>"),
    ("Este Código de Conducta es una adaptación del ", "This Code of Conduct is adapted from the "),
    ("https://berlincodeofconduct.org/es", "https://berlincodeofconduct.org/"),
    (", distribuido bajo una licencia Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0).",
     ", distributed under a Creative Commons Attribution-ShareAlike 4.0 International licence (CC BY-SA 4.0)."),
    ("https://creativecommons.org/licenses/by-sa/4.0/deed.es", "https://creativecommons.org/licenses/by-sa/4.0/"),
    ('title="Licencia CC BY-SA 4.0"', 'title="CC BY-SA 4.0 licence"'),
    ('alt="Licencia Creative Commons Reconocimiento-CompartirIgual 4.0"',
     'alt="Creative Commons Attribution-ShareAlike 4.0 licence"'),
    ("¿Has vivido o visto algo que no encaja con este código? Escríbenos a",
     "Have you experienced or witnessed something that goes against this code? Please write to us at"),
    (", a cualquiera de <a", ", via any of <a"),
    (">nuestras redes</a> o habla con cualquier persona de la organización durante el evento.",
     ">our social media channels</a> or speak to any member of the organising team during the event."),
]

TABLAS = {"inicio": INICIO, "catalogo": CATALOGO, "stats": STATS, "conducta": CONDUCTA}


def fechas(t: str) -> str:
    meses = "|".join(MESES)
    t = re.sub(rf"\b({'|'.join(DIAS)}) (\d{{1,2}}) de ({meses})\b",
               lambda m: f"{DIAS[m[1]]} {m[2]} {MONTHS[MESES.index(m[3])]}", t)
    cortos = "|".join(CORTOS)
    t = re.sub(rf"\b(\d{{1,2}}) ({cortos}) (\d{{4}})\b",
               lambda m: f"{m[1]} {SHORT[CORTOS.index(m[2])]} {m[3]}", t)
    t = re.sub(rf"\b({cortos}) (\d{{4}})\b", lambda m: f"{SHORT[CORTOS.index(m[1])]} {m[2]}", t)
    t = re.sub(r"(\d{4}), en ", r"\1, in ", t)  # «13 nov 2026, en Gijón»
    t = re.sub(r", de (\d\d:\d\d) a (\d\d:\d\d)", r", \1 to \2", t)
    t = re.sub(r", a las (\d\d:\d\d)", r", at \1", t)
    return re.sub(r"\bdesde ([A-Z][a-z]{2} \d{4})", r"since \1", t)


def rutas(t: str, pagina: str) -> str:
    """Las páginas inglesas viven en en/: los recursos están un nivel por encima."""
    t = re.sub(r'(src|href)="(assets/|styles\.css)', r'\1="../\2', t)
    t = t.replace('<html lang="es">', '<html lang="en">')
    t = t.replace('content="es_ES"', 'content="en_GB"')
    _, _, ruta_es, ruta_en = PAGINAS[pagina]
    for atributo in ('<link rel="canonical" href="', '<meta property="og:url" content="'):
        t = t.replace(f"{atributo}{DOMINIO}{ruta_es}\"", f"{atributo}{DOMINIO}{ruta_en}\"")
    return re.sub(r'<nav class="lang( lang--banderas)?" aria-label="Idioma">.*?</nav>',
                  lambda m: selector(pagina, "en", banderas=bool(m[1])), t)


def traducir(t: str, pagina: str) -> tuple[str, list[str]]:
    perdidas = []
    pares = COMUNES + TABLAS[pagina]
    for es, en in sorted(pares, key=lambda p: -len(p[0])):
        if es in t:
            t = t.replace(es, en)
        elif (es, en) not in COMUNES:
            perdidas.append(es[:70])
    t = re.sub(r"(LinkedIn|X|Web) de ([^\"<]+)\"",
               lambda m: f"{m[2]}'s {'website' if m[1] == 'Web' else m[1]}\"", t)
    if pagina == "catalogo":
        t = re.sub(r'(<li class="topic[^"]*">)([^<]+)(</li>)', lambda m: m[1] + TEMAS.get(m[2], m[2]) + m[3], t)
        t = re.sub(r"\bTemporada (\d+)", r"Season \1", t)
        t = re.sub(r">(\d+) eventos? en ", lambda m: f">{m[1]} event{'s' if m[1] != '1' else ''} in ", t)
    if pagina == "inicio":
        # Fecha de Últimos eventos y, en el aviso con la fecha ya confirmada, la línea del 📆 y el sello
        t = re.sub(r'(📆</span><span>|event__fecha">)(\d{1,2}) de (\w+)(?: de( \d{4}))?<',
                   lambda m: f"{m[1]}{m[2]} {MONTHS[MESES.index(m[3])]}{m[4] or ''}<", t)
        t = t.replace('aria-label="Fecha confirmada"', 'aria-label="Date confirmed"')
        t = t.replace(">Fecha</text>", ">Date</text>").replace(">confirmada</text>", ">confirmed</text>")
        t = re.sub(r'teaser__mes">(\w+) de (\d{4})<',
                   lambda m: f'teaser__mes">{MONTHS[MESES.index(m[1].lower())]} {m[2]}<', t)
        t = re.sub(r'(teaser__falso" aria-hidden="true"><strong>\{ASC\} - )(\w+)<',
                   lambda m: f"{m[1]}{MONTHS[MESES.index(m[2])]}<", t)
        t = re.sub(r'title="Temporada (\d+)"', r'title="Season \1"', t)
        # Solo en inglés: aviso de que los eventos son en castellano, bajo la misión
        t = re.sub(r'(<p class="band__subtitle">.*?</p>)',
                   r'\1\n        <p class="band__nota">* Our events are mostly in Spanish, although we '
                   r"don't rule out holding some in English in the future.</p>", t, count=1)
    if pagina == "stats":
        t = re.sub(r" en (\d+) eventos<", r" across \1 events<", t)
        t = re.sub(r"(\d+) en ([^<]+?) y (\d+) en ([^<]+?)<", r"\1 in \2 and \3 in \4<", t)
        t = re.sub(r"\bde (\d+), con apoyo de empresas e instituciones", r"out of \1, backed by companies and institutions", t)
        t = re.sub(r"(\d)\.(\d{3})\b", r"\1,\2", t)  # 1.015 -> 1,015
    return fechas(t), perdidas


def main() -> int:
    DESTINO.mkdir(exist_ok=True)
    avisos = 0
    for pagina, (fichero_es, fichero_en, _, _) in PAGINAS.items():
        origen = RAIZ / fichero_es
        if not origen.exists():
            print(f"Aviso: falta {fichero_es}, no se genera en/{fichero_en}", file=sys.stderr)
            continue
        texto, perdidas = traducir(rutas(origen.read_text(encoding="utf-8"), pagina), pagina)
        (DESTINO / fichero_en).write_text(texto, encoding="utf-8")
        for p in perdidas:
            avisos += 1
            print(f"Aviso: en {fichero_es} ya no aparece «{p}…»: revisa su traducción", file=sys.stderr)
        print(f"en/{fichero_en}")
    return 0 if not avisos else 0  # los avisos no deben tumbar la Action


if __name__ == "__main__":
    sys.exit(main())
