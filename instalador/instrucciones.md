Crea o amplía una web PHP (LAMP) con las herramientas del servidor MCP `GeneradorWeb`.

Petición del usuario: $ARGUMENTS

**Al empezar un proyecto, primero se enseña y se pregunta. No generes nada hasta que el usuario elija.**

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
7. SEO y posicionamiento: pasa `contexto.palabra_clave` y da a cada página un título de hasta 60 caracteres y una descripción de 70 a 160.
8. Llama a `generar_pagina` con `destino` = la raíz del proyecto (ruta absoluta), el `estilo` y la `gama` elegidos. No uses `sobrescribir` sin preguntar. Para otra página del mismo sitio, usa otro `nombre`: se añade al mismo JSON. Corrige lo que salga en `seo`.
9. Di qué se escribió, el estilo y la gama, cómo probarla (`php -S localhost:8000 -t public`) y recuerda tres cosas:
   - para cambiar la web solo se edita `config/sitio.json` (estándar en `config/LEEME.md`);
   - las imágenes van en las carpetas de `public/assets/img/`;
   - los componentes propios están en `src/componentes_propios/`.
10. Cuando el usuario dé la web por terminada, pídele los datos del hosting (servidor, usuario, protocolo y carpeta pública) y llama a `preparar_despliegue`. No despliegues tú: dile que pruebe `desplegar.cmd --simular` y luego `desplegar.cmd` (o `./desplegar.sh`).
