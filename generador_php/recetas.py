"""Propone componentes y gama a partir del contexto de la página.

Es una ayuda, no una decisión: el agente la usa como punto de partida y la ajusta
a lo que pida el usuario. Se elige la receta con más palabras clave en el contexto.
"""

from __future__ import annotations

import unicodedata
from typing import Any

GAMAS: dict[str, str] = {
    "marino": "Azul marino con acento naranja. Institucional, noticias.",
    "esmeralda": "Verde esmeralda con acento violeta. Salud, sostenibilidad.",
    "terracota": "Terracota con acento verde azulado. Gastronomía, artesanía.",
    "lavanda": "Violeta con acento frambuesa. Creatividad, cultura.",
    "coral": "Rojo coral con acento azul. Eventos, ocio.",
    "oliva": "Verde oliva con acento ocre. Campo, turismo rural.",
    "pizarra": "Gris pizarra con acento celeste. Tecnología, paneles.",
    "oro": "Dorado con acento azul noche. Lujo, inmobiliaria.",
    "ciruela": "Ciruela con acento turquesa. Moda, belleza.",
    "menta": "Verde menta con acento mandarina. Educación, infancia.",
    "vibrante": "Fucsia intenso con acento cian. Moda, ocio, público joven.",
    "citrico": "Naranja vivo con acento verde lima. Comida, deporte, eventos.",
}

ESTILOS: dict[str, str] = {
    "base": "Neutro y limpio: el de por defecto.",
    "editorial": "Periódico clásico: serifa, filetes en vez de cajas, cabecera de diario.",
    "revista": "Magacín moderno: titulares enormes y gruesos, fotos grandes redondeadas.",
    "minimal": "Mucho aire, líneas finas, sin sombras, detalles en monoespaciada.",
    "brutal": "Bordes gruesos, sombras duras, esquinas rectas, titulares en mayúsculas.",
    "elegante": "Lujo discreto: serifa de alto contraste, centrado, botones finos.",
    "amable": "Cercano: letra redondeada, esquinas muy redondas, fondos suaves.",
    "tech": "Producto digital: portada oscura con rejilla, monoespaciada en detalles.",
    "comercial": "Tienda o negocio con oferta: barra de color, compacto, precios marcados.",
    "calido": "Minimalismo cálido: mucho aire, fondo con un toque cálido, serifa con carácter, sin sombras fuertes.",
    "collage": "Orgánico y artesanal: grano de papel, fotos giradas con cinta, formas irregulares.",
    "cristal": "Paneles translúcidos con desenfoque sobre luces de la gama; luce en modo oscuro.",
    "retro": "Años 80 y ciencia ficción: rejilla en perspectiva, cursiva gruesa, brillo y sombras duras.",
}

# (nombre, palabras clave, gama, [(tipo, variante, motivo)])
RECETAS: list[tuple[str, list[str], str, list[tuple[str, str | None, str]]]] = [
    ("periodico", ["noticia", "periodico", "diario", "revista", "actualidad", "prensa", "informativo"], "marino", [
        ("banner", "franja", "aviso de última hora"),
        ("cabecera", "centrada", "nombre del medio"),
        ("noticias", "destacada", "portada con la noticia principal"),
        ("noticias", "lista", "más noticias"),
        ("galeria", "carrusel", "fotos del día"),
        ("banner", "promocional", "suscripción o publicidad"),
        ("pie", "columnas", "secciones del medio"),
    ]),
    ("blog", ["blog", "articulo", "post", "opinion", "escritor", "receta"], "lavanda", [
        ("cabecera", "simple", "navegación"),
        ("articulo", None, "el artículo principal"),
        ("tarjetas", "imagen", "artículos relacionados"),
        ("llamada", None, "suscripción al boletín"),
        ("pie", "simple", "cierre"),
    ]),
    ("portfolio", ["portfolio", "fotograf", "galeria", "fotos", "artista", "diseñador", "disenador", "arquitect"], "pizarra", [
        ("cabecera", "simple", "navegación"),
        ("portada", "imagen", "una foto potente de entrada"),
        ("galeria", "mosaico", "los trabajos"),
        ("testimonios", None, "opiniones de clientes"),
        ("formulario", None, "contacto o encargo"),
        ("pie", "simple", "cierre"),
    ]),
    ("tienda", ["tienda", "producto", "precio", "plan", "suscripcion", "venta", "saas", "app"], "esmeralda", [
        ("banner", "franja", "oferta activa"),
        ("cabecera", "simple", "navegación con botón de compra"),
        ("portada", "dividida", "producto y beneficio principal"),
        ("tarjetas", "icono", "ventajas"),
        ("tarjetas", "precio", "planes y precios"),
        ("testimonios", None, "confianza"),
        ("faq", None, "dudas antes de comprar"),
        ("pie", "columnas", "enlaces legales y de ayuda"),
    ]),
    ("evento", ["evento", "congreso", "festival", "concierto", "feria", "jornada", "boda", "fiesta"], "coral", [
        ("cabecera", "simple", "navegación con botón de entradas"),
        ("portada", "imagen", "fecha y lugar del evento"),
        ("cifras", None, "ponentes, días, asistentes"),
        ("tarjetas", "imagen", "ponentes o actividades"),
        ("tabla", None, "programa por horas"),
        ("galeria", "rejilla", "ediciones anteriores"),
        ("tarjetas", "precio", "tipos de entrada"),
        ("faq", None, "cómo llegar, horarios"),
        ("pie", "simple", "cierre"),
    ]),
    ("restaurante", ["restaurante", "bar", "cafeteria", "cocina", "menu", "gastronom", "panaderia", "bodega"], "terracota", [
        ("cabecera", "centrada", "nombre del local"),
        ("portada", "imagen", "foto del plato o del local"),
        ("texto", None, "historia de la casa"),
        ("tarjetas", "imagen", "platos destacados"),
        ("galeria", "mosaico", "el local y los platos"),
        ("testimonios", None, "opiniones"),
        ("formulario", None, "reservas"),
        ("pie", "columnas", "horario y contacto"),
    ]),
    ("educacion", ["curso", "academia", "colegio", "escuela", "formacion", "clases", "infantil", "guarderia"], "menta", [
        ("cabecera", "simple", "navegación"),
        ("portada", "dividida", "qué se aprende"),
        ("tarjetas", "icono", "metodología o asignaturas"),
        ("cifras", None, "alumnos, aprobados, años"),
        ("noticias", "rejilla", "novedades del centro"),
        ("faq", None, "matrícula y horarios"),
        ("formulario", None, "solicitud de información"),
        ("pie", "columnas", "contacto"),
    ]),
    ("turismo", ["turismo", "hotel", "casa rural", "alojamiento", "viaje", "ruta", "pueblo", "camping"], "oliva", [
        ("cabecera", "simple", "navegación con botón de reservar"),
        ("portada", "imagen", "el paisaje"),
        ("tarjetas", "imagen", "habitaciones o rutas"),
        ("galeria", "carrusel", "fotos del entorno"),
        ("testimonios", None, "opiniones de huéspedes"),
        ("formulario", None, "reserva o consulta"),
        ("pie", "columnas", "cómo llegar"),
    ]),
    ("inmobiliaria", ["inmobiliaria", "piso", "vivienda", "casa", "alquiler", "lujo", "joyeria"], "oro", [
        ("cabecera", "simple", "navegación"),
        ("portada", "imagen", "inmueble destacado"),
        ("tarjetas", "imagen", "inmuebles"),
        ("cifras", None, "operaciones, años"),
        ("llamada", None, "valoración gratuita"),
        ("formulario", None, "contacto"),
        ("pie", "columnas", "oficinas"),
    ]),
    ("moda", ["moda", "belleza", "peluqueria", "estetica", "ropa", "boutique", "maquillaje"], "ciruela", [
        ("banner", "franja", "promoción"),
        ("cabecera", "centrada", "marca"),
        ("portada", "imagen", "colección"),
        ("galeria", "mosaico", "lookbook"),
        ("tarjetas", "imagen", "productos o servicios"),
        ("testimonios", None, "clientas y clientes"),
        ("pie", "columnas", "tiendas y redes"),
    ]),
    ("empresa", [], "marino", [
        ("cabecera", "simple", "navegación con botón de contacto"),
        ("portada", "centrada", "qué hace la empresa"),
        ("tarjetas", "icono", "servicios"),
        ("cifras", None, "datos de confianza"),
        ("testimonios", None, "clientes"),
        ("noticias", "rejilla", "novedades"),
        ("llamada", None, "pedir presupuesto"),
        ("formulario", None, "contacto"),
        ("pie", "columnas", "enlaces y aviso legal"),
    ]),
]


def _normalizar(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()


def proponer(contexto: dict[str, Any]) -> dict[str, Any]:
    """Devuelve la receta que mejor encaja con el contexto, y las demás por si acaso."""
    texto = _normalizar(" ".join(str(v) for v in contexto.values() if isinstance(v, str)))
    puntos = [(sum(1 for p in claves if _normalizar(p) in texto), i) for i, (_, claves, _, _) in enumerate(RECETAS)]
    mejor_puntos, mejor = max(puntos, key=lambda x: (x[0], -x[1]))
    if mejor_puntos == 0:
        mejor = len(RECETAS) - 1  # empresa genérica
    nombre, _, gama, pasos = RECETAS[mejor]
    return {
        "receta": nombre,
        "gama": gama,
        "gama_descripcion": GAMAS[gama],
        "componentes": [{"tipo": t, **({"variante": v} if v else {}), "para": m} for t, v, m in pasos],
        "otras_recetas": [r[0] for r in RECETAS if r[0] != nombre],
        "nota": "Es una propuesta: quita, añade o cambia variantes según lo que pida el usuario, y rellena los datos "
                "de cada componente con textos acordes al contexto. Las imágenes que falten se sustituyen por imágenes de ejemplo.",
    }
