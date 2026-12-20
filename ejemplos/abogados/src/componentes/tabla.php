<?php

declare(strict_types=1);

/**
 * Tabla de datos. En un proyecto real las filas salen de una consulta preparada con PDO.
 * $d: titulo, intro, fondo_alt, columnas [texto], filas [[valor]], texto_vacia
 */
$columnas = lista($d, 'columnas');
$filas = lista($d, 'filas');
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <div class="ui-tabla-envoltorio">
      <table class="ui-tabla">
        <thead><tr><?php foreach ($columnas as $c): ?><th scope="col"><?= e(is_string($c) ? $c : '') ?></th><?php endforeach; ?></tr></thead>
        <tbody>
          <?php if ($filas === []): ?>
            <tr><td colspan="<?= count($columnas) ?>" class="ui-suave"><?= e(txt($d, 'texto_vacia', 'No hay datos.')) ?></td></tr>
          <?php endif; ?>
          <?php foreach ($filas as $fila): ?>
            <tr><?php foreach ((array) $fila as $valor): ?><td><?= e(is_scalar($valor) ? (string) $valor : '') ?></td><?php endforeach; ?></tr>
          <?php endforeach; ?>
        </tbody>
      </table>
    </div>
  </div>
</section>
