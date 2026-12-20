# GeneradorWeb · documentación técnica (0.8)

> ¿No eres técnico? Empieza por el [README](README.md): explica la instalación y el uso paso a paso.

Servidor MCP que recibe el **contexto de la página** (de qué va, para quién) y la **lista de componentes** elegidos, y escribe una página PHP lista para un servidor LAMP. Funciona con Claude Code, GitHub Copilot (VS Code) y OpenAI Codex: los tres lanzan el servidor por stdio.

Sigue las reglas de PHP de [duxman/agentes](https://github.com/duxman/agentes) (`php.md`, `php-seguridad.md`). El estilo es **propio** (clases `.ui-*`, tokens `--c-*`), sin nada de Cencora.

## Instalar (global, comando /GeneradorWeb)

```
git clone https://github.com/duxman/GeneradorWeb.git
cd GeneradorWeb
python3 instalar_global.py            # Python 3.10 o superior; al final pregunta, paso a paso, si quieres imágenes con IA
```

Instala el servidor en `~/.generadorweb` (con su propio entorno virtual) y lo registra **para tu usuario**, así sirve en cualquier proyecto. Reinicia el cliente y escribe `/GeneradorWeb <de qué va la página>`.

| Cliente | Qué registra | Cómo se llama |
|---|---|---|
| Claude Code | servidor en `~/.claude.json`, comando `~/.claude/commands/GeneradorWeb.md` y skill `~/.claude/skills/generadorweb/` | `/GeneradorWeb` |
| Copilot en VS Code | servidor en `mcp.json` del perfil de usuario y prompt `prompts/GeneradorWeb.prompt.md` | `/GeneradorWeb` |
| Copilot CLI | servidor en `~/.copilot/mcp-config.json` y skill `~/.copilot/skills/generadorweb/` | `/generadorweb` |
| (todos) | también `/GeneradorWebContenido` (skill `generadorweb-contenido`) para artículos, noticias y galería | |
| Codex | bloque `[mcp_servers.GeneradorWeb]` en `~/.codex/config.toml`, skill `~/.agents/skills/generadorweb/` y prompt `~/.codex/prompts/GeneradorWeb.md` | `$generadorweb` o `/prompts:GeneradorWeb` |

Las skills van en minúsculas porque el estándar de skills no admite mayúsculas en el nombre; por eso en Claude Code y VS Code se añade además el comando con el nombre exacto `/GeneradorWeb`.

Opciones: `--simular` (muestra lo que haría), `--clientes claude,copilot,vscode,codex`, `--sin-venv` (usa tu Python; necesita `pip install "mcp>=2.3,<3"`), `--forzar` (sustituye un comando `GeneradorWeb` que no sea suyo). Antes de cambiar un archivo tuyo deja una copia `*.antes-generadorweb`. Repetir la instalación actualiza sin duplicar.

Para quitarlo: `python3 desinstalar_global.py` (borra solo lo que puso, según `~/.generadorweb/manifiesto.json`).

Instalación por proyecto (alternativa): `pip install .` y las configuraciones de `clientes/`. Opcional: `GENERADOR_PHP_RAIZ` limita dónde puede escribir.

## La web se configura con un JSON

Todo lo configurable está en **`config/sitio.json`**, fuera de `public/`: nombre, título, descripción, logo, teléfono, correo, dirección, horario, redes, menú, noticias, imágenes de la galería, estilo, gama y las secciones de cada página. Para cambiar la web solo se edita ese archivo; las páginas de `public/` son tres líneas que lo leen (`src/web.php`).

El estándar (qué hay que aportar, dónde van las imágenes y un ejemplo completo) está en [`generador_php/ESTANDAR.md`](generador_php/ESTANDAR.md), que se copia a cada proyecto como `config/LEEME.md`. Junto al JSON va `sitio.schema.json`, para que VS Code avise y complete al editar. Comprobarlo: `python -m generador_php validar config/sitio.json`.

## Webs de ejemplo

En [`ejemplos/`](ejemplos/LEEME.md) hay cinco webs completas, cada una con su `encargo.json` y la web generada: panadería, abogados, electricistas, juguetería y taller de coches. Para probar una, `php -S localhost:8000 -t ejemplos/taller/public`.

## Encargo del diseñador

**Primera vez.** Si en la carpeta no hay `config/sitio.json`, `encargo.json` ni `ENCARGO.md`, `/GeneradorWeb` llama a `iniciar_encargo` (o `python -m generador_php iniciar /ruta/proyecto`): deja `encargo.json` en blanco (nunca pisa uno existente) y `editor-encargo.html` con ese encargo incrustado, y devuelve `como_actualizarlo`, los pasos que el asistente le da al usuario. El editor guarda el borrador en `localStorage` con una clave por proyecto; si el `encargo.json` incrustado cambia (otra huella), manda el archivo. «Guardar encargo.json» usa `showSaveFilePicker` en Chrome y Edge (escribe en el archivo elegido y lo recuerda) y, si no está, lo descarga. `revisar_encargo` devuelve `vacio: true` mientras siga en blanco. `crear_editor_encargo` vuelve a crear el editor con el `encargo.json` actual.

[`editor-encargo.html`](editor-encargo.html) es el editor visual para el diseñador: se abre con doble clic en el navegador (no necesita internet ni servidor) y se rellena con clics: datos del negocio, contacto, estilo y gama eligiendo entre muestras, páginas y componentes desde una paleta, con un formulario para cada uno. Un contador avisa en todo momento de lo que falta y lo guarda solo en el navegador. «Rellenar lo que falta con ejemplos» pone lorem ipsum variado donde falte, para ver ya el formato y cambiarlo después; `generar_desde_encargo` con `rellenar_ejemplos` hace lo mismo al crear la web. Al terminar, «Guardar encargo.json» en la carpeta del proyecto. `crear_editor_encargo` (o `python -m generador_php editor-encargo /ruta/proyecto`) deja una copia en el proyecto. Ejemplo: [`ejemplos/encargo-panaderia.json`](ejemplos/encargo-panaderia.json), que se puede abrir con «Abrir encargo…».

**`encargo.json` es el único origen al crear una web (0.9).** El editor y el chat escriben en el mismo archivo: por el chat, el asistente guarda lo acordado con `actualizar_encargo` (mezcla `sitio`, `contacto`, `apariencia` e `ia` clave a clave; sustituye las listas; las páginas, por nombre; si el resultado quedara mal formado no guarda nada) y rehace el editor para que se abra con ello. La web se crea siempre con `generar_desde_encargo`; ya creada, se cambia en `config/sitio.json`.

**Propuestas primero.** El paso «Estilo y color» del editor y `opciones_de_inicio` empiezan por las 16 propuestas (estilo, gama y secciones). Elegir una pone su estilo y su gama y, si la portada aún no tiene nada escrito, sus secciones vacías. Estilos y gamas sueltos quedan en «Avanzado».

**`ENCARGO.md` está obsoleto.** Se sigue leyendo (`revisar_encargo` avisa en `conviene`), pero ya no se mantiene y se quitará en una versión futura. `convertir_encargo` lo pasa a `encargo.json` sin tocar el original. Ejemplo antiguo: [`ejemplos/ENCARGO-panaderia.md`](ejemplos/ENCARGO-panaderia.md).

## Artículos e imágenes con IA desde el encargo

En el editor, cada imagen tiene cuatro opciones: **Automática** (imagen de ejemplo), **Mi foto** (se sube dentro del encargo o se pone su ruta), **Crear con IA** (se escribe qué tiene que salir) y **Retocar mi foto con IA** (se sube la foto y se dice qué cambiar). El paso «Artículos e IA» permite marcar «Crear con IA todas las imágenes automáticas» (banner de la portada, noticias, galería, tarjetas…: la IA usa los textos de cada sección), un estilo de fotos común y la lista de artículos a escribir (título, idea, palabra clave, categoría, autor, si sale en portada y su imagen).

**Todo desde una descripción.** Cada sección (portada, tarjetas, preguntas…), cada noticia, cada foto de la galería y cada artículo tiene el botón «Generar con IA desde una descripción»: se escribe una sola frase (p. ej. «Portada para una panadería artesana de Huesca, obrador al amanecer») y no se piden más datos. En el encargo queda como `"generar": "…"`. Al crear la web la sección sale con textos provisionales; luego el asistente escribe los textos de cada una a partir de esa frase y del contexto del encargo y los guarda con `rellenar_seccion` (que valida y prepara las imágenes de esa sección), y `generar_imagenes` crea las fotos. En los artículos basta la idea: el título lo pone el asistente.

Al crear la web, lo que hay que generar se marca con una imagen provisional y se apunta en `contenido-pendiente.json` (raíz del proyecto, no se sube). Después, `plan_de_contenido` dice qué queda: el asistente escribe los artículos con el formato de siempre, y `generar_imagenes` crea las imágenes y cambia las rutas provisionales en `config/sitio.json` y en los artículos. `editar_imagen` retoca cualquier imagen ya puesta (el original queda en `originales/`).

Las imágenes necesitan una clave en el entorno del servidor MCP: `OPENAI_API_KEY` (modelo por defecto `gpt-image-2.6-flare`) `GEMINI_API_KEY` (`gemini-3.1-flash-image`) u `OPENROUTER_API_KEY` (`openai/gpt-image-2`: el mejor valorado en las comparativas de septiembre de 2026 y de los más baratos, y retoca fotos; vale cualquier modelo de imagen de OpenRouter, como `sourceful/riverflow-v2.5-pro` o `google/gemini-3.1-flash-image`). Opcionales: `GENERADORWEB_IMAGENES` (`openai`, `gemini` u `openrouter`, si hay varias) y `GENERADORWEB_MODELO_IMAGEN`. Lo más fácil es el asistente guiado: `python3 instalar_global.py --configurar-ia` (también se ofrece al instalar). Pregunta paso a paso si quieres IA, el proveedor (OpenRouter recomendado), la clave (no se ve al pegarla), el modelo con su precio y si quieres probarla creando una imagen; luego la deja en el bloque `env` del servidor en la configuración MCP de cada cliente. Reinstalar no la borra. Sin preguntas: `export OPENROUTER_API_KEY=...` y `--claves-ia`. La clave nunca se guarda en el proyecto. Opcional: el asistente puede guardarla en el gestor de claves del sistema (paquete `keyring`, servicio `generadorweb`); entonces la configuración MCP solo lleva `GENERADORWEB_CLAVE_EN=keyring` y `ia.py` la lee de ahí. Si el gestor falla, vuelve a la configuración. `desinstalar_global.py` la borra. Cada imagen cuesta dinero: el asistente dice cuántas son y espera el visto bueno antes de crearlas. Sin clave, la web funciona con las imágenes de ejemplo.

## Diseño: revisar_diseno, frontend-design e Impeccable

`revisar_diseno` pasa el detector de [Impeccable](https://impeccable.style) (Apache 2.0) por cada página generada. Revisa contraste, jerarquía de títulos, longitud de línea, texto diminuto, imágenes rotas, textos de relleno y los patrones típicos de webs hechas por IA. Devuelve los problemas por regla y dónde se arreglan en GeneradorWeb. Necesita php y Node.js; `npx` descarga el detector la primera vez. Con él se corrigió el CSS de los estilos y gamas en la 0.8:
- contraste del acento y del enlace activo;
- iconos sin recuadro;
- sin rejilla de fondo en «tech»;
- categoría del artículo en la línea de datos;
- estrellas sin texto en degradado.

Como complementos, el instalador ofrece (o `python3 instalar_global.py --complementos`) las skills [frontend-design](https://skills.sh/anthropics/claude-plugins-official/frontend-design) de Anthropic e Impeccable (`critique`, `audit`, `polish`…). `/GeneradorWeb` las usa si están, pero aplica sus mejoras solo por las vías del estándar: `sitio.json`, variante, estilo y gama, o componentes propios.

## Contenido: /GeneradorWebContenido

Segundo comando para artículos, noticias e imágenes de la galería. Pide el texto o la imagen, dice dónde dejarla, revisa el formato y lo da de alta en `config/sitio.json`. Los artículos son ficheros HTML con cabecera en `contenido/articulos/`. Pueden llevar enlaces resaltados (`class="destacado"`) y botones, y se revisan etiqueta a etiqueta. Al pintarlos se vuelven a limpiar. Formato completo en [`generador_php/ESTANDAR.md`](generador_php/ESTANDAR.md).

## Al empezar: elegir estilo y componentes

`/GeneradorWeb` no genera nada hasta que eliges. Primero enseña los estilos, las gamas, las propuestas que encajan con tu web y el catálogo de componentes (`opciones_de_inicio`), y si quieres verlas, deja un muestrario en `muestrario/index.html` (`crear_muestrario`).

## Componentes propios

Si hace falta una sección que no está en el catálogo, se crea a medida para el proyecto (`guia_componente_propio`, `crear_componente`): esquema en `config/componentes/`, PHP en `src/componentes_propios/` y CSS en `public/assets/css/propios/`. Al crearlo se rechaza todo lo que rompería el estilo elegido: colores o fuentes fijas, reglas fuera de `.ui-<nombre>` y `!important`. También lo que rompería la seguridad: salida sin escapar, estilos o scripts en línea y lectura de la petición. Así sigue al estilo y a la gama como los demás.

## SEO, carpetas y despliegue

- **SEO en todas las páginas**: canónica, Open Graph, un solo `h1`, schema.org del negocio (SEO local), FAQ y artículos, `robots.txt` y `sitemap.xml` desde el JSON, caché y compresión. `revisar_seo` (o `validar`) avisa de lo que falta para posicionar: URL, títulos, descripciones, palabra clave por página, datos del negocio local, texto e imágenes.
- **GeoSEO según a quién va dirigida la web** (`sitio.alcance`, en el editor «¿A quién va dirigida la web?»): `local`, `comarcal`, `provincial`, `regional`, `nacional` o `internacional`, con la zona, otras zonas o países, el código de provincia o comunidad (`ES-HU`) y coordenadas. Cambia la ficha schema.org (`areaServed` y coordenadas), añade las metas `geo.*` en alcances locales a regionales y los consejos de `revisar_seo` (zona en la palabra clave, Google Business Profile, páginas por zona, artículos a nivel nacional, una web por idioma a nivel internacional).
- **Carpetas de contenido** creadas al iniciar: `public/assets/img/{logo,portada,galeria,noticias,productos,equipo}` y `public/assets/docs`.
- **Despliegue**: `preparar_despliegue` crea `desplegar.cmd`, `desplegar.sh`, `desplegar.py` y `despliegue.ini` (sftp o ftps; FTP sin cifrar solo con `permitir_ftp_inseguro`, que queda anotado en `despliegue.ini` y avisa en rojo; sin guardar la contraseña). Lo lanza la persona; solo sube lo nuevo o modificado desde la última subida (huellas en `.despliegue/estado.json`), `--simular` enseña qué subiría y `--todo` lo sube todo otra vez. Modo `fuera` (config/src/datos fuera de `public_html`) o `dentro` (`public_html/_privado`).

## Herramientas MCP

| Herramienta | Qué hace |
|---|---|
| `proponer_pagina(contexto)` | Propone componentes, variantes y gama según el contexto (periódico, blog, portfolio, tienda, evento, restaurante, educación, turismo, inmobiliaria, moda o empresa) |
| `opciones_de_inicio(categoria, destino)` | Lo que se enseña y se pregunta al empezar: estilos, gamas, propuestas y componentes |
| `crear_muestrario(destino)` | Las propuestas en HTML en `<destino>/muestrario/` para verlas y elegir |
| `listar_componentes(destino)` | Catálogo con variantes y esquema JSON de los datos de cada componente, más los propios del proyecto |
| `guia_componente_propio` / `crear_componente(...)` | Reglas y creación de un componente a medida que cuadra con el estilo |
| `listar_gamas` | Las 12 gamas de color |
| `listar_estilos` | Los 12 estilos de página (más `base`) |
| `listar_propuestas(categoria)` | 16 páginas completas listas para adaptar: 4 de noticias, 4 de tienda, 4 de presupuestos y 4 de negocio |
| `vista_previa` | Devuelve el `config/sitio.json` que se escribiría, sin escribir nada |
| `esquema_config` | JSON Schema del estándar de `config/sitio.json` |
| `validar_config(config)` | Comprueba un `sitio.json` editado a mano |
| `revisar_seo(config)` | Avisos de SEO y posicionamiento |
| `iniciar_encargo(destino)` | Primera vez: `encargo.json` en blanco y su editor, con los pasos para rellenarlo |
| `actualizar_encargo(destino, cambios)` | Guarda en `encargo.json` lo acordado por el chat y rehace el editor |
| `crear_editor_encargo` / `revisar_encargo` / `generar_desde_encargo` | Editor visual, qué falta y creación de la web |
| `convertir_encargo` / `crear_plantilla_encargo` | Obsoletos: pasar `ENCARGO.md` a `encargo.json` / crear la plantilla Markdown |
| `formato_articulo` / `crear_articulo` / `revisar_articulo` / `registrar_articulo` | Artículos HTML con formato revisado |
| `anadir_noticia` / `anadir_imagen_galeria` / `revisar_contenido` | Noticias, galería y revisión de todo el contenido |
| `revisar_diseno(destino)` | Revisión de diseño con el detector de Impeccable sobre las páginas generadas |
| `rellenar_seccion(destino, id, datos)` | Guarda los textos que escribe el asistente para una sección, noticia o foto pedida solo con una descripción |
| `plan_de_contenido` / `generar_imagenes(destino, ids, textos)` / `editar_imagen(destino, imagen, texto)` | Artículos e imágenes pendientes del encargo; crear imágenes con IA (OpenAI, Gemini u OpenRouter) y retocar una existente |
| `preparar_despliegue(destino, servidor, usuario, protocolo, ...)` | Crea los scripts para subir la web al hosting (no sube nada) |
| `generar_pagina(contexto, componentes, destino, gama, estilo, datos, nombre, ...)` | Escribe la web en el proyecto; con otro `nombre` añade una página al mismo JSON |

`contexto` = `{"sitio", "descripcion", "publico", "tono", "idioma"}` (los dos primeros obligatorios).
Cada componente = `{"tipo": ..., "variante": ..., <sus datos>}`. Ejemplo completo: `ejemplos/muestra.json`.

## Componentes (23)

| Componente | Variantes |
|---|---|
| `cabecera` | simple, centrada (menú plegable en móvil, sin JS) |
| `portada` | centrada, izquierda, dividida (texto + imagen), imagen (foto a pantalla completa), partida (panel de color y foto a sangre); `insignia` con punto, `destacado` (palabra resaltada del título), `nota`; los botones a teléfono o WhatsApp llevan icono |
| `banner` | promocional (bloque con imagen y botón), franja (aviso arriba) |
| `noticias` | rejilla, lista, destacada (una grande y el resto al lado), lateral (imagen grande alternando lados), fondo (imagen de fondo con el titular encima), deslizante (fila con el dedo o flechas) |
| `articulo` | artículo completo con entradilla, autor, fecha, imagen con pie y cita |
| `tarjetas` | imagen, icono, precio (planes con ventajas), servicio (icono sobre la foto y «Ver más →»), sobre-foto (título encima de la foto), mosaico (bento: uno grande y el resto alrededor, sin huecos) |
| `ventajas` | franja de ventajas con icono bajo la portada |
| `zonas` | lista con chincheta o etiquetas; si no lleva zonas, salen de `sitio.alcance` (SEO local) |
| `galeria` | rejilla, mosaico, carrusel (scroll-snap) + visor a pantalla completa (`galeria.js`, funciona sin JS) |
| `faq` | lista, dos-columnas (título a un lado, preguntas en tarjetas) |
| `llamada` | suave, oscura (franja de lado a lado con teléfono y WhatsApp) |
| `cabecera` (además) | `selector_modo` o `apariencia.selector_modo`: botón de modo claro/oscuro que recuerda la elección |
| `pie` | simple, columnas; `flotante`: botón fijo de WhatsApp (`contacto.whatsapp`) o llamar |
| `testimonios`, `cifras`, `texto`, `tabla` | |
| `formulario` | POST con CSRF, validación en servidor (texto, correo, teléfono, número, fecha, lista) |
| `productos` | rejilla, compacta, escaparate (precio, oferta, valoración, etiqueta) |
| `categorias` | imagen, chips |
| `presupuesto` | opciones con precio (casillas o cantidades), total en vivo con `presupuesto.js` y **recalculado en el servidor** con IVA |
| `pasos`, `contacto` (teléfono, correo, dirección, horario, mapa y «Cómo llegar»: OpenStreetMap si hay coordenadas, si no Google Maps; por RGPD el mapa no se carga hasta pulsar «Ver mapa» con `mapa.js`, y sin JS queda el enlace), `logos` | |

Todas las secciones con título admiten `antetitulo`, un rótulo corto encima del título.

Cada componente es un archivo PHP en `src/componentes/` que recibe un array `$d` (lo que pone su sección en el JSON), así que **también se pueden usar en cualquier página PHP**:

```php
require __DIR__ . '/../src/ayudas.php';
componente('noticias', ['variante' => 'lista', 'titulo' => 'Breves', 'elementos' => [...]]);
```

Las imágenes que falten se sustituyen por imágenes de ejemplo con la gama de la página y un motivo (paisaje, producto, ciudad, comida, interior, personas, casa): `assets/img/ejemplo-<gama>-<motivo>-N.svg`.

## Estilos (12) y propuestas (16)

Un estilo cambia la forma (tipografía, bordes, espaciado, cabecera, tarjetas); la gama cambia el color. Se combinan: `base.css` + `estilos/<estilo>.css` + `gamas/<gama>.css`.

editorial, revista, minimal, brutal, elegante, amable, tech, comercial, y los de tendencia 2026-2027: calido (minimalismo cálido), collage (orgánico con grano y fotos giradas), cristal (paneles translúcidos, mejor en oscuro) y retro (80 y ciencia ficción).

Para que las páginas no sean planas, `apariencia.relieve` (`suave` por defecto, `intenso` o `plano`) alterna el fondo de las secciones seguidas y da profundidad a la portada, y `apariencia.separador` (`curva`, `diagonal`, `onda`, `zigzag` o `ninguno`) da forma al borde de las secciones con fondo. Por defecto, comercial y retro usan diagonal, elegante y calido curva, collage onda y brutal zigzag.

| Tipo | Propuestas (estilo · gama) |
|---|---|
| Noticias | diario (editorial · marino), revista (revista · coral), tech (tech · pizarra), boletín (minimal · oliva) |
| Tienda | juguetes (amable · menta), joyería (elegante · oro), urbana (brutal · lavanda), ferretería (comercial · terracota) |
| Presupuestos | web (tech · marino), reformas (amable · esmeralda), asesoría (minimal · marino), catering (revista · terracota) |
| Negocio | salón (elegante · ciruela), panadería (amable · terracota), consultora (tech · esmeralda), librería (editorial · oliva) |

`python herramientas/crear_galeria.py /tmp/galeria` las genera todas con capturas en una galería estática.

## Gamas (12, con modo claro y oscuro)

marino, esmeralda, terracota, lavanda, coral, oliva, pizarra, oro, ciruela, menta, vibrante (fucsia y cian), citrico (naranja y lima). El modo sigue al sistema o se fija con `<html data-modo="claro|oscuro">`. Se regeneran con `python herramientas/crear_gamas.py`, que comprueba el contraste WCAG AA de cada par.

## Qué genera

```
ver-web.cmd, ver-web.command   lanzadores de php -S localhost:8000 -t public (Windows; macOS y Linux)
config/sitio.json          LO ÚNICO QUE SE EDITA: datos, contacto, menú, noticias, galería, apariencia y páginas
config/sitio.schema.json   esquema para el editor;  config/LEEME.md  el estándar
public/index.php           tres líneas: pinta paginas.index del JSON (una por página)
public/assets/css/         base.css, los 12 estilos y las 12 gamas (cambiar de gama es cambiar el JSON)
public/assets/js/          galeria.js, presupuesto.js, carrusel.js, mapa.js y modo.js
public/assets/img/         tus imágenes y las de ejemplo
src/web.php                lee el JSON y pinta las secciones
src/reglas.json            reglas compartidas con el generador (no se edita)
src/ayudas.php             escape, sesión segura, CSRF, cabeceras, validación
src/componentes/*.php      los 23 componentes
datos/                     envíos de formularios
```

**Caché:** `config()` compila `sitio.json` a `datos/cache/config-*.php` (var_export, escritura atómica) y lo vuelve a hacer cuando cambian la fecha o el tamaño del JSON; OPcache lo guarda en memoria. No hay que hacer nada al editar el JSON. Si `datos/` no se puede escribir, se lee el JSON en cada visita. La caché no se sube al hosting ni va a git.

`config/`, `src/` y `datos/` llevan un `.htaccess` que impide servirlos; el `DocumentRoot` es `public/`. Otra ubicación del JSON: variable `GENERADORWEB_CONFIG`.

## Reglas compartidas (fuente única)

Los valores por defecto de cada sección (qué sale del bloque `sitio`, `contacto`, `menu`…), el separador de cada estilo y las secciones que alternan fondo están **solo** en [`generador_php/reglas.py`](generador_php/reglas.py), de forma declarativa. De ahí sale `plantillas/reglas.json`, que se copia a cada web como `src/reglas.json` (lo lee `web.php`) y va incrustado en el editor del encargo. Python, PHP y JavaScript tienen cada uno un intérprete pequeño de esas reglas, y `pruebas/test_reglas.py` comprueba que los tres dan el mismo resultado con los mismos datos. Lo que «falta» en el encargo se comprueba en Python (`revisar_encargo`) y en el editor; `test_falta_lo_mismo_que_en_python` exige que cuenten lo mismo con los 5 ejemplos y con encargos incompletos. Para cambiar una regla: se edita `reglas.py` y se ejecuta `python -m generador_php.reglas`.

## PHP en local

Las webs necesitan PHP 8.1 o superior con `mbstring`. Instalación paso a paso en el [README](README.md#5-ver-tu-web-en-el-ordenador): `winget install PHP.PHP.8.4` o XAMPP en Windows, `brew install php` en macOS y `apt install php-cli php-mbstring` en Debian y Ubuntu. `ver-web.cmd` busca `php` en el PATH y después en `C:\xampp\php\php.exe`. Si a ese PHP le falta `mbstring` (el ZIP oficial y winget no traen `php.ini`), lo arranca con `-d extension_dir=<carpeta de php>\ext -d extension=mbstring`, así que no hace falta tocar `php.ini`. A mano: `php -S localhost:8000 -t public`.

## Ver la muestra sin servidor

`python herramientas/crear_muestra_html.py muestra.html` crea una página autocontenida con todos los componentes y un selector de gama y modo.

## Pruebas

```
python -m unittest discover pruebas             # PHP válido, valores hostiles, esquemas, propuestas, instalador
python pruebas/prueba_mcp.py                    # servidor MCP de punta a punta por stdio
python pruebas/prueba_mcp.py --config ~/.claude.json   # el GeneradorWeb ya instalado
python pruebas/humo.py [--imagen]                # prueba de humo en el ordenador real (ver HUMO.md)
```

[`HUMO.md`](HUMO.md) es la lista de comprobación de la 0.9: `humo.py` revisa la instalación, arranca el servidor MCP como cada cliente, PHP y mbstring, la web de ejemplo, el formulario y `datos/` (no se sirve, se puede escribir, aguanta 20 000 envíos) y, con `--imagen`, crea una imagen real tras pedir confirmación. El resto (clientes reales, Windows y macOS) se marca a mano.

## Si prefieres librerías conocidas

Los componentes no dependen de ninguna librería. Si se quiere un visor o carrusel más completo, las alternativas habituales son PhotoSwipe o GLightbox (visor) y Swiper (carrusel); según tus reglas, se descargan y se sirven en local con su versión anotada.

## Suposiciones (por confirmar)

1. Servidor en **Python**; los componentes los elige el agente, con `proponer_pagina` como punto de partida. El JSON se lee en cada petición (sin caché), suficiente para webs pequeñas.
2. Los formularios guardan a través de una interfaz pequeña (`AlmacenEnvios` en `ayudas.php`): **JSONL** por defecto (un archivo por formulario, con `LOCK_EX`) o **SQLite** con `"formularios": {"almacen": "sqlite"}` en `sitio.json` (`datos/envios.sqlite`; si el hosting no tiene `pdo_sqlite`, vuelve a JSONL y lo anota en el registro de PHP). Tabla y noticias, con **datos fijos** en la página.
3. PHP **sin framework ni Composer**, un archivo por página.
4. Probado con un cliente MCP por stdio (SDK 2.3), con el instalador en una carpeta personal de prueba y en Chrome (escritorio, móvil, claro y oscuro). **No probado** en sesión real de Claude Code, Copilot ni Codex, ni en Windows o macOS. Requiere el SDK `mcp` 2.3 o superior (el 1.x no está soportado).
5. Los totales de presupuesto son orientativos; el IVA se configura por formulario.
