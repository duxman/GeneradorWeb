<?php

declare(strict_types=1);

/**
 * Sección de texto plano.
 * $d: titulo, fondo_alt, parrafos [texto]
 */
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor"><div class="ui-prosa">
    <?php if (txt($d, 'titulo') !== ''): ?><h2><?= e($d['titulo']) ?></h2><?php endif; ?>
    <?php foreach (lista($d, 'parrafos') as $p): ?><p><?= e(is_string($p) ? $p : '') ?></p><?php endforeach; ?>
  </div></div>
</section>
