# GeneradorWeb · generador-php (prototipo 0.3)

Servidor MCP que recibe el **contexto de la página** (de qué va, para quién) y la **lista de componentes** elegidos, y escribe una página PHP lista para un servidor LAMP. Funciona con Claude Code, GitHub Copilot (VS Code) y OpenAI Codex: los tres lanzan el servidor por stdio.

Sigue las reglas de PHP de [duxman/agentes](https://github.com/duxman/agentes) (`php.md`, `php-seguridad.md`). El estilo es **propio** (clases `.ui-*`, tokens `--c-*`), sin nada de Cencora.

## Instalar (global, comando /GeneradorWeb)

```
git clone https://github.com/duxman/GeneradorWeb.git
cd GeneradorWeb
python3 instalar_global.py            # Python 3.10 o superior
```

Instala el servidor en `~/.generadorweb` (con su propio entorno virtual) y lo registra **para tu usuario**, así sirve en cualquier proyecto. Reinicia el cliente y escribe `/GeneradorWeb <de qué va la página>`.

| Cliente | Qué registra | Cómo se llama |
|---|---|---|
| Claude Code | servidor en `~/.claude.json`, comando `~/.claude/commands/GeneradorWeb.md` y skill `~/.claude/skills/generadorweb/` | `/GeneradorWeb` |
| Copilot en VS Code | servidor en `mcp.json` del perfil de usuario y prompt `prompts/GeneradorWeb.prompt.md` | `/GeneradorWeb` |
| Copilot CLI | servidor en `~/.copilot/mcp-config.json` y skill `~/.copilot/skills/generadorweb/` | `/generadorweb` |
| Codex | bloque `[mcp_servers.GeneradorWeb]` en `~/.codex/config.toml`, skill `~/.agents/skills/generadorweb/` y prompt `~/.codex/prompts/GeneradorWeb.md` | `$generadorweb` o `/prompts:GeneradorWeb` |

Las skills van en minúsculas porque el estándar de skills no admite mayúsculas en el nombre; por eso en Claude Code y VS Code se añade además el comando con el nombre exacto `/GeneradorWeb`.

Opciones: `--simular` (muestra lo que haría), `--clientes claude,copilot,vscode,codex`, `--sin-venv` (usa tu Python; necesita `pip install mcp`), `--forzar` (sustituye un comando `GeneradorWeb` que no sea suyo). Antes de cambiar un archivo tuyo deja una copia `*.antes-generadorweb`. Repetir la instalación actualiza sin duplicar.

Para quitarlo: `python3 desinstalar_global.py` (borra solo lo que puso, según `~/.generadorweb/manifiesto.json`).

Instalación por proyecto (alternativa): `pip install .` y las configuraciones de `clientes/`. Opcional: `GENERADOR_PHP_RAIZ` limita dónde puede escribir.

## Herramientas MCP

| Herramienta | Qué hace |
|---|---|
| `proponer_pagina(contexto)` | Propone componentes, variantes y gama según el contexto (periódico, blog, portfolio, tienda, evento, restaurante, educación, turismo, inmobiliaria, moda o empresa) |
| `listar_componentes` | Catálogo con variantes y esquema JSON de los datos de cada componente |
| `listar_gamas` | Las 10 gamas de color |
| `listar_estilos` | Los 8 estilos de página (más `base`) |
| `listar_propuestas(categoria)` | 16 páginas completas listas para adaptar: 4 de noticias, 4 de tienda, 4 de presupuestos y 4 de negocio |
| `vista_previa` | Devuelve el PHP sin escribir nada |
| `generar_pagina(contexto, componentes, destino, gama, estilo, ...)` | Escribe la página en el proyecto |

`contexto` = `{"sitio", "descripcion", "publico", "tono", "idioma"}` (los dos primeros obligatorios).
Cada componente = `{"tipo": ..., "variante": ..., <sus datos>}`. Ejemplo completo: `ejemplos/muestra.json`.

## Componentes (21)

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
| `productos` | rejilla, compacta, escaparate (precio, oferta, valoración, etiqueta) |
| `categorias` | imagen, chips |
| `presupuesto` | opciones con precio (casillas o cantidades), total en vivo con `presupuesto.js` y **recalculado en el servidor** con IVA |
| `pasos`, `contacto` (teléfono, correo, dirección, horario), `logos` | |

Cada componente es un archivo PHP en `src/componentes/` que recibe un array `$d`, así que **se pueden usar en cualquier página PHP** sin el generador:

```php
require __DIR__ . '/../src/ayudas.php';
componente('noticias', ['variante' => 'lista', 'titulo' => 'Breves', 'elementos' => [...]]);
```

Las imágenes que falten se sustituyen por imágenes de ejemplo con la gama de la página y un motivo (paisaje, producto, ciudad, comida, interior, personas, casa): `assets/img/ejemplo-<gama>-<motivo>-N.svg`.

## Estilos (8) y propuestas (16)

Un estilo cambia la forma (tipografía, bordes, espaciado, cabecera, tarjetas); la gama cambia el color. Se combinan: `base.css` + `estilos/<estilo>.css` + `gamas/<gama>.css`.

editorial, revista, minimal, brutal, elegante, amable, tech, comercial.

| Tipo | Propuestas (estilo · gama) |
|---|---|
| Noticias | diario (editorial · marino), revista (revista · coral), tech (tech · pizarra), boletín (minimal · oliva) |
| Tienda | juguetes (amable · menta), joyería (elegante · oro), urbana (brutal · lavanda), ferretería (comercial · terracota) |
| Presupuestos | web (tech · marino), reformas (amable · esmeralda), asesoría (minimal · marino), catering (revista · terracota) |
| Negocio | salón (elegante · ciruela), panadería (amable · terracota), consultora (tech · esmeralda), librería (editorial · oliva) |

`python herramientas/crear_galeria.py /tmp/galeria` las genera todas con capturas en una galería estática.

## Gamas (10, con modo claro y oscuro)

marino, esmeralda, terracota, lavanda, coral, oliva, pizarra, oro, ciruela, menta. El modo sigue al sistema o se fija con `<html data-modo="claro|oscuro">`. Se regeneran con `python herramientas/crear_gamas.py`, que comprueba el contraste WCAG AA de cada par.

## Qué genera

```
public/<nombre>.php        la página: una llamada componente() por bloque, con sus textos
public/assets/css/         base.css + estilos/<estilo>.css + gamas/<gama>.css, en local
public/assets/js/          galeria.js y presupuesto.js (si hacen falta)
public/assets/img/         imágenes de ejemplo (si faltó alguna)
src/ayudas.php             escape, sesión segura, CSRF, cabeceras, validación
src/componentes/*.php      los 21 componentes
datos/                     envíos del formulario, fuera de public/
```

## Ver la muestra sin servidor

`python herramientas/crear_muestra_html.py muestra.html` crea una página autocontenida con todos los componentes y un selector de gama y modo.

## Pruebas

```
python -m unittest discover pruebas             # PHP válido, valores hostiles, esquemas, propuestas, instalador
python pruebas/prueba_mcp.py                    # servidor MCP de punta a punta por stdio
python pruebas/prueba_mcp.py --config ~/.claude.json   # el GeneradorWeb ya instalado
```

## Si prefieres librerías conocidas

Los componentes no dependen de ninguna librería. Si se quiere un visor o carrusel más completo, las alternativas habituales son PhotoSwipe o GLightbox (visor) y Swiper (carrusel); según tus reglas, se descargan y se sirven en local con su versión anotada.

## Suposiciones (por confirmar)

1. Servidor en **Python**; los componentes los elige el agente, con `proponer_pagina` como punto de partida.
2. Formularios guardan en **JSONL**, no en MySQL; tabla y noticias con **datos fijos** en la página.
3. PHP **sin framework ni Composer**, un archivo por página.
4. Probado con un cliente MCP por stdio (SDK 2.3), con el instalador en una carpeta personal de prueba y en Chrome (escritorio, móvil, claro y oscuro). **No probado** en sesión real de Claude Code, Copilot ni Codex, ni en Windows o macOS, ni con el SDK 1.x.
5. Los totales de presupuesto son orientativos; el IVA se configura por formulario.
