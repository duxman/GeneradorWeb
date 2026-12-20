<?php

declare(strict_types=1);

/**
 * Franja de ventajas con icono, separadas por líneas. Suele ir justo debajo de la portada.
 * $d: elementos [{icono, titulo, texto, url}]
 */
?>
<section class="ui-ventajas" aria-label="Ventajas">
  <div class="ui-contenedor">
    <ul class="ui-ventajas__lista">
      <?php foreach (lista($d, 'elementos') as $v): ?>
        <li class="ui-ventaja">
          <?php if (icono(txt($v, 'icono')) !== ''): ?><span class="ui-ventaja__icono"><?= icono($v['icono']) ?></span><?php endif; ?>
          <span>
            <?php if (txt($v, 'url') !== ''): ?>
              <a class="ui-ventaja__titulo" href="<?= e(url_segura($v['url'])) ?>"><?= e(txt($v, 'titulo')) ?></a>
            <?php else: ?>
              <strong class="ui-ventaja__titulo"><?= e(txt($v, 'titulo')) ?></strong>
            <?php endif; ?>
            <?php if (txt($v, 'texto') !== ''): ?><span class="ui-ventaja__texto"><?= e($v['texto']) ?></span><?php endif; ?>
          </span>
        </li>
      <?php endforeach; ?>
    </ul>
  </div>
</section>
