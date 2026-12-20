<?php

declare(strict_types=1);

/**
 * Cómo funciona: pasos numerados en orden.
 * $d: titulo, intro, fondo_alt, elementos [{titulo, texto, icono}]
 */
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <ol class="ui-pasos">
      <?php foreach (lista($d, 'elementos') as $p): ?>
        <li class="ui-paso">
          <span class="ui-paso__marca" aria-hidden="true"><?= icono(txt($p, 'icono')) ?></span>
          <h3><?= e(txt($p, 'titulo')) ?></h3>
          <?php if (txt($p, 'texto') !== ''): ?><p><?= e($p['texto']) ?></p><?php endif; ?>
        </li>
      <?php endforeach; ?>
    </ol>
  </div>
</section>
