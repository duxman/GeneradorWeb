# Estándar de configuración de la web (GeneradorWeb)

Toda la web se cambia editando **un solo archivo: `config/sitio.json`**. Está fuera de `public/`, así que Apache nunca lo sirve. Las páginas de `public/` solo tienen tres líneas que lo leen; no hace falta tocarlas.

Si el editor es VS Code, el JSON enlaza `sitio.schema.json` y avisa de errores y completa claves mientras escribes. Para comprobarlo a mano: `python -m generador_php validar config/sitio.json`. Si el JSON tiene un error, la web muestra «La web no está bien configurada» y el detalle queda en el registro de errores de PHP.

## Qué hay que aportar

| Dato | Dónde va | Obligatorio |
|---|---|---|
| Nombre del negocio o de la web | `sitio.nombre` | sí |
| Título (pestaña y titular de la portada) | `sitio.titulo` | no, usa el nombre |
| Descripción del proyecto | `sitio.descripcion` | recomendado: sale en la portada y en buscadores |
| Logo | `sitio.logo` → `assets/img/logo.svg` | no |
| Teléfono, correo, dirección | `contacto.telefono`, `contacto.correo`, `contacto.direccion` | recomendado: salen en el pie y en la sección de contacto |
| Horario | `contacto.horario`: `[{"dias": "Lunes a viernes", "horas": "9:00 a 14:00"}]` | no |
| Redes sociales | `redes`: `[{"texto": "Instagram", "url": "https://..."}]` | no |
| Menú | `menu`: `[{"texto": "Inicio", "url": "./"}]` | no |
| Banner principal | la sección `portada` de la página (titular, texto, imagen, botones) | recomendado |
| Noticias | `noticias`: lista de `{titulo, resumen, fecha (AAAA-MM-DD), categoria, imagen, alt, url}` | si la página tiene noticias |
| Imágenes de la galería | `galeria`: lista de `{src, alt, pie}` | si la página tiene galería |
| Estilo, gama de color y modo | `apariencia`: `{"estilo": "elegante", "gama": "oro", "modo": "auto"}` | no |

## Imágenes

Se suben a `public/assets/img/` y en el JSON se ponen con ruta relativa:

```
public/assets/img/logo.svg
public/assets/img/portada/principal.jpg
public/assets/img/galeria/01.jpg, 02.jpg...
public/assets/img/noticias/2026-12-20-apertura.jpg
```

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

## Reglas

1. **Lo general arriba, una sola vez.** Las secciones `cabecera`, `portada`, `noticias`, `galeria`, `contacto` y `pie` toman de `sitio`, `contacto`, `redes`, `menu`, `noticias` y `galeria` lo que no lleven. Si una sección trae su propio dato, manda el suyo.
2. **Para añadir una noticia o una foto**, se añade a la lista general. `max` en la sección limita cuántas se ven (las primeras de la lista).
3. **Para añadir una página**, se añade una clave en `paginas` (por ejemplo `contacto`) y se crea `public/contacto.php` copiando `public/index.php` y cambiando `'index'` por `'contacto'`. O se le pide a `/GeneradorWeb`.
4. **Las secciones** son los componentes del catálogo (`listar_componentes` o `sitio.schema.json`): cabecera, portada, banner, noticias, articulo, tarjetas, galeria, testimonios, cifras, faq, llamada, texto, formulario, tabla, productos, categorias, presupuesto, pasos, contacto, logos y pie. Se pintan en el orden de la lista.
5. **Formularios y presupuestos** también se definen aquí (campos, opciones y precios). Los envíos se guardan en `datos/`, fuera de `public/`, y el total de un presupuesto lo recalcula siempre el servidor con los precios del JSON.
6. Todo texto del JSON se escapa al pintarlo, y las direcciones que no sean `http(s)`, rutas del sitio o anclas se cambian por `#`.
7. Otra ubicación del JSON: variable de entorno `GENERADORWEB_CONFIG` con la ruta completa.
