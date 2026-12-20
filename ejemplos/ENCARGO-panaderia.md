# Encargo de web · GeneradorWeb

<!-- Ejemplo rellenado: panadería con portada y página de contacto. -->

## 1. Negocio
- nombre*: Panadería Lola
- titulo: Panadería en Huesca
- descripcion*: Panadería en Huesca con pan de masa madre, bollería artesana y tartas por encargo desde 1982.
- url: https://panaderialola.es
- tipo: Bakery
- logo: assets/img/logo/logo.svg

## 2. Contacto, redes y menú
- telefono: +34 974 000 000
- correo: hola@panaderialola.es
- direccion: C/ Mayor 1
- localidad: Huesca
- codigo_postal: 22001
- horario:
  - dias: Lunes a sábado | horas: 7:30 a 14:00 | schema: Mo-Sa 07:30-14:00
- redes:
  - texto: Instagram | url: https://instagram.com/panaderialola
- menu:
  - texto: Inicio | url: ./
  - texto: Contacto | url: contacto.php

## 3. Apariencia
- estilo*: amable
- gama*: terracota
- modo: auto

## 4. Listas generales (las usan las secciones de noticias y galería)
- noticias:
  - titulo: Abrimos los domingos | resumen: Desde enero, pan recién hecho también el domingo. | fecha: 2026-12-20 | imagen: assets/img/noticias/domingos.jpg | alt: Escaparate en domingo
- galeria:
  - src: assets/img/galeria/hogaza.jpg | alt: Hogaza de masa madre recién horneada
  - src: assets/img/galeria/obrador.jpg | alt: El obrador por la mañana | pie: Amasamos cada noche

## Página: index
- titulo: Panadería en Huesca con masa madre
- descripcion: Panadería en Huesca: pan de masa madre, bollería artesana y tartas por encargo. Ven a vernos a la calle Mayor.
- palabra_clave: panadería en Huesca

### Componentes
- [x] cabecera
- [x] portada
- [x] tarjetas
- [x] noticias
- [x] galeria
- [x] faq
- [x] pie
- [ ] banner

### Datos de los componentes

#### portada
- variante: dividida
- titulo*: Panadería en Huesca con masa madre
- texto: Pan hecho despacio, cada noche, como siempre.
- imagen: assets/img/portada/principal.jpg
- alt: Mostrador con pan recién hecho
- botones:
  - texto: Haz tu pedido | url: contacto.php

#### tarjetas
- variante: icono
- titulo: Lo que hacemos
- elementos:
  - titulo: Pan de masa madre | texto: Fermentación lenta de 24 horas. | icono: hoja
  - titulo: Bollería | texto: Croissants y ensaimadas cada mañana. | icono: estrella
  - titulo: Tartas por encargo | texto: Para cumpleaños y celebraciones. | icono: corazon

#### noticias
- titulo: Novedades
- max: 3

#### galeria
- variante: mosaico
- titulo: El obrador

#### faq
- titulo: Preguntas frecuentes
- elementos:
  - pregunta: ¿Hacéis pan sin gluten? | respuesta: Sí, por encargo con 24 horas de antelación.
  - pregunta: ¿Se puede reservar? | respuesta: Sí, por teléfono o desde la página de contacto.

## Página: contacto
- titulo: Contacto y horario
- descripcion: Teléfono, dirección y horario de Panadería Lola en Huesca. Haz tu pedido o reserva de tartas por encargo.
- palabra_clave: panadería Huesca horario

### Componentes
- [x] cabecera
- [x] contacto
- [x] formulario
- [x] pie

### Datos de los componentes

#### contacto
- titulo: Ven a vernos

#### formulario
- titulo: Haz tu pedido
- campos:
  - nombre: nombre | etiqueta: Tu nombre | obligatorio: si
  - nombre: telefono | etiqueta: Teléfono | tipo: tel | obligatorio: si
  - nombre: pedido | etiqueta: Qué quieres | tipo: textarea
