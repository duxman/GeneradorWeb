<?php

declare(strict_types=1);

/**
 * Portada (hero) al principio de la página.
 * $d: variante (centrada|izquierda|dividida|imagen), antetitulo, titulo, texto, imagen, alt, botones [{texto, url}]
 */
$v = txt($d, 'variante', 'centrada');
$clase = ['centrada' => ' ui-portada--centrada', 'dividida' => ' ui-portada--dividida', 'imagen' => ' ui-portada--imagen'][$v] ?? '';
$botones = lista($d, 'botones');
?>
<section class="ui-portada<?= $clase ?>">
  <?php if ($v === 'imagen' && txt($d, 'imagen') !== ''): ?>
    <img src="<?= e(url_segura($d['imagen'])) ?>" alt="" fetchpriority="high">
  <?php endif; ?>
  <div class="ui-contenedor">
    <div class="ui-portada__texto">
      <?php if (txt($d, 'antetitulo') !== ''): ?><span class="ui-etiqueta ui-etiqueta--acento"><?= e($d['antetitulo']) ?></span><?php endif; ?>
      <h1><?= e(txt($d, 'titulo')) ?></h1>
      <?php if (txt($d, 'texto') !== ''): ?><p><?= e($d['texto']) ?></p><?php endif; ?>
      <?php if ($botones): ?>
        <div class="ui-portada__acciones">
          <?php foreach ($botones as $i => $b): ?>
            <a class="ui-boton<?= $v === 'dividida' ? ($i === 0 ? '' : ' ui-boton--borde') : ($i === 0 ? ' ui-boton--claro' : ' ui-boton--borde ui-boton--claro') ?>" href="<?= e(url_segura($b['url'] ?? '')) ?>"><?= e(txt($b, 'texto')) ?></a>
          <?php endforeach; ?>
        </div>
      <?php endif; ?>
    </div>
    <?php if ($v === 'dividida' && txt($d, 'imagen') !== ''): ?>
      <img src="<?= e(url_segura($d['imagen'])) ?>" alt="<?= e(txt($d, 'alt')) ?>" width="800" height="600">
    <?php endif; ?>
  </div>
</section>
