<?php

declare(strict_types=1);

/**
 * Portada (hero) al principio de la página.
 * $d: variante (centrada|izquierda|dividida|imagen|partida), antetitulo, insignia, titulo, destacado, texto,
 *     imagen, alt, botones [{texto, url}], nota
 * Los botones a tel:, mailto: o WhatsApp llevan su icono.
 */
$v = txt($d, 'variante', 'centrada');
$clase = ['centrada' => ' ui-portada--centrada', 'dividida' => ' ui-portada--dividida', 'imagen' => ' ui-portada--imagen',
    'partida' => ' ui-portada--partida'][$v] ?? '';
$botones = lista($d, 'botones');
$con_imagen = txt($d, 'imagen') !== '';
$clara = $v === 'dividida';
?>
<section class="ui-portada<?= $clase ?><?= $v === 'partida' && !$con_imagen ? ' ui-portada--sin-imagen' : '' ?>">
  <?php if ($v === 'imagen' && $con_imagen): ?>
    <img src="<?= e(url_segura($d['imagen'])) ?>" alt="" fetchpriority="high">
  <?php endif; ?>
  <div class="ui-contenedor">
    <div class="ui-portada__texto">
      <?php if (txt($d, 'insignia') !== ''): ?><p class="ui-insignia"><span class="ui-insignia__punto" aria-hidden="true"></span><?= e($d['insignia']) ?></p><?php endif; ?>
      <?php if (txt($d, 'antetitulo') !== ''): ?><span class="ui-etiqueta ui-etiqueta--acento"><?= e($d['antetitulo']) ?></span><?php endif; ?>
      <h1><?= titulo_destacado(txt($d, 'titulo'), txt($d, 'destacado')) ?></h1>
      <?php if (txt($d, 'texto') !== ''): ?><p><?= e($d['texto']) ?></p><?php endif; ?>
      <?php if ($botones): ?>
        <div class="ui-portada__acciones">
          <?php foreach ($botones as $i => $b): ?>
            <?php $url = url_segura($b['url'] ?? ''); ?>
            <a class="ui-boton<?= $clara ? ($i === 0 ? '' : ' ui-boton--borde') : ($i === 0 ? ($v === 'partida' ? ' ui-boton--acento' : ' ui-boton--claro') : ' ui-boton--borde ui-boton--claro') ?>" href="<?= e($url) ?>"><?= icono_de_enlace($url) ?><?= e(txt($b, 'texto')) ?></a>
          <?php endforeach; ?>
        </div>
      <?php endif; ?>
      <?php if (txt($d, 'nota') !== ''): ?><p class="ui-portada__nota"><?= icono('reloj') ?><?= e($d['nota']) ?></p><?php endif; ?>
    </div>
    <?php if ($v === 'dividida' && $con_imagen): ?>
      <img src="<?= e(url_segura($d['imagen'])) ?>" alt="<?= e(txt($d, 'alt')) ?>" width="800" height="600">
    <?php endif; ?>
  </div>
  <?php if ($v === 'partida' && $con_imagen): ?>
    <img class="ui-portada__foto" src="<?= e(url_segura($d['imagen'])) ?>" alt="<?= e(txt($d, 'alt')) ?>" width="960" height="720" fetchpriority="high">
  <?php endif; ?>
</section>
