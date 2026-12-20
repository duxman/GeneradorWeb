# Estándar de configuración de la web (GeneradorWeb)

Toda la web se cambia editando **un solo archivo: `config/sitio.json`**. Está fuera de `public/`, así que Apache nunca lo sirve. Las páginas de `public/` solo tienen tres líneas que lo leen; no hace falta tocarlas.

Si el editor es VS Code, el JSON enlaza `sitio.schema.json` y avisa de errores y completa claves mientras escribes. Para comprobarlo a mano: `python -m generador_php validar config/sitio.json`. Si el JSON tiene un error, la web muestra «La web no está bien configurada» y el detalle queda en el registro de errores de PHP.

## Qué hay que aportar

| Dato | Dónde va | Obligatorio |
|---|---|---|
| Nombre del negocio o de la web | `sitio.nombre` | sí |
| Título (pestaña y titular de la portada) | `sitio.titulo` | no, usa el nombre |
| Descripción del proyecto | `sitio.descripcion` | recomendado: sale en la portada y en buscadores |
| Logo | `sitio.logo` → `assets/img/logo/logo.svg` | no |
| Dirección pública de la web | `sitio.url`: `https://midominio.es` | **sí para publicar**: canónicas, sitemap y redes |
| Tipo de negocio (buscadores) | `sitio.tipo`: `LocalBusiness`, `Bakery`, `Store`, `Restaurant`... | recomendado si hay local |
| Imagen al compartir en redes | `sitio.imagen_social` (1200×630) | recomendado |
| Teléfono, correo, dirección | `contacto.telefono`, `contacto.correo`, `contacto.direccion`, `localidad`, `codigo_postal`, `provincia` | recomendado: salen en el pie, en contacto y en la ficha para buscadores |
| Horario | `contacto.horario`: `[{"dias": "Lunes a viernes", "horas": "9:00 a 14:00", "schema": "Mo-Fr 09:00-14:00"}]` | no |
| Por cada página: título, descripción y palabra clave | `paginas.<p>.titulo` (≤ 60), `descripcion` (70-160), `palabra_clave` | recomendado: es lo que sale en Google |
| Redes sociales | `redes`: `[{"texto": "Instagram", "url": "https://..."}]` | no |
| Menú | `menu`: `[{"texto": "Inicio", "url": "./"}]` | no |
| Banner principal | la sección `portada` de la página (titular, texto, imagen, botones) | recomendado |
| Noticias | `noticias`: lista de `{titulo, resumen, fecha (AAAA-MM-DD), categoria, imagen, alt, url}` | si la página tiene noticias |
| Imágenes de la galería | `galeria`: lista de `{src, alt, pie}` | si la página tiene galería |
| Estilo, gama de color y modo | `apariencia`: `{"estilo": "elegante", "gama": "oro", "modo": "auto"}` | no |
| Relieve y bordes entre secciones | `apariencia.relieve`: `suave` (por defecto: fondos alternos y portada con luces), `intenso` o `plano`; `apariencia.separador`: `curva`, `diagonal`, `onda`, `zigzag` o `ninguno` (por defecto, el del estilo). Una sección con `fondo_alt` puesto a mano manda sobre la alternancia | no |

## Carpetas donde dejar el contenido

Se crean al iniciar el proyecto. Las imágenes se dejan ahí y en el JSON se ponen con ruta relativa:

```
public/assets/img/logo/        logo.svg, favicon.png
public/assets/img/portada/     banner principal: principal.jpg
public/assets/img/galeria/     fotos de la galería: obrador-01.jpg...
public/assets/img/noticias/    una por noticia: 2026-12-20-apertura.jpg
public/assets/img/productos/   fotos de productos
public/assets/img/equipo/      fotos de personas
public/assets/docs/            PDF y otros documentos para descargar
```

Nombres en minúsculas, sin espacios y descriptivos (`pan-masa-madre.jpg`, no `IMG_0042.jpg`): también cuentan para buscadores. Mejor en `.webp` o `.jpg` comprimido.

También valen direcciones `https://`. Cada imagen lleva su texto alternativo (`alt`), que describe lo que se ve. Tamaños orientativos: portada 1600×900, galería y noticias 1200×800, logo de 40 px de alto. Mientras no haya imágenes reales, el generador pone unas de ejemplo (`assets/img/ejemplo-*.svg`).

## Estructura del JSON

```json
{
  "$schema": "./sitio.schema.json",
  "version": 1,
  "sitio": { "nombre": "Panadería Lola", "titulo": "Panadería Lola", "descripcion": "Pan de masa madre...", "idioma": "es", "logo": "" },
  "contacto": { "telefono": "+34 600 000 000", "correo": "hola@ejemplo.es", "direccion": "C/ Mayor 1, Huesca",
                "horario": [ { "dias": "Lunes a sábado", "horas": "7:30 a 14:00" } ] },
  "redes": [ { "texto": "Instagram", "url": "https://instagram.com/..." } ],
  "menu": [ { "texto": "Inicio", "url": "./" }, { "texto": "Contacto", "url": "contacto.php" } ],
  "apariencia": { "estilo": "amable", "gama": "terracota", "modo": "auto" },
  "noticias": [ { "titulo": "Abrimos los domingos", "fecha": "2026-12-20", "resumen": "...", "imagen": "assets/img/noticias/domingos.jpg" } ],
  "galeria": [ { "src": "assets/img/galeria/01.jpg", "alt": "Hogaza recién salida del horno" } ],
  "paginas": {
    "index": {
      "titulo": "Panadería Lola",
      "secciones": [
        { "tipo": "cabecera" },
        { "tipo": "portada", "variante": "dividida", "imagen": "assets/img/portada/principal.jpg", "alt": "Mostrador" },
        { "tipo": "noticias", "titulo": "Novedades", "max": 3 },
        { "tipo": "galeria", "variante": "mosaico", "titulo": "El obrador" },
        { "tipo": "contacto", "titulo": "Visítanos" },
        { "tipo": "pie" }
      ]
    }
  }
}
```

## SEO y posicionamiento

La web pone sola en cada página: título y descripción, URL canónica, etiquetas para redes (Open Graph), un solo `h1`, datos estructurados schema.org del negocio (con dirección, teléfono, horario y redes), preguntas frecuentes (`faq`) y artículos, `robots.txt` y `sitemap.xml` (salen del JSON; las páginas con `"indexar": false` quedan fuera), caché y compresión en Apache.

Lo que depende de ti, y que revisa `python -m generador_php validar config/sitio.json` (líneas «SEO:»):

1. `sitio.url` con `https://`.
2. Cada página con su `titulo`, `descripcion` y `palabra_clave` propios, sin repetir entre páginas. La palabra clave debe aparecer en el título, la descripción y el titular de la portada.
3. Texto propio y útil (al menos 150 palabras por página) y fotos reales con su `alt`.
4. `sitio.alcance`: a quién va dirigida la web. `nivel` = `local`, `comarcal`, `provincial`, `regional`, `nacional` o `internacional`; `zona` (si falta, `contacto.localidad`), `zonas` (otras localidades), `paises` (internacional), `codigo_region` ISO 3166-2 (`ES-HU`), `latitud` y `longitud`. Sale en schema.org (`areaServed`, `geo`) y, de local a regional, en las metas `geo.region`, `geo.placename`, `geo.position` e `ICBM`. Ejemplo: `"alcance": {"nivel": "provincial", "zona": "Huesca", "zonas": ["Jaca", "Barbastro"], "codigo_region": "ES-HU"}`.
5. Negocio local: `sitio.tipo` concreto y nombre, dirección y teléfono idénticos aquí, en Google Business Profile y en directorios.
6. Tras publicar: alta en Google Search Console y Bing Webmaster Tools y envío de `https://tudominio/sitemap.xml`.

## Publicar en el hosting

Cuando la web esté terminada, `/GeneradorWeb` crea `desplegar.cmd` (Windows), `desplegar.sh` (Linux y macOS) y `despliegue.ini` con los datos del hosting (sin contraseña). Primero `desplegar.cmd --simular` para ver qué se sube y adónde; luego `desplegar.cmd`. Sube `public/` a `public_html` y `config/`, `src/` y `datos/` fuera de ella (o a `public_html/_privado`, protegida, si el hosting no deja otra cosa). Solo sube lo nuevo o lo modificado desde la última subida (un componente, una página, una imagen o el JSON que hayas cambiado): guarda una huella de cada archivo en `.despliegue/estado.json`; `--todo` vuelve a subirlo todo. Nunca borra nada ni pisa los envíos de formularios; si borraste algo en local que ya estaba subido, lo avisa. Necesita PHP 8.1 o superior en el hosting.

## Artículos, noticias e imágenes de la galería

Se añaden con `/GeneradorWebContenido`, que pide el texto o la imagen, dice dónde dejarla, revisa el formato y da de alta todo en este JSON.

**Artículos**: un fichero por artículo en `contenido/articulos/<nombre>.html` (fuera de `public/`), con nombre en minúsculas y guiones. Se ven en `articulo.php?a=<nombre>`, con la cabecera y el pie de la portada. Formato:

```html
<!-- articulo
titulo: Abrimos también los domingos
resumen: Desde enero abrimos los domingos por la mañana con pan recién hecho y bollería.
fecha: 2026-12-20
autor: Lola Pérez
categoria: Novedades
imagen: assets/img/noticias/domingos.jpg
alt: Escaparate de la panadería con pan recién hecho
palabra_clave: panadería abierta domingos Huesca
portada: si
-->
<p>Primer párrafo del artículo...</p>
<h2>Subtítulo</h2>
<p>Texto con <a class="destacado" href="https://...">un enlace resaltado</a> y <strong>negritas</strong>.</p>
<p><a class="boton" href="contacto.php">Haz tu pedido</a></p>
```

- Obligatorio: `titulo`, `resumen` y `fecha` (AAAA-MM-DD). Con `portada: si` sale también en la lista de noticias.
- Etiquetas permitidas: `p`, `h2`, `h3`, `h4`, `ul`, `ol`, `li`, `strong`, `em`, `b`, `i`, `mark`, `small`, `sub`, `sup`, `a`, `blockquote`, `cite`, `q`, `figure`, `figcaption`, `img` (con `alt`), `br`, `hr`, `code`, `pre` y tablas.
- Enlaces: `class="destacado"` (resaltado), `class="boton"` o `class="boton-secundario"`; direcciones `https://`, rutas del sitio, `#ancla`, `mailto:` o `tel:`.
- No se permite: `h1` (el título ya lo es), saltos de nivel (`h2` → `h4`), estilos, scripts, `iframe`, formularios ni atributos `on...`.
- La revisión (`python -m generador_php revisar-contenido .`) indica la línea de cada error. Aunque alguien edite el fichero después, la web vuelve a limpiar el HTML al pintarlo.

**Noticias breves**: en la lista general `noticias`. **Galería**: la imagen se deja en `public/assets/img/galeria/` (jpg o webp, de 1200 a 2000 px de ancho, menos de 500 KB) y se añade a `galeria` con su `alt`.

## Formularios

Los envíos se guardan en `datos/`, fuera de `public/` y sin subirse nunca al hosting desde tu ordenador. Por defecto, un archivo por formulario (`datos/<página>-<formulario>.jsonl`, una línea por envío). Con `"formularios": {"almacen": "sqlite"}` van a `datos/envios.sqlite`, si el hosting tiene SQLite (si no, siguen en JSONL).

## Encargo del diseñador

Lo más sencillo es el editor visual `editor-encargo.html` (lo crea `crear_editor_encargo` o `python -m generador_php editor-encargo <proyecto>`): se abre en el navegador y se rellena con clics; dice en todo momento qué falta y descarga `encargo.json`, que se deja en la raíz del proyecto. No se sube al hosting. Para ver la web antes de tener todos los textos, «Rellenar lo que falta con ejemplos» (o `generar_desde_encargo` con `rellenar_ejemplos`) pone lorem ipsum donde falte; luego se cambia en `config/sitio.json`.

`encargo.json` es el único origen al crear una web: el asistente también escribe en él lo que acordáis por el chat. **Obsoleto:** `ENCARGO.md`, una plantilla en Markdown que rellena el diseñador: datos del negocio, contacto, apariencia, listas generales y, por cada página, los componentes estándar marcados con `[x]` y sus datos. `python -m generador_php encargo > ENCARGO.md` la crea en blanco y `revisar-encargo` dice qué falta (lo que impide crear la web), qué conviene añadir y qué imágenes hay que entregar y dónde. Con todo completo, `/GeneradorWeb` crea la web a partir de él. Ejemplos rellenados: `ejemplos/encargo-panaderia.json` y `ejemplos/ENCARGO-panaderia.md` del repositorio. Si están los dos, manda `encargo.json`. `ENCARGO.md` se sigue leyendo pero ya no se mantiene; `convertir_encargo` lo pasa a `encargo.json`.

### Imágenes y artículos con IA

Junto a cualquier campo de imagen del encargo.json puede ir `"ia": {"<campo>": {"modo": "generar", "texto": "…"}}`; también `"modo": "editar"` (con `"foto"` en data URL y el texto del cambio) o `"modo": "archivo"` (foto subida tal cual). Arriba del todo, `"ia": {"imagenes": "generar", "estilo": "…"}` hace que se creen con IA todas las imágenes sin indicar, y `"articulos": [{"titulo", "idea", "palabra_clave", "categoria", "autor", "portada", "ia"}]` son los artículos que escribirá el asistente. En el encargo, una sección (`{"tipo": "tarjetas", "generar": "Tres servicios: pan, bollería y encargos"}`), una noticia o una foto de la galería pueden llevar solo `"generar"` con una descripción: se crean con textos provisionales y el asistente los escribe después con `rellenar_seccion`. En los artículos basta `idea`; sin `titulo`, lo pone el asistente. Lo pendiente queda en `contenido-pendiente.json` con imágenes provisionales `.svg`; `generar_imagenes` las sustituye. Las fotos originales retocadas se guardan en `originales/`. Ninguno de los dos se sube al hosting.

## Componentes propios

Si ningún componente del catálogo sirve, se crea uno a medida, del proyecto, con `/GeneradorWeb` (herramientas `guia_componente_propio` y `crear_componente`). Son tres archivos:

```
config/componentes/<nombre>.json         descripción y esquema de sus datos
src/componentes_propios/<nombre>.php     su HTML
public/assets/css/propios/<nombre>.css   su estilo
```

Se usa como cualquier otro: `{ "tipo": "<nombre>", ...sus datos }` en las secciones de una página. Para que **siempre cuadre con el estilo y la gama elegidos**, al crearlo se comprueba que:

- el CSS solo usa los tokens del sistema (colores `--c-*`, fuentes `--f-*`, tamaños `--t-*`, espacios `--e*`, radios `--r-*`, sombras `--sombra-*`), sin colores ni fuentes fijas ni `!important`, y todas sus reglas cuelgan de `.ui-<nombre>`;
- el PHP reutiliza las piezas comunes (`ui-seccion`, `ui-contenedor`, la cabeza de sección, `ui-boton`...), escapa todo con `e()` y no lleva estilos ni scripts en línea.

Así, al cambiar `apariencia.estilo` o `apariencia.gama`, el componente cambia con el resto de la web. Su CSS se carga después del estilo y antes de la gama.

## Reglas

1. **Lo general arriba, una sola vez.** Las secciones `cabecera`, `portada`, `noticias`, `galeria`, `contacto` y `pie` toman de `sitio`, `contacto`, `redes`, `menu`, `noticias` y `galeria` lo que no lleven. Si una sección trae su propio dato, manda el suyo.
2. **Para añadir una noticia o una foto**, se añade a la lista general. `max` en la sección limita cuántas se ven (las primeras de la lista).
3. **Para añadir una página**, se añade una clave en `paginas` (por ejemplo `contacto`) y se crea `public/contacto.php` copiando `public/index.php` y cambiando `'index'` por `'contacto'`. O se le pide a `/GeneradorWeb`.
4. **Las secciones** son los componentes del catálogo (`listar_componentes` o `sitio.schema.json`): cabecera, portada, banner, noticias, articulo, tarjetas, galeria, testimonios, cifras, faq, llamada, texto, formulario, tabla, productos, categorias, presupuesto, pasos, contacto, logos y pie. Se pintan en el orden de la lista.
5. **Formularios y presupuestos** también se definen aquí (campos, opciones y precios). Los envíos se guardan en `datos/`, fuera de `public/`, y el total de un presupuesto lo recalcula siempre el servidor con los precios del JSON.
6. Todo texto del JSON se escapa al pintarlo, y las direcciones que no sean `http(s)`, rutas del sitio o anclas se cambian por `#`.
7. Otra ubicación del JSON: variable de entorno `GENERADORWEB_CONFIG` con la ruta completa.
