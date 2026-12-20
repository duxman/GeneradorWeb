<?php

declare(strict_types=1);

/**
 * Pie de página sencillo o con columnas de enlaces.
 * $d: variante (simple|columnas), sitio, texto, columnas [{titulo, enlaces [{texto, url}]}],
 *     contacto {telefono, whatsapp, correo, direccion}, redes [{texto, url}], flotante (botón fijo de WhatsApp o llamar)
 */
?>
<footer class="ui-pie">
  <div class="ui-contenedor">
    <?php if (txt($d, 'variante') === 'columnas' && lista($d, 'columnas')): ?>
      <div class="ui-pie__columnas">
        <div>
          <h2><?= e(txt($d, 'sitio')) ?></h2>
        </div>
        <?php foreach (lista($d, 'columnas') as $col): ?>
          <nav aria-label="<?= e(txt($col, 'titulo')) ?>">
            <h2><?= e(txt($col, 'titulo')) ?></h2>
            <ul>
              <?php foreach (lista($col, 'enlaces') as $en): ?>
                <li><a href="<?= e(url_segura($en['url'] ?? '')) ?>"><?= e(txt($en, 'texto')) ?></a></li>
              <?php endforeach; ?>
            </ul>
          </nav>
        <?php endforeach; ?>
      </div>
    <?php endif; ?>
    <?php
    $c = is_array($d['contacto'] ?? null) ? $d['contacto'] : [];
    $tel = preg_replace('/[^0-9+]/', '', txt($c, 'telefono'));
    ?>
    <?php if (txt($c, 'telefono') !== '' || txt($c, 'correo') !== '' || txt($c, 'direccion') !== '' || lista($d, 'redes')): ?>
      <ul class="ui-pie__datos">
        <?php if (txt($c, 'direccion') !== ''): ?><li><?= icono('ubicacion') ?><?= e($c['direccion']) ?></li><?php endif; ?>
        <?php if (txt($c, 'telefono') !== ''): ?><li><?= icono('telefono') ?><a href="tel:<?= e($tel) ?>"><?= e($c['telefono']) ?></a></li><?php endif; ?>
        <?php if (txt($c, 'correo') !== ''): ?><li><?= icono('sobre') ?><a href="mailto:<?= e($c['correo']) ?>"><?= e($c['correo']) ?></a></li><?php endif; ?>
        <?php foreach (lista($d, 'redes') as $r): ?>
          <?php if (is_array($r)): ?><li><a href="<?= e(url_segura($r['url'] ?? '')) ?>" rel="noopener"><?= e(txt($r, 'texto')) ?></a></li><?php endif; ?>
        <?php endforeach; ?>
      </ul>
    <?php endif; ?>
    <p class="ui-pie__legal"><?= e(txt($d, 'texto')) ?></p>
  </div>
</footer>
<?php
$wa = preg_replace('/[^0-9]/', '', txt($c, 'whatsapp'));
if (!empty($d['flotante']) && ($wa !== '' || $tel !== '')):
    $url = $wa !== '' ? 'https://wa.me/' . $wa : 'tel:' . $tel; ?>
<a class="ui-flotante" href="<?= e($url) ?>"<?= $wa !== '' ? ' rel="noopener"' : '' ?>><?= icono_de_enlace($url) ?><span><?= $wa !== '' ? 'WhatsApp' : 'Llamar' ?></span></a>
<?php endif; ?>
