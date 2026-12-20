/* Flechas para las filas deslizantes ([data-carrusel]). Sin JS la fila se desliza igual con el dedo,
   la rueda o el teclado; las flechas solo se añaden si hay algo que desplazar. */
(function () {
  'use strict';
  document.querySelectorAll('[data-carrusel]').forEach(function (fila) {
    var caja = document.createElement('div');
    caja.className = 'ui-carrusel__flechas';
    [['anterior', -1, '\u2190'], ['siguiente', 1, '\u2192']].forEach(function (b) {
      var boton = document.createElement('button');
      boton.type = 'button';
      boton.className = 'ui-carrusel__flecha';
      boton.setAttribute('aria-label', b[0] === 'anterior' ? 'Anteriores' : 'Siguientes');
      boton.textContent = b[2];
      boton.addEventListener('click', function () {
        fila.scrollBy({ left: b[1] * fila.clientWidth * 0.85, behavior: 'smooth' });
      });
      caja.appendChild(boton);
    });
    if (fila.scrollWidth > fila.clientWidth + 4) { fila.after(caja); }
  });
}());
