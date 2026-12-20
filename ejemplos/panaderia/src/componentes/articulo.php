<?php

declare(strict_types=1);

/**
 * Artículo completo: cabecera, imagen con pie, cuerpo y cita destacada.
 * $d: categoria, titulo, entradilla, autor, fecha (AAAA-MM-DD), imagen, alt, pie_imagen,
 *     parrafos [texto], cita {texto, autor}, cita_tras (número de párrafo tras el que va la cita)
 *     _cuerpo_html: lo pone pintar_articulo() con el HTML limpio del fichero; el JSON no puede traerlo.
 */
$parrafos = lista($d, 'parrafos');
$cita = is_array($d['cita'] ?? null) ? $d['cita'] : null;
$tras = (int) ($d['cita_tras'] ?? 1);
?>
<section class="ui-seccion">
  <article class="ui-contenedor ui-articulo">
    <header class="ui-articulo__cabeza">
      <h1><?= e(txt($d, 'titulo')) ?></h1>
      <?php if (txt($d, 'entradilla') !== ''): ?><p class="ui-articulo__entradilla"><?= e($d['entradilla']) ?></p><?php endif; ?>
      <p class="ui-suave">
        <?php if (txt($d, 'categoria') !== ''): ?><span class="ui-articulo__categoria"><?= e($d['categoria']) ?></span> · <?php endif; ?>
        <?php if (txt($d, 'autor') !== ''): ?>Por <strong><?= e($d['autor']) ?></strong><?php endif; ?>
        <?php if (txt($d, 'fecha') !== ''): ?> · <time datetime="<?= e($d['fecha']) ?>"><?= e(fecha_legible($d['fecha'])) ?></time><?php endif; ?>
      </p>
    </header>
    <?php if (txt($d, 'imagen') !== ''): ?>
      <figure class="ui-articulo__imagen">
        <img src="<?= e(url_segura($d['imagen'])) ?>" alt="<?= e(txt($d, 'alt')) ?>" width="1200" height="675">
        <?php if (txt($d, 'pie_imagen') !== ''): ?><figcaption><?= e($d['pie_imagen']) ?></figcaption><?php endif; ?>
      </figure>
    <?php endif; ?>
    <div class="ui-articulo__cuerpo">
      <?php if (isset($d['_cuerpo_html']) && is_string($d['_cuerpo_html'])): ?>
        <?php /* Cuerpo de un fichero de artículo, ya limpiado por html_seguro() (nunca viene del JSON). */ ?>
        <?= $d['_cuerpo_html'] . "\n" ?>
      <?php endif; ?>
      <?php foreach ($parrafos as $i => $p): ?>
        <p><?= e(is_string($p) ? $p : '') ?></p>
        <?php if ($cita && $i + 1 === $tras): ?>
          <blockquote class="ui-cita">
            <p><?= e(txt($cita, 'texto')) ?></p>
            <?php if (txt($cita, 'autor') !== ''): ?><footer>— <?= e($cita['autor']) ?></footer><?php endif; ?>
          </blockquote>
        <?php endif; ?>
      <?php endforeach; ?>
    </div>
  </article>
</section>
