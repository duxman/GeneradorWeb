<?php

declare(strict_types=1);

/**
 * Preguntas frecuentes plegables (details, sin JS).
 * $d: variante (lista|dos-columnas), antetitulo, titulo, intro, fondo_alt, elementos [{pregunta, respuesta}]
 */
$dos = txt($d, 'variante') === 'dos-columnas';
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor<?= $dos ? ' ui-faq-dos' : '' ?>">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <div class="ui-faq<?= $dos ? ' ui-faq--tarjetas' : '' ?>">
      <?php foreach (lista($d, 'elementos') as $f): ?>
        <details>
          <summary><?= e(txt($f, 'pregunta')) ?></summary>
          <p><?= e(txt($f, 'respuesta')) ?></p>
        </details>
      <?php endforeach; ?>
    </div>
  </div>
</section>
