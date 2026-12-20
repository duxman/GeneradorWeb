<?php

declare(strict_types=1);

/**
 * Zonas a las que da servicio el negocio, con foto opcional. Si no lleva elementos, salen de sitio.alcance.
 * $d: variante (lista|etiquetas), antetitulo, titulo, intro, texto, imagen, alt, elementos [{nombre, url}], boton {texto, url}
 */
$v = txt($d, 'variante', 'lista');
$foto = txt($d, 'imagen') !== '';
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor<?= $foto ? ' ui-zonas--con-foto' : '' ?>">
    <?php if ($foto): ?>
      <img class="ui-zonas__foto" src="<?= e(url_segura($d['imagen'])) ?>" alt="<?= e(txt($d, 'alt')) ?>" loading="lazy" width="800" height="600">
    <?php endif; ?>
    <div>
      <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
      <?php if (txt($d, 'texto') !== ''): ?><p class="ui-zonas__texto"><?= e($d['texto']) ?></p><?php endif; ?>
      <ul class="ui-zonas ui-zonas--<?= $v === 'etiquetas' ? 'etiquetas' : 'lista' ?>">
        <?php foreach (lista($d, 'elementos') as $z): ?>
          <li>
            <?php if (txt($z, 'url') !== ''): ?>
              <a href="<?= e(url_segura($z['url'])) ?>"><?= $v === 'lista' ? icono('ubicacion') : '' ?><span><?= e(txt($z, 'nombre')) ?></span><?= $v === 'lista' ? icono('flecha') : '' ?></a>
            <?php else: ?>
              <span class="ui-zonas__item"><?= $v === 'lista' ? icono('ubicacion') : '' ?><span><?= e(txt($z, 'nombre')) ?></span></span>
            <?php endif; ?>
          </li>
        <?php endforeach; ?>
      </ul>
      <?php if (is_array($d['boton'] ?? null)): ?><a class="ui-boton" href="<?= e(url_segura($d['boton']['url'] ?? '')) ?>"><?= icono('ubicacion') ?><?= e(txt($d['boton'], 'texto')) ?></a><?php endif; ?>
    </div>
  </div>
</section>
