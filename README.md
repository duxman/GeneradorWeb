# generador-php (prototipo 0.2)

Servidor MCP que recibe el **contexto de la página** (de qué va, para quién) y la **lista de componentes** elegidos, y escribe una página PHP lista para un servidor LAMP. Funciona con Claude Code, GitHub Copilot (VS Code) y OpenAI Codex: los tres lanzan el servidor por stdio.

Sigue las reglas de PHP de [duxman/agentes](https://github.com/duxman/agentes) (`php.md`, `php-seguridad.md`). El estilo es **propio** (clases `.ui-*`, tokens `--c-*`), sin nada de Cencora.

## Instalar

```
pip install /ruta/a/generador-php      # deja el comando generador-php-mcp
```

| Cliente | Configuración |
|---|---|
| Claude Code | `clientes/claude-code/.mcp.json` en la raíz del proyecto (o `claude mcp add generador-php -- generador-php-mcp`) y el comando `/pagina-php` de `clientes/claude-code/.claude/commands/` |
| Copilot en VS Code | `clientes/vscode-copilot/.vscode/mcp.json` |
| Codex | el bloque de `clientes/codex/config.toml` en `~/.codex/config.toml` |

Opcional: `GENERADOR_PHP_RAIZ` limita dónde puede escribir.

## Herramientas MCP

| Herramienta | Qué hace |
|---|---|
| `proponer_pagina(contexto)` | Propone componentes, variantes y gama según el contexto (periódico, blog, portfolio, tienda, evento, restaurante, educación, turismo, inmobiliaria, moda o empresa) |
| `listar_componentes` | Catálogo con variantes y esquema JSON de los datos de cada componente |
| `listar_gamas` | Las 10 gamas de color |
| `vista_previa` | Devuelve el PHP sin escribir nada |
| `generar_pagina(contexto, componentes, destino, gama, ...)` | Escribe la página en el proyecto |

`contexto` = `{"sitio", "descripcion", "publico", "tono", "idioma"}` (los dos primeros obligatorios).
Cada componente = `{"tipo": ..., "variante": ..., <sus datos>}`. Ejemplo completo: `ejemplos/muestra.json`.

## Componentes (15)

| Componente | Variantes |
|---|---|
| `cabecera` | simple, centrada (menú plegable en móvil, sin JS) |
| `portada` | centrada, izquierda, dividida (texto + imagen), imagen (foto a pantalla completa) |
| `banner` | promocional (bloque con imagen y botón), franja (aviso arriba) |
| `noticias` | rejilla, lista, destacada (una grande y el resto al lado) |
| `articulo` | artículo completo con entradilla, autor, fecha, imagen con pie y cita |
| `tarjetas` | imagen, icono, precio (planes con ventajas) |
| `galeria` | rejilla, mosaico, carrusel (scroll-snap) + visor a pantalla completa (`galeria.js`, funciona sin JS) |
| `testimonios`, `cifras`, `faq`, `llamada`, `texto`, `tabla`, `pie` (simple, columnas) | |
| `formulario` | POST con CSRF, validación en servidor (texto, correo, teléfono, número, fecha, lista) |

Cada componente es un archivo PHP en `src/componentes/` que recibe un array `$d`, así que **se pueden usar en cualquier página PHP** sin el generador:

```php
require __DIR__ . '/../src/ayudas.php';
componente('noticias', ['variante' => 'lista', 'titulo' => 'Breves', 'elementos' => [...]]);
```

Las imágenes que falten se sustituyen por imágenes de ejemplo (`assets/img/ejemplo-N.svg`).

## Gamas (10, con modo claro y oscuro)

marino, esmeralda, terracota, lavanda, coral, oliva, pizarra, oro, ciruela, menta. El modo sigue al sistema o se fija con `<html data-modo="claro|oscuro">`. Se regeneran con `python herramientas/crear_gamas.py`, que comprueba el contraste WCAG AA de cada par.

## Qué genera

```
public/<nombre>.php        la página: una llamada componente() por bloque, con sus textos
public/assets/css/         base.css + gamas/<gama>.css, en local
public/assets/js/          galeria.js (si hay galería)
public/assets/img/         imágenes de ejemplo (si faltó alguna)
src/ayudas.php             escape, sesión segura, CSRF, cabeceras, validación
src/componentes/*.php      los 15 componentes
datos/                     envíos del formulario, fuera de public/
```

## Ver la muestra sin servidor

`python herramientas/crear_muestra_html.py muestra.html` crea una página autocontenida con todos los componentes y un selector de gama y modo.

## Pruebas

```
python -m unittest pruebas/test_generador.py   # PHP válido, valores hostiles, esquemas, recetas, gamas
python pruebas/prueba_mcp.py                    # servidor MCP de punta a punta por stdio
```

## Si prefieres librerías conocidas

Los componentes no dependen de ninguna librería. Si se quiere un visor o carrusel más completo, las alternativas habituales son PhotoSwipe o GLightbox (visor) y Swiper (carrusel); según tus reglas, se descargan y se sirven en local con su versión anotada.

## Suposiciones (por confirmar)

1. Servidor en **Python**; los componentes los elige el agente, con `proponer_pagina` como punto de partida.
2. Formularios guardan en **JSONL**, no en MySQL; tabla y noticias con **datos fijos** en la página.
3. PHP **sin framework ni Composer**, un archivo por página.
4. Probado con un cliente MCP por stdio (SDK 2.3) y en Chrome (escritorio, móvil, claro y oscuro). **No probado** en sesión real de Claude Code, Copilot ni Codex, ni con el SDK 1.x.
