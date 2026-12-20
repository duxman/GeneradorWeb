<?php

declare(strict_types=1);

/**
 * Pie de página sencillo o con columnas de enlaces.
 * $d: variante (simple|columnas), sitio, texto, columnas [{titulo, enlaces [{texto, url}]}]
 */
?>
<footer class="ui-pie">
  <div class="ui-contenedor">
    <?php if (txt($d, 'variante') === 'columnas' && lista($d, 'columnas')): ?>
      <div class="ui-pie__columnas">
        <div>
          <h2><?= e(txt($d, 'sitio')) ?></h2>
        </div>
        <?php foreach (lista($d, 'columnas') as $col): ?>
          <nav aria-label="<?= e(txt($col, 'titulo')) ?>">
            <h2><?= e(txt($col, 'titulo')) ?></h2>
            <ul>
              <?php foreach (lista($col, 'enlaces') as $en): ?>
                <li><a href="<?= e(url_segura($en['url'] ?? '')) ?>"><?= e(txt($en, 'texto')) ?></a></li>
              <?php endforeach; ?>
            </ul>
          </nav>
        <?php endforeach; ?>
      </div>
    <?php endif; ?>
    <p class="ui-pie__legal"><?= e(txt($d, 'texto')) ?></p>
  </div>
</footer>
