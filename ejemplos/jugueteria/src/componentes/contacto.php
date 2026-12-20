<?php

declare(strict_types=1);

/**
 * Datos de contacto del negocio: dirección, teléfono, correo, horario e imagen o plano.
 * El teléfono y el correo salen también como texto (algunos navegadores no abren tel: o mailto:).
 * $d: titulo, intro, fondo_alt, direccion, telefono, correo, horario [{dias, horas}], imagen, alt, boton {texto, url}
 */
$tel = preg_replace('/[^0-9+]/', '', txt($d, 'telefono'));
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor ui-contacto">
    <div>
      <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
      <ul class="ui-contacto__datos">
        <?php if (txt($d, 'direccion') !== ''): ?><li><?= icono('ubicacion') ?><span><?= e($d['direccion']) ?></span></li><?php endif; ?>
        <?php if (txt($d, 'telefono') !== ''): ?><li><?= icono('telefono') ?><a href="tel:<?= e($tel) ?>"><?= e($d['telefono']) ?></a></li><?php endif; ?>
        <?php if (txt($d, 'correo') !== ''): ?><li><?= icono('sobre') ?><a href="mailto:<?= e($d['correo']) ?>"><?= e($d['correo']) ?></a></li><?php endif; ?>
      </ul>
      <?php if (lista($d, 'horario')): ?>
        <h3><?= icono('reloj') ?> Horario</h3>
        <dl class="ui-horario">
          <?php foreach (lista($d, 'horario') as $h): ?><dt><?= e(txt($h, 'dias')) ?></dt><dd><?= e(txt($h, 'horas')) ?></dd><?php endforeach; ?>
        </dl>
      <?php endif; ?>
      <?php if (is_array($d['boton'] ?? null)): ?><a class="ui-boton" href="<?= e(url_segura($d['boton']['url'] ?? '')) ?>"><?= e(txt($d['boton'], 'texto')) ?></a><?php endif; ?>
    </div>
    <?php if (txt($d, 'imagen') !== ''): ?>
      <img class="ui-contacto__imagen" src="<?= e(url_segura($d['imagen'])) ?>" alt="<?= e(txt($d, 'alt')) ?>" loading="lazy" width="800" height="600">
    <?php endif; ?>
  </div>
</section>
