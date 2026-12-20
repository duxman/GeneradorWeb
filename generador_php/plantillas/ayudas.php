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
];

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
    if (!in_array($nombre, COMPONENTES, true)) {
        throw new InvalidArgumentException('Componente desconocido.');
    }
    (static function (array $d, array $estado) use ($nombre): void {
        require __DIR__ . '/componentes/' . $nombre . '.php';
    })($d, $estado);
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
    if (preg_match('~^[a-z0-9_\-./?=&%]+$~i', $url) === 1 && !str_contains($url, '..') && !str_contains($url, ':')) {
        return $url;
    }
    return '#';
}

/**
 * Valor de texto de un array, o $defecto si falta o no es texto/número.
 *
 * @param array<string, mixed> $d Datos.
 * @param string $clave Clave.
 * @param string $defecto Valor por defecto.
 * @return string
 */
function txt(array $d, string $clave, string $defecto = ''): string
{
    $v = $d[$clave] ?? $defecto;
    return is_string($v) || is_int($v) || is_float($v) ? (string) $v : $defecto;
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
    header("Content-Security-Policy: default-src 'self'; img-src 'self' data: https:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'");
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
 * @return array<string, array{enviado: bool, errores: array<string, string>, valores: array<string, string>, general: string}>
 */
function procesar_formularios(string $pagina, array $formularios): array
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
            case 'select':
                if (!in_array($valor, $campo['opciones'] ?? [], true)) {
                    $errores[$nombre] = 'Elige una de las opciones.';
                }
                break;
        }
    }

    if ($errores === []) {
        guardar_envio($pagina, $id, $valores);
        $estado[$id]['enviado'] = true;
        return $estado;
    }
    $estado[$id]['errores'] = $errores;
    $estado[$id]['valores'] = $valores;
    return $estado;
}

/**
 * Guarda un envío válido como una línea JSON fuera de la carpeta pública.
 *
 * @param string $pagina Identificador de la página.
 * @param string $formulario Identificador del formulario.
 * @param array<string, string> $valores Valores ya validados.
 * @return void
 * @throws RuntimeException Si no se puede escribir.
 */
function guardar_envio(string $pagina, string $formulario, array $valores): void
{
    $carpeta = __DIR__ . '/../datos';
    if (!is_dir($carpeta) && !mkdir($carpeta, 0750, true) && !is_dir($carpeta)) {
        throw new RuntimeException('No se pudo crear la carpeta de datos.');
    }
    $linea = json_encode(['fecha' => date('c'), 'valores' => $valores], JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR);
    $archivo = $carpeta . '/' . $pagina . '-' . $formulario . '.jsonl';
    if (file_put_contents($archivo, $linea . "\n", FILE_APPEND | LOCK_EX) === false) {
        throw new RuntimeException('No se pudo guardar el envío.');
    }
}
