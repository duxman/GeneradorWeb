Crea y da de alta contenido de la web (artículos, noticias e imágenes de la galería) con las herramientas del servidor MCP `GeneradorWeb`.

Petición del usuario: $ARGUMENTS

`destino` es siempre la raíz del proyecto actual (ruta absoluta), donde está `config/sitio.json`. Si no existe, la web aún no está creada: dile que use antes /GeneradorWeb.

Pregunta qué quiere añadir si no lo dice: artículo, noticia o imagen de galería.

**Artículo**
1. Pide el texto del artículo, o el nombre del fichero si ya lo ha dejado en `contenido/articulos/`. El texto puede ser HTML con enlaces resaltados (`<a class="destacado">`) y botones (`<a class="boton">`); `formato_articulo` tiene el formato y las etiquetas permitidas.
2. Pide o propón: título, resumen de 70 a 160 caracteres, fecha, autor, categoría, palabra clave y si debe salir en noticias.
3. Si lleva imagen, dile dónde dejarla: `public/assets/img/noticias/` (nombre en minúsculas y sin espacios, por ejemplo `abrimos-los-domingos.jpg`), y su texto alternativo.
4. Si te da el texto, conviértelo al formato (párrafos en `<p>`, subtítulos en `<h2>`, sin `<h1>`, sin estilos ni scripts) y llama a `crear_articulo`. Si ya hay fichero, llama a `revisar_articulo` y después a `registrar_articulo`.
5. Si la revisión da errores, explícale cada uno con su línea y cómo arreglarlo. No lo publiques hasta que cumpla. Los avisos (SEO, longitud, imágenes) díselos, pero no bloquean.

**Noticia breve**: pide título, resumen, fecha, categoría, enlace opcional e imagen (en `public/assets/img/noticias/`) con su alt, y llama a `anadir_noticia`.

**Imagen de galería**: dile que la deje en `public/assets/img/galeria/` (jpg o webp, de 1200 a 2000 px de ancho, menos de 500 KB, nombre descriptivo en minúsculas). Pídele qué se ve (alt) y un pie opcional, y llama a `anadir_imagen_galeria` con `src` = `assets/img/galeria/<archivo>`.

Al terminar, llama a `revisar_contenido` y resume: qué se añadió, en qué dirección se ve (por ejemplo `articulo.php?a=<slug>`), los avisos pendientes y que, para publicarlo, basta con volver a desplegar (`desplegar.cmd`).
