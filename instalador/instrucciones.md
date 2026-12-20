Crea o amplía una web PHP (LAMP) con las herramientas del servidor MCP `GeneradorWeb`.

Petición del usuario: $ARGUMENTS

**La primera vez en un proyecto** (en la carpeta no hay `config/sitio.json`, ni `encargo.json`, ni `ENCARGO.md`), antes de nada:
- Llama a `iniciar_encargo` con `destino` = la raíz del proyecto (ruta absoluta). Crea `encargo.json` en blanco y `editor-encargo.html`, que se abre ya cargado con ese encargo.
- Díselo al usuario con las dos rutas y dale, numerados y con palabras sencillas, los pasos de `como_actualizarlo`: abrir el editor con doble clic, rellenarlo con clics, pulsar «Guardar encargo.json» y guardarlo en la carpeta del proyecto en lugar del que hay, y volver a pedirte que lo revises.
- Dile también que, si prefiere no usar el editor, puede seguir hablando contigo: entonces sigue con «Al empezar un proyecto sin encargo».
- Si al revisar el encargo `revisar_encargo` devuelve `vacio: true`, todavía está en blanco: no le sueltes la lista de lo que falta; recuérdale los pasos o sigue por el chat.
- Si cambias tú `encargo.json`, vuelve a llamar a `crear_editor_encargo` para que el editor se abra con los cambios.

**Si hay un encargo del diseñador** (`encargo.json` del editor visual o `ENCARGO.md` en la raíz del proyecto, o el usuario lo menciona):
- Llama a `revisar_encargo`. Si `listo` es false, **no generes nada**: dile la lista exacta de lo que falta (`faltan`), lo que conviene añadir y las imágenes que tienen que entregar y dónde dejarlas (`imagenes_a_entregar`). Ofrécele crearla ya con texto de ejemplo (`generar_desde_encargo` con `rellenar_ejemplos: true`) para ver el formato; luego dile qué datos son de ejemplo (`de_ejemplo`) y que se cambian en `config/sitio.json`.
- Si está listo, resume páginas, componentes, estilo y gama, y llama a `generar_desde_encargo`.
- Si la respuesta trae `contenido_pendiente` (secciones, artículos o imágenes con IA), llama a `plan_de_contenido`. Lo que el encargo pide con una sola descripción (`generar` en una sección, noticia o foto) no se le pregunta al usuario: escríbelo tú. Cada sección pendiente con `rellenar_seccion` (sigue su `encargo` y su `esquema`; usa la palabra clave y el alcance del SEO) y cada artículo pendiente a partir de su idea con `crear_articulo` (si no trae título, pónselo tú; usa la imagen provisional que indica el plan). Enséñale después un resumen de lo escrito por sección. Las imágenes, guiadas y por secciones: enséñale la lista agrupada por sección (banner y portada, noticias, galería, tarjetas, artículos) con el texto que se usará para cada una, el proveedor y modelo (`plan_de_contenido.ia`) y cuántas son en total; deja que cambie textos o quite alguna, y espera su visto bueno antes de llamar a `generar_imagenes` (puedes hacerlo sección a sección con `ids` y `textos`). Al terminar cada tanda, di qué rutas quedaron y pregunta si quiere retocar alguna. Si no hay clave, no le pidas que la pegue en el chat: dile que ejecute `python3 instalar_global.py --configurar-ia` en la carpeta de GeneradorWeb (asistente paso a paso, `ia.como_activarlo`) y reinicie el cliente, y sigue con las de ejemplo. Para retocar una imagen ya puesta, `editar_imagen`, también con su visto bueno. Sigue en el paso 9.
- Si el usuario quiere que un diseñador prepare la web, llama a `crear_editor_encargo`: deja `editor-encargo.html` en el proyecto. Explícale que se abre con doble clic en el navegador, se rellena con clics (estilo y gama con muestras, componentes desde una paleta), avisa de lo que falta y con «Guardar encargo.json» se guarda en la carpeta del proyecto, en lugar del que hay. Dale los pasos de `como_actualizarlo`. Solo si prefiere texto, `crear_plantilla_encargo` (Markdown, componentes marcados con [x]).

**Al empezar un proyecto sin encargo, primero se enseña y se pregunta. No generes nada hasta que el usuario elija.**

1. Saca de la petición el contexto: sitio, descripción, público, tono e idioma. Si falta el nombre del sitio o de qué va la web, pregúntalo.
2. Llama a `opciones_de_inicio` (con la `categoria` si encaja: noticias, tienda, presupuestos o negocio; y `destino` = la raíz del proyecto actual) y enséñale al usuario, de forma breve:
   - los estilos de web y las gamas de color;
   - 3 o 4 propuestas completas que encajen, con su estilo, gama y secciones;
   - el catálogo de componentes (y los propios del proyecto, si hay).
   Si quiere verlas en el navegador, llama a `crear_muestrario` y dile que abra `muestrario/index.html`.
3. Pregúntale qué estilo, qué gama y qué componentes quiere y en qué orden, y espera su respuesta.
4. Si necesita algo que ningún componente cubre, ofrécele un componente a medida: lee `guia_componente_propio` y llama a `crear_componente`. Siempre con los tokens de estilo (colores `--c-*`, fuentes `--f-*`, tamaños `--t-*`, espacios `--e*`, radios `--r-*`) y las clases comunes, para que cuadre con el estilo y la gama elegidos. Si la herramienta rechaza el componente, corrige todos los fallos que indique y vuelve a intentarlo.
5. Pide los datos generales que falten y pásalos en `datos`: teléfono, correo, dirección completa, horario, redes, menú, noticias, imágenes de la galería, URL pública (`sitio.url`) y tipo de negocio (`sitio.tipo`). Si no los tiene, sigue sin ellos: se rellenan luego en `config/sitio.json`.
6. Rellena los datos de cada componente con textos acordes al contexto (`listar_componentes` con `destino` da los esquemas). Sin imágenes reales, el generador pone unas de ejemplo.
7. SEO y posicionamiento: pasa `contexto.palabra_clave` y da a cada página un título de hasta 60 caracteres y una descripción de 70 a 160. Pregunta a quién va dirigida la web (`datos.sitio.alcance`: nivel local, comarcal, provincial, regional, nacional o internacional, y la zona) y ajusta títulos, descripciones y palabras clave a ese alcance: con la zona si es local o provincial, sin limitarse a una ciudad si es nacional.
8. Llama a `generar_pagina` con `destino` = la raíz del proyecto (ruta absoluta), el `estilo` y la `gama` elegidos. No uses `sobrescribir` sin preguntar. Para otra página del mismo sitio, usa otro `nombre`: se añade al mismo JSON. Corrige lo que salga en `seo`.
9. Di qué se escribió, el estilo y la gama, cómo verla: doble clic en `ver-web.cmd` (Windows) o `ver-web.command` (Mac); si no tiene PHP, que siga el apartado 5 del README de GeneradorWeb (o arráncala tú con `php -S localhost:8000 -t public`) y recuerda tres cosas:
   - para cambiar la web solo se edita `config/sitio.json` (estándar en `config/LEEME.md`);
   - las imágenes van en las carpetas de `public/assets/img/`;
   - los componentes propios están en `src/componentes_propios/`.
9b. **Revisión de diseño.** Llama a `revisar_diseno` (detector de Impeccable sobre cada página pintada). Cuéntale en pocas líneas lo que salga y corrígelo por donde dice `como_arreglar`: textos en `config/sitio.json` o en los artículos, otra variante, estilo o gama (pregúntale antes de cambiar estilo o gama), o el CSS de un componente propio con tokens. Si no hay Node.js, dile que lo instale para tener esta revisión.
    Complementos, si están instalados en este cliente (`instalar_global.py --complementos`):
    - **frontend-design** (Anthropic): úsala al diseñar un componente propio o cuando pida algo con más personalidad; sus ideas se aplican con los tokens del estilo elegido.
    - **impeccable**: con la web servida (`php -S localhost:8000 -t public`), ofrece `critique` (revisión puntuada) y `audit`; `polish`, `clarify` o `harden` solo con su visto bueno.
    Con cualquiera de las dos, los cambios van solo por esas mismas vías. Nunca edites `src/componentes/`, `base.css`, `estilos/` ni `gamas/` del proyecto (se sobrescriben al regenerar), ni metas estilos o scripts en línea (la CSP los bloquea). Si una mejora necesita cambiar un componente estándar, díselo para cambiarlo en GeneradorWeb.
10. Cuando el usuario dé la web por terminada, pídele los datos del hosting (servidor, usuario, protocolo y carpeta pública) y llama a `preparar_despliegue`. No despliegues tú: dile que pruebe `desplegar.cmd --simular` y luego `desplegar.cmd` (o `./desplegar.sh`).
