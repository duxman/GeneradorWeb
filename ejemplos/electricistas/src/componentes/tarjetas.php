<?php

declare(strict_types=1);

/**
 * Rejilla de tarjetas: con imagen, con icono o de precios.
 * $d: variante (imagen|icono|precio|servicio|sobre-foto), antetitulo, titulo, intro, ver_todo {texto, url}, fondo_alt,
 *     enlace_texto (variante servicio),
 *     elementos [{titulo, texto, imagen, alt, icono (1-2 caracteres), etiqueta, url,
 *                 precio, periodo, ventajas [texto], boton {texto, url}, destacada}]
 */
$v = txt($d, 'variante', 'imagen');
$con_foto = in_array($v, ['imagen', 'servicio', 'sobre-foto', 'mosaico'], true);
$sobre = $v === 'sobre-foto' || $v === 'mosaico';
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <div class="ui-rejilla<?= $v === 'mosaico' ? ' ui-rejilla--mosaico' : '' ?>">
      <?php foreach (lista($d, 'elementos') as $t): ?>
        <?php $boton = is_array($t['boton'] ?? null) ? $t['boton'] : null; ?>
        <article class="ui-tarjeta<?= $v !== 'imagen' && $v !== 'icono' ? ' ui-tarjeta--' . e($v) : '' ?><?= $v === 'mosaico' ? ' ui-tarjeta--sobre-foto' . (txt($t, 'imagen') === '' ? ' ui-tarjeta--color' : '') : '' ?><?= !empty($t['destacada']) ? ' ui-tarjeta--destacada' : '' ?>">
          <?php if ($con_foto && txt($t, 'imagen') !== ''): ?>
            <img class="ui-tarjeta__imagen" src="<?= e(url_segura($t['imagen'])) ?>" alt="<?= e(txt($t, 'alt')) ?>" loading="lazy" width="640" height="400">
          <?php endif; ?>
          <?php if ($sobre && txt($t, 'url') !== ''): ?><span class="ui-tarjeta__flecha" aria-hidden="true"><?= icono('flecha') ?></span><?php endif; ?>
          <div class="ui-tarjeta__cuerpo">
            <?php if ($v === 'servicio' && icono(txt($t, 'icono')) !== ''): ?><span class="ui-tarjeta__insignia" aria-hidden="true"><?= icono($t['icono']) ?></span><?php endif; ?>
            <?php if ($v === 'icono'): ?><span class="ui-tarjeta__icono" aria-hidden="true"><?= icono(txt($t, 'icono')) ?: e(mb_substr(txt($t, 'icono', mb_substr(txt($t, 'titulo'), 0, 1)), 0, 2)) ?></span><?php endif; ?>
            <?php if (txt($t, 'etiqueta') !== ''): ?><span><span class="ui-etiqueta<?= $v === 'precio' ? ' ui-etiqueta--acento' : '' ?>"><?= e($t['etiqueta']) ?></span></span><?php endif; ?>
            <h3>
              <?php if (txt($t, 'url') !== '' && !$boton): ?>
                <a class="ui-tarjeta__enlace" href="<?= e(url_segura($t['url'])) ?>"><?= e(txt($t, 'titulo')) ?></a>
              <?php else: ?>
                <?= e(txt($t, 'titulo')) ?>
              <?php endif; ?>
            </h3>
            <?php if ($v === 'precio' && txt($t, 'precio') !== ''): ?>
              <p class="ui-precio"><?= e($t['precio']) ?><?php if (txt($t, 'periodo') !== ''): ?> <span class="ui-suave"><?= e($t['periodo']) ?></span><?php endif; ?></p>
            <?php endif; ?>
            <?php if (txt($t, 'texto') !== ''): ?><p><?= e($t['texto']) ?></p><?php endif; ?>
            <?php if ($v === 'servicio' && txt($t, 'url') !== '' && !$boton): ?><span class="ui-tarjeta__mas" aria-hidden="true"><?= e(txt($d, 'enlace_texto', 'Ver más')) ?> →</span><?php endif; ?>
            <?php if (lista($t, 'ventajas')): ?>
              <ul class="ui-lista-ventajas">
                <?php foreach (lista($t, 'ventajas') as $vent): ?><li><?= e(is_string($vent) ? $vent : '') ?></li><?php endforeach; ?>
              </ul>
            <?php endif; ?>
            <?php if ($boton): ?>
              <div class="ui-tarjeta__pie">
                <a class="ui-boton<?= empty($t['destacada']) && $v === 'precio' ? ' ui-boton--borde' : '' ?>" href="<?= e(url_segura($boton['url'] ?? '')) ?>"><?= e(txt($boton, 'texto')) ?></a>
              </div>
            <?php endif; ?>
          </div>
        </article>
      <?php endforeach; ?>
    </div>
  </div>
</section>
