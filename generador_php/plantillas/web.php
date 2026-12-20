<?php

declare(strict_types=1);

/**
 * Motor de las páginas: lee config/sitio.json (fuera de public/) y pinta la página pedida.
 *
 * Para cambiar la web solo se edita config/sitio.json: datos del negocio, contacto, menú,
 * noticias, galería, estilo, gama y las secciones de cada página. Ver ESTANDAR.md.
 * La ruta se puede cambiar con la variable de entorno GENERADORWEB_CONFIG.
 */

require_once __DIR__ . '/ayudas.php';

/**
 * Ruta del JSON de configuración.
 *
 * @return string
 */
function ruta_config(): string
{
    $env = getenv('GENERADORWEB_CONFIG');
    return is_string($env) && $env !== '' ? $env : __DIR__ . '/../config/sitio.json';
}

/**
 * Lee y comprueba la configuración (una vez por petición).
 *
 * @return array<string, mixed>
 * @throws RuntimeException Si falta o no es válida.
 */
function config(): array
{
    static $cfg = null;
    if ($cfg !== null) {
        return $cfg;
    }
    $ruta = ruta_config();
    $texto = is_file($ruta) ? file_get_contents($ruta) : false;
    if ($texto === false) {
        throw new RuntimeException('No se encuentra la configuración en ' . $ruta);
    }
    try {
        $datos = json_decode($texto, true, 64, JSON_THROW_ON_ERROR);
    } catch (JsonException $e) {
        throw new RuntimeException('config/sitio.json no es un JSON válido: ' . $e->getMessage());
    }
    if (!is_array($datos) || !is_array($datos['sitio'] ?? null) || txt($datos['sitio'], 'nombre') === ''
        || !is_array($datos['paginas'] ?? null)) {
        throw new RuntimeException('config/sitio.json necesita sitio.nombre y paginas.');
    }
    return $cfg = $datos;
}

/**
 * Sección de la configuración como array (o [] si falta).
 *
 * @param array<string, mixed> $cfg Configuración.
 * @param string $clave Clave de primer nivel.
 * @return array<mixed>
 */
function bloque(array $cfg, string $clave): array
{
    return is_array($cfg[$clave] ?? null) ? $cfg[$clave] : [];
}

/**
 * Completa los datos de una sección con los datos generales del sitio, sin pisar lo que ya tenga.
 * Mismas reglas que aplicar_defectos() en el generador (generador_php/config.py).
 *
 * @param string $tipo Tipo de componente.
 * @param array<string, mixed> $d Datos de la sección.
 * @param array<string, mixed> $cfg Configuración.
 * @return array<string, mixed>
 */
function con_datos_del_sitio(string $tipo, array $d, array $cfg): array
{
    $sitio = bloque($cfg, 'sitio');
    $contacto = bloque($cfg, 'contacto');
    $vacio = static fn (string $k): bool => !isset($d[$k]) || $d[$k] === '' || $d[$k] === [];
    switch ($tipo) {
        case 'cabecera':
            if ($vacio('sitio')) { $d['sitio'] = txt($sitio, 'nombre'); }
            if ($vacio('logo') && txt($sitio, 'logo') !== '') { $d['logo'] = $sitio['logo']; }
            if ($vacio('enlaces')) { $d['enlaces'] = bloque($cfg, 'menu'); }
            break;
        case 'portada':
            if ($vacio('titulo')) { $d['titulo'] = txt($sitio, 'titulo', txt($sitio, 'nombre')); }
            if ($vacio('texto')) { $d['texto'] = txt($sitio, 'descripcion'); }
            break;
        case 'noticias':
        case 'galeria':
            $clave = $tipo === 'noticias' ? 'elementos' : 'imagenes';
            if ($vacio($clave)) {
                $todo = bloque($cfg, $tipo);
                $max = (int) ($d['max'] ?? 0);
                $d[$clave] = $max > 0 ? array_slice($todo, 0, $max) : $todo;
            }
            break;
        case 'contacto':
            foreach (['direccion', 'telefono', 'correo', 'horario'] as $k) {
                if ($vacio($k) && isset($contacto[$k])) { $d[$k] = $contacto[$k]; }
            }
            if ($vacio('imagen') && txt($contacto, 'imagen') !== '') { $d['imagen'] = $contacto['imagen']; }
            break;
        case 'pie':
            if ($vacio('sitio')) { $d['sitio'] = txt($sitio, 'nombre'); }
            if ($vacio('texto')) { $d['texto'] = '© ' . date('Y') . ' ' . txt($sitio, 'nombre'); }
            if ($vacio('contacto')) { $d['contacto'] = $contacto; }
            if ($vacio('redes')) { $d['redes'] = bloque($cfg, 'redes'); }
            break;
    }
    return $d;
}

/**
 * Convierte la lista de campos de un formulario en el mapa que usan los componentes y el validador.
 *
 * @param array<int, mixed> $lista Campos tal como están en el JSON.
 * @return array<string, array<string, mixed>>
 */
function campos_de(array $lista): array
{
    $campos = [];
    foreach ($lista as $c) {
        if (!is_array($c) || preg_match('/^[a-z][a-z0-9_]{0,40}$/', txt($c, 'nombre')) !== 1) {
            continue;
        }
        $tipo = txt($c, 'tipo', 'text');
        $campos[$c['nombre']] = [
            'etiqueta' => txt($c, 'etiqueta', $c['nombre']),
            'tipo' => $tipo,
            'obligatorio' => !empty($c['obligatorio']),
            'max' => (int) ($c['max'] ?? ($tipo === 'textarea' ? 2000 : 200)),
            'opciones' => array_values(array_filter(lista($c, 'opciones'), 'is_string')),
        ];
    }
    return $campos;
}

/**
 * Prepara las secciones de una página: datos del sitio y definición de sus formularios.
 *
 * @param array<int, mixed> $secciones Secciones del JSON.
 * @param array<string, mixed> $cfg Configuración.
 * @return array{0: array<int, array{0: string, 1: array<string, mixed>}>, 1: array<string, array<string, mixed>>}
 */
function preparar_secciones(array $secciones, array $cfg): array
{
    $piezas = [];
    $formularios = [];
    foreach ($secciones as $s) {
        if (!is_array($s) || !in_array($s['tipo'] ?? null, COMPONENTES, true)) {
            error_log('generadorweb: sección sin tipo válido, se omite');
            continue;
        }
        $tipo = $s['tipo'];
        $d = con_datos_del_sitio($tipo, $s, $cfg);
        unset($d['tipo']);
        if ($tipo === 'formulario' || $tipo === 'presupuesto') {
            $id = 'formulario-' . (count($formularios) + 1);
            $contacto = campos_de(lista($d, 'campos'));
            $todos = $contacto;
            $precios = [];
            if ($tipo === 'presupuesto') {
                foreach (lista($d, 'opciones') as $o) {
                    if (!is_array($o) || preg_match('/^[a-z][a-z0-9_]{0,40}$/', txt($o, 'campo')) !== 1) {
                        continue;
                    }
                    $cantidad = txt($o, 'tipo', 'casilla') === 'cantidad';
                    $todos[$o['campo']] = ['etiqueta' => txt($o, 'nombre'), 'tipo' => $cantidad ? 'cantidad' : 'casilla',
                        'obligatorio' => false, 'max' => 6, 'max_cantidad' => (int) ($o['max'] ?? 999), 'opciones' => []];
                    $precios[$o['campo']] = (float) ($o['precio'] ?? 0);
                }
            }
            $d['id'] = $id;
            $d['campos'] = $contacto;
            $formularios[$id] = ['campos' => $todos] + ($precios ? ['precios' => $precios] : []);
        }
        $piezas[] = [$tipo, $d];
    }
    return [$piezas, $formularios];
}

/**
 * Pinta una página de config/sitio.json.
 *
 * @param string $id Clave de la página en "paginas" (index, contacto...).
 * @return void
 */
function pintar_pagina(string $id): void
{
    try {
        $cfg = config();
    } catch (RuntimeException $e) {
        error_log('generadorweb: ' . $e->getMessage());
        http_response_code(500);
        header('Content-Type: text/plain; charset=utf-8');
        echo PHP_SAPI === 'cli' ? $e->getMessage() . "\n" : "La web no está bien configurada. Revisa config/sitio.json.\n";
        return;
    }
    $pagina = $cfg['paginas'][$id] ?? null;
    if (!is_array($pagina)) {
        http_response_code(404);
        echo 'Página no encontrada.';
        return;
    }
    $sitio = bloque($cfg, 'sitio');
    $ap = bloque($cfg, 'apariencia');
    $css = __DIR__ . '/../public/assets/css';
    $estilo = txt($ap, 'estilo', 'base');
    $gama = txt($ap, 'gama', 'marino');
    // Solo nombres sencillos y que existan: nunca se arma una ruta arbitraria con el JSON.
    $estilo = preg_match('/^[a-z]+$/', $estilo) === 1 && is_file("$css/estilos/$estilo.css") ? $estilo : '';
    $gama = preg_match('/^[a-z]+$/', $gama) === 1 && is_file("$css/gamas/$gama.css") ? $gama : 'marino';
    $modo = in_array(txt($ap, 'modo'), ['claro', 'oscuro'], true) ? $ap['modo'] : '';

    [$piezas, $formularios] = preparar_secciones(lista($pagina, 'secciones'), $cfg);
    iniciar_sesion_segura();
    enviar_cabeceras_seguridad();
    $estado = $formularios ? procesar_formularios($id, $formularios) : [];

    // Antes de <main>: franjas y cabecera iniciales. Después: el pie final.
    $inicio = 0;
    while ($inicio < count($piezas) && ($piezas[$inicio][0] === 'cabecera'
        || ($piezas[$inicio][0] === 'banner' && txt($piezas[$inicio][1], 'variante') === 'franja'))) {
        $inicio++;
    }
    $fin = count($piezas);
    while ($fin > $inicio && $piezas[$fin - 1][0] === 'pie') {
        $fin--;
    }
    $tipos = array_column($piezas, 0);
    $titulo = txt($pagina, 'titulo', txt($sitio, 'titulo', txt($sitio, 'nombre')));
    $descripcion = txt($pagina, 'descripcion', txt($sitio, 'descripcion'));
    ?>
<!DOCTYPE html>
<html lang="<?= e(txt($sitio, 'idioma', 'es')) ?>"<?= $modo !== '' ? ' data-modo="' . e($modo) . '"' : '' ?>>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title><?= e($titulo) ?></title>
  <meta name="description" content="<?= e($descripcion) ?>">
  <link rel="stylesheet" href="assets/css/base.css">
<?php if ($estilo !== ''): ?>
  <link rel="stylesheet" href="assets/css/estilos/<?= e($estilo) ?>.css">
<?php endif; ?>
  <link rel="stylesheet" href="assets/css/gamas/<?= e($gama) ?>.css">
</head>
<body>
<?php
    foreach ($piezas as $i => [$tipo, $d]) {
        if ($i === $inicio) {
            echo "<main id=\"contenido\">\n";
        }
        if ($i === $fin) {
            echo "</main>\n";
        }
        componente($tipo, $d, $estado);
    }
    if ($inicio >= count($piezas)) {
        echo "<main id=\"contenido\"></main>\n";
    } elseif ($fin === count($piezas)) {
        echo "</main>\n";
    }
    if (in_array('galeria', $tipos, true)) {
        echo "<script src=\"assets/js/galeria.js\" defer></script>\n";
    }
    if (in_array('presupuesto', $tipos, true)) {
        echo "<script src=\"assets/js/presupuesto.js\" defer></script>\n";
    }
    echo "</body>\n</html>\n";
}
