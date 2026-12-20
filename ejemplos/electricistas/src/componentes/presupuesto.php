<?php

declare(strict_types=1);

/**
 * Configurador de presupuesto: el cliente marca servicios o pone cantidades, ve el total al momento
 * (assets/js/presupuesto.js) y lo envía con sus datos. El servidor recalcula el total con sus precios.
 * $d: id, titulo, intro, fondo_alt, moneda, iva (porcentaje), nota, boton, mensaje_ok,
 *     opciones [{campo, nombre, descripcion, precio, unidad, tipo (casilla|cantidad)}],
 *     campos {nombre: {...}} (los de contacto, como en formulario)
 * $estado: el que devuelve procesar_formularios.
 */
$id = txt($d, 'id');
$est = $estado[$id] ?? ['enviado' => false, 'errores' => [], 'valores' => [], 'general' => ''];
$moneda = txt($d, 'moneda', '€');
$iva = (float) ($d['iva'] ?? 21);
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>" id="presupuesto">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <?php if ($est['enviado']): ?>
      <p class="ui-aviso ui-aviso--ok" role="status">
        <?= e(txt($d, 'mensaje_ok', 'Solicitud recibida.')) ?>
        Total estimado: <strong><?= e(dinero((float) ($est['total'] ?? 0) * (1 + $iva / 100), $moneda)) ?></strong> (IVA incluido).
      </p>
    <?php elseif ($est['general'] !== ''): ?>
      <p class="ui-aviso ui-aviso--error" role="alert"><?= e($est['general']) ?></p>
    <?php elseif ($est['errores'] !== []): ?>
      <p class="ui-aviso ui-aviso--error" role="alert">Revisa los campos marcados.</p>
    <?php endif; ?>
    <form class="ui-presupuesto" method="post" data-presupuesto data-iva="<?= e((string) $iva) ?>" data-moneda="<?= e($moneda) ?>" novalidate>
      <input type="hidden" name="_csrf" value="<?= e(csrf_token()) ?>">
      <input type="hidden" name="_formulario" value="<?= e($id) ?>">
      <fieldset class="ui-presupuesto__opciones">
        <legend>Elige lo que necesitas</legend>
        <?php foreach (lista($d, 'opciones') as $o): ?>
          <?php
            $campo = txt($o, 'campo');
            $fid = e($id . '-' . $campo);
            $valor = $est['valores'][$campo] ?? '';
            $error = $est['errores'][$campo] ?? null;
          ?>
          <div class="ui-opcion">
            <?php if (txt($o, 'tipo', 'casilla') === 'cantidad'): ?>
              <label for="<?= $fid ?>"><strong><?= e(txt($o, 'nombre')) ?></strong><?php if (txt($o, 'descripcion') !== ''): ?><span class="ui-suave"><?= e($o['descripcion']) ?></span><?php endif; ?></label>
              <span class="ui-opcion__precio"><?= e(dinero((float) $o['precio'], $moneda)) ?><?= txt($o, 'unidad') !== '' ? ' / ' . e($o['unidad']) : '' ?></span>
              <input class="ui-control ui-opcion__cantidad" id="<?= $fid ?>" name="<?= e($campo) ?>" type="number" min="0" step="1" inputmode="numeric" value="<?= e($valor) ?>" placeholder="0" data-precio="<?= e((string) (float) $o['precio']) ?>"<?= $error !== null ? ' aria-invalid="true"' : '' ?>>
            <?php else: ?>
              <input class="ui-opcion__casilla" id="<?= $fid ?>" name="<?= e($campo) ?>" type="checkbox" value="1"<?= $valor === '1' ? ' checked' : '' ?> data-precio="<?= e((string) (float) $o['precio']) ?>">
              <label for="<?= $fid ?>"><strong><?= e(txt($o, 'nombre')) ?></strong><?php if (txt($o, 'descripcion') !== ''): ?><span class="ui-suave"><?= e($o['descripcion']) ?></span><?php endif; ?></label>
              <span class="ui-opcion__precio"><?= e(dinero((float) $o['precio'], $moneda)) ?><?= txt($o, 'unidad') !== '' ? ' / ' . e($o['unidad']) : '' ?></span>
            <?php endif; ?>
            <?php if ($error !== null): ?><span class="ui-error"><?= e($error) ?></span><?php endif; ?>
          </div>
        <?php endforeach; ?>
      </fieldset>
      <div class="ui-presupuesto__lateral">
        <div class="ui-presupuesto__total" aria-live="polite">
          <span>Total estimado</span>
          <strong data-total><?= e(dinero(0, $moneda)) ?></strong>
          <small class="ui-suave" data-desglose>Base 0,00 <?= e($moneda) ?> + IVA <?= e((string) $iva) ?> %</small>
          <?php if (txt($d, 'nota') !== ''): ?><small class="ui-suave"><?= e($d['nota']) ?></small><?php endif; ?>
        </div>
        <?php foreach ((array) ($d['campos'] ?? []) as $nombre => $c): ?>
          <?php
            $fid = e($id . '-' . $nombre);
            $error = $est['errores'][$nombre] ?? null;
            $extra = (!empty($c['obligatorio']) ? ' required' : '') . ($error !== null ? ' aria-invalid="true" aria-describedby="' . $fid . '-error"' : '');
          ?>
          <div class="ui-campo">
            <label for="<?= $fid ?>"><?= e($c['etiqueta'] ?? $nombre) ?><?= !empty($c['obligatorio']) ? ' *' : '' ?></label>
            <?php if (($c['tipo'] ?? 'text') === 'textarea'): ?>
              <textarea class="ui-control" id="<?= $fid ?>" name="<?= e($nombre) ?>" rows="3" maxlength="<?= (int) ($c['max'] ?? 2000) ?>"<?= $extra ?>><?= e($est['valores'][$nombre] ?? '') ?></textarea>
            <?php else: ?>
              <input class="ui-control" id="<?= $fid ?>" name="<?= e($nombre) ?>" type="<?= e($c['tipo'] ?? 'text') ?>" maxlength="<?= (int) ($c['max'] ?? 200) ?>" value="<?= e($est['valores'][$nombre] ?? '') ?>"<?= $extra ?>>
            <?php endif; ?>
            <?php if ($error !== null): ?><span class="ui-error" id="<?= $fid ?>-error"><?= e($error) ?></span><?php endif; ?>
          </div>
        <?php endforeach; ?>
        <button class="ui-boton" type="submit"><?= e(txt($d, 'boton', 'Pedir presupuesto')) ?></button>
      </div>
    </form>
  </div>
</section>
