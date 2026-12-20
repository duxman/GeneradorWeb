/*
 * Visor de imágenes para las galerías (.ui-galeria[data-galeria]).
 * Usa <dialog>; se cierra con Esc, con el botón o pulsando fuera. Flechas para pasar.
 * Sin este archivo, cada enlace abre la imagen sola: la galería sigue funcionando.
 */
(function () {
  'use strict';
  var galerias = document.querySelectorAll('[data-galeria]');
  if (!galerias.length || typeof HTMLDialogElement === 'undefined') { return; }

  var visor = document.createElement('dialog');
  visor.className = 'ui-visor';
  visor.setAttribute('aria-label', 'Visor de imágenes');
  var img = document.createElement('img');
  var pie = document.createElement('p');
  var barra = document.createElement('div');
  barra.className = 'ui-visor__barra';
  function boton(texto, etiqueta) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'ui-boton ui-boton--claro'; b.textContent = texto;
    b.setAttribute('aria-label', etiqueta);
    barra.appendChild(b);
    return b;
  }
  var antes = boton('←', 'Anterior');
  var cerrar = boton('Cerrar', 'Cerrar el visor');
  var despues = boton('→', 'Siguiente');
  visor.append(img, pie, barra);
  document.body.appendChild(visor);

  var enlaces = [];
  var actual = 0;
  function mostrar(i) {
    actual = (i + enlaces.length) % enlaces.length;
    var a = enlaces[actual];
    var miniatura = a.querySelector('img');
    var fig = a.closest('figure');
    var texto = fig && fig.querySelector('figcaption');
    img.src = a.getAttribute('href');
    img.alt = miniatura ? miniatura.alt : '';
    pie.textContent = texto ? texto.textContent : '';
  }

  galerias.forEach(function (g) {
    g.querySelectorAll('a').forEach(function (a) {
      var indice = enlaces.push(a) - 1;
      a.addEventListener('click', function (ev) {
        ev.preventDefault();
        mostrar(indice);
        visor.showModal();
      });
    });
  });

  antes.addEventListener('click', function () { mostrar(actual - 1); });
  despues.addEventListener('click', function () { mostrar(actual + 1); });
  cerrar.addEventListener('click', function () { visor.close(); });
  visor.addEventListener('click', function (ev) { if (ev.target === visor) { visor.close(); } });
  visor.addEventListener('keydown', function (ev) {
    if (ev.key === 'ArrowLeft') { mostrar(actual - 1); }
    if (ev.key === 'ArrowRight') { mostrar(actual + 1); }
  });
}());
