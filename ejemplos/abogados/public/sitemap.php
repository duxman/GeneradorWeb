<?php

declare(strict_types=1);

// sitemap.xml, generado desde config/sitio.json.
require is_file(__DIR__ . '/../src/web.php')
    ? __DIR__ . '/../src/web.php'
    : __DIR__ . '/_privado/src/web.php'; // hosting sin carpetas fuera de public_html

pintar_sitemap();
