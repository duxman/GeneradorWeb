<?php

declare(strict_types=1);

/**
 * Formulario enviado por POST a la misma página, con token CSRF y validación en el servidor
 * (procesar_formularios en ayudas.php).
 * $d: id, titulo, intro, boton, mensaje_ok, fondo_alt,
 *     campos {nombre: {etiqueta, tipo (text|email|tel|number|date|textarea|select), obligatorio, max, opciones}}
 * $estado: el que devuelve procesar_formularios.
 */
$id = txt($d, 'id');
$est = $estado[$id] ?? ['enviado' => false, 'errores' => [], 'valores' => [], 'general' => ''];
?>
<section class="ui-seccion<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/_seccion_cabeza.php'; ?>
    <?php if ($est['enviado']): ?>
      <p class="ui-aviso ui-aviso--ok" role="status"><?= e(txt($d, 'mensaje_ok', 'Enviado. Gracias.')) ?></p>
    <?php elseif ($est['general'] !== ''): ?>
      <p class="ui-aviso ui-aviso--error" role="alert"><?= e($est['general']) ?></p>
    <?php elseif ($est['errores'] !== []): ?>
      <p class="ui-aviso ui-aviso--error" role="alert">Revisa los campos marcados.</p>
    <?php endif; ?>
    <form class="ui-formulario" method="post" novalidate>
      <input type="hidden" name="_csrf" value="<?= e(csrf_token()) ?>">
      <input type="hidden" name="_formulario" value="<?= e($id) ?>">
      <?php foreach ((array) ($d['campos'] ?? []) as $nombre => $c): ?>
        <?php
          $fid = e($id . '-' . $nombre);
          $error = $est['errores'][$nombre] ?? null;
          $valor = $est['valores'][$nombre] ?? '';
          $extra = (!empty($c['obligatorio']) ? ' required' : '') . ($error !== null ? ' aria-invalid="true" aria-describedby="' . $fid . '-error"' : '');
          $tipo = $c['tipo'] ?? 'text';
        ?>
        <div class="ui-campo">
          <label for="<?= $fid ?>"><?= e($c['etiqueta'] ?? $nombre) ?><?= !empty($c['obligatorio']) ? ' *' : '' ?></label>
          <?php if ($tipo === 'textarea'): ?>
            <textarea class="ui-control" id="<?= $fid ?>" name="<?= e($nombre) ?>" rows="5" maxlength="<?= (int) ($c['max'] ?? 2000) ?>"<?= $extra ?>><?= e($valor) ?></textarea>
          <?php elseif ($tipo === 'select'): ?>
            <select class="ui-control" id="<?= $fid ?>" name="<?= e($nombre) ?>"<?= $extra ?>>
              <option value="">Elige…</option>
              <?php foreach ($c['opciones'] ?? [] as $op): ?>
                <option value="<?= e($op) ?>"<?= $valor === $op ? ' selected' : '' ?>><?= e($op) ?></option>
              <?php endforeach; ?>
            </select>
          <?php else: ?>
            <input class="ui-control" id="<?= $fid ?>" name="<?= e($nombre) ?>" type="<?= e($tipo) ?>" maxlength="<?= (int) ($c['max'] ?? 200) ?>" value="<?= e($valor) ?>"<?= $extra ?>>
          <?php endif; ?>
          <?php if ($error !== null): ?><span class="ui-error" id="<?= $fid ?>-error"><?= e($error) ?></span><?php endif; ?>
        </div>
      <?php endforeach; ?>
      <button class="ui-boton" type="submit"><?= e(txt($d, 'boton', 'Enviar')) ?></button>
    </form>
  </div>
</section>
