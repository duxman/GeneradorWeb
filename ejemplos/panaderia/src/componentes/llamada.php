<?php

declare(strict_types=1);

/**
 * Llamada a la acción centrada.
 * $d: titulo, texto, boton {texto, url}, boton2 {texto, url}
 */
?>
<section class="ui-seccion">
  <div class="ui-contenedor">
    <div class="ui-llamada">
      <h2><?= e(txt($d, 'titulo')) ?></h2>
      <?php if (txt($d, 'texto') !== ''): ?><p><?= e($d['texto']) ?></p><?php endif; ?>
      <?php foreach (['boton' => '', 'boton2' => ' ui-boton--borde'] as $k => $clase): ?>
        <?php if (is_array($d[$k] ?? null)): ?>
          <a class="ui-boton<?= $clase ?>" href="<?= e(url_segura($d[$k]['url'] ?? '')) ?>"><?= e(txt($d[$k], 'texto')) ?></a>
        <?php endif; ?>
      <?php endforeach; ?>
    </div>
  </div>
</section>
