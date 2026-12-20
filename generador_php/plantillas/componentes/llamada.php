<?php

declare(strict_types=1);

/**
 * Llamada a la acción: bloque centrado (suave) o franja oscura de lado a lado (oscura).
 * $d: variante (suave|oscura), titulo, texto, boton {texto, url}, boton2 {texto, url}
 */
$oscura = txt($d, 'variante') === 'oscura';
?>
<section class="<?= $oscura ? 'ui-llamada-franja' : 'ui-seccion' ?>">
  <div class="ui-contenedor">
    <div class="ui-llamada<?= $oscura ? ' ui-llamada--oscura' : '' ?>">
      <div class="ui-llamada__texto">
        <h2><?= e(txt($d, 'titulo')) ?></h2>
        <?php if (txt($d, 'texto') !== ''): ?><p><?= e($d['texto']) ?></p><?php endif; ?>
      </div>
      <div class="ui-llamada__acciones">
        <?php foreach (['boton' => $oscura ? ' ui-boton--acento' : '', 'boton2' => $oscura ? ' ui-boton--claro' : ' ui-boton--borde'] as $k => $clase): ?>
          <?php if (is_array($d[$k] ?? null)): ?>
            <?php $url = url_segura($d[$k]['url'] ?? ''); ?>
            <a class="ui-boton<?= $clase ?>" href="<?= e($url) ?>"><?= icono_de_enlace($url) ?><?= e(txt($d[$k], 'texto')) ?></a>
          <?php endif; ?>
        <?php endforeach; ?>
      </div>
    </div>
  </div>
</section>
