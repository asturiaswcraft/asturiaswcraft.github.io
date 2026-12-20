// Monta el correo al cargar la página, para que no esté entero en el HTML
// y no lo recojan los bots que solo leen el código fuente.
// Uso: <a data-correo data-asunto="…">usuario [arroba] dominio</a>
// Si el enlace tiene más contenido, el texto que cambia va en <span data-correo-texto>.
(() => {
  const correo = ['asturiascrafters', 'gmail.com'].join('@');
  document.querySelectorAll('[data-correo]').forEach((a) => {
    const asunto = a.dataset.asunto ? `?subject=${a.dataset.asunto}` : '';
    a.href = `mailto:${correo}${asunto}`;
    const texto = a.querySelector('[data-correo-texto]') || (a.children.length ? null : a);
    if (texto) texto.textContent = correo;
  });
})();
