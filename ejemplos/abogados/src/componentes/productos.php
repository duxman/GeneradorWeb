<?php

declare(strict_types=1);

/**
 * Rejilla de productos de tienda: foto, nombre, precio (y anterior), etiqueta, valoración y botón.
 * $d: variante (rejilla|compacta|escaparate), titulo, intro, ver_todo {texto, url}, fondo_alt, moneda,
 *     elementos [{nombre, descripcion, precio (número), precio_anterior, etiqueta, valoracion (0-5), opiniones,
 *                 imagen, alt, url, boton (texto)}]
 */
$v = txt($d, 'variante', 'rejilla');
$moneda = txt($d, 'moneda', '€');
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <div class="ui-productos ui-productos--<?= e(in_array($v, ['rejilla', 'compacta', 'escaparate'], true) ? $v : 'rejilla') ?>">
      <?php foreach (lista($d, 'elementos') as $p): ?>
        <article class="ui-producto">
          <a class="ui-producto__foto" href="<?= e(url_segura(txt($p, 'url', '#'))) ?>">
            <img src="<?= e(url_segura(txt($p, 'imagen'))) ?>" alt="<?= e(txt($p, 'alt', txt($p, 'nombre'))) ?>" loading="lazy" width="600" height="600">
            <?php if (txt($p, 'etiqueta') !== ''): ?><span class="ui-producto__etiqueta"><?= e($p['etiqueta']) ?></span><?php endif; ?>
          </a>
          <div class="ui-producto__info">
            <h3><a href="<?= e(url_segura(txt($p, 'url', '#'))) ?>"><?= e(txt($p, 'nombre')) ?></a></h3>
            <?php if (txt($p, 'descripcion') !== ''): ?><p class="ui-suave"><?= e($p['descripcion']) ?></p><?php endif; ?>
            <?php if (isset($p['valoracion'])): ?>
              <?php $val = max(0, min(5, (float) $p['valoracion'])); ?>
              <p class="ui-valoracion" aria-label="<?= e(number_format($val, 1, ',', '') . ' de 5') ?>">
                <span class="ui-valoracion__estrellas" aria-hidden="true"><span class="ui-valoracion__llenas ui-v<?= (int) (round($val * 2) * 10) ?>">★★★★★</span>★★★★★</span>
                <?php if (isset($p['opiniones'])): ?><span class="ui-suave">(<?= (int) $p['opiniones'] ?>)</span><?php endif; ?>
              </p>
            <?php endif; ?>
            <p class="ui-producto__precio">
              <strong><?= e(dinero((float) ($p['precio'] ?? 0), $moneda)) ?></strong>
              <?php if (isset($p['precio_anterior'])): ?><s class="ui-suave"><?= e(dinero((float) $p['precio_anterior'], $moneda)) ?></s><?php endif; ?>
            </p>
            <a class="ui-boton ui-producto__boton" href="<?= e(url_segura(txt($p, 'url', '#'))) ?>"><?= icono('carrito') ?><?= e(txt($p, 'boton', 'Añadir')) ?></a>
          </div>
        </article>
      <?php endforeach; ?>
    </div>
  </div>
</section>
