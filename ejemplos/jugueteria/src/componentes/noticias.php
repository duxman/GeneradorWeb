<?php

declare(strict_types=1);

/**
 * Noticias en rejilla, lista o destacada (una grande y el resto al lado).
 * $d: variante (rejilla|lista|destacada), titulo, intro, ver_todo {texto, url}, fondo_alt,
 *     elementos [{titulo, resumen, fecha (AAAA-MM-DD), categoria, imagen, alt, url}]
 */
$v = txt($d, 'variante', 'rejilla');
$clase = ['lista' => 'ui-noticias-lista', 'destacada' => 'ui-noticias-destacada'][$v] ?? 'ui-rejilla';
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <div class="<?= $clase ?>">
      <?php foreach (lista($d, 'elementos') as $n): ?>
        <article class="ui-tarjeta">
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
