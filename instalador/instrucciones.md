Genera una página web PHP (LAMP) con las herramientas del servidor MCP `GeneradorWeb`.

Petición del usuario: $ARGUMENTS

1. Saca de la petición el contexto: sitio, descripción, público, tono e idioma. Si falta el nombre del sitio o de qué va la página, pregúntalo antes de seguir.
2. Elige el punto de partida:
   - Si el tipo de web encaja (noticias, tienda, presupuesto, negocio), llama a `listar_propuestas` y ofrece 2 o 3 propuestas con su estilo y gama.
   - Si no, llama a `proponer_pagina` con el contexto.
   - Los componentes, estilo o gama que pida el usuario mandan sobre la propuesta.
3. Pide los datos generales que falten y pásalos en `datos` (teléfono, correo, dirección, horario, redes, menú, noticias e imágenes de la galería). Si no los tiene, sigue sin ellos: se rellenan luego en `config/sitio.json`.
4. Llama a `listar_componentes` (y `listar_estilos` o `listar_gamas` si hace falta) y rellena los datos de cada componente con textos acordes al contexto. Sin imágenes reales, deja que el generador ponga las de ejemplo.
5. Si el usuario quiere ver el resultado antes, usa `vista_previa`.
6. Llama a `generar_pagina` con `destino` = la raíz del proyecto actual (ruta absoluta). No uses `sobrescribir` sin preguntar. Para otra página del mismo sitio, usa otro `nombre`: se añade al mismo JSON.
7. SEO y posicionamiento: pasa `contexto.palabra_clave`, un título y una descripción de 70 a 160 caracteres por página, y pide la URL pública (`datos.sitio.url`) y, si es un negocio local, `datos.sitio.tipo` y la dirección completa. Corrige lo que salga en `seo` de la respuesta.
8. Di qué archivos se escribieron, qué estilo y gama usaste y cómo probarla (`php -S localhost:8000 -t public`) y recuerda que, para cambiar la web, solo hay que editar `config/sitio.json` (estándar en `config/LEEME.md`) y que las imágenes van en las carpetas de `public/assets/img/`.
9. Cuando el usuario dé la web por terminada, pídele los datos del hosting (servidor, usuario, protocolo, carpeta pública) y llama a `preparar_despliegue`. No despliegues tú: dile que pruebe `desplegar.cmd --simular` y luego `desplegar.cmd` (o `./desplegar.sh`).
