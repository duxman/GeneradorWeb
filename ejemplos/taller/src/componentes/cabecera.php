<?php

declare(strict_types=1);

/**
 * Cabecera fija con logo, menú y botón opcional. En móvil el menú se pliega (details, sin JS).
 * $d: sitio, logo (imagen opcional), variante (simple|centrada), enlaces [{texto, url}], boton {texto, url}
 */
$enlaces = lista($d, 'enlaces');
$boton = is_array($d['boton'] ?? null) ? $d['boton'] : null;
$menu = static function () use ($enlaces, $boton): void { ?>
<nav class="ui-menu" aria-label="Principal">
  <?php foreach ($enlaces as $i => $en): ?>
    <a href="<?= e(url_segura($en['url'] ?? '')) ?>"<?= es_pagina_actual((string) ($en['url'] ?? '')) ? ' aria-current="page"' : '' ?>><?= e(txt($en, 'texto')) ?></a>
  <?php endforeach; ?>
  <?php if ($boton): ?>
    <a class="ui-boton" href="<?= e(url_segura($boton['url'] ?? '')) ?>"><?= e(txt($boton, 'texto')) ?></a>
  <?php endif; ?>
</nav>
<?php };
?>
<a class="ui-saltar" href="#contenido">Saltar al contenido</a>
<header class="ui-cabecera<?= txt($d, 'variante') === 'centrada' ? ' ui-cabecera--centrada' : '' ?>">
  <div class="ui-contenedor ui-cabecera__fila">
    <a class="ui-logo" href="./"><?php if (txt($d, 'logo') !== ''): ?><img src="<?= e(url_segura($d['logo'])) ?>" alt="" height="40"><?php endif; ?><?= e(txt($d, 'sitio')) ?></a>
    <?php if ($enlaces || $boton): ?>
      <?php $menu(); ?>
      <details class="ui-menu-movil">
        <summary>Menú</summary>
        <?php $menu(); ?>
      </details>
    <?php endif; ?>
  </div>
</header>
