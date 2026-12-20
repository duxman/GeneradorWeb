<?php

declare(strict_types=1);

/**
 * Banner: franja de aviso arriba o bloque promocional con imagen.
 * $d: variante (franja|promocional), titulo, texto, imagen, alt, boton {texto, url}
 */
$boton = is_array($d['boton'] ?? null) ? $d['boton'] : null;
if (txt($d, 'variante', 'promocional') === 'franja'): ?>
<aside class="ui-banner-franja" aria-label="Aviso">
  <div class="ui-contenedor">
    <span><strong><?= e(txt($d, 'titulo')) ?></strong> <?= e(txt($d, 'texto')) ?></span>
    <?php if ($boton): ?><a href="<?= e(url_segura($boton['url'] ?? '')) ?>"><?= e(txt($boton, 'texto')) ?> →</a><?php endif; ?>
  </div>
</aside>
<?php else: ?>
<section class="ui-seccion">
  <div class="ui-contenedor">
    <div class="ui-banner">
      <div class="ui-banner__texto">
        <h2><?= e(txt($d, 'titulo')) ?></h2>
        <?php if (txt($d, 'texto') !== ''): ?><p><?= e($d['texto']) ?></p><?php endif; ?>
        <?php if ($boton): ?><a class="ui-boton" href="<?= e(url_segura($boton['url'] ?? '')) ?>"><?= e(txt($boton, 'texto')) ?></a><?php endif; ?>
      </div>
      <?php if (txt($d, 'imagen') !== ''): ?>
        <img src="<?= e(url_segura($d['imagen'])) ?>" alt="<?= e(txt($d, 'alt')) ?>" loading="lazy" width="800" height="500">
      <?php endif; ?>
    </div>
  </div>
</section>
<?php endif;
