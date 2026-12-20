<?php

declare(strict_types=1);

/**
 * Ayudas comunes de las páginas generadas por generador-php.
 *
 * Vive fuera de la carpeta pública (src/). Las páginas lo cargan con require.
 * Seguridad según las reglas php-seguridad.md del equipo de agentes:
 * escape de salida, CSRF en todo POST, cabeceras de seguridad y sesión segura.
 */

/**
 * Escapa un texto para imprimirlo en HTML (contenido o atributo entre comillas).
 *
 * @param string|int|float|null $texto Valor a imprimir.
 * @return string Texto escapado.
 */
function e(string|int|float|null $texto): string
{
    return htmlspecialchars((string) $texto, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

/**
 * Componentes que se pueden incluir. Lista cerrada: nunca se arma una ruta con datos de fuera.
 */
const COMPONENTES = [
    'cabecera', 'portada', 'banner', 'noticias', 'articulo', 'tarjetas', 'galeria',
    'testimonios', 'cifras', 'faq', 'llamada', 'texto', 'formulario', 'tabla', 'pie',
    'productos', 'categorias', 'presupuesto', 'pasos', 'contacto', 'logos', 'ventajas', 'zonas',
];

/**
 * Iconos de trazo (24x24, currentColor). Lista cerrada: un nombre desconocido no pinta nada.
 */
const ICONOS = [
    'carrito' => '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.6 12.2a2 2 0 0 0 2 1.6h8.2a2 2 0 0 0 2-1.5L22 8H6"/>',
    'sobre' => '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    'telefono' => '<path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2z"/>',
    'whatsapp' => '<path d="M4 20l1.3-3.9A8.5 8.5 0 1 1 8 18.8z"/><path d="M9 8.5c0 3.6 2.9 6.5 6.5 6.5l1-1.6-2-1-1 .8a4.5 4.5 0 0 1-2.2-2.2l.8-1-1-2z"/>',
    'llave' => '<circle cx="8" cy="15" r="4"/><path d="m10.8 12.2 8.2-8.2M16 7l2 2M14 9l1.5 1.5"/>',
    'sol' => '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    'luna' => '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>',
    'flecha' => '<path d="M5 12h14M13 6l6 6-6 6"/>',
    'reloj' => '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'ubicacion' => '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    'calendario' => '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    'camion' => '<path d="M3 6h11v10H3zM14 10h4l3 3v3h-7"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
    'escudo' => '<path d="M12 3 4 6v6c0 4.5 3.4 8 8 9 4.6-1 8-4.5 8-9V6z"/><path d="m9 12 2 2 4-4"/>',
    'estrella' => '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/>',
    'herramienta' => '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18v3h3l6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z"/>',
    'chat' => '<path d="M4 5h16v11H9l-5 4z"/>',
    'rayo' => '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
    'hoja' => '<path d="M5 19c0-9 6-14 15-14 0 9-5 15-14 15"/><path d="M5 19 13 11"/>',
    'euro' => '<path d="M17 6a7 7 0 1 0 0 12M4 10h9M4 14h9"/>',
    'check' => '<path d="m5 12 5 5 9-10"/>',
    'camara' => '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
    'documento' => '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    'personas' => '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.5"/><path d="M15.5 14.2A5 5 0 0 1 21 19"/>',
    'casa' => '<path d="m3 11 9-7 9 7v9H3z"/><path d="M10 20v-5h4v5"/>',
    'corazon' => '<path d="M12 20s-8-4.8-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 9c0 6.2-8 11-8 11z"/>',
    'grafico' => '<path d="M4 20V4M4 20h16M8 16v-5M12 16V8M16 16v-3"/>',
    'codigo' => '<path d="m8 7-5 5 5 5M16 7l5 5-5 5"/>',
];

/**
 * Ruta de la página que se está pintando ('' para la portada, 'contacto.php', 'articulo.php?a=slug').
 * Con argumento la fija (lo hace pintar_pagina); sin argumento la devuelve.
 */
function pagina_actual(?string $ruta = null): string
{
    static $actual = '';
    if ($ruta !== null) {
        $actual = $ruta;
    }
    return $actual;
}

/**
 * ¿Lleva este enlace del menú a la página actual? Compara rutas locales: './', '/', 'index.php' son la portada.
 */
function es_pagina_actual(string $url): bool
{
    if (preg_match('#^[a-z][a-z0-9+.-]*:|^//|^\##i', $url) === 1) {
        return false;
    }
    $limpia = ltrim(preg_replace('#^\./#', '', $url) ?? '', '/');
    $limpia = $limpia === 'index.php' ? '' : $limpia;
    return $limpia === pagina_actual();
}

/**
 * Imprime un icono de ICONOS como SVG en línea (decorativo, aria-hidden).
 *
 * @param string $nombre Nombre del icono.
 * @return string SVG o cadena vacía.
 */
function icono(string $nombre): string
{
    if (!isset(ICONOS[$nombre])) {
        return '';
    }
    return '<svg class="ui-icono" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' . ICONOS[$nombre] . '</svg>';
}

/**
 * Formatea un importe: 1234.5 -> "1.234,50 €".
 *
 * @param float $valor Importe.
 * @param string $moneda Símbolo.
 * @return string
 */
function dinero(float $valor, string $moneda = '€'): string
{
    return number_format($valor, 2, ',', '.') . ' ' . $moneda;
}

/**
 * Pinta un componente de src/componentes/ con sus datos.
 *
 * @param string $nombre Uno de COMPONENTES.
 * @param array<string, mixed> $d Datos del componente (ver el comentario de cada archivo).
 * @param array<string, mixed> $estado Estado de los formularios (solo lo usa 'formulario').
 * @return void
 * @throws InvalidArgumentException Si el componente no existe.
 */
function componente(string $nombre, array $d, array $estado = []): void
{
    if (in_array($nombre, COMPONENTES, true)) {
        $archivo = __DIR__ . '/componentes/' . $nombre . '.php';
    } elseif (in_array($nombre, componentes_propios(), true)) {
        $archivo = __DIR__ . '/componentes_propios/' . $nombre . '.php';
    } else {
        throw new InvalidArgumentException('Componente desconocido.');
    }
    (static function (array $d, array $estado) use ($archivo): void {
        require $archivo;
    })($d, $estado);
}

/**
 * Título con una palabra o frase resaltada (portada.destacado). Devuelve HTML ya escapado.
 */
function titulo_destacado(string $titulo, string $destacado): string
{
    $pos = $destacado !== '' ? mb_stripos($titulo, $destacado) : false;
    if ($pos === false) {
        return e($titulo);
    }
    $largo = mb_strlen($destacado);
    return e(mb_substr($titulo, 0, $pos)) . '<em class="ui-destacado">' . e(mb_substr($titulo, $pos, $largo)) . '</em>'
        . e(mb_substr($titulo, $pos + $largo));
}

/** Icono que va con un enlace según adónde lleva: teléfono, WhatsApp, correo o mapa. */
function icono_de_enlace(string $url): string
{
    return match (true) {
        str_starts_with($url, 'tel:') => icono('telefono'),
        str_starts_with($url, 'mailto:') => icono('sobre'),
        (bool) preg_match('#^https://(wa\.me|api\.whatsapp\.com)/#', $url) => icono('whatsapp'),
        default => '',
    };
}

/**
 * Componentes propios del proyecto (src/componentes_propios/*.php). La lista sale de los archivos que
 * existen, nunca de los datos: un nombre que no esté aquí no se incluye.
 *
 * @return array<int, string>
 */
function componentes_propios(): array
{
    static $lista = null;
    if ($lista === null) {
        $lista = [];
        foreach (glob(__DIR__ . '/componentes_propios/*.php') ?: [] as $f) {
            $n = basename($f, '.php');
            if (preg_match('/^[a-z][a-z0-9-]{2,40}$/', $n) === 1 && !in_array($n, COMPONENTES, true)) {
                $lista[] = $n;
            }
        }
    }
    return $lista;
}

/**
 * Devuelve una URL apta para href o src: http(s), ruta del sitio, ancla o ruta relativa sin "..".
 * Cualquier otra cosa (javascript:, data:, ...) se cambia por "#".
 *
 * @param mixed $url URL candidata.
 * @return string URL sin escapar (escápala con e() al imprimirla).
 */
function url_segura(mixed $url): string
{
    if (!is_string($url) || $url === '') {
        return '#';
    }
    if (preg_match('~^(https?://|/(?!/)|#)~i', $url) === 1) {
        return $url;
    }
    if (preg_match('~^(mailto:[^\s"<>@]+@[^\s"<>]+|tel:\+?[0-9 ().-]{6,20})$~i', $url) === 1) {
        return $url;
    }
    if (preg_match('~^[a-z0-9_\-./?=&%]+$~i', $url) === 1 && !str_contains($url, '..') && !str_contains($url, ':')) {
        return $url;
    }
    return '#';
}

/**
 * Valor de texto de un array, o $defecto si falta, está vacío o no es texto/número.
 *
 * @param array<string, mixed> $d Datos.
 * @param string $clave Clave.
 * @param string $defecto Valor por defecto.
 * @return string
 */
function txt(array $d, string $clave, string $defecto = ''): string
{
    $v = $d[$clave] ?? $defecto;
    // Un texto vacío cuenta como que falta: el JSON trae huecos "" para rellenar.
    return (is_string($v) && $v !== '') || is_int($v) || is_float($v) ? (string) $v : $defecto;
}

/**
 * Lista de un array, o [] si falta.
 *
 * @param array<string, mixed> $d Datos.
 * @param string $clave Clave.
 * @return array<int, mixed>
 */
function lista(array $d, string $clave): array
{
    $v = $d[$clave] ?? [];
    return is_array($v) ? array_values($v) : [];
}

/**
 * Convierte AAAA-MM-DD en "20 de diciembre de 2026". Si no es una fecha, la devuelve tal cual.
 *
 * @param string $fecha Fecha ISO.
 * @return string
 */
function fecha_legible(string $fecha): string
{
    $f = DateTimeImmutable::createFromFormat('!Y-m-d', $fecha);
    if ($f === false) {
        return $fecha;
    }
    $meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
        'septiembre', 'octubre', 'noviembre', 'diciembre'];
    return (int) $f->format('j') . ' de ' . $meses[(int) $f->format('n') - 1] . ' de ' . $f->format('Y');
}

/**
 * Inicia la sesión con cookie HttpOnly, SameSite=Lax y Secure si hay HTTPS.
 *
 * @return void
 */
function iniciar_sesion_segura(): void
{
    if (session_status() === PHP_SESSION_ACTIVE) {
        return;
    }
    $https = !empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off';
    session_set_cookie_params([
        'lifetime' => 0,
        'path' => '/',
        'secure' => $https,
        'httponly' => true,
        'samesite' => 'Lax',
    ]);
    ini_set('session.use_strict_mode', '1');
    session_start();
}

/**
 * Envía las cabeceras de seguridad básicas. Sin scripts en línea: la CSP lo prohíbe.
 *
 * @return void
 */
function enviar_cabeceras_seguridad(): void
{
    header("Content-Security-Policy: default-src 'self'; img-src 'self' data: https:; frame-src https://www.openstreetmap.org https://maps.google.com https://www.google.com; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'");
    header('X-Content-Type-Options: nosniff');
    header('Referrer-Policy: strict-origin-when-cross-origin');
    header('X-Frame-Options: DENY');
}

/**
 * Devuelve el token CSRF de la sesión, creándolo si no existe.
 *
 * @return string Token en hexadecimal.
 */
function csrf_token(): string
{
    if (empty($_SESSION['csrf']) || !is_string($_SESSION['csrf'])) {
        $_SESSION['csrf'] = bin2hex(random_bytes(32));
    }
    return $_SESSION['csrf'];
}

/**
 * Comprueba el token CSRF recibido por POST.
 *
 * @return bool true si coincide con el de la sesión.
 */
function csrf_valido(): bool
{
    $recibido = $_POST['_csrf'] ?? '';
    return is_string($recibido) && isset($_SESSION['csrf']) && hash_equals($_SESSION['csrf'], $recibido);
}

/**
 * Valida y procesa el formulario enviado, si lo hay.
 *
 * Cada formulario se describe con un array:
 *   ['campos' => [nombre => ['etiqueta', 'tipo', 'obligatorio', 'max', 'opciones']],
 *    'mensaje_ok' => string]
 * Si el envío es válido, se guarda como una línea JSON en datos/<pagina>-<formulario>.jsonl
 * (fuera de la carpeta pública). En un proyecto real se cambia por un INSERT con PDO.
 *
 * @param string $pagina Identificador de la página (para el archivo de datos).
 * @param array<string, array<string, mixed>> $formularios Definición de los formularios.
 * @param string $almacen jsonl o sqlite (formularios.almacen en sitio.json).
 * @return array<string, array{enviado: bool, errores: array<string, string>, valores: array<string, string>, general: string}>
 */
function procesar_formularios(string $pagina, array $formularios, string $almacen = 'jsonl'): array
{
    $estado = [];
    foreach ($formularios as $id => $_) {
        $estado[$id] = ['enviado' => false, 'errores' => [], 'valores' => [], 'general' => ''];
    }
    if (($_SERVER['REQUEST_METHOD'] ?? 'GET') !== 'POST') {
        return $estado;
    }
    $id = $_POST['_formulario'] ?? '';
    if (!is_string($id) || !isset($formularios[$id])) {
        return $estado;
    }
    if (!csrf_valido()) {
        $estado[$id]['general'] = 'La sesión ha caducado. Vuelve a enviar el formulario.';
        return $estado;
    }

    $errores = [];
    $valores = [];
    foreach ($formularios[$id]['campos'] as $nombre => $campo) {
        $bruto = $_POST[$nombre] ?? '';
        $valor = is_string($bruto) ? trim($bruto) : '';
        $valores[$nombre] = $valor;
        $max = (int) ($campo['max'] ?? 1000);

        if ($valor === '') {
            if (!empty($campo['obligatorio'])) {
                $errores[$nombre] = 'Este campo es obligatorio.';
            }
            continue;
        }
        if (mb_strlen($valor) > $max) {
            $errores[$nombre] = "Como mucho {$max} caracteres.";
            continue;
        }
        switch ($campo['tipo']) {
            case 'email':
                if (filter_var($valor, FILTER_VALIDATE_EMAIL) === false) {
                    $errores[$nombre] = 'Escribe una dirección completa, por ejemplo nombre@empresa.com.';
                }
                break;
            case 'tel':
                if (preg_match('/^\+?[0-9 ().-]{6,20}$/', $valor) !== 1) {
                    $errores[$nombre] = 'Escribe un teléfono válido.';
                }
                break;
            case 'number':
                if (filter_var($valor, FILTER_VALIDATE_FLOAT) === false) {
                    $errores[$nombre] = 'Escribe un número.';
                }
                break;
            case 'date':
                $fecha = DateTimeImmutable::createFromFormat('!Y-m-d', $valor);
                if ($fecha === false || $fecha->format('Y-m-d') !== $valor) {
                    $errores[$nombre] = 'Escribe una fecha válida.';
                }
                break;
            case 'cantidad':
                if (filter_var($valor, FILTER_VALIDATE_INT, ['options' => ['min_range' => 0, 'max_range' => (int) ($campo['max_cantidad'] ?? 999)]]) === false) {
                    $errores[$nombre] = 'Escribe una cantidad entre 0 y ' . (int) ($campo['max_cantidad'] ?? 999) . '.';
                }
                break;
            case 'casilla':
                if ($valor !== '1') {
                    $errores[$nombre] = 'Valor no válido.';
                }
                break;
            case 'select':
                if (!in_array($valor, $campo['opciones'] ?? [], true)) {
                    $errores[$nombre] = 'Elige una de las opciones.';
                }
                break;
        }
    }

    if ($errores === [] && !empty($formularios[$id]['precios'])) {
        // Presupuesto: el total se calcula siempre aquí, con los precios del servidor, nunca con lo que mande el navegador.
        $total = calcular_presupuesto($formularios[$id], $valores);
        if ($total <= 0) {
            $errores['_general'] = 'Elige al menos una opción.';
            $estado[$id]['general'] = 'Elige al menos una opción.';
        } else {
            $valores['_total_sin_iva'] = number_format($total, 2, '.', '');
            $estado[$id]['total'] = $total;
        }
    }
    if ($errores === []) {
        guardar_envio($pagina, $id, $valores, $almacen);
        $estado[$id]['enviado'] = true;
        return $estado;
    }
    $estado[$id]['errores'] = $errores;
    $estado[$id]['valores'] = $valores;
    return $estado;
}

/**
 * Total sin IVA de un presupuesto: suma precio × cantidad (o precio si es una casilla marcada).
 *
 * @param array<string, mixed> $def Definición del formulario, con 'precios' => [campo => precio].
 * @param array<string, string> $valores Valores ya validados.
 * @return float
 */
function calcular_presupuesto(array $def, array $valores): float
{
    $total = 0.0;
    foreach ($def['precios'] as $campo => $precio) {
        $v = $valores[$campo] ?? '';
        if ($v === '') {
            continue;
        }
        $cantidad = ($def['campos'][$campo]['tipo'] ?? '') === 'casilla' ? 1 : (int) $v;
        $total += $cantidad * (float) $precio;
    }
    return round($total, 2);
}

/**
 * Dónde se guardan los envíos de los formularios. Todo pasa por aquí: cambiar de almacén no toca los componentes.
 */
interface AlmacenEnvios
{
    /**
     * @param array<string, string> $valores Valores ya validados.
     * @throws RuntimeException Si no se puede guardar.
     */
    public function guardar(string $pagina, string $formulario, array $valores): void;
}

/** Un archivo JSONL por formulario (datos/<pagina>-<formulario>.jsonl), una línea por envío, con bloqueo. */
final class AlmacenJsonl implements AlmacenEnvios
{
    public function __construct(private string $carpeta)
    {
    }

    public function guardar(string $pagina, string $formulario, array $valores): void
    {
        $linea = json_encode(['fecha' => date('c'), 'valores' => $valores], JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR);
        $archivo = $this->carpeta . '/' . $pagina . '-' . $formulario . '.jsonl';
        if (file_put_contents($archivo, $linea . "\n", FILE_APPEND | LOCK_EX) === false) {
            throw new RuntimeException('No se pudo guardar el envío.');
        }
    }
}

/** SQLite (datos/envios.sqlite): una tabla con fecha, página, formulario y los valores en JSON. */
final class AlmacenSqlite implements AlmacenEnvios
{
    private PDO $bd;

    public function __construct(string $archivo)
    {
        $this->bd = new PDO('sqlite:' . $archivo, null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
        $this->bd->exec('PRAGMA busy_timeout = 5000');
        $this->bd->exec('CREATE TABLE IF NOT EXISTS envios (id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL, '
            . 'pagina TEXT NOT NULL, formulario TEXT NOT NULL, valores TEXT NOT NULL)');
    }

    public function guardar(string $pagina, string $formulario, array $valores): void
    {
        $consulta = $this->bd->prepare('INSERT INTO envios (fecha, pagina, formulario, valores) VALUES (?, ?, ?, ?)');
        $consulta->execute([date('c'), $pagina, $formulario,
            json_encode($valores, JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR)]);
    }
}

/**
 * El almacén elegido en sitio.json (formularios.almacen: jsonl por defecto, o sqlite). Si se pide sqlite y el
 * hosting no tiene pdo_sqlite, se usa jsonl y se anota en el registro de errores de PHP.
 *
 * @param string $almacen jsonl o sqlite.
 */
function almacen_envios(string $almacen = 'jsonl'): AlmacenEnvios
{
    $carpeta = __DIR__ . '/../datos';
    if (!is_dir($carpeta) && !mkdir($carpeta, 0750, true) && !is_dir($carpeta)) {
        throw new RuntimeException('No se pudo crear la carpeta de datos.');
    }
    if ($almacen === 'sqlite') {
        if (extension_loaded('pdo_sqlite')) {
            return new AlmacenSqlite($carpeta . '/envios.sqlite');
        }
        error_log('GeneradorWeb: formularios.almacen = sqlite, pero falta pdo_sqlite; se guarda en JSONL.');
    }
    return new AlmacenJsonl($carpeta);
}

/**
 * Guarda un envío válido fuera de la carpeta pública, en el almacén configurado.
 *
 * @param string $pagina Identificador de la página.
 * @param string $formulario Identificador del formulario.
 * @param array<string, string> $valores Valores ya validados.
 * @param string $almacen jsonl o sqlite (formularios.almacen en sitio.json).
 * @return void
 * @throws RuntimeException Si no se puede escribir.
 */
function guardar_envio(string $pagina, string $formulario, array $valores, string $almacen = 'jsonl'): void
{
    try {
        almacen_envios($almacen)->guardar($pagina, $formulario, $valores);
    } catch (PDOException $e) {
        throw new RuntimeException('No se pudo guardar el envío.', 0, $e);
    }
}
