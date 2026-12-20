<?php

declare(strict_types=1);

/**
 * Datos de contacto del negocio: dirección, teléfono, correo, horario e imagen o plano.
 * El teléfono y el correo salen también como texto (algunos navegadores no abren tel: o mailto:).
 * $d: titulo, intro, fondo_alt, direccion, localidad, telefono, correo, horario [{dias, horas}], imagen, alt,
 *     boton {texto, url}, mapa (por defecto sí si hay dirección), latitud, longitud
 * El mapa es de OpenStreetMap si hay coordenadas (no deja cookies) y, si no, de Google Maps con la dirección.
 */
$tel = preg_replace('/[^0-9+]/', '', txt($d, 'telefono'));
$lugar = implode(', ', array_filter([txt($d, 'direccion'), txt($d, 'localidad')], static fn ($v) => $v !== ''));
$coords = is_numeric($d['latitud'] ?? null) && is_numeric($d['longitud'] ?? null) ? [(float) $d['latitud'], (float) $d['longitud']] : null;
$mapa = ($d['mapa'] ?? true) !== false && ($coords !== null || txt($d, 'direccion') !== '');
if ($mapa) {
    if ($coords !== null) {
        [$la, $lo] = $coords;
        $src = 'https://www.openstreetmap.org/export/embed.html?' . http_build_query([
            'bbox' => sprintf('%.5f,%.5f,%.5f,%.5f', $lo - 0.006, $la - 0.003, $lo + 0.006, $la + 0.003),
            'layer' => 'mapnik', 'marker' => sprintf('%.5f,%.5f', $la, $lo)]);
        $destino = sprintf('%.6f,%.6f', $la, $lo);
    } else {
        $src = 'https://maps.google.com/maps?' . http_build_query(['q' => $lugar, 'z' => 16, 'output' => 'embed']);
        $destino = $lugar;
    }
    $llegar = 'https://www.google.com/maps/dir/?' . http_build_query(['api' => 1, 'destination' => $destino]);
}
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
      <div class="ui-contacto__acciones">
        <?php if (is_array($d['boton'] ?? null)): ?><a class="ui-boton" href="<?= e(url_segura($d['boton']['url'] ?? '')) ?>"><?= e(txt($d['boton'], 'texto')) ?></a><?php endif; ?>
        <?php if ($mapa): ?><a class="ui-boton ui-boton--borde" href="<?= e($llegar) ?>" rel="noopener" target="_blank"><?= icono('ubicacion') ?> Cómo llegar</a><?php endif; ?>
      </div>
    </div>
    <?php if ($mapa || txt($d, 'imagen') !== ''): ?>
      <div class="ui-contacto__visual">
        <?php if (txt($d, 'imagen') !== ''): ?>
          <img class="ui-contacto__imagen" src="<?= e(url_segura($d['imagen'])) ?>" alt="<?= e(txt($d, 'alt')) ?>" loading="lazy" width="800" height="600">
        <?php endif; ?>
        <?php if ($mapa): ?>
          <iframe class="ui-mapa" src="<?= e($src) ?>" title="Mapa: <?= e($lugar !== '' ? $lugar : 'ubicación') ?>" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
        <?php endif; ?>
      </div>
    <?php endif; ?>
  </div>
</section>
