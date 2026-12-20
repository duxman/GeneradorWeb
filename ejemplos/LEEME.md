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

Hace falta PHP 8.1 o superior:

```
php -S localhost:8000 -t ejemplos/abogados/public
```

Después se abre http://localhost:8000. Los formularios funcionan y guardan los envíos en `datos/`.

## Volver a generarlas

Si se cambia un `encargo.json` o el generador:

```
python herramientas/crear_ejemplos.py            (todas)
python herramientas/crear_ejemplos.py taller     (solo una)
```
