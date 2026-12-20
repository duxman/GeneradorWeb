"""Propuestas de página completas, cuatro por categoría (noticias, tienda, presupuestos y negocio).

Cada propuesta combina un estilo, una gama y una estructura de componentes distintos, con
textos de ejemplo. Sirven de punto de partida: el agente copia los componentes y cambia
los textos por los del usuario. Los nombres de los sitios, teléfonos (555) y opiniones son inventados.
"""

from __future__ import annotations

import copy
from typing import Any


def E(texto: str, url: str = "#") -> dict[str, str]:
    return {"texto": texto, "url": url}


def menu(*textos: str) -> list[dict[str, str]]:
    return [E(t) for t in textos]


def pie(sitio: str, *columnas: tuple[str, list[str]]) -> dict[str, Any]:
    return {"tipo": "pie", "variante": "columnas" if columnas else "simple",
            "texto": f"© 2026 {sitio} · Sitio de ejemplo: textos, precios y opiniones inventados.",
            "columnas": [{"titulo": t, "enlaces": menu(*ls)} for t, ls in columnas]}


def noticia(titulo: str, resumen: str, fecha: str, categoria: str) -> dict[str, str]:
    return {"titulo": titulo, "resumen": resumen, "fecha": fecha, "categoria": categoria, "url": "#"}


def producto(nombre: str, precio: float, **kw: Any) -> dict[str, Any]:
    return {"nombre": nombre, "precio": precio, "url": "#", **kw}


CONTACTO_FORM = [
    {"nombre": "nombre", "etiqueta": "Nombre", "obligatorio": True, "max": 100},
    {"nombre": "correo", "etiqueta": "Correo", "tipo": "email", "obligatorio": True},
    {"nombre": "telefono", "etiqueta": "Teléfono", "tipo": "tel"},
]

PROPUESTAS: list[dict[str, Any]] = [
    # ======================================================================= NOTICIAS
    {
        "id": "noticias-diario", "categoria": "noticias", "nombre": "Diario clásico",
        "resumen": "Periódico local de toda la vida: cabecera de diario, portada a tres columnas y filetes.",
        "estilo": "editorial", "gama": "marino",
        "contexto": {"sitio": "El Diario de la Sierra", "descripcion": "Periódico digital de la comarca de la sierra.", "motivo": "paisaje"},
        "componentes": [
            {"tipo": "banner", "variante": "franja", "titulo": "Última hora:", "texto": "Cortada la carretera del puerto por nieve hasta mañana.", "boton": E("Ver avisos")},
            {"tipo": "cabecera", "enlaces": menu("Portada", "Comarca", "Opinión", "Deportes", "Cultura", "Agenda")},
            {"tipo": "noticias", "variante": "destacada", "titulo": "Portada", "elementos": [
                noticia("El pleno aprueba el nuevo centro de salud de Valdemoro de la Sierra", "Las obras empezarán en primavera y darán servicio a seis pueblos.", "2026-12-19", "Comarca"),
                noticia("La nevada deja treinta centímetros en las cumbres", "Protección Civil pide no subir al puerto sin cadenas.", "2026-12-19", "Tiempo"),
                noticia("El instituto gana el concurso regional de robótica", "Un equipo de cinco alumnos de bachillerato.", "2026-12-18", "Educación"),
                noticia("Vuelve el mercado de Navidad a la plaza", "Cuarenta puestos de productores locales.", "2026-12-18", "Agenda"),
                noticia("El club de montaña estrena refugio", "Doce plazas, abierto todo el año.", "2026-12-17", "Deportes"),
            ]},
            {"tipo": "noticias", "variante": "lista", "titulo": "Más noticias", "ver_todo": E("Hemeroteca"), "elementos": [
                noticia("Los vecinos de La Granja piden un autobús los domingos", "Recogen más de 600 firmas.", "2026-12-17", "Comarca"),
                noticia("Opinión: la sierra necesita vivienda para quedarse", "Tribuna de la alcaldesa de Navalosa.", "2026-12-16", "Opinión"),
                noticia("Concierto de la banda municipal por Santa Cecilia", "Entrada libre hasta completar aforo.", "2026-12-16", "Cultura"),
            ]},
            {"tipo": "galeria", "variante": "carrusel", "titulo": "La sierra en fotos", "intro": "Las imágenes que nos mandáis los lectores.",
             "imagenes": [{"alt": "Pico nevado", "pie": "El pico al amanecer"}, {"alt": "Embalse helado", "pie": "Embalse"}, {"alt": "Pueblo con nieve"}, {"alt": "Bosque de pinos", "pie": "Pinar"}, {"alt": "Ermita"}]},
            {"tipo": "banner", "variante": "promocional", "titulo": "Hazte suscriptor por 3 € al mes", "texto": "Sin publicidad y con la edición del domingo en PDF.", "boton": E("Suscribirme")},
            pie("El Diario de la Sierra", ("Secciones", ["Comarca", "Opinión", "Deportes", "Cultura"]), ("El Diario", ["Quiénes somos", "Contacto", "Publicidad", "Aviso legal"])),
        ],
    },
    {
        "id": "noticias-revista", "categoria": "noticias", "nombre": "Revista urbana",
        "resumen": "Magacín cultural con portada a pantalla completa, titulares enormes y mosaico de fotos.",
        "estilo": "revista", "gama": "coral",
        "contexto": {"sitio": "Pulso", "descripcion": "Revista de cultura, música y ciudad.", "motivo": "ciudad"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Música", "Ciudad", "Comer", "Agenda"), "boton": E("Newsletter")},
            {"tipo": "portada", "variante": "imagen", "antetitulo": "Reportaje", "titulo": "La noche que cambió el barrio", "texto": "Veinte años de salas pequeñas, bandas grandes y vecinos que no duermen.", "botones": [E("Leer el reportaje")]},
            {"tipo": "noticias", "variante": "destacada", "titulo": "Lo último", "elementos": [
                noticia("Cinco discos locales que vas a escuchar todo el invierno", "Del punk de garaje al pop de dormitorio.", "2026-12-19", "Música"),
                noticia("El mercado de abastos se convierte en sala de conciertos", "Los jueves, a las ocho.", "2026-12-18", "Ciudad"),
                noticia("Dónde comer ramen sin hacer cola", "Tres sitios nuevos al norte del río.", "2026-12-17", "Comer"),
            ]},
            {"tipo": "tarjetas", "variante": "imagen", "titulo": "Reportajes", "ver_todo": E("Ver todos"), "elementos": [
                {"titulo": "Las últimas tiendas de discos", "texto": "Quién compra vinilo en 2026.", "etiqueta": "Música", "url": "#"},
                {"titulo": "Azoteas abiertas", "texto": "La ciudad vista desde arriba.", "etiqueta": "Ciudad", "url": "#"},
                {"titulo": "Cocinas de madrugada", "texto": "Los que cocinan cuando cerramos.", "etiqueta": "Comer", "url": "#"},
            ]},
            {"tipo": "galeria", "variante": "mosaico", "titulo": "Fotos de la semana", "fondo_alt": True,
             "imagenes": [{"alt": "Concierto", "pie": "Sala Riviera"}, {"alt": "Calle de noche"}, {"alt": "Mercado"}, {"alt": "Terraza", "pie": "Azotea"}, {"alt": "Puente"}, {"alt": "Plaza"}]},
            {"tipo": "llamada", "titulo": "La agenda del finde, cada jueves en tu correo", "texto": "Gratis. Sin spam. Te das de baja con un clic.", "boton": E("Apuntarme")},
            pie("Pulso"),
        ],
    },
    {
        "id": "noticias-tech", "categoria": "noticias", "nombre": "Noticias de tecnología",
        "resumen": "Medio digital especializado: portada oscura con rejilla, secciones en botones y mucho titular.",
        "estilo": "tech", "gama": "pizarra",
        "contexto": {"sitio": "Bit a Bit", "descripcion": "Noticias y análisis de tecnología en español.", "motivo": "producto"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Noticias", "Análisis", "Guías", "Podcast"), "boton": E("Suscribirse")},
            {"tipo": "portada", "variante": "izquierda", "antetitulo": "Análisis", "titulo": "Probamos el portátil que quiere jubilar al sobremesa", "texto": "Tres semanas de uso real, batería incluida.", "botones": [E("Leer el análisis"), E("Ver el vídeo")]},
            {"tipo": "categorias", "variante": "chips", "elementos": [{"nombre": n} for n in ("Móviles", "Portátiles", "IA", "Seguridad", "Software libre", "Ciencia", "Videojuegos")]},
            {"tipo": "noticias", "variante": "rejilla", "titulo": "Última hora", "ver_todo": E("Todas"), "elementos": [
                noticia("Actualización de seguridad urgente para routers domésticos", "Afecta a tres fabricantes; cómo comprobar el tuyo.", "2026-12-19", "Seguridad"),
                noticia("El nuevo estándar de carga llega a los portátiles", "Qué cambia y qué cargadores sirven.", "2026-12-19", "Portátiles"),
                noticia("Una distribución Linux pensada para ordenadores viejos", "Arranca en 20 segundos con 2 GB de RAM.", "2026-12-18", "Software libre"),
                noticia("Los móviles plegables bajan de precio", "Ya hay modelos por menos de 600 €.", "2026-12-18", "Móviles"),
                noticia("Guía: copia de seguridad en diez minutos", "Sin pagar nada.", "2026-12-17", "Guías"),
                noticia("El telescopio europeo publica su primer mapa", "Doce millones de galaxias.", "2026-12-17", "Ciencia"),
            ]},
            {"tipo": "logos", "titulo": "Nos citan", "elementos": [{"nombre": n} for n in ("Diario Uno", "Radio Centro", "TecnoTV", "La Crónica", "Ondas")]},
            {"tipo": "formulario", "titulo": "El resumen de la semana", "intro": "Cada viernes, lo importante en cinco minutos.", "boton": "Suscribirme", "mensaje_ok": "Hecho. Revisa tu correo para confirmar.",
             "campos": [{"nombre": "correo", "etiqueta": "Correo", "tipo": "email", "obligatorio": True}]},
            pie("Bit a Bit", ("Secciones", ["Noticias", "Análisis", "Guías"]), ("Bit a Bit", ["Equipo", "Ética", "Contacto"])),
        ],
    },
    {
        "id": "noticias-boletin", "categoria": "noticias", "nombre": "Boletín de nicho",
        "resumen": "Publicación pequeña y especializada: sobria, mucho aire, el artículo manda.",
        "estilo": "minimal", "gama": "oliva",
        "contexto": {"sitio": "La Huerta Hoy", "descripcion": "Noticias y consejos para quien cultiva su propio huerto.", "motivo": "paisaje"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Artículos", "Calendario", "Archivo")},
            {"tipo": "portada", "variante": "centrada", "titulo": "Lo que pasa en el huerto, cada semana", "texto": "Noticias, calendario de siembra y respuestas a vuestras dudas."},
            {"tipo": "articulo", "categoria": "Esta semana", "titulo": "Diciembre: qué sembrar aunque haga frío", "entradilla": "Ajos, habas y guisantes agradecen esta época. Te contamos cómo.",
             "autor": "Equipo de La Huerta Hoy", "fecha": "2026-12-18", "pie_imagen": "Habas recién nacidas en un bancal.",
             "parrafos": ["El frío no es el enemigo: lo es el agua estancada. Antes de sembrar, comprueba que el bancal drena bien.",
                          "Los ajos se plantan con la punta hacia arriba, a cuatro dedos de profundidad y a un palmo entre ellos.",
                          "Las habas y los guisantes necesitan tutor en cuanto pasan de un palmo de altura."],
             "cita": {"texto": "Por San Andrés, el ajo en la tierra es.", "autor": "Refrán"}},
            {"tipo": "noticias", "variante": "lista", "titulo": "Otras noticias", "elementos": [
                noticia("Nuevos huertos urbanos en tres barrios", "El plazo para pedir parcela acaba en enero.", "2026-12-16", "Ciudad"),
                noticia("Cómo hacer compost en un balcón", "Con una caja y diez minutos a la semana.", "2026-12-12", "Guía"),
            ]},
            {"tipo": "formulario", "titulo": "Recibe el boletín", "boton": "Suscribirme", "mensaje_ok": "Gracias. El próximo boletín sale el lunes.",
             "campos": [{"nombre": "correo", "etiqueta": "Correo", "tipo": "email", "obligatorio": True}]},
            pie("La Huerta Hoy"),
        ],
    },
    # ======================================================================= TIENDA
    {
        "id": "tienda-juguetes", "categoria": "tienda", "nombre": "Tienda cercana",
        "resumen": "Tienda familiar con letra redondeada, categorías con foto, valoraciones y ventajas de compra.",
        "estilo": "amable", "gama": "menta",
        "contexto": {"sitio": "Cuentacuentos", "descripcion": "Juguetes de madera y libros infantiles.", "motivo": "producto"},
        "componentes": [
            {"tipo": "banner", "variante": "franja", "titulo": "Envío gratis", "texto": "en pedidos de más de 40 €."},
            {"tipo": "cabecera", "enlaces": menu("Juguetes", "Libros", "Regalos", "Ofertas"), "boton": E("Mi cesta")},
            {"tipo": "portada", "variante": "dividida", "antetitulo": "Nueva colección", "titulo": "Juguetes que duran más que la infancia", "texto": "Madera de haya, pinturas al agua y hechos a mano cerca de casa.", "botones": [E("Ver juguetes"), E("Ideas de regalo")]},
            {"tipo": "categorias", "titulo": "Explora", "elementos": [{"nombre": "Bebés", "detalle": "0-2 años"}, {"nombre": "Construcción", "detalle": "3-8 años"}, {"nombre": "Libros", "detalle": "Para leer juntos"}, {"nombre": "Juegos de mesa", "detalle": "Toda la familia"}]},
            {"tipo": "productos", "titulo": "Los más queridos", "ver_todo": E("Ver todo"), "elementos": [
                producto("Arcoíris de madera", 34.9, valoracion=4.8, opiniones=126, etiqueta="Favorito"),
                producto("Tren con letras", 29.5, valoracion=4.6, opiniones=88),
                producto("Bloques de colores (40 piezas)", 39, precio_anterior=45, valoracion=4.9, opiniones=210, etiqueta="-13 %"),
                producto("Cuento «El oso que no dormía»", 14.5, valoracion=4.7, opiniones=54),
            ]},
            {"tipo": "tarjetas", "variante": "icono", "fondo_alt": True, "elementos": [
                {"icono": "camion", "titulo": "Envío en 48 h", "texto": "Gratis desde 40 €."},
                {"icono": "escudo", "titulo": "Juguetes seguros", "texto": "Pinturas al agua, sin piezas sueltas."},
                {"icono": "corazon", "titulo": "Envolvemos para regalo", "texto": "Con tarjeta escrita a mano."},
            ]},
            {"tipo": "faq", "titulo": "Preguntas frecuentes", "elementos": [
                {"pregunta": "¿Puedo devolver un juguete?", "respuesta": "Sí, tienes 30 días y la devolución es gratis."},
                {"pregunta": "¿Hacéis envíos a las islas?", "respuesta": "Sí, en 3 a 5 días laborables."},
            ]},
            pie("Cuentacuentos", ("Tienda", ["Juguetes", "Libros", "Ofertas"]), ("Ayuda", ["Envíos", "Devoluciones", "Contacto"])),
        ],
    },
    {
        "id": "tienda-joyeria", "categoria": "tienda", "nombre": "Boutique",
        "resumen": "Joyería con escaparate de fotos verticales, serifa fina, mucho blanco y botones discretos.",
        "estilo": "elegante", "gama": "oro",
        "contexto": {"sitio": "Aurum", "descripcion": "Joyería artesanal en plata y oro.", "motivo": "producto"},
        "componentes": [
            {"tipo": "cabecera", "variante": "centrada", "enlaces": menu("Colecciones", "Anillos", "Collares", "Taller", "Cita previa")},
            {"tipo": "portada", "variante": "imagen", "motivo": "interior", "titulo": "Colección Invierno", "texto": "Piezas únicas hechas a mano en nuestro taller.", "botones": [E("Descubrir")]},
            {"tipo": "productos", "variante": "escaparate", "titulo": "Piezas destacadas", "elementos": [
                producto("Anillo Aurora", 240, descripcion="Plata y oro de 18 k", boton="Ver pieza"),
                producto("Collar Brisa", 185, descripcion="Plata de ley", boton="Ver pieza"),
                producto("Pendientes Luna", 160, descripcion="Oro de 9 k", boton="Ver pieza"),
            ]},
            {"tipo": "texto", "titulo": "El taller", "fondo_alt": True, "parrafos": ["Cada pieza pasa por las mismas manos desde el boceto hasta el pulido. Trabajamos con metales reciclados y piedras de origen trazable.", "Si buscas algo especial, lo diseñamos contigo."]},
            {"tipo": "galeria", "variante": "rejilla", "titulo": "Detalles", "imagenes": [{"alt": "Detalle de anillo"}, {"alt": "Herramientas del taller"}, {"alt": "Collar sobre tela"}, {"alt": "Pulido a mano"}]},
            {"tipo": "testimonios", "titulo": "Opiniones", "elementos": [{"texto": "Me hicieron el anillo de compromiso con el oro de mi abuela. Perfecto.", "nombre": "Lucía", "cargo": "Clienta"}]},
            {"tipo": "llamada", "titulo": "Visítanos en el taller", "texto": "Con cita previa, de martes a sábado.", "boton": E("Pedir cita")},
            pie("Aurum"),
        ],
    },
    {
        "id": "tienda-urbana", "categoria": "tienda", "nombre": "Tienda atrevida",
        "resumen": "Moda urbana con bordes gruesos, sombras duras, ofertas a la vista y titulares en mayúsculas.",
        "estilo": "brutal", "gama": "lavanda",
        "contexto": {"sitio": "Asfalto", "descripcion": "Ropa urbana y zapatillas.", "motivo": "producto"},
        "componentes": [
            {"tipo": "banner", "variante": "franja", "titulo": "Rebajas:", "texto": "hasta -40 % en sudaderas.", "boton": E("Comprar")},
            {"tipo": "cabecera", "enlaces": menu("Novedades", "Ropa", "Zapatillas", "Rebajas"), "boton": E("Cesta (0)")},
            {"tipo": "portada", "variante": "izquierda", "titulo": "Drop 07: hecho para la calle", "texto": "Sudaderas pesadas, pantalones anchos y nada de logos gigantes.", "botones": [E("Ver el drop"), E("Lookbook")]},
            {"tipo": "categorias", "elementos": [{"nombre": "Sudaderas"}, {"nombre": "Pantalones"}, {"nombre": "Zapatillas"}, {"nombre": "Gorras"}]},
            {"tipo": "productos", "titulo": "Lo más vendido", "elementos": [
                producto("Sudadera Bloque", 49, precio_anterior=79, etiqueta="-38 %"),
                producto("Pantalón Cargo Ancho", 59),
                producto("Zapatilla Losa", 89, etiqueta="Nuevo"),
                producto("Gorra Cinco Paneles", 25, precio_anterior=32, etiqueta="-22 %"),
            ]},
            {"tipo": "banner", "variante": "promocional", "titulo": "-10 % en tu primera compra", "texto": "Apúntate y te mandamos el código.", "boton": E("Quiero el código")},
            pie("Asfalto", ("Tienda", ["Novedades", "Rebajas", "Guía de tallas"]), ("Ayuda", ["Envíos", "Cambios", "Contacto"])),
        ],
    },
    {
        "id": "tienda-ferreteria", "categoria": "tienda", "nombre": "Tienda con mucho catálogo",
        "resumen": "Ferretería online: barra de color, listado compacto, precios grandes y ventajas de servicio.",
        "estilo": "comercial", "gama": "terracota",
        "contexto": {"sitio": "Ferretería El Clavo", "descripcion": "Ferretería de barrio con tienda online.", "motivo": "producto"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Herramientas", "Fontanería", "Electricidad", "Jardín", "Ofertas"), "boton": E("Cesta")},
            {"tipo": "categorias", "variante": "chips", "elementos": [{"nombre": n} for n in ("Taladros", "Tornillería", "Pintura", "Cerraduras", "Iluminación", "Riego", "Escaleras")]},
            {"tipo": "banner", "variante": "promocional", "titulo": "Semana de la herramienta", "texto": "Hasta un 25 % en marcas profesionales.", "boton": E("Ver ofertas")},
            {"tipo": "productos", "variante": "compacta", "titulo": "Ofertas de la semana", "ver_todo": E("Ver las 120 ofertas"), "elementos": [
                producto("Taladro percutor 18 V con dos baterías", 89.95, precio_anterior=119, etiqueta="Oferta", valoracion=4.5, opiniones=312),
                producto("Caja de tornillos surtidos (600 uds.)", 12.5, valoracion=4.7, opiniones=95),
                producto("Pintura plástica blanca 15 l", 42, precio_anterior=49, etiqueta="Oferta", valoracion=4.3, opiniones=61),
                producto("Cerradura de seguridad", 54.9, valoracion=4.6, opiniones=40),
                producto("Manguera extensible 30 m", 24.99, valoracion=4.1, opiniones=128),
                producto("Escalera de aluminio 5 peldaños", 64, valoracion=4.8, opiniones=77),
            ]},
            {"tipo": "tarjetas", "variante": "icono", "fondo_alt": True, "elementos": [
                {"icono": "camion", "titulo": "Recoge en tienda en 2 h", "texto": "O te lo llevamos mañana."},
                {"icono": "herramienta", "titulo": "Te asesoramos", "texto": "Llámanos antes de comprar."},
                {"icono": "euro", "titulo": "Precio de barrio", "texto": "Igualamos precios de grandes superficies."},
            ]},
            {"tipo": "contacto", "titulo": "La tienda", "direccion": "Calle del Hierro 12, Valladolid", "telefono": "+34 555 123 456", "correo": "tienda@ejemplo.com",
             "horario": [{"dias": "Lunes a viernes", "horas": "9:00 a 14:00 y 16:30 a 20:00"}, {"dias": "Sábado", "horas": "9:30 a 14:00"}]},
            pie("Ferretería El Clavo"),
        ],
    },
    # ======================================================================= PRESUPUESTOS
    {
        "id": "presupuesto-web", "categoria": "presupuestos", "nombre": "Estudio digital",
        "resumen": "Agencia web: portada oscura, cómo trabajamos en pasos y configurador de presupuesto con total en vivo.",
        "estilo": "tech", "gama": "marino",
        "contexto": {"sitio": "Píxel Norte", "descripcion": "Estudio de diseño y desarrollo web para pequeñas empresas.", "motivo": "producto"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Servicios", "Proyectos", "Precios"), "boton": E("Pedir presupuesto", "#presupuesto")},
            {"tipo": "portada", "variante": "izquierda", "antetitulo": "Webs para negocios", "titulo": "Tu web lista en cuatro semanas, con precio cerrado", "texto": "Calcula tu presupuesto aquí mismo. Sin llamadas comerciales.", "botones": [E("Calcular ahora", "#presupuesto"), E("Ver proyectos")]},
            {"tipo": "pasos", "titulo": "Cómo trabajamos", "elementos": [
                {"icono": "chat", "titulo": "Hablamos", "texto": "Una videollamada de 30 minutos para entender tu negocio."},
                {"icono": "documento", "titulo": "Propuesta", "texto": "Precio cerrado y calendario por escrito."},
                {"icono": "codigo", "titulo": "Construimos", "texto": "Ves el avance cada semana."},
                {"icono": "rayo", "titulo": "Publicamos", "texto": "Y te enseñamos a cambiar tus textos."},
            ]},
            {"tipo": "presupuesto", "titulo": "Calcula tu presupuesto", "intro": "Marca lo que necesitas. El precio es orientativo y te lo confirmamos en 24 horas.", "fondo_alt": True,
             "nota": "Precio orientativo; confirmación por escrito.",
             "opciones": [
                 {"campo": "web", "nombre": "Web corporativa", "descripcion": "Hasta 5 páginas, adaptada a móvil", "precio": 900},
                 {"campo": "tienda", "nombre": "Tienda online", "descripcion": "Catálogo, pagos y envíos", "precio": 2200},
                 {"campo": "paginas", "nombre": "Páginas adicionales", "precio": 120, "unidad": "página", "tipo": "cantidad", "max": 50},
                 {"campo": "seo", "nombre": "Posicionamiento inicial", "descripcion": "Palabras clave y alta en buscadores", "precio": 350},
                 {"campo": "logo", "nombre": "Logotipo", "precio": 300},
                 {"campo": "mantenimiento", "nombre": "Mantenimiento", "descripcion": "Copias, actualizaciones y cambios pequeños", "precio": 45, "unidad": "mes", "tipo": "cantidad", "max": 24},
             ],
             "campos": CONTACTO_FORM + [{"nombre": "detalles", "etiqueta": "Cuéntanos tu proyecto", "tipo": "textarea"}],
             "boton": "Enviar solicitud", "mensaje_ok": "Gracias, te escribimos en 24 horas."},
            {"tipo": "logos", "titulo": "Han confiado en nosotros", "elementos": [{"nombre": n} for n in ("Clínica Sol", "Bodegas Río", "Talleres Vega", "Academia Faro")]},
            {"tipo": "faq", "titulo": "Dudas habituales", "elementos": [
                {"pregunta": "¿El precio incluye el dominio y el alojamiento?", "respuesta": "El primer año sí; después, unos 80 € al año."},
                {"pregunta": "¿Podré cambiar los textos yo mismo?", "respuesta": "Sí, te dejamos un panel sencillo y una formación de una hora."},
            ]},
            pie("Píxel Norte"),
        ],
    },
    {
        "id": "presupuesto-reformas", "categoria": "presupuestos", "nombre": "Reformas",
        "resumen": "Empresa de reformas cercana: servicios con iconos, configurador por metros, trabajos y contacto.",
        "estilo": "amable", "gama": "esmeralda",
        "contexto": {"sitio": "Reformas Hogar Claro", "descripcion": "Reformas de pisos, cocinas y baños.", "motivo": "interior"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Servicios", "Trabajos", "Presupuesto", "Contacto"), "boton": E("Llamar: 555 123 456")},
            {"tipo": "portada", "variante": "dividida", "motivo": "casa", "titulo": "Reformamos tu casa sin sorpresas en la factura", "texto": "Presupuesto al momento, por metros, y visita gratis para confirmarlo.", "botones": [E("Calcular presupuesto", "#presupuesto"), E("Ver trabajos")]},
            {"tipo": "tarjetas", "variante": "icono", "titulo": "Lo que hacemos", "elementos": [
                {"icono": "casa", "titulo": "Reforma integral", "texto": "Del suelo al techo, con un solo interlocutor."},
                {"icono": "herramienta", "titulo": "Cocinas y baños", "texto": "En dos semanas, con muebles a medida."},
                {"icono": "rayo", "titulo": "Electricidad", "texto": "Boletín y certificado incluidos."},
            ]},
            {"tipo": "presupuesto", "titulo": "Tu presupuesto en un minuto", "intro": "Pon los metros aproximados y marca lo que quieras hacer.", "fondo_alt": True,
             "nota": "Orientativo: lo confirmamos tras la visita gratuita.",
             "opciones": [
                 {"campo": "pintura", "nombre": "Pintura", "precio": 9, "unidad": "m²", "tipo": "cantidad", "max": 1000},
                 {"campo": "suelo", "nombre": "Suelo laminado", "descripcion": "Material e instalación", "precio": 28, "unidad": "m²", "tipo": "cantidad", "max": 500},
                 {"campo": "bano", "nombre": "Baño completo", "descripcion": "Plato de ducha, mueble y alicatado", "precio": 4500},
                 {"campo": "cocina", "nombre": "Cocina completa", "descripcion": "Muebles, encimera y electrodomésticos básicos", "precio": 6200},
                 {"campo": "puntos_luz", "nombre": "Puntos de luz y enchufes", "precio": 45, "unidad": "punto", "tipo": "cantidad", "max": 100},
                 {"campo": "escombros", "nombre": "Retirada de escombros", "precio": 180},
             ],
             "campos": CONTACTO_FORM + [{"nombre": "direccion", "etiqueta": "Población"}],
             "boton": "Quiero la visita gratis", "mensaje_ok": "Te llamamos hoy para concertar la visita."},
            {"tipo": "galeria", "variante": "rejilla", "titulo": "Trabajos recientes", "imagenes": [{"alt": "Salón reformado", "pie": "Salón en Chamberí"}, {"alt": "Cocina nueva", "pie": "Cocina abierta"}, {"alt": "Baño", "pie": "Baño con ducha"}, {"alt": "Dormitorio"}]},
            {"tipo": "testimonios", "titulo": "Opiniones", "elementos": [
                {"texto": "Terminaron el baño el día que dijeron y al precio que dijeron.", "nombre": "Ana", "cargo": "Madrid"},
                {"texto": "Muy limpios trabajando, con niños en casa se agradece.", "nombre": "Jorge", "cargo": "Alcorcón"},
            ]},
            {"tipo": "contacto", "titulo": "Contacto", "direccion": "Avenida de la Paz 40, Madrid", "telefono": "+34 555 123 456", "correo": "hola@ejemplo.com",
             "horario": [{"dias": "Lunes a viernes", "horas": "8:00 a 18:00"}]},
            pie("Reformas Hogar Claro"),
        ],
    },
    {
        "id": "presupuesto-asesoria", "categoria": "presupuestos", "nombre": "Despacho profesional",
        "resumen": "Asesoría fiscal sobria: mucho aire, cifras de confianza, servicios y tarifa por meses.",
        "estilo": "minimal", "gama": "marino",
        "contexto": {"sitio": "Asesoría Atalaya", "descripcion": "Asesoría fiscal y contable para autónomos y pymes.", "motivo": "interior"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Servicios", "Tarifas", "Equipo", "Contacto")},
            {"tipo": "portada", "variante": "centrada", "titulo": "Tus impuestos, en orden y a tiempo", "texto": "Asesoría para autónomos y pequeñas empresas. Tarifa clara, sin letra pequeña.", "botones": [E("Calcular mi tarifa", "#presupuesto")]},
            {"tipo": "cifras", "elementos": [{"valor": "18", "texto": "años de experiencia"}, {"valor": "650", "texto": "clientes activos"}, {"valor": "24 h", "texto": "para responder dudas"}]},
            {"tipo": "tarjetas", "variante": "icono", "titulo": "Servicios", "elementos": [
                {"icono": "documento", "titulo": "Fiscal", "texto": "IVA, IRPF, sociedades y declaración de la renta."},
                {"icono": "grafico", "titulo": "Contable", "texto": "Libros, cierres y cuentas anuales."},
                {"icono": "personas", "titulo": "Laboral", "texto": "Contratos, nóminas y seguros sociales."},
                {"icono": "escudo", "titulo": "Inspecciones", "texto": "Te acompañamos ante Hacienda."},
            ]},
            {"tipo": "presupuesto", "titulo": "Calcula tu tarifa", "intro": "Elige los servicios. El precio es mensual salvo que se indique.", "fondo_alt": True,
             "nota": "Tarifa orientativa. La primera consulta es gratuita.",
             "opciones": [
                 {"campo": "autonomo", "nombre": "Gestión de autónomo", "descripcion": "Impuestos trimestrales y renta", "precio": 55, "unidad": "mes", "tipo": "cantidad", "max": 12},
                 {"campo": "sociedad", "nombre": "Gestión de sociedad", "descripcion": "Contabilidad e impuestos", "precio": 120, "unidad": "mes", "tipo": "cantidad", "max": 12},
                 {"campo": "nominas", "nombre": "Nóminas", "precio": 18, "unidad": "empleado y mes", "tipo": "cantidad", "max": 500},
                 {"campo": "constitucion", "nombre": "Constitución de sociedad", "descripcion": "Pago único", "precio": 450},
                 {"campo": "renta", "nombre": "Declaración de la renta", "descripcion": "Pago único", "precio": 60},
             ],
             "campos": CONTACTO_FORM, "boton": "Solicitar tarifa", "mensaje_ok": "Gracias. Te enviamos la propuesta por correo."},
            {"tipo": "faq", "titulo": "Preguntas", "elementos": [
                {"pregunta": "¿Tengo permanencia?", "respuesta": "No. Puedes darte de baja avisando con un mes."},
                {"pregunta": "¿Trabajáis en remoto?", "respuesta": "Sí, con clientes de toda España."},
            ]},
            {"tipo": "contacto", "titulo": "El despacho", "direccion": "Plaza Mayor 3, 2.º, Salamanca", "telefono": "+34 555 987 654", "correo": "despacho@ejemplo.com",
             "horario": [{"dias": "Lunes a jueves", "horas": "9:00 a 18:00"}, {"dias": "Viernes", "horas": "9:00 a 14:00"}]},
            pie("Asesoría Atalaya"),
        ],
    },
    {
        "id": "presupuesto-catering", "categoria": "presupuestos", "nombre": "Eventos y catering",
        "resumen": "Catering con foto de portada, titulares grandes, presupuesto por invitados y mosaico de platos.",
        "estilo": "revista", "gama": "terracota",
        "contexto": {"sitio": "Mesa y Mantel", "descripcion": "Catering para bodas, empresas y celebraciones.", "motivo": "comida"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Menús", "Eventos", "Galería"), "boton": E("Presupuesto", "#presupuesto")},
            {"tipo": "portada", "variante": "imagen", "titulo": "Comer bien también es parte de la fiesta", "texto": "Bodas, comidas de empresa y celebraciones de 20 a 400 invitados.", "botones": [E("Calcular presupuesto", "#presupuesto")]},
            {"tipo": "pasos", "titulo": "Así de fácil", "elementos": [
                {"icono": "calendario", "titulo": "Elige fecha", "texto": "Y cuántos seréis."},
                {"icono": "documento", "titulo": "Calcula", "texto": "Menú, bebida y servicio."},
                {"icono": "corazon", "titulo": "Prueba de menú", "texto": "Gratis para eventos de más de 50 personas."},
            ]},
            {"tipo": "presupuesto", "titulo": "Presupuesto de tu evento", "fondo_alt": True, "nota": "IVA del 10 % en hostelería.", "iva": 10,
             "opciones": [
                 {"campo": "menu", "nombre": "Menú completo", "descripcion": "Entrantes, principal y postre", "precio": 38, "unidad": "persona", "tipo": "cantidad", "max": 400},
                 {"campo": "barra", "nombre": "Barra libre (2 horas)", "precio": 15, "unidad": "persona", "tipo": "cantidad", "max": 400},
                 {"campo": "camareros", "nombre": "Camareros extra", "precio": 120, "unidad": "camarero", "tipo": "cantidad", "max": 30},
                 {"campo": "flores", "nombre": "Decoración floral de mesas", "precio": 350},
                 {"campo": "tarta", "nombre": "Tarta para el evento", "precio": 180},
             ],
             "campos": CONTACTO_FORM + [{"nombre": "fecha", "etiqueta": "Fecha del evento", "tipo": "date", "obligatorio": True}],
             "boton": "Reservar fecha", "mensaje_ok": "¡Recibido! Te llamamos para la prueba de menú."},
            {"tipo": "galeria", "variante": "mosaico", "titulo": "De nuestras cocinas", "imagenes": [{"alt": "Plato principal"}, {"alt": "Entrante", "pie": "Croquetas"}, {"alt": "Postre"}, {"alt": "Mesa montada", "pie": "Boda en finca"}, {"alt": "Canapés"}, {"alt": "Arroz"}]},
            {"tipo": "testimonios", "titulo": "Lo que dicen", "elementos": [{"texto": "Los invitados todavía hablan del arroz.", "nombre": "Marta y Álex", "cargo": "Boda, junio"}]},
            pie("Mesa y Mantel"),
        ],
    },
    # ======================================================================= NEGOCIO
    {
        "id": "negocio-salon", "categoria": "negocio", "nombre": "Salón de belleza",
        "resumen": "Peluquería con foto de portada, servicios con tarifas, mosaico de trabajos y horario.",
        "estilo": "elegante", "gama": "ciruela",
        "contexto": {"sitio": "Salón Violeta", "descripcion": "Peluquería y estética.", "motivo": "personas"},
        "componentes": [
            {"tipo": "cabecera", "variante": "centrada", "enlaces": menu("Servicios", "Tarifas", "Trabajos", "Reservar")},
            {"tipo": "portada", "variante": "imagen", "titulo": "Tu pelo, en buenas manos", "texto": "Corte, color y cuidado con productos sin sulfatos.", "botones": [E("Reservar cita")]},
            {"tipo": "tarjetas", "variante": "imagen", "titulo": "Servicios", "elementos": [
                {"titulo": "Corte y peinado", "texto": "Asesoramiento incluido."}, {"titulo": "Color y mechas", "texto": "Tintes vegetales."}, {"titulo": "Tratamientos", "texto": "Hidratación y keratina."}]},
            {"tipo": "tabla", "titulo": "Tarifas", "fondo_alt": True, "columnas": ["Servicio", "Duración", "Precio"], "filas": [["Corte", "45 min", "28 €"], ["Color", "90 min", "55 €"], ["Mechas", "2 h", "75 €"], ["Tratamiento hidratante", "30 min", "25 €"]]},
            {"tipo": "galeria", "variante": "mosaico", "titulo": "Trabajos", "imagenes": [{"alt": "Corte bob"}, {"alt": "Mechas"}, {"alt": "Recogido"}, {"alt": "Color cobre"}, {"alt": "Corte corto"}, {"alt": "Ondas"}]},
            {"tipo": "testimonios", "titulo": "Opiniones", "elementos": [{"texto": "Por fin alguien que entiende lo que pido.", "nombre": "Elena", "cargo": "Clienta"}, {"texto": "El mejor color que me han hecho.", "nombre": "Sara", "cargo": "Clienta"}]},
            {"tipo": "contacto", "titulo": "Reserva", "direccion": "Calle Flor 8, Sevilla", "telefono": "+34 555 246 810",
             "horario": [{"dias": "Martes a viernes", "horas": "10:00 a 20:00"}, {"dias": "Sábado", "horas": "9:00 a 14:00"}], "boton": E("Reservar por teléfono")},
            pie("Salón Violeta"),
        ],
    },
    {
        "id": "negocio-panaderia", "categoria": "negocio", "nombre": "Negocio de barrio",
        "resumen": "Panadería artesana con historia, productos estrella, cifras, carrusel de fotos y horario.",
        "estilo": "amable", "gama": "terracota",
        "contexto": {"sitio": "Horno de San Blas", "descripcion": "Panadería y pastelería artesana desde 1962.", "motivo": "comida"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Nuestro pan", "Dulces", "Encargos", "Dónde estamos")},
            {"tipo": "portada", "variante": "dividida", "antetitulo": "Desde 1962", "titulo": "Pan de masa madre, cocido cada mañana en horno de leña", "texto": "Tres generaciones madrugando para que desayunes bien.", "botones": [E("Ver horario", "#contacto"), E("Hacer un encargo")]},
            {"tipo": "texto", "titulo": "Nuestra historia", "parrafos": ["El abuelo Blas abrió el horno en 1962 con un saco de harina y un horno de leña que todavía usamos.", "Hoy seguimos con la misma masa madre y con harinas de molinos de la provincia."]},
            {"tipo": "tarjetas", "variante": "imagen", "titulo": "Los imprescindibles", "fondo_alt": True, "elementos": [
                {"titulo": "Hogaza de centeno", "texto": "48 horas de fermentación."}, {"titulo": "Roscón", "texto": "Por encargo, en Navidad."}, {"titulo": "Magdalenas de aceite", "texto": "La receta de la abuela."}]},
            {"tipo": "cifras", "elementos": [{"valor": "1962", "texto": "año de apertura"}, {"valor": "48 h", "texto": "de fermentación"}, {"valor": "3", "texto": "generaciones"}]},
            {"tipo": "galeria", "variante": "carrusel", "titulo": "Del obrador", "imagenes": [{"alt": "Hogazas"}, {"alt": "Bollería"}, {"alt": "Horno de leña"}, {"alt": "Tartas"}]},
            {"tipo": "contacto", "titulo": "Dónde estamos", "direccion": "Plaza de San Blas 4, Burgos", "telefono": "+34 555 135 790",
             "horario": [{"dias": "Lunes a sábado", "horas": "7:00 a 14:30"}, {"dias": "Domingo", "horas": "8:00 a 13:00"}]},
            pie("Horno de San Blas"),
        ],
    },
    {
        "id": "negocio-consultora", "categoria": "negocio", "nombre": "Empresa de servicios",
        "resumen": "Consultora: portada oscura con rejilla, clientes, servicios, cifras, opiniones y formulario.",
        "estilo": "tech", "gama": "esmeralda",
        "contexto": {"sitio": "Clave Consultores", "descripcion": "Consultoría de procesos y digitalización para pymes.", "motivo": "ciudad"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Servicios", "Casos", "Equipo"), "boton": E("Hablemos")},
            {"tipo": "portada", "variante": "centrada", "antetitulo": "Consultoría para pymes", "titulo": "Menos papeleo, más negocio", "texto": "Ordenamos tus procesos y elegimos contigo las herramientas que de verdad vas a usar.", "botones": [E("Pedir diagnóstico gratis"), E("Ver casos")]},
            {"tipo": "logos", "titulo": "Trabajamos con", "elementos": [{"nombre": n} for n in ("Transportes Ruiz", "Óptica Centro", "Grupo Lumen", "Cervezas Alba", "Clínica Mar")]},
            {"tipo": "tarjetas", "variante": "icono", "titulo": "Qué hacemos", "elementos": [
                {"icono": "grafico", "titulo": "Diagnóstico", "texto": "Medimos dónde se pierde el tiempo."},
                {"icono": "codigo", "titulo": "Digitalización", "texto": "Facturación, CRM y almacén conectados."},
                {"icono": "personas", "titulo": "Formación", "texto": "Para que tu equipo lo use desde el primer día."},
            ]},
            {"tipo": "cifras", "fondo_alt": True, "elementos": [{"valor": "120", "texto": "empresas"}, {"valor": "-30 %", "texto": "tiempo administrativo"}, {"valor": "9/10", "texto": "nos recomiendan"}]},
            {"tipo": "testimonios", "titulo": "Casos", "elementos": [{"texto": "Pasamos de tres días a una mañana para cerrar el mes.", "nombre": "Carlos", "cargo": "Gerente, empresa de transportes"}, {"texto": "Por fin sabemos qué stock tenemos.", "nombre": "Nuria", "cargo": "Directora, óptica"}]},
            {"tipo": "formulario", "titulo": "Pide tu diagnóstico", "intro": "Gratis y sin compromiso.", "boton": "Enviar", "mensaje_ok": "Gracias. Te escribimos esta semana.",
             "campos": CONTACTO_FORM + [{"nombre": "empresa", "etiqueta": "Empresa"}, {"nombre": "mensaje", "etiqueta": "¿Qué te gustaría mejorar?", "tipo": "textarea"}]},
            pie("Clave Consultores", ("Servicios", ["Diagnóstico", "Digitalización", "Formación"]), ("Empresa", ["Equipo", "Casos", "Contacto"])),
        ],
    },
    {
        "id": "negocio-libreria", "categoria": "negocio", "nombre": "Librería y cultura",
        "resumen": "Librería independiente con aire de periódico: recomendados, agenda de actividades y contacto.",
        "estilo": "editorial", "gama": "oliva",
        "contexto": {"sitio": "Librería El Desván", "descripcion": "Librería independiente con actividades culturales.", "motivo": "interior"},
        "componentes": [
            {"tipo": "cabecera", "enlaces": menu("Recomendados", "Agenda", "Club de lectura", "Dónde estamos")},
            {"tipo": "portada", "variante": "centrada", "titulo": "Libros elegidos uno a uno", "texto": "Una librería pequeña donde siempre hay alguien para recomendarte algo.", "botones": [E("Ver recomendados")]},
            {"tipo": "tarjetas", "variante": "imagen", "motivo": "producto", "titulo": "Recomendados del mes", "elementos": [
                {"titulo": "La casa del lago", "texto": "Novela. Para leer de un tirón.", "etiqueta": "Novela"},
                {"titulo": "Pequeña historia del pan", "texto": "Ensayo ligero y sabroso.", "etiqueta": "Ensayo"},
                {"titulo": "El zorro que contaba estrellas", "texto": "Álbum ilustrado, desde 4 años.", "etiqueta": "Infantil"},
            ]},
            {"tipo": "tabla", "titulo": "Agenda", "fondo_alt": True, "columnas": ["Fecha", "Actividad", "Hora"], "filas": [["Jueves 8", "Presentación de «La casa del lago»", "19:00"], ["Sábado 10", "Cuentacuentos infantil", "11:30"], ["Martes 13", "Club de lectura", "19:30"]]},
            {"tipo": "texto", "titulo": "Club de lectura", "parrafos": ["Nos vemos un martes al mes para hablar del libro elegido. Es gratis y no hace falta haberlo terminado."]},
            {"tipo": "contacto", "titulo": "Dónde estamos", "direccion": "Calle Real 21, Segovia", "telefono": "+34 555 112 233", "correo": "libros@ejemplo.com",
             "horario": [{"dias": "Lunes a sábado", "horas": "10:00 a 14:00 y 17:00 a 20:30"}]},
            pie("Librería El Desván"),
        ],
    },
]

CATEGORIAS = ("noticias", "tienda", "presupuestos", "negocio")


def listar_propuestas(categoria: str | None = None) -> list[dict[str, Any]]:
    """Propuestas completas (con sus componentes), de una categoría o de todas."""
    return [copy.deepcopy(p) for p in PROPUESTAS if categoria in (None, "", p["categoria"])]


def propuesta(id_: str) -> dict[str, Any]:
    for p in PROPUESTAS:
        if p["id"] == id_:
            return copy.deepcopy(p)
    raise KeyError(id_)
