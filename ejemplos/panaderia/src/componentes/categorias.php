<?php

declare(strict_types=1);

/**
 * Categorías o secciones: mosaico de fotos con nombre, o fila de botones (chips).
 * $d: variante (imagen|chips), titulo, intro, fondo_alt, elementos [{nombre, url, imagen, alt, detalle}]
 */
$v = txt($d, 'variante', 'imagen');
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?><?= $v === 'chips' ? ' ui-seccion--estrecha' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <?php if ($v === 'chips'): ?>
      <nav class="ui-chips" aria-label="<?= e(txt($d, 'titulo', 'Categorías')) ?>">
        <?php foreach (lista($d, 'elementos') as $c): ?><a href="<?= e(url_segura(txt($c, 'url', '#'))) ?>"><?= e(txt($c, 'nombre')) ?></a><?php endforeach; ?>
      </nav>
    <?php else: ?>
      <div class="ui-categorias">
        <?php foreach (lista($d, 'elementos') as $c): ?>
          <a class="ui-categoria" href="<?= e(url_segura(txt($c, 'url', '#'))) ?>">
            <img src="<?= e(url_segura(txt($c, 'imagen'))) ?>" alt="" loading="lazy" width="500" height="500">
            <span><strong><?= e(txt($c, 'nombre')) ?></strong><?php if (txt($c, 'detalle') !== ''): ?><small><?= e($c['detalle']) ?></small><?php endif; ?></span>
          </a>
        <?php endforeach; ?>
      </div>
    <?php endif; ?>
  </div>
</section>
