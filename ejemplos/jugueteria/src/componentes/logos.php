<?php

declare(strict_types=1);

/**
 * Franja de nombres o logotipos de clientes, medios o marcas.
 * $d: titulo, elementos [{nombre, imagen}] (sin imagen se muestra el nombre como texto)
 */
?>
<section class="ui-seccion ui-seccion--estrecha">
  <div class="ui-contenedor">
    <?php if (txt($d, 'titulo') !== ''): ?><p class="ui-logos__titulo"><?= e($d['titulo']) ?></p><?php endif; ?>
    <ul class="ui-logos">
      <?php foreach (lista($d, 'elementos') as $l): ?>
        <li><?php if (txt($l, 'imagen') !== ''): ?><img src="<?= e(url_segura($l['imagen'])) ?>" alt="<?= e(txt($l, 'nombre')) ?>" loading="lazy" height="40"><?php else: ?><?= e(txt($l, 'nombre')) ?><?php endif; ?></li>
      <?php endforeach; ?>
    </ul>
  </div>
</section>
