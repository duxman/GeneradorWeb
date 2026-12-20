<?php

declare(strict_types=1);

/**
 * Noticias en rejilla, lista, destacada (una grande y el resto al lado), lateral (imagen grande alternando lados),
 * fondo (imagen de fondo con el titular encima) o deslizante (fila con scroll-snap; carrusel.js añade flechas).
 * $d: variante (rejilla|lista|destacada|lateral|fondo|deslizante), antetitulo, titulo, intro, ver_todo {texto, url}, fondo_alt,
 *     elementos [{titulo, resumen, fecha (AAAA-MM-DD), categoria, imagen, alt, url}]
 */
$v = txt($d, 'variante', 'rejilla');
$clase = ['lista' => 'ui-noticias-lista', 'destacada' => 'ui-noticias-destacada', 'lateral' => 'ui-noticias-lateral',
    'fondo' => 'ui-rejilla ui-noticias-fondo', 'deslizante' => 'ui-noticias-deslizante'][$v] ?? 'ui-rejilla';
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <div class="<?= $clase ?>"<?= $v === 'deslizante' ? ' data-carrusel tabindex="0" aria-label="' . e(txt($d, 'titulo', 'Noticias')) . '"' : '' ?>>
      <?php foreach (lista($d, 'elementos') as $n): ?>
        <article class="ui-tarjeta<?= $v === 'fondo' ? ' ui-tarjeta--sobre-foto' . (txt($n, 'imagen') === '' ? ' ui-tarjeta--color' : '') : '' ?>">
          <?php if (txt($n, 'imagen') !== ''): ?>
            <img class="ui-tarjeta__imagen" src="<?= e(url_segura($n['imagen'])) ?>" alt="<?= e(txt($n, 'alt')) ?>" loading="lazy" width="640" height="400">
          <?php endif; ?>
          <div class="ui-tarjeta__cuerpo">
            <div class="ui-noticia__meta">
              <?php if (txt($n, 'categoria') !== ''): ?><span class="ui-etiqueta"><?= e($n['categoria']) ?></span><?php endif; ?>
              <?php if (txt($n, 'fecha') !== ''): ?><time datetime="<?= e($n['fecha']) ?>"><?= e(fecha_legible($n['fecha'])) ?></time><?php endif; ?>
            </div>
            <h3><a class="ui-tarjeta__enlace" href="<?= e(url_segura($n['url'] ?? '#')) ?>"><?= e(txt($n, 'titulo')) ?></a></h3>
            <?php if (txt($n, 'resumen') !== ''): ?><p><?= e($n['resumen']) ?></p><?php endif; ?>
          </div>
        </article>
      <?php endforeach; ?>
    </div>
  </div>
</section>
