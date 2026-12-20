<?php

declare(strict_types=1);

/** Cabecera común de sección: título, intro y enlace "ver todo". Lo incluyen otros componentes. */
$ver = is_array($d['ver_todo'] ?? null) ? $d['ver_todo'] : null;
if (txt($d, 'antetitulo') !== '' || txt($d, 'titulo') !== '' || txt($d, 'intro') !== '' || $ver): ?>
  <div class="ui-seccion__cabeza">
    <div>
      <?php if (txt($d, 'antetitulo') !== ''): ?><p class="ui-antetitulo"><?= e($d['antetitulo']) ?></p><?php endif; ?>
      <?php if (txt($d, 'titulo') !== ''): ?><h2><?= e($d['titulo']) ?></h2><?php endif; ?>
      <?php if (txt($d, 'intro') !== ''): ?><p class="ui-seccion__intro"><?= e($d['intro']) ?></p><?php endif; ?>
    </div>
    <?php if ($ver): ?><a href="<?= e(url_segura($ver['url'] ?? '')) ?>"><?= e(txt($ver, 'texto', 'Ver todo')) ?> →</a><?php endif; ?>
  </div>
<?php endif;
