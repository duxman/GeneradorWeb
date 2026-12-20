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
 * Lee y comprueba config/sitio.json (sin caché).
 *
 * @return array<string, mixed>
 * @throws RuntimeException Si falta o no es válida.
 */
function leer_config_json(string $ruta): array
{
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
    return $datos;
}

/** Archivo de caché de la configuración: datos/cache/, fuera de public/ y sin subir al hosting. */
function ruta_cache_config(string $ruta): string
{
    return __DIR__ . '/../datos/cache/config-' . substr(sha1($ruta), 0, 12) . '.php';
}

/**
 * Configuración de la web, compilada a PHP para no decodificar el JSON en cada visita.
 *
 * sitio.json sigue siendo lo único que se edita. La primera visita tras cambiarlo (otra fecha de modificación u
 * otro tamaño) lo lee, lo comprueba y deja datos/cache/config-*.php, que OPcache guarda en memoria. Si datos/ no
 * se puede escribir, se lee el JSON cada vez, como antes.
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
    clearstatcache(true, $ruta);
    $info = @stat($ruta);
    if ($info === false) {
        throw new RuntimeException('No se encuentra la configuración en ' . $ruta);
    }
    $marca = $info['mtime'] . '-' . $info['size'];
    $cache = ruta_cache_config($ruta);
    if (is_file($cache)) {
        $c = include $cache;
        if (is_array($c) && ($c['marca'] ?? null) === $marca && is_array($c['cfg'] ?? null)) {
            return $cfg = $c['cfg'];
        }
    }
    $cfg = leer_config_json($ruta);
    guardar_cache_config($cache, $marca, $cfg);
    return $cfg;
}

/** Escribe la caché de forma atómica (archivo temporal + rename). Si no se puede, no pasa nada. */
function guardar_cache_config(string $cache, string $marca, array $cfg): void
{
    $carpeta = dirname($cache);
    if (!is_dir($carpeta) && !@mkdir($carpeta, 0775, true) && !is_dir($carpeta)) {
        return;
    }
    $tmp = $carpeta . '/.' . basename($cache) . '.' . bin2hex(random_bytes(4));
    $php = "<?php\n// Generado desde config/sitio.json. No se edita: se rehace solo al cambiar el JSON.\nreturn "
        . var_export(['marca' => $marca, 'cfg' => $cfg], true) . ";\n";
    if (@file_put_contents($tmp, $php, LOCK_EX) === false) {
        return;
    }
    if (!@rename($tmp, $cache)) {
        @unlink($tmp);
        return;
    }
    if (function_exists('opcache_invalidate')) {
        opcache_invalidate($cache, true);
    }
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
 * Reglas compartidas con el generador y el editor del encargo: src/reglas.json, que se genera desde
 * generador_php/reglas.py. No se edita a mano.
 *
 * @return array<string, mixed>
 */
function reglas(): array
{
    static $r = null;
    if ($r === null) {
        $r = json_decode((string) file_get_contents(__DIR__ . '/reglas.json'), true, 64, JSON_THROW_ON_ERROR);
    }
    return $r;
}

/** Valor de una ruta con puntos (sitio.alcance.zona) dentro de la configuración, o null. */
function valor_en(array $cfg, string $ruta): mixed
{
    $v = $cfg;
    foreach (explode('.', $ruta) as $parte) {
        if (!is_array($v) || !array_key_exists($parte, $v)) {
            return null;
        }
        $v = $v[$parte];
    }
    return $v;
}

function es_vacio(mixed $v): bool
{
    return $v === null || $v === '' || $v === [];
}

/** @param array<int, string> $rutas */
function primero_no_vacio(array $cfg, array $rutas): mixed
{
    foreach ($rutas as $ruta) {
        $v = valor_en($cfg, $ruta);
        if (!es_vacio($v)) {
            return $v;
        }
    }
    return null;
}

/**
 * Completa una sección con los datos generales del sitio (teléfono, menú, noticias...) sin pisar los suyos,
 * según reglas.json (defectos). Es el mismo intérprete que generador_php/reglas.py:aplicar.
 *
 * @param array<string, mixed> $d
 * @param array<string, mixed> $cfg
 * @return array<string, mixed>
 */
function con_datos_del_sitio(string $tipo, array $d, array $cfg): array
{
    $texto = static fn (mixed $v): string => is_string($v) ? trim($v) : '';
    foreach (reglas()['defectos'][$tipo] ?? [] as $r) {
        if (isset($r['grupo'])) {
            $fuentes = [];
            foreach ($r['grupo'] as $campo => $ruta) {
                $fuentes[$campo] = valor_en($cfg, $ruta);
            }
            $libres = array_filter(array_keys($fuentes), static fn ($c) => es_vacio($d[$c] ?? null));
            $numeros = array_filter($fuentes, static fn ($v) => is_numeric($v));
            if (count($libres) === count($fuentes) && count($numeros) === count($fuentes)) {
                foreach ($fuentes as $campo => $v) {
                    $d[$campo] = $v;
                }
            }
            continue;
        }
        $campo = $r['campo'];
        if (!empty($r['si_no_existe'])) {
            if (!array_key_exists($campo, $d)) {
                $v = primero_no_vacio($cfg, $r['de']);
                if ($v) {
                    $d[$campo] = $v;
                }
            }
            continue;
        }
        if (!es_vacio($d[$campo] ?? null)) {
            continue;
        }
        if (isset($r['de'])) {
            $v = primero_no_vacio($cfg, $r['de']);
            $max = isset($r['max']) ? ($d[$r['max']] ?? null) : null;
            if (is_array($v) && array_is_list($v) && is_int($max) && $max > 0) {
                $v = array_slice($v, 0, $max);
            }
        } elseif (isset($r['nombres'])) {
            $primero = '';
            foreach ($r['nombres']['primero'] as $ruta) {
                if (($primero = $texto(valor_en($cfg, $ruta))) !== '') {
                    break;
                }
            }
            $lista = valor_en($cfg, $r['nombres']['lista']);
            $nombres = array_merge([$primero], array_map($texto, is_array($lista) && array_is_list($lista) ? $lista : []));
            $v = array_values(array_map(static fn ($n) => ['nombre' => $n], array_filter($nombres, static fn ($n) => $n !== '')));
        } elseif (isset($r['plantilla'])) {
            $t = str_replace('{año}', date('Y'), $r['plantilla']);
            $t = (string) preg_replace_callback('/\{([a-z_.]+)\}/', static fn ($m) => $texto(valor_en($cfg, $m[1])), $t);
            $v = trim((string) preg_replace('/\s+/', ' ', $t));
        } elseif (isset($r['elegir'])) {
            $origen = valor_en($cfg, $r['elegir']['de']);
            $v = [];
            foreach ($r['elegir']['claves'] as $k) {
                if (is_array($origen) && !es_vacio($origen[$k] ?? null)) {
                    $v[$k] = $origen[$k];
                }
            }
        } else {
            continue;
        }
        if (!es_vacio($v)) {
            $d[$campo] = $v;
        }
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
 * @param array<int, array<string, mixed>> $internos Datos internos por número de sección (no salen del JSON).
 * @return array{0: array<int, array{0: string, 1: array<string, mixed>}>, 1: array<string, array<string, mixed>>}
 */
function preparar_secciones(array $secciones, array $cfg, array $internos = []): array
{
    $piezas = [];
    $formularios = [];
    foreach ($secciones as $i => $s) {
        if (!is_array($s) || !(in_array($s['tipo'] ?? null, COMPONENTES, true) || in_array($s['tipo'] ?? null, componentes_propios(), true))) {
            error_log('generadorweb: sección sin tipo válido, se omite');
            continue;
        }
        $tipo = $s['tipo'];
        // Las claves que empiezan por _ son internas (p. ej. el HTML ya limpio de un artículo): no pueden venir del JSON.
        $s = array_filter($s, static fn ($k): bool => !str_starts_with((string) $k, '_'), ARRAY_FILTER_USE_KEY);
        $d = con_datos_del_sitio($tipo, $s, $cfg);
        unset($d['tipo']);
        if (isset($internos[$i])) {
            $d = $internos[$i] + $d;
        }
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
 * URL absoluta del sitio para una ruta relativa (o '' si no se configuró sitio.url).
 *
 * @param array<string, mixed> $cfg Configuración.
 * @param string $ruta Ruta relativa (assets/img/x.jpg, contacto.php...) o URL https.
 * @return string
 */
function url_absoluta(array $cfg, string $ruta): string
{
    if (preg_match('~^https?://~i', $ruta) === 1) {
        return $ruta;
    }
    $base = txt(bloque($cfg, 'sitio'), 'url');
    if (preg_match('~^https?://[^\s"<>]+$~i', $base) !== 1) {
        return '';
    }
    return rtrim($base, '/') . '/' . ltrim($ruta, '/');
}

/**
 * Dirección de una página: index -> raíz del sitio, otra -> otra.php.
 *
 * @param string $id Página.
 * @return string
 */
function ruta_pagina(string $id): string
{
    return $id === 'index' ? '' : $id . '.php';
}

/**
 * Título, descripción, canónica, imagen e indexación de una página.
 *
 * @param string $id Página.
 * @param array<string, mixed> $pagina Datos de la página.
 * @param array<string, mixed> $cfg Configuración.
 * @param array<int, string> $tipos Tipos de sección de la página.
 * @param string $ruta Ruta de la página si no es <id>.php (artículos: articulo.php?a=...).
 * @return array<string, mixed>
 */
function datos_seo(string $id, array $pagina, array $cfg, array $tipos, string $ruta = ''): array
{
    $sitio = bloque($cfg, 'sitio');
    $nombre = txt($sitio, 'nombre');
    $t = txt($pagina, 'titulo', txt($sitio, 'titulo', $nombre));
    $titulo = ($nombre === '' || str_contains(mb_strtolower($t), mb_strtolower($nombre))) ? $t : $t . ' · ' . $nombre;
    $imagen = txt($pagina, 'imagen', txt($sitio, 'imagen_social', txt($sitio, 'logo')));
    return [
        'id' => $id,
        'titulo' => $titulo,
        'titulo_corto' => $t,
        'descripcion' => txt($pagina, 'descripcion', txt($sitio, 'descripcion')),
        'canonica' => url_absoluta($cfg, $ruta !== '' ? $ruta : ruta_pagina($id)),
        'imagen' => $imagen !== '' ? url_absoluta($cfg, $imagen) : '',
        'indexar' => ($pagina['indexar'] ?? true) !== false,
        'idioma' => txt($sitio, 'idioma', 'es'),
        'sitio' => $nombre,
        'favicon' => txt($sitio, 'favicon'),
        'geo' => etiquetas_geo($cfg),
        'ld' => datos_estructurados($id, $pagina, $cfg, $tipos),
    ];
}

/**
 * Etiquetas geo del <head> para webs de alcance local, comarcal, provincial o regional (sitio.alcance).
 *
 * @param array<string, mixed> $cfg Configuración.
 * @return array<string, string>
 */
function etiquetas_geo(array $cfg): array
{
    $a = bloque(bloque($cfg, 'sitio'), 'alcance');
    if (!in_array(txt($a, 'nivel'), ['local', 'comarcal', 'provincial', 'regional'], true)) {
        return [];
    }
    $pais = strtoupper(txt(bloque($cfg, 'contacto'), 'pais', 'ES'));
    $region = preg_match('/^[A-Z]{2}(-[A-Z0-9]{1,3})?$/', txt($a, 'codigo_region')) === 1 ? $a['codigo_region'] : $pais;
    $geo = ['geo.region' => $region, 'geo.placename' => txt($a, 'zona')];
    if (is_numeric($a['latitud'] ?? null) && is_numeric($a['longitud'] ?? null)) {
        $pos = (float) $a['latitud'] . ';' . (float) $a['longitud'];
        $geo['geo.position'] = $pos;
        $geo['ICBM'] = str_replace(';', ', ', $pos);
    }
    return array_filter($geo, static fn ($v) => $v !== '');
}

/**
 * Relieve (plano|suave|intenso) y separador (ninguno|curva|diagonal|onda|zigzag) de apariencia, con sus valores
 * por defecto: relieve suave y el separador propio del estilo.
 *
 * @param array<string, mixed> $ap apariencia.
 * @return array{0: string, 1: string}
 */
function relieve_de(array $ap, string $estilo): array
{
    $reglas = reglas()['apariencia'];
    $relieve = in_array(txt($ap, 'relieve'), ['plano', 'suave', 'intenso'], true) ? $ap['relieve'] : $reglas['relieve'];
    $sep = txt($ap, 'separador');
    if (!in_array($sep, ['ninguno', 'curva', 'diagonal', 'onda', 'zigzag'], true)) {
        $sep = $reglas['separador_por_estilo'][$estilo] ?? 'ninguno';
    }
    return [$relieve, $relieve === 'plano' ? 'ninguno' : $sep];
}

/**
 * Da ritmo a la página: con relieve suave o intenso, las secciones que no dicen nada de fondo_alt van
 * alternando el fondo (una sí, otra no), para que no salga todo del mismo color.
 *
 * @param array<int, array{0: string, 1: array<string, mixed>}> $piezas
 * @return array<int, array{0: string, 1: array<string, mixed>}>
 */
function alternar_fondos(array $piezas, string $relieve): array
{
    if ($relieve === 'plano') {
        return $piezas;
    }
    $n = 0;
    foreach ($piezas as $i => [$tipo, $d]) {
        if (!in_array($tipo, reglas()['apariencia']['con_fondo_alterno'], true)) {
            $n = 0; // tras una portada, banner o llamada se empieza de nuevo
            continue;
        }
        if (!array_key_exists('fondo_alt', $d)) {
            $piezas[$i][1]['fondo_alt'] = $n % 2 === 1;
        }
        $n = !empty($piezas[$i][1]['fondo_alt']) ? 0 : $n + 1;
    }
    return $piezas;
}

/**
 * Zona a la que da servicio el negocio, para schema.org (areaServed), según sitio.alcance.
 *
 * @param array<string, mixed> $a sitio.alcance.
 * @return array<int, array<string, string>>
 */
function zona_servida(array $a): array
{
    $nivel = txt($a, 'nivel');
    $tipo = match ($nivel) {
        'local', 'comarcal' => 'City',
        'provincial', 'regional' => 'AdministrativeArea',
        'nacional', 'internacional' => 'Country',
        default => '',
    };
    if ($tipo === '') {
        return [];
    }
    $nombres = $nivel === 'internacional' ? lista($a, 'paises') : array_merge([txt($a, 'zona')], lista($a, 'zonas'));
    $zonas = [];
    foreach ($nombres as $i => $n) {
        if (is_string($n) && trim($n) !== '') {
            // la principal con su tipo; las demás zonas de un negocio local son localidades
            $zonas[] = ['@type' => ($i === 0 || $nivel === 'internacional') ? $tipo : 'City', 'name' => trim($n)];
        }
    }
    return $zonas;
}

/**
 * Datos estructurados schema.org (JSON-LD) de la página: el negocio, la web y, según las secciones,
 * preguntas frecuentes y artículos. Es lo que usan los buscadores para fichas y resultados enriquecidos.
 *
 * @param string $id Página.
 * @param array<string, mixed> $pagina Datos de la página.
 * @param array<string, mixed> $cfg Configuración.
 * @param array<int, string> $tipos Tipos de sección.
 * @return array<int, array<string, mixed>>
 */
function datos_estructurados(string $id, array $pagina, array $cfg, array $tipos): array
{
    $sitio = bloque($cfg, 'sitio');
    $c = bloque($cfg, 'contacto');
    $url = url_absoluta($cfg, '');
    $alcance = bloque($sitio, 'alcance');
    $negocio = array_filter([
        '@type' => preg_match('/^[A-Za-z]+$/', txt($sitio, 'tipo')) === 1 ? $sitio['tipo'] : 'Organization',
        'name' => txt($sitio, 'nombre'),
        'description' => txt($sitio, 'descripcion'),
        'url' => $url,
        'logo' => txt($sitio, 'logo') !== '' ? url_absoluta($cfg, $sitio['logo']) : '',
        'image' => txt($sitio, 'imagen_social') !== '' ? url_absoluta($cfg, $sitio['imagen_social']) : '',
        'telephone' => txt($c, 'telefono'),
        'email' => txt($c, 'correo'),
        'priceRange' => txt($sitio, 'rango_precios'),
        'sameAs' => array_values(array_filter(array_map(
            static fn ($r) => is_array($r) && preg_match('~^https://~', txt($r, 'url')) === 1 ? $r['url'] : '',
            bloque($cfg, 'redes')
        ))),
        'address' => txt($c, 'direccion') === '' ? [] : array_filter([
            '@type' => 'PostalAddress',
            'streetAddress' => txt($c, 'direccion'),
            'addressLocality' => txt($c, 'localidad'),
            'postalCode' => txt($c, 'codigo_postal'),
            'addressRegion' => txt($c, 'provincia'),
            'addressCountry' => txt($c, 'pais', 'ES'),
        ]),
        'openingHours' => array_values(array_filter(array_map(
            static fn ($h) => is_array($h) ? txt($h, 'schema') : '',
            lista($c, 'horario')
        ))),
        'areaServed' => zona_servida($alcance),
        'geo' => is_numeric($alcance['latitud'] ?? null) && is_numeric($alcance['longitud'] ?? null)
            ? ['@type' => 'GeoCoordinates', 'latitude' => (float) $alcance['latitud'], 'longitude' => (float) $alcance['longitud']]
            : [],
    ], static fn ($v) => $v !== '' && $v !== []);
    $grafo = [$negocio];
    if ($id === 'index' && $url !== '') {
        $grafo[] = ['@type' => 'WebSite', 'name' => txt($sitio, 'nombre'), 'url' => $url,
            'inLanguage' => txt($sitio, 'idioma', 'es')];
    }
    foreach (lista($pagina, 'secciones') as $s) {
        if (!is_array($s)) {
            continue;
        }
        if (($s['tipo'] ?? '') === 'faq') {
            $preguntas = [];
            foreach (lista($s, 'elementos') as $q) {
                if (is_array($q) && txt($q, 'pregunta') !== '') {
                    $preguntas[] = ['@type' => 'Question', 'name' => $q['pregunta'],
                        'acceptedAnswer' => ['@type' => 'Answer', 'text' => txt($q, 'respuesta')]];
                }
            }
            if ($preguntas) {
                $grafo[] = ['@type' => 'FAQPage', 'mainEntity' => $preguntas];
            }
        }
        if (($s['tipo'] ?? '') === 'articulo' && txt($s, 'titulo') !== '') {
            $grafo[] = array_filter([
                '@type' => 'Article',
                'headline' => $s['titulo'],
                'description' => txt($s, 'entradilla'),
                'datePublished' => txt($s, 'fecha'),
                'author' => txt($s, 'autor') !== '' ? ['@type' => 'Person', 'name' => $s['autor']] : [],
                'image' => txt($s, 'imagen') !== '' ? url_absoluta($cfg, $s['imagen']) : '',
                'publisher' => ['@type' => 'Organization', 'name' => txt($sitio, 'nombre')],
            ], static fn ($v) => $v !== '' && $v !== []);
        }
    }
    return $grafo;
}

/**
 * Imprime las etiquetas de buscadores y redes sociales del <head>.
 *
 * @param array<string, mixed> $seo Lo que devuelve datos_seo().
 * @return void
 */
function pintar_meta_seo(array $seo): void
{
    $m = static fn (string $atr, string $clave, string $valor): string =>
        $valor === '' ? '' : '  <meta ' . $atr . '="' . e($clave) . '" content="' . e($valor) . "\">\n";
    echo $m('name', 'description', $seo['descripcion']);
    echo $m('name', 'robots', $seo['indexar'] ? 'index, follow, max-image-preview:large' : 'noindex, follow');
    if ($seo['canonica'] !== '') {
        echo '  <link rel="canonical" href="' . e($seo['canonica']) . "\">\n";
    }
    if ($seo['favicon'] !== '') {
        echo '  <link rel="icon" href="' . e(url_segura($seo['favicon'])) . "\">\n";
    }
    echo $m('property', 'og:type', $seo['id'] === 'index' ? 'website' : 'article');
    echo $m('property', 'og:site_name', $seo['sitio']);
    echo $m('property', 'og:title', $seo['titulo_corto']);
    echo $m('property', 'og:description', $seo['descripcion']);
    echo $m('property', 'og:url', $seo['canonica']);
    echo $m('property', 'og:image', $seo['imagen']);
    echo $m('property', 'og:locale', str_replace('-', '_', $seo['idioma']) === 'es' ? 'es_ES' : str_replace('-', '_', $seo['idioma']));
    foreach ($seo['geo'] ?? [] as $clave => $valor) {
        echo $m('name', $clave, $valor);
    }
    echo $m('name', 'twitter:card', $seo['imagen'] !== '' ? 'summary_large_image' : 'summary');
    $ld = json_encode(['@context' => 'https://schema.org', '@graph' => $seo['ld']],
        JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_HEX_TAG | JSON_HEX_AMP);
    if ($ld !== false) {
        // JSON_HEX_TAG evita que un "</script>" de los datos cierre el bloque.
        echo '  <script type="application/ld+json">' . $ld . "</script>\n";
    }
}

/**
 * robots.txt: permite todo, protege las carpetas privadas por si acaso y enlaza el mapa del sitio.
 *
 * @return void
 */
function pintar_robots(): void
{
    header('Content-Type: text/plain; charset=utf-8');
    echo "User-agent: *\nAllow: /\nDisallow: /_privado/\n";
    try {
        $mapa = url_absoluta(config(), 'sitemap.xml');
    } catch (RuntimeException) {
        $mapa = '';
    }
    if ($mapa !== '') {
        echo "\nSitemap: {$mapa}\n";
    }
}

/**
 * sitemap.xml con las páginas indexables de config/sitio.json. Necesita sitio.url.
 *
 * @return void
 */
function pintar_sitemap(): void
{
    try {
        $cfg = config();
    } catch (RuntimeException $e) {
        error_log('generadorweb: ' . $e->getMessage());
        http_response_code(500);
        return;
    }
    header('Content-Type: application/xml; charset=utf-8');
    $fecha = date('Y-m-d', (int) (filemtime(ruta_config()) ?: time()));
    echo '<?xml version="1.0" encoding="UTF-8"?>' . "\n";
    echo '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' . "\n";
    foreach (bloque($cfg, 'paginas') as $id => $p) {
        $url = url_absoluta($cfg, ruta_pagina((string) $id));
        if ($url === '' || !is_array($p) || ($p['indexar'] ?? true) === false) {
            continue;
        }
        echo '  <url><loc>' . e($url) . '</loc><lastmod>' . $fecha . '</lastmod>'
            . '<priority>' . ($id === 'index' ? '1.0' : '0.8') . "</priority></url>\n";
    }
    foreach (bloque($cfg, 'articulos') as $a) {
        $url = is_array($a) && preg_match('/^[a-z0-9][a-z0-9-]{2,80}$/', txt($a, 'slug')) === 1
            ? url_absoluta($cfg, 'articulo.php?a=' . $a['slug']) : '';
        if ($url !== '') {
            $f = preg_match('/^\d{4}-\d{2}-\d{2}$/', txt($a, 'fecha')) === 1 ? $a['fecha'] : $fecha;
            echo '  <url><loc>' . e($url) . '</loc><lastmod>' . $f . "</lastmod><priority>0.6</priority></url>\n";
        }
    }
    echo "</urlset>\n";
}

/**
 * Pinta una página de config/sitio.json.
 *
 * @param string $id Clave de la página en "paginas" (index, contacto...).
 * @return void
 */
function pintar_pagina(string $id, string $publico = '', ?array $pagina_fija = null, array $internos = [], string $ruta = ''): void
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
    $pagina = $pagina_fija ?? ($cfg['paginas'][$id] ?? null);
    if (!is_array($pagina)) {
        http_response_code(404);
        echo 'Página no encontrada.';
        return;
    }
    pagina_actual($ruta !== '' ? $ruta : ruta_pagina($id));
    $sitio = bloque($cfg, 'sitio');
    $ap = bloque($cfg, 'apariencia');
    $css = ($publico !== '' ? $publico : dirname(__DIR__) . '/public') . '/assets/css';
    $estilo = txt($ap, 'estilo', 'base');
    $gama = txt($ap, 'gama', 'marino');
    // Solo nombres sencillos y que existan: nunca se arma una ruta arbitraria con el JSON.
    $estilo = preg_match('/^[a-z]+$/', $estilo) === 1 && is_file("$css/estilos/$estilo.css") ? $estilo : '';
    $gama = preg_match('/^[a-z]+$/', $gama) === 1 && is_file("$css/gamas/$gama.css") ? $gama : 'marino';
    $modo = in_array(txt($ap, 'modo'), ['claro', 'oscuro'], true) ? $ap['modo'] : '';
    [$relieve, $separador] = relieve_de($ap, $estilo);

    [$piezas, $formularios] = preparar_secciones(lista($pagina, 'secciones'), $cfg, $internos);
    iniciar_sesion_segura();
    enviar_cabeceras_seguridad();
    $almacen = txt(bloque($cfg, 'formularios'), 'almacen', 'jsonl') === 'sqlite' ? 'sqlite' : 'jsonl';
    $estado = $formularios ? procesar_formularios($id, $formularios, $almacen) : [];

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
    $seo = datos_seo($id, $pagina, $cfg, $tipos, $ruta);
    $titulo = $seo['titulo'];
    $necesita_h1 = !in_array('portada', $tipos, true) && !in_array('articulo', $tipos, true);
    ?>
<!DOCTYPE html>
<html lang="<?= e(txt($sitio, 'idioma', 'es')) ?>"<?= $modo !== '' ? ' data-modo="' . e($modo) . '"' : '' ?>>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title><?= e($titulo) ?></title>
<?php pintar_meta_seo($seo); ?>
<?php if (!empty($ap['selector_modo'])): ?>
  <script src="assets/js/modo.js"></script>
<?php endif; ?>
  <link rel="stylesheet" href="assets/css/base.css">
<?php if ($estilo !== ''): ?>
  <link rel="stylesheet" href="assets/css/estilos/<?= e($estilo) ?>.css">
<?php endif; ?>
<?php foreach (array_unique(array_intersect($tipos, componentes_propios())) as $propio): ?>
<?php if (is_file("$css/propios/$propio.css")): ?>
  <link rel="stylesheet" href="assets/css/propios/<?= e($propio) ?>.css">
<?php endif; ?>
<?php endforeach; ?>
  <link rel="stylesheet" href="assets/css/gamas/<?= e($gama) ?>.css">
</head>
<body class="ui-relieve--<?= e($relieve) ?> ui-sep--<?= e($separador) ?> ui-mov--<?= txt($ap, 'movimiento') === 'ninguno' ? 'ninguno' : 'suave' ?>">
<?php
    $piezas = alternar_fondos($piezas, $relieve);
    foreach ($piezas as $i => [$tipo, $d]) {
        if ($i === $inicio) {
            echo "<main id=\"contenido\">\n";
            if ($necesita_h1) {
                // Una página sin portada ni artículo también necesita su h1 para los buscadores.
                echo '<h1 class="ui-oculto">' . e(txt($pagina, 'titulo', $titulo)) . "</h1>\n";
            }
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
    $deslizantes = array_filter($piezas, static fn ($p) => $p[0] === 'noticias' && txt($p[1], 'variante') === 'deslizante');
    if ($deslizantes) {
        echo "<script src=\"assets/js/carrusel.js\" defer></script>\n";
    }
    if (in_array('contacto', $tipos, true)) {
        echo "<script src=\"assets/js/mapa.js\" defer></script>\n";
    }
    if (in_array('galeria', $tipos, true)) {
        echo "<script src=\"assets/js/galeria.js\" defer></script>\n";
    }
    if (in_array('presupuesto', $tipos, true)) {
        echo "<script src=\"assets/js/presupuesto.js\" defer></script>\n";
    }
    echo "</body>\n</html>\n";
}


/**
 * Etiquetas y atributos que admite el cuerpo de un artículo. Lo demás se quita (y su contenido, si es peligroso).
 */
const HTML_PERMITIDO = [
    'p' => [], 'h2' => [], 'h3' => [], 'h4' => [], 'ul' => [], 'ol' => ['start'], 'li' => [],
    'strong' => [], 'em' => [], 'b' => [], 'i' => [], 'mark' => [], 'small' => [], 'sub' => [], 'sup' => [],
    'a' => ['href', 'title', 'class'], 'blockquote' => [], 'cite' => [], 'q' => [], 'figure' => [], 'figcaption' => [],
    'img' => ['src', 'alt', 'width', 'height'], 'br' => [], 'hr' => [], 'code' => [], 'pre' => [],
    'table' => [], 'caption' => [], 'thead' => [], 'tbody' => [], 'tr' => [], 'th' => ['colspan', 'rowspan', 'scope'],
    'td' => ['colspan', 'rowspan'],
];
const HTML_FUERA_CON_CONTENIDO = ['script', 'style', 'iframe', 'object', 'embed', 'form', 'svg', 'math', 'template',
    'noscript', 'select', 'textarea', 'video', 'audio', 'frame', 'frameset', 'head', 'title', 'meta', 'link', 'base'];
const CLASES_ENLACE = ['destacado' => 'ui-enlace-destacado', 'boton' => 'ui-boton', 'boton-secundario' => 'ui-boton ui-boton--secundario'];

/**
 * Limpia el HTML de un artículo: deja solo HTML_PERMITIDO, URLs seguras y las clases de enlace conocidas.
 * Aunque el fichero se revisa al darlo de alta, aquí se vuelve a limpiar por si se editó después.
 *
 * @param string $html Cuerpo del artículo.
 * @return string HTML seguro.
 */
function html_seguro(string $html): string
{
    $doc = new DOMDocument();
    $previo = libxml_use_internal_errors(true);
    $doc->loadHTML('<?xml encoding="utf-8"?><div id="raiz">' . $html . '</div>', LIBXML_NONET | LIBXML_HTML_NODEFDTD | LIBXML_HTML_NOIMPLIED);
    libxml_clear_errors();
    libxml_use_internal_errors($previo);
    $raiz = $doc->getElementById('raiz');
    if ($raiz === null) {
        return '';
    }
    limpiar_nodo($raiz);
    $salida = '';
    foreach ($raiz->childNodes as $hijo) {
        $salida .= $doc->saveHTML($hijo);
    }
    return $salida;
}

/**
 * Recorre los hijos de un nodo quitando lo no permitido.
 *
 * @param DOMNode $nodo Nodo.
 * @return void
 */
function limpiar_nodo(DOMNode $nodo): void
{
    foreach (iterator_to_array($nodo->childNodes) as $hijo) {
        if ($hijo instanceof DOMComment || $hijo instanceof DOMProcessingInstruction) {
            $nodo->removeChild($hijo);
            continue;
        }
        if (!$hijo instanceof DOMElement) {
            continue;
        }
        $tag = strtolower($hijo->tagName);
        if (in_array($tag, HTML_FUERA_CON_CONTENIDO, true)) {
            $nodo->removeChild($hijo);
            continue;
        }
        limpiar_nodo($hijo);
        if (!isset(HTML_PERMITIDO[$tag])) {
            // Etiqueta desconocida: se queda su contenido, no la etiqueta.
            while ($hijo->firstChild !== null) {
                $nodo->insertBefore($hijo->firstChild, $hijo);
            }
            $nodo->removeChild($hijo);
            continue;
        }
        foreach (iterator_to_array($hijo->attributes) as $atr) {
            if (!in_array(strtolower($atr->name), HTML_PERMITIDO[$tag], true)) {
                $hijo->removeAttribute($atr->name);
            }
        }
        if ($tag === 'a') {
            $hijo->setAttribute('href', url_segura($hijo->getAttribute('href')));
            $clase = $hijo->getAttribute('class');
            $hijo->removeAttribute('class');
            if (isset(CLASES_ENLACE[$clase])) {
                $hijo->setAttribute('class', CLASES_ENLACE[$clase]);
            }
            if (preg_match('~^https?://~i', $hijo->getAttribute('href')) === 1) {
                $hijo->setAttribute('rel', 'noopener noreferrer');
            }
        }
        if ($tag === 'img') {
            $hijo->setAttribute('src', url_segura($hijo->getAttribute('src')));
            $hijo->setAttribute('loading', 'lazy');
            if (!$hijo->hasAttribute('alt')) {
                $hijo->setAttribute('alt', '');
            }
        }
        if ($tag === 'blockquote') {
            $hijo->setAttribute('class', 'ui-cita');
        }
        foreach (['width', 'height', 'colspan', 'rowspan', 'start'] as $num) {
            if ($hijo->hasAttribute($num) && preg_match('/^\d{1,4}$/', $hijo->getAttribute($num)) !== 1) {
                $hijo->removeAttribute($num);
            }
        }
    }
}

/**
 * Pinta un artículo de contenido/articulos/ (articulo.php?a=<slug>) dentro de la web:
 * con la cabecera y el pie de la portada, y la sección "articulo" con sus datos y su cuerpo limpio.
 *
 * @param string $publico Carpeta pública (la de articulo.php).
 * @return void
 */
function pintar_articulo(string $publico): void
{
    try {
        $cfg = config();
    } catch (RuntimeException $e) {
        pintar_pagina('articulo', $publico);
        return;
    }
    $slug = $_GET['a'] ?? '';
    $art = null;
    if (is_string($slug) && preg_match('/^[a-z0-9][a-z0-9-]{2,80}$/', $slug) === 1) {
        foreach (bloque($cfg, 'articulos') as $a) {
            if (is_array($a) && txt($a, 'slug') === $slug) {
                $art = $a;
                break;
            }
        }
    }
    // El fichero sale del slug validado y tiene que coincidir con el registrado en el JSON.
    $archivo = dirname(__DIR__) . '/contenido/articulos/' . $slug . '.html';
    if ($art === null || txt($art, 'archivo') !== 'contenido/articulos/' . $slug . '.html' || !is_file($archivo)) {
        http_response_code(404);
        pintar_pagina('articulo', $publico, ['titulo' => 'Artículo no encontrado', 'indexar' => false, 'secciones' => [
            ['tipo' => 'cabecera'], ['tipo' => 'texto', 'titulo' => 'Artículo no encontrado',
                'parrafos' => ['Puede que se haya movido o que la dirección no esté bien escrita.']], ['tipo' => 'pie'],
        ]]);
        return;
    }
    $texto = (string) file_get_contents($archivo);
    $cuerpo = preg_replace('/^\s*<!--\s*articulo\b.*?-->/s', '', $texto, 1) ?? '';

    // Cabecera y pie: los de la portada, para que el artículo se vea dentro de la web.
    $portada = lista(bloque($cfg, 'paginas')['index'] ?? [], 'secciones');
    $antes = array_values(array_filter($portada, static fn ($s) => is_array($s) && in_array($s['tipo'] ?? '', ['cabecera'], true)));
    $despues = array_values(array_filter($portada, static fn ($s) => is_array($s) && ($s['tipo'] ?? '') === 'pie'));
    $secciones = [...($antes ?: [['tipo' => 'cabecera']]), ['tipo' => 'articulo', 'parrafos' => []], ...($despues ?: [['tipo' => 'pie']])];
    $n = count($antes ?: [1]);
    $datos = ['titulo' => txt($art, 'titulo'), 'entradilla' => txt($art, 'resumen'), 'autor' => txt($art, 'autor'),
        'fecha' => txt($art, 'fecha'), 'categoria' => txt($art, 'categoria'), 'imagen' => txt($art, 'imagen'),
        'alt' => txt($art, 'alt'), '_cuerpo_html' => html_seguro($cuerpo)];
    $secciones[$n] = ['tipo' => 'articulo', 'titulo' => $datos['titulo'], 'entradilla' => $datos['entradilla'],
        'autor' => $datos['autor'], 'fecha' => $datos['fecha'], 'categoria' => $datos['categoria'],
        'imagen' => $datos['imagen'], 'alt' => $datos['alt']];
    $pagina = ['titulo' => txt($art, 'titulo'), 'descripcion' => txt($art, 'resumen'), 'imagen' => txt($art, 'imagen'),
        'secciones' => $secciones];
    pintar_pagina('articulo', $publico, $pagina, [$n => ['_cuerpo_html' => $datos['_cuerpo_html']]], 'articulo.php?a=' . $slug);
}
