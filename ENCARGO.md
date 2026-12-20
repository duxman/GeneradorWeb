# Encargo de web · GeneradorWeb

> **Obsoleto desde la 0.9.** El encargo es ahora `encargo.json`, que se rellena con `editor-encargo.html` o hablando
> con el asistente. Esta plantilla se sigue leyendo, pero ya no se mantiene: pide «convierte ENCARGO.md a encargo.json».

<!--
Cómo rellenarlo:
1. Escribe después de los dos puntos. Lo marcado con * es obligatorio. Lo que va entre estas marcas es ayuda.
2. En cada página, marca con [x] los componentes que quieras, en el orden en que se verán
   (puedes mover las líneas). Rellena después sus datos en «Datos de los componentes».
3. Listas: un elemento por línea empezando por «  - ». Varios datos de un elemento se separan con |.
   Dentro de un elemento, una lista va separada por ; y un enlace es «Texto -> dirección».
4. Imágenes: pon la ruta donde estará (assets/img/galeria/foto.jpg) y entrega el archivo con ese nombre.
   Si no hay imagen todavía, déjalo vacío y se pondrá una de ejemplo.
5. Para otra página, copia todo el bloque «## Página: index» y cambia el nombre (contacto, servicios...).
Cuando esté listo, pide /GeneradorWeb usar ENCARGO.md: lo revisará y te dirá qué falta.
-->

## 1. Negocio
- nombre*: <!-- nombre del negocio o de la web; sale en la cabecera y el pie -->
- titulo: <!-- título de la pestaña y titular de la portada si no lleva otro -->
- descripcion*: <!-- de qué va el proyecto; sale en la portada y en buscadores -->
- idioma: <!-- código de idioma, por defecto es -->
- logo: <!-- ruta relativa (assets/img/x.jpg) o https://; si falta, se pone una imagen de ejemplo -->
- url: <!-- dirección pública de la web, https://midominio.es (para canónicas, sitemap y redes) -->
- imagen_social: <!-- imagen al compartir en redes, 1200x630 (assets/img/social.jpg) -->
- favicon: <!-- icono de la pestaña (assets/img/logo/favicon.png) -->
- rango_precios: <!-- para la ficha del negocio en buscadores: €, €€, €€€ -->
- alcance: nivel:  | zona:  | zonas:  | paises:  | codigo_region:  | latitud:  | longitud:
- tipo:  <!-- Organization | LocalBusiness | Store | OnlineStore | Restaurant | Bakery | CafeOrCoffeeShop | BeautySalon | HairSalon | BookStore | JewelryStore | ToyStore | HardwareStore | ClothingStore | ProfessionalService | AccountingService | LegalService | HomeAndConstructionBusiness | FoodEstablishment | NewsMediaOrganization | EducationalOrganization | MedicalBusiness | LodgingBusiness | SportsActivityLocation | AutomotiveBusiness | TravelAgency -->

## 2. Contacto, redes y menú
- telefono: 
- whatsapp: <!-- número de WhatsApp con prefijo, p. ej. +34 600 000 000 -->
- correo: 
- direccion: <!-- calle y número -->
- localidad: 
- codigo_postal: 
- provincia: 
- pais: <!-- código de país, por defecto ES -->
- horario:
  - dias*:  | horas*:  | schema:
- imagen: <!-- foto del local o plano (opcional) -->
- redes:
  - texto: Instagram | url: https://
- menu:
  - texto: Inicio | url: ./

## 3. Apariencia
- estilo*:  <!-- base | editorial | revista | minimal | brutal | elegante | amable | tech | comercial | calido | collage | cristal | retro -->
- gama*:  <!-- marino | esmeralda | terracota | lavanda | coral | oliva | pizarra | oro | ciruela | menta | vibrante | citrico -->
- modo: auto  <!-- auto | claro | oscuro -->
- relieve: suave  <!-- suave | intenso | plano -->
- movimiento: suave  <!-- suave | ninguno -->
- separador:  <!-- curva | diagonal | onda | zigzag | ninguno; vacío = el del estilo -->

## 4. Listas generales (las usan las secciones de noticias y galería)
- noticias:
  - titulo*:  | resumen:  | fecha:  | categoria:  | imagen:  | alt:  | url:
- galeria:
  - src:  | grande:  | alt*:  | pie:

## Página: index
- titulo:  <!-- hasta 60 caracteres -->
- descripcion:  <!-- 70 a 160 caracteres -->
- palabra_clave:  <!-- lo que buscaría un cliente para llegar aquí -->

### Componentes
<!-- Marca con [x] y ordena. Para repetir uno, duplica su línea y su bloque de datos con (2), (3)... -->
- [ ] cabecera  <!-- Barra superior fija con el nombre del sitio, menú (plegable en móvil) y un botón opcional. (variantes: simple, centrada) -->
- [ ] portada  <!-- Portada (hero) grande al principio: titular, texto y botones. (variantes: centrada, izquierda, dividida, imagen, partida) -->
- [ ] banner  <!-- Banner publicitario o de aviso. (variantes: promocional, franja) -->
- [ ] noticias  <!-- Listado de noticias con imagen, categoría, fecha y resumen. (variantes: rejilla, lista, destacada, lateral, fondo, deslizante) -->
- [ ] articulo  <!-- Artículo completo para leer: categoría, titular, entradilla, autor, fecha, imagen con pie, párrafos y cita destacada. -->
- [ ] tarjetas  <!-- Rejilla de tarjetas para servicios, productos, artículos relacionados o planes de precios. (variantes: imagen, icono, precio, servicio, sobre-foto, mosaico) -->
- [ ] ventajas  <!-- Franja de ventajas con icono (24 horas, cobertura, garantía...); queda bien justo bajo la portada. -->
- [ ] galeria  <!-- Galería de imágenes con visor a pantalla completa (flechas, Esc). (variantes: rejilla, mosaico, carrusel) -->
- [ ] testimonios  <!-- Opiniones de clientes o usuarios con nombre, cargo y foto opcional. -->
- [ ] cifras  <!-- Cifras destacadas (años, clientes, premios...). -->
- [ ] faq  <!-- Preguntas frecuentes plegables. (variantes: lista, dos-columnas) -->
- [ ] llamada  <!-- Llamada a la acción: titular, texto y uno o dos botones (tel:, mailto: y WhatsApp llevan icono). (variantes: suave, oscura) -->
- [ ] zonas  <!-- Zonas a las que das servicio (salen de sitio.alcance si no pones otras): ayuda al SEO local. (variantes: lista, etiquetas) -->
- [ ] texto  <!-- Sección de texto plano con título opcional. -->
- [ ] formulario  <!-- Formulario por POST con CSRF y validación en el servidor; guarda los envíos válidos en datos/. -->
- [ ] tabla  <!-- Tabla de datos con cabecera de columnas. -->
- [ ] productos  <!-- Productos de tienda online: foto, nombre, precio (y precio anterior), etiqueta, valoración y botón de añadir. (variantes: rejilla, compacta, escaparate) -->
- [ ] categorias  <!-- Categorías o secciones del sitio, como mosaico de fotos o como fila de botones. (variantes: imagen, chips) -->
- [ ] presupuesto  <!-- Configurador de presupuesto: el cliente marca servicios o indica cantidades, ve el total con IVA al momento y lo envía con sus datos. El servidor recalcula el total con sus propios precios. -->
- [ ] pasos  <!-- Cómo funciona: pasos numerados con icono opcional. -->
- [ ] contacto  <!-- Datos del negocio: dirección, teléfono, correo, horario, mapa con «Cómo llegar» e imagen del local. -->
- [ ] logos  <!-- Franja de clientes, marcas o medios (con logotipo o solo el nombre). -->
- [ ] pie  <!-- Pie de página. (variantes: simple, columnas) -->

### Datos de los componentes
<!-- Solo cuentan los de los componentes marcados. Lo que esté vacío en cabecera, portada, noticias, galería,
     contacto y pie se toma de los apartados 1 a 4. -->

#### cabecera
- variante: <!-- simple | centrada; por defecto simple -->
- sitio: <!-- si falta, sitio.nombre -->
- logo: <!-- ruta relativa (assets/img/x.jpg) o https://; si falta, se pone una imagen de ejemplo -->
- enlaces:
  - texto*:  | url*:
- boton: texto*:  | url*:
- selector_modo: <!-- si o no; botón de modo claro/oscuro (si falta, apariencia.selector_modo) -->

#### portada
- variante: <!-- centrada | izquierda | dividida | imagen | partida; por defecto centrada -->
- antetitulo: 
- insignia: <!-- aviso corto con un punto que late, p. ej. «Servicio 24 h · 365 días» -->
- titulo*: 
- destacado: <!-- palabra o frase del título que sale resaltada -->
- texto: 
- imagen: <!-- ruta relativa (assets/img/x.jpg) o https://; si falta, se pone una imagen de ejemplo -->
- alt: 
- botones:
  - texto*:  | url*:
- nota: <!-- línea pequeña bajo los botones, p. ej. «En 20 minutos en tu casa» -->

#### banner
- variante: <!-- promocional | franja; por defecto promocional -->
- titulo*: 
- texto: 
- imagen: <!-- ruta relativa (assets/img/x.jpg) o https://; si falta, se pone una imagen de ejemplo -->
- alt: 
- boton: texto*:  | url*:

#### noticias
- variante: <!-- rejilla | lista | destacada | lateral | fondo | deslizante; por defecto rejilla -->
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- elementos*:
  - titulo*:  | resumen:  | fecha:  | categoria:  | imagen:  | alt:  | url:
- max: <!-- número; cuántas de la lista general 'noticias' mostrar -->

#### articulo
- categoria: 
- titulo*: 
- entradilla: 
- autor: 
- fecha: <!-- AAAA-MM-DD -->
- imagen: <!-- ruta relativa (assets/img/x.jpg) o https://; si falta, se pone una imagen de ejemplo -->
- alt: 
- pie_imagen: 
- parrafos*:
  - 
- cita: texto*:  | autor:
- cita_tras: <!-- número; párrafo tras el que va la cita (por defecto 1) -->

#### tarjetas
- variante: <!-- imagen | icono | precio | servicio | sobre-foto | mosaico; por defecto imagen -->
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- enlace_texto: <!-- texto del enlace de cada tarjeta en la variante servicio (por defecto «Ver más») -->
- elementos*:
  - titulo*:  | texto:  | imagen:  | alt:  | icono:  | etiqueta:  | url:  | precio:  | periodo:  | ventajas:  | boton:  | destacada:

#### ventajas
- elementos*:
  - icono:  | titulo*:  | texto:  | url:

#### galeria
- variante: <!-- rejilla | mosaico | carrusel; por defecto rejilla -->
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- imagenes*:
  - src:  | grande:  | alt*:  | pie:
- max: <!-- número; cuántas de la lista general 'galeria' mostrar -->

#### testimonios
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- elementos*:
  - texto*:  | nombre*:  | cargo:  | foto:

#### cifras
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- elementos*:
  - valor*:  | texto*:

#### faq
- variante: <!-- lista | dos-columnas; por defecto lista -->
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- elementos*:
  - pregunta*:  | respuesta*:

#### llamada
- variante: <!-- suave | oscura; por defecto suave -->
- titulo*: 
- texto: 
- boton: texto*:  | url*:
- boton2: texto*:  | url*:

#### zonas
- variante: <!-- lista | etiquetas; por defecto lista -->
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- texto: 
- imagen: <!-- ruta relativa (assets/img/x.jpg) o https://; si falta, se pone una imagen de ejemplo -->
- alt: 
- elementos*:
  - nombre*:  | url:
- boton: texto*:  | url*:

#### texto
- titulo: 
- fondo_alt: <!-- si o no -->
- parrafos*:
  - 

#### formulario
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- boton: 
- mensaje_ok: 
- campos*:
  - nombre*:  | etiqueta*:  | tipo:  | obligatorio:  | max:  | opciones:

#### tabla
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- columnas*:
  - 
- filas:
  - celda ; celda ; celda
- texto_vacia: 

#### productos
- variante: <!-- rejilla | compacta | escaparate; por defecto rejilla -->
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- moneda: <!-- por defecto € -->
- elementos*:
  - nombre*:  | descripcion:  | precio*:  | precio_anterior:  | etiqueta:  | valoracion:  | opiniones:  | imagen:  | alt:  | url:  | boton:

#### categorias
- variante: <!-- imagen | chips; por defecto imagen -->
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- elementos*:
  - nombre*:  | detalle:  | url:  | imagen:  | alt:

#### presupuesto
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- moneda: 
- iva: <!-- número; porcentaje, por defecto 21 -->
- nota: <!-- aclaración bajo el total -->
- boton: 
- mensaje_ok: 
- opciones*:
  - campo*:  | nombre*:  | descripcion:  | precio*:  | unidad:  | tipo:  | max:
- campos:
  - nombre*:  | etiqueta*:  | tipo:  | obligatorio:  | max:

#### pasos
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- elementos*:
  - titulo*:  | texto:  | icono:

#### contacto
- antetitulo: <!-- rótulo pequeño encima del título, p. ej. «Servicios» -->
- titulo: 
- intro: 
- ver_todo: texto*:  | url*:
- fondo_alt: <!-- si o no -->
- direccion: 
- localidad: 
- telefono: 
- correo: 
- mapa: <!-- si o no; mapa y botón «Cómo llegar» (por defecto, sí si hay dirección); con latitud y longitud usa OpenStreetMap, si no, Google Maps. Por RGPD no se carga hasta que el visitante pulsa «Ver mapa» -->
- latitud: <!-- número -->
- longitud: <!-- número -->
- horario:
  - dias*:  | horas*:  | schema:
- imagen: <!-- ruta relativa (assets/img/x.jpg) o https://; si falta, se pone una imagen de ejemplo -->
- alt: 
- boton: texto*:  | url*:

#### logos
- titulo: 
- elementos*:
  - nombre*:  | imagen:

#### pie
- variante: <!-- simple | columnas; por defecto simple -->
- sitio: <!-- si falta, sitio.nombre -->
- texto: 
- columnas:
  - titulo*:  | enlaces:
- contacto: telefono:  | whatsapp:  | correo:  | direccion:
- redes:
  - texto*:  | url*:
- flotante: <!-- si o no; botón fijo abajo a la derecha para escribir por WhatsApp (contacto.whatsapp) o llamar (contacto.telefono) -->
