# Webs de ejemplo

Cinco negocios inventados, cada uno con su encargo y la web ya generada para probarla:

| Carpeta | Negocio | Estilo y gama | Páginas |
|---|---|---|---|
| `panaderia/` | Panadería Lola (Huesca) | calido + terracota | index, contacto, artículo |
| `abogados/` | Ortega & Vidal Abogados (Zaragoza) | elegante + pizarra | index, areas, contacto, artículo |
| `electricistas/` | Voltia Electricistas (Valencia) | comercial + oro | index, presupuesto (calculadora), contacto, artículo |
| `jugueteria/` | La Peonza (Logroño) | collage + citrico | index, juguetes (tienda), contacto, artículo |
| `taller/` | Taller Mecánico Ruedas (Valladolid) | brutal + marino | index, precios (tabla), cita, artículo |

Cada carpeta tiene:

- `encargo.json`: lo que rellenaría el diseñador. Se puede abrir en `editor-encargo.html` con «Abrir encargo…».
- `articulos-fuente/`: el artículo en el formato estándar.
- La web generada: `config/sitio.json`, `public/`, `src/`, `contenido/` y `datos/`.

Las imágenes son las de ejemplo que se generan solas, con los colores de cada gama.

## Probar una web

Hace falta PHP 8.1 o superior. Cómo instalarlo: apartado 5 del [README](../README.md#5-ver-tu-web-en-el-ordenador).

Entra en la carpeta de la web que quieras ver y haz doble clic en **`ver-web.cmd`** (Windows) o **`ver-web.command`** (Mac). Se abre el navegador con la web en http://localhost:8000. Para pararla, cierra la ventana negra.

También puedes pedírselo al asistente, por ejemplo: «arranca la web de ejemplo de los abogados».

Los formularios funcionan y guardan los envíos en `datos/`.

**Para usar un ejemplo como punto de partida:** abre `editor-encargo.html`, pulsa «Abrir encargo…» y elige el `encargo.json` de esa carpeta. Cambia lo que quieras y descárgalo para tu web.
