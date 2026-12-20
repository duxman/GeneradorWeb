<?php

declare(strict_types=1);

// Página "presupuesto". Su contenido está en config/sitio.json, en paginas.presupuesto:
// para cambiar la web se edita ese JSON, no este archivo.
require is_file(__DIR__ . '/../src/web.php')
    ? __DIR__ . '/../src/web.php'
    : __DIR__ . '/_privado/src/web.php'; // hosting sin carpetas fuera de public_html

pintar_pagina('presupuesto', __DIR__);
