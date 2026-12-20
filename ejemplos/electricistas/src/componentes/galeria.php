<?php

declare(strict_types=1);

/**
 * Galería de imágenes en rejilla, mosaico o carrusel (scroll-snap). Al pulsar, se abre
 * el visor de assets/js/galeria.js; sin JS, el enlace abre la imagen sola.
 * $d: variante (rejilla|mosaico|carrusel), titulo, intro, fondo_alt,
 *     imagenes [{src, grande (opcional, la de alta resolución), alt, pie}]
 */
$v = txt($d, 'variante', 'rejilla');
$clase = ['mosaico' => ' ui-galeria--mosaico', 'carrusel' => ' ui-galeria--carrusel'][$v] ?? '';
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <div class="ui-galeria<?= $clase ?>" data-galeria<?= $v === 'carrusel' ? ' tabindex="0" role="region" aria-label="' . e(txt($d, 'titulo', 'Galería')) . '"' : '' ?>>
      <?php foreach (lista($d, 'imagenes') as $im): ?>
        <figure>
          <a href="<?= e(url_segura(txt($im, 'grande', txt($im, 'src')))) ?>">
            <img src="<?= e(url_segura(txt($im, 'src'))) ?>" alt="<?= e(txt($im, 'alt')) ?>" loading="lazy" width="600" height="600">
          </a>
          <?php if (txt($im, 'pie') !== ''): ?><figcaption><?= e($im['pie']) ?></figcaption><?php endif; ?>
        </figure>
      <?php endforeach; ?>
    </div>
  </div>
</section>
