/*
 * Total en vivo de los configuradores de presupuesto (form[data-presupuesto]).
 * Solo informa: el total válido lo calcula el servidor con sus propios precios.
 */
(function () {
  'use strict';
  document.querySelectorAll('form[data-presupuesto]').forEach(function (form) {
    var iva = parseFloat(form.dataset.iva || '0');
    var moneda = form.dataset.moneda || '€';
    var total = form.querySelector('[data-total]');
    var desglose = form.querySelector('[data-desglose]');
    var fmt = new Intl.NumberFormat('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    function calcular() {
      var base = 0;
      form.querySelectorAll('[data-precio]').forEach(function (el) {
        var precio = parseFloat(el.dataset.precio) || 0;
        if (el.type === 'checkbox') { base += el.checked ? precio : 0; }
        else { base += Math.max(0, parseInt(el.value, 10) || 0) * precio; }
        var fila = el.closest('.ui-opcion');
        if (fila) { fila.classList.toggle('ui-opcion--activa', el.type === 'checkbox' ? el.checked : (parseInt(el.value, 10) || 0) > 0); }
      });
      total.textContent = fmt.format(base * (1 + iva / 100)) + ' ' + moneda;
      desglose.textContent = 'Base ' + fmt.format(base) + ' ' + moneda + ' + IVA ' + iva + ' %';
    }
    form.addEventListener('input', calcular);
    form.addEventListener('change', calcular);
    calcular();
  });
}());
