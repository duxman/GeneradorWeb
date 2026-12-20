/* Mapa de contacto bajo petición (RGPD): no se conecta con el servicio del mapa hasta que se pulsa «Ver mapa».
   Sin JS el botón sigue oculto y queda el enlace «Abrir en…». */
(function () {
  'use strict';
  document.querySelectorAll('[data-mapa]').forEach(function (caja) {
    var boton = caja.querySelector('[data-ver-mapa]');
    if (!boton) { return; }
    boton.hidden = false;
    boton.addEventListener('click', function () {
      var marco = document.createElement('iframe');
      marco.className = 'ui-mapa';
      marco.src = caja.getAttribute('data-mapa');
      marco.title = caja.getAttribute('data-titulo') || 'Mapa';
      marco.referrerPolicy = 'no-referrer-when-downgrade';
      caja.replaceWith(marco);
      marco.focus();
    });
  });
}());
