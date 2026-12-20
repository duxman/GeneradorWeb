/* Botón de modo claro / oscuro (apariencia.selector_modo). Se carga en <head> para aplicar la elección
   guardada antes de pintar y evitar el destello; el botón está oculto hasta que este script lo activa. */
(function () {
  'use strict';
  var clave = 'generadorweb-modo';
  var raiz = document.documentElement;
  try {
    var guardado = localStorage.getItem(clave);
    if (guardado === 'claro' || guardado === 'oscuro') { raiz.setAttribute('data-modo', guardado); }
  } catch (e) { /* sin almacenamiento: se sigue al sistema */ }
  function actual() {
    var m = raiz.getAttribute('data-modo');
    if (m === 'claro' || m === 'oscuro') { return m; }
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'oscuro' : 'claro';
  }
  document.addEventListener('DOMContentLoaded', function () {
    Array.prototype.forEach.call(document.querySelectorAll('[data-cambiar-modo]'), function (boton) {
      function pintar() { boton.setAttribute('aria-pressed', String(actual() === 'oscuro')); }
      pintar();
      boton.hidden = false;
      boton.addEventListener('click', function () {
        var nuevo = actual() === 'oscuro' ? 'claro' : 'oscuro';
        raiz.setAttribute('data-modo', nuevo);
        try { localStorage.setItem(clave, nuevo); } catch (e) { /* nada */ }
        pintar();
      });
    });
  });
}());
