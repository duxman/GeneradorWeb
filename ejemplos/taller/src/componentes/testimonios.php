<?php

declare(strict_types=1);

/**
 * Testimonios de clientes o usuarios.
 * $d: titulo, intro, fondo_alt, elementos [{texto, nombre, cargo, foto}]
 */
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <div class="ui-rejilla">
      <?php foreach (lista($d, 'elementos') as $t): ?>
        <figure class="ui-testimonio">
          <blockquote><p><?= e(txt($t, 'texto')) ?></p></blockquote>
          <figcaption>
            <?php if (txt($t, 'foto') !== ''): ?><img src="<?= e(url_segura($t['foto'])) ?>" alt="" loading="lazy" width="44" height="44"><?php endif; ?>
            <span><strong><?= e(txt($t, 'nombre')) ?></strong><?php if (txt($t, 'cargo') !== ''): ?><br><span class="ui-suave"><?= e($t['cargo']) ?></span><?php endif; ?></span>
          </figcaption>
        </figure>
      <?php endforeach; ?>
    </div>
  </div>
</section>
