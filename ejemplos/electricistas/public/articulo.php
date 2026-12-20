<?php

declare(strict_types=1);

// Artículos: articulo.php?a=<slug> pinta contenido/articulos/<slug>.html si está en config/sitio.json.
require is_file(__DIR__ . '/../src/web.php')
    ? __DIR__ . '/../src/web.php'
    : __DIR__ . '/_privado/src/web.php'; // hosting sin carpetas fuera de public_html

pintar_articulo(__DIR__);
