<?php

declare(strict_types=1);

/**
 * Cifras destacadas (logros, datos clave).
 * $d: titulo, intro, fondo_alt, elementos [{valor, texto}]
 */
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <div class="ui-cifras">
      <?php foreach (lista($d, 'elementos') as $c): ?>
        <div><span class="ui-cifra__valor"><?= e(txt($c, 'valor')) ?></span><span class="ui-cifra__texto"><?= e(txt($c, 'texto')) ?></span></div>
      <?php endforeach; ?>
    </div>
  </div>
</section>
