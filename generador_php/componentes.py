"""Catálogo de componentes: descripción, variantes y esquema JSON de sus datos.

Cada componente es un archivo PHP reutilizable en plantillas/componentes/<tipo>.php
que recibe un array $d. El generador valida aquí los datos con el mismo esquema que
publica el servidor MCP, y escribe en la página una llamada componente('<tipo>', [...]).
"""

from __future__ import annotations

import re
from typing import Any


class ErrorComponente(ValueError):
    """Datos de un componente que no cumplen su esquema."""


# ---------------------------------------------------------------- piezas de esquema

def T(desc: str = "", **kw: Any) -> dict[str, Any]:
    return {"type": "string", **({"description": desc} if desc else {}), **kw}


B = {"type": "boolean"}
ENLACE = {"type": "object", "properties": {"texto": T(), "url": T("http(s)://, /ruta, #ancla o ruta relativa")}, "required": ["texto", "url"]}
IMAGEN = T("ruta relativa (assets/img/x.jpg) o https://; si falta, se pone una imagen de ejemplo")
FECHA = T("AAAA-MM-DD", pattern=r"^\d{4}-\d{2}-\d{2}$")
CABEZA = {"antetitulo": T("rótulo pequeño encima del título, p. ej. «Servicios»"), "titulo": T(), "intro": T(),
          "ver_todo": ENLACE, "fondo_alt": B}


def OBJ(props: dict[str, Any], req: list[str] | None = None) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": req or []}


def LISTA(items: dict[str, Any], minimo: int = 0) -> dict[str, Any]:
    return {"type": "array", "items": items, **({"minItems": minimo} if minimo else {})}


def VARIANTE(*valores: str) -> dict[str, Any]:
    return {"type": "string", "enum": list(valores), "description": f"por defecto {valores[0]}"}


# ---------------------------------------------------------------- catálogo
# imagenes: (clave de lista, clave de imagen, variantes que la usan, motivo fijo) que se rellenan con imágenes de ejemplo si faltan.

CATALOGO: dict[str, dict[str, Any]] = {
    "cabecera": {
        "descripcion": "Barra superior fija con el nombre del sitio, menú (plegable en móvil) y un botón opcional.",
        "variantes": {"simple": "logo a la izquierda y menú a la derecha", "centrada": "logo y menú centrados"},
        "esquema": OBJ({"variante": VARIANTE("simple", "centrada"), "sitio": T("si falta, sitio.nombre"),
                        "logo": IMAGEN, "enlaces": LISTA(ENLACE), "boton": ENLACE,
                        "selector_modo": {"type": "boolean", "description": "botón de modo claro/oscuro (si falta, apariencia.selector_modo)"}}),
    },
    "portada": {
        "descripcion": "Portada (hero) grande al principio: titular, texto y botones.",
        "variantes": {"centrada": "degradado de la gama y texto centrado", "izquierda": "degradado y texto a la izquierda",
                      "dividida": "texto a un lado e imagen al otro", "imagen": "foto a pantalla completa con el texto encima",
                      "partida": "panel de color con el texto y foto a sangre al lado, de borde a borde"},
        "esquema": OBJ({"variante": VARIANTE("centrada", "izquierda", "dividida", "imagen", "partida"), "antetitulo": T(),
                        "insignia": T("aviso corto con un punto que late, p. ej. «Servicio 24 h · 365 días»"),
                        "titulo": T(), "destacado": T("palabra o frase del título que sale resaltada"),
                        "texto": T(), "imagen": IMAGEN, "alt": T(),
                        "botones": LISTA(ENLACE), "nota": T("línea pequeña bajo los botones, p. ej. «En 20 minutos en tu casa»")},
                       ["titulo"]),
        "imagenes": [(None, "imagen", ("dividida", "imagen", "partida"), None)],
    },
    "banner": {
        "descripcion": "Banner publicitario o de aviso.",
        "variantes": {"promocional": "bloque de color con imagen y botón", "franja": "franja fina de aviso (ponla antes de la cabecera)"},
        "esquema": OBJ({"variante": VARIANTE("promocional", "franja"), "titulo": T(), "texto": T(),
                        "imagen": IMAGEN, "alt": T(), "boton": ENLACE}, ["titulo"]),
        "imagenes": [(None, "imagen", ("promocional",), None)],
    },
    "noticias": {
        "descripcion": "Listado de noticias con imagen, categoría, fecha y resumen.",
        "variantes": {"rejilla": "tarjetas en columnas", "lista": "una debajo de otra con la imagen al lado",
                      "destacada": "la primera grande y el resto al lado (portada de periódico)",
                      "lateral": "imagen grande a un lado y texto al otro, alternando lados (revista)",
                      "fondo": "la imagen de fondo con el titular encima",
                      "deslizante": "fila que se desliza con el dedo o con flechas"},
        "esquema": OBJ({"variante": VARIANTE("rejilla", "lista", "destacada", "lateral", "fondo", "deslizante"), **CABEZA,
                        "elementos": LISTA(OBJ({"titulo": T(), "resumen": T(), "fecha": FECHA, "categoria": T(),
                                                "imagen": IMAGEN, "alt": T(), "url": T()}, ["titulo"]), 1),
                        "max": {"type": "integer", "minimum": 1, "description": "cuántas de la lista general 'noticias' mostrar"}}, ["elementos"]),
        "imagenes": [("elementos", "imagen", None, None)],
    },
    "articulo": {
        "descripcion": "Artículo completo para leer: categoría, titular, entradilla, autor, fecha, imagen con pie, párrafos y cita destacada.",
        "variantes": {},
        "esquema": OBJ({"categoria": T(), "titulo": T(), "entradilla": T(), "autor": T(), "fecha": FECHA,
                        "imagen": IMAGEN, "alt": T(), "pie_imagen": T(), "parrafos": LISTA(T(), 1),
                        "cita": OBJ({"texto": T(), "autor": T()}, ["texto"]),
                        "cita_tras": {"type": "integer", "description": "párrafo tras el que va la cita (por defecto 1)"}},
                       ["titulo", "parrafos"]),
        "imagenes": [(None, "imagen", None, None)],
    },
    "tarjetas": {
        "descripcion": "Rejilla de tarjetas para servicios, productos, artículos relacionados o planes de precios.",
        "variantes": {"imagen": "tarjeta con foto arriba", "icono": "tarjeta con icono o inicial (servicios, ventajas)",
                      "precio": "planes de precios con lista de ventajas y botón",
                      "servicio": "foto con un icono encima y enlace «Ver más →»",
                      "sobre-foto": "foto entera con el título encima y una flecha en la esquina",
                      "mosaico": "bento: bloques grandes y pequeños, con foto o de color"},
        "esquema": OBJ({"variante": VARIANTE("imagen", "icono", "precio", "servicio", "sobre-foto", "mosaico"), **CABEZA,
                        "enlace_texto": T("texto del enlace de cada tarjeta en la variante servicio (por defecto «Ver más»)"),
                        "elementos": LISTA(OBJ({"titulo": T(), "texto": T(), "imagen": IMAGEN, "alt": T(),
                                                "icono": T("nombre de icono (carrito, sobre, telefono, whatsapp, reloj, ubicacion, calendario, camion, escudo, estrella, herramienta, llave, chat, rayo, hoja, euro, check, camara, documento, personas, casa, corazon, grafico, codigo) o 1-2 caracteres"), "etiqueta": T(), "url": T(),
                                                "precio": T("p. ej. 29 €"), "periodo": T("p. ej. /mes"),
                                                "ventajas": LISTA(T()), "boton": ENLACE, "destacada": B}, ["titulo"]), 1)},
                       ["elementos"]),
        "imagenes": [("elementos", "imagen", ("imagen", "servicio", "sobre-foto", "mosaico"), None)],
    },
    "ventajas": {
        "descripcion": "Franja de ventajas con icono (24 horas, cobertura, garantía...); queda bien justo bajo la portada.",
        "variantes": {},
        "esquema": OBJ({"elementos": LISTA(OBJ({"icono": T("nombre de icono, como en tarjetas"), "titulo": T(), "texto": T(),
                                                 "url": T()}, ["titulo"]), 1)}, ["elementos"]),
    },
    "galeria": {
        "descripcion": "Galería de imágenes con visor a pantalla completa (flechas, Esc).",
        "variantes": {"rejilla": "cuadrados iguales", "mosaico": "tamaños variados, estilo revista",
                      "carrusel": "fila deslizable con el dedo o la rueda"},
        "esquema": OBJ({"variante": VARIANTE("rejilla", "mosaico", "carrusel"), **CABEZA,
                        "imagenes": LISTA(OBJ({"src": IMAGEN, "grande": T("versión grande opcional"),
                                               "alt": T(), "pie": T()}, ["alt"]), 1),
                        "max": {"type": "integer", "minimum": 1, "description": "cuántas de la lista general 'galeria' mostrar"}}, ["imagenes"]),
        "imagenes": [("imagenes", "src", None, None)],
    },
    "testimonios": {
        "descripcion": "Opiniones de clientes o usuarios con nombre, cargo y foto opcional.",
        "variantes": {},
        "esquema": OBJ({**CABEZA, "elementos": LISTA(OBJ({"texto": T(), "nombre": T(), "cargo": T(), "foto": IMAGEN},
                                                         ["texto", "nombre"]), 1)}, ["elementos"]),
    },
    "cifras": {
        "descripcion": "Cifras destacadas (años, clientes, premios...).",
        "variantes": {},
        "esquema": OBJ({**CABEZA, "elementos": LISTA(OBJ({"valor": T(), "texto": T()}, ["valor", "texto"]), 1)}, ["elementos"]),
    },
    "faq": {
        "descripcion": "Preguntas frecuentes plegables.",
        "variantes": {"lista": "una columna de preguntas", "dos-columnas": "título a la izquierda y preguntas en tarjetas a la derecha"},
        "esquema": OBJ({"variante": VARIANTE("lista", "dos-columnas"), **CABEZA, "elementos": LISTA(OBJ({"pregunta": T(), "respuesta": T()}, ["pregunta", "respuesta"]), 1)},
                       ["elementos"]),
    },
    "llamada": {
        "descripcion": "Llamada a la acción: titular, texto y uno o dos botones (tel:, mailto: y WhatsApp llevan icono).",
        "variantes": {"suave": "bloque centrado con fondo suave", "oscura": "franja oscura de lado a lado, texto a un lado y botones al otro"},
        "esquema": OBJ({"variante": VARIANTE("suave", "oscura"), "titulo": T(), "texto": T(), "boton": ENLACE, "boton2": ENLACE},
                       ["titulo"]),
    },
    "zonas": {
        "descripcion": "Zonas a las que das servicio (salen de sitio.alcance si no pones otras): ayuda al SEO local.",
        "variantes": {"lista": "lista con chincheta y flecha", "etiquetas": "etiquetas en varias filas"},
        "esquema": OBJ({"variante": VARIANTE("lista", "etiquetas"), **CABEZA, "texto": T(), "imagen": IMAGEN, "alt": T(),
                        "elementos": LISTA(OBJ({"nombre": T(), "url": T()}, ["nombre"]), 1), "boton": ENLACE}, ["elementos"]),
        "imagenes": [(None, "imagen", None, None)],
    },
    "texto": {
        "descripcion": "Sección de texto plano con título opcional.",
        "variantes": {},
        "esquema": OBJ({"titulo": T(), "fondo_alt": B, "parrafos": LISTA(T(), 1)}, ["parrafos"]),
    },
    "formulario": {
        "descripcion": "Formulario por POST con CSRF y validación en el servidor; guarda los envíos válidos en datos/.",
        "variantes": {},
        "esquema": OBJ({**CABEZA, "boton": T(), "mensaje_ok": T(),
                        "campos": LISTA(OBJ({"nombre": T("minúsculas, números y _", pattern=r"^[a-z][a-z0-9_]{0,40}$"),
                                             "etiqueta": T(),
                                             "tipo": {"type": "string", "enum": ["text", "email", "tel", "number", "date", "textarea", "select"]},
                                             "obligatorio": B, "max": {"type": "integer", "minimum": 1},
                                             "opciones": LISTA(T())}, ["nombre", "etiqueta"]), 1)}, ["campos"]),
    },
    "tabla": {
        "descripcion": "Tabla de datos con cabecera de columnas.",
        "variantes": {},
        "esquema": OBJ({**CABEZA, "columnas": LISTA(T(), 1), "filas": LISTA({"type": "array", "items": {"type": ["string", "number"]}}),
                        "texto_vacia": T()}, ["columnas"]),
    },
    "productos": {
        "descripcion": "Productos de tienda online: foto, nombre, precio (y precio anterior), etiqueta, valoración y botón de añadir.",
        "variantes": {"rejilla": "tarjetas en columnas", "compacta": "foto al lado, para listados largos",
                      "escaparate": "fotos grandes verticales sin caja, estilo boutique"},
        "esquema": OBJ({"variante": VARIANTE("rejilla", "compacta", "escaparate"), **CABEZA, "moneda": T("por defecto €"),
                        "elementos": LISTA(OBJ({"nombre": T(), "descripcion": T(), "precio": {"type": "number"},
                                                "precio_anterior": {"type": "number"}, "etiqueta": T("p. ej. Oferta, Nuevo"),
                                                "valoracion": {"type": "number", "description": "0 a 5"},
                                                "opiniones": {"type": "integer"}, "imagen": IMAGEN, "alt": T(), "url": T(),
                                                "boton": T("texto del botón, por defecto Añadir")}, ["nombre", "precio"]), 1)},
                       ["elementos"]),
        "imagenes": [("elementos", "imagen", None, "producto")],
    },
    "categorias": {
        "descripcion": "Categorías o secciones del sitio, como mosaico de fotos o como fila de botones.",
        "variantes": {"imagen": "fotos con el nombre encima", "chips": "botones redondeados en una fila"},
        "esquema": OBJ({"variante": VARIANTE("imagen", "chips"), **CABEZA,
                        "elementos": LISTA(OBJ({"nombre": T(), "detalle": T(), "url": T(), "imagen": IMAGEN, "alt": T()}, ["nombre"]), 1)},
                       ["elementos"]),
        "imagenes": [("elementos", "imagen", ("imagen",), None)],
    },
    "presupuesto": {
        "descripcion": "Configurador de presupuesto: el cliente marca servicios o indica cantidades, ve el total con IVA al momento y lo envía con sus datos. El servidor recalcula el total con sus propios precios.",
        "variantes": {},
        "esquema": OBJ({**CABEZA, "moneda": T(), "iva": {"type": "number", "description": "porcentaje, por defecto 21"},
                        "nota": T("aclaración bajo el total"), "boton": T(), "mensaje_ok": T(),
                        "opciones": LISTA(OBJ({"campo": T("minúsculas, números y _", pattern=r"^[a-z][a-z0-9_]{0,40}$"),
                                               "nombre": T(), "descripcion": T(), "precio": {"type": "number", "minimum": 0},
                                               "unidad": T("p. ej. m², hora, persona"),
                                               "tipo": {"type": "string", "enum": ["casilla", "cantidad"]},
                                               "max": {"type": "integer", "minimum": 1}}, ["campo", "nombre", "precio"]), 1),
                        "campos": LISTA(OBJ({"nombre": T(pattern=r"^[a-z][a-z0-9_]{0,40}$"), "etiqueta": T(),
                                             "tipo": {"type": "string", "enum": ["text", "email", "tel", "date", "textarea"]},
                                             "obligatorio": B, "max": {"type": "integer", "minimum": 1}}, ["nombre", "etiqueta"]))},
                       ["opciones"]),
    },
    "pasos": {
        "descripcion": "Cómo funciona: pasos numerados con icono opcional.",
        "variantes": {},
        "esquema": OBJ({**CABEZA, "elementos": LISTA(OBJ({"titulo": T(), "texto": T(), "icono": T("nombre de icono, ver iconos")},
                                                         ["titulo"]), 2)}, ["elementos"]),
    },
    "contacto": {
        "descripcion": "Datos del negocio: dirección, teléfono, correo, horario, mapa con «Cómo llegar» e imagen del local.",
        "variantes": {},
        "esquema": OBJ({**CABEZA, "direccion": T(), "localidad": T(), "telefono": T(), "correo": T(),
                        "mapa": {"type": "boolean", "description": "mapa y botón «Cómo llegar» (por defecto, sí si hay "
                                 "dirección); con latitud y longitud usa OpenStreetMap, si no, Google Maps. Por RGPD "
                                 "no se carga hasta que el visitante pulsa «Ver mapa»"},
                        "latitud": {"type": "number"}, "longitud": {"type": "number"},
                        "horario": LISTA(OBJ({"dias": T(), "horas": T(),
                                              "schema": T("para buscadores, p. ej. Mo-Fr 09:00-14:00")}, ["dias", "horas"])),
                        "imagen": IMAGEN, "alt": T(), "boton": ENLACE}),
        "imagenes": [(None, "imagen", None, "interior")],
    },
    "logos": {
        "descripcion": "Franja de clientes, marcas o medios (con logotipo o solo el nombre).",
        "variantes": {},
        "esquema": OBJ({"titulo": T(), "elementos": LISTA(OBJ({"nombre": T(), "imagen": T()}, ["nombre"]), 1)}, ["elementos"]),
    },
    "pie": {
        "descripcion": "Pie de página.",
        "variantes": {"simple": "una línea de texto", "columnas": "columnas de enlaces y la línea legal"},
        "esquema": OBJ({"variante": VARIANTE("simple", "columnas"), "sitio": T("si falta, sitio.nombre"), "texto": T(),
                        "columnas": LISTA(OBJ({"titulo": T(), "enlaces": LISTA(ENLACE)}, ["titulo"])),
                        "contacto": OBJ({"telefono": T(), "whatsapp": T(), "correo": T(), "direccion": T()}),
                        "redes": LISTA(ENLACE),
                        "flotante": {"type": "boolean", "description": "botón fijo abajo a la derecha para escribir por "
                                     "WhatsApp (contacto.whatsapp) o llamar (contacto.telefono)"}}),
    },
}


# ---------------------------------------------------------------- validador mínimo de esquemas

_TIPOS = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


def _es(valor: Any, tipo: str) -> bool:
    if tipo in ("integer", "number") and isinstance(valor, bool):
        return False
    return isinstance(valor, _TIPOS[tipo])


def validar(valor: Any, esq: dict[str, Any], ruta: str = "") -> None:
    """Comprueba tipo, enum, pattern, required, propiedades conocidas, items y mínimos."""
    tipos = esq.get("type")
    tipos = tipos if isinstance(tipos, list) else [tipos] if tipos else []
    if tipos and not any(_es(valor, t) for t in tipos):
        raise ErrorComponente(f"{ruta or 'valor'}: se esperaba {' o '.join(tipos)}")
    if "enum" in esq and valor not in esq["enum"]:
        raise ErrorComponente(f"{ruta}: {valor!r} no es válido; usa {', '.join(esq['enum'])}")
    if "pattern" in esq and isinstance(valor, str) and not re.match(esq["pattern"], valor):
        raise ErrorComponente(f"{ruta}: {valor!r} no tiene el formato esperado ({esq.get('description', esq['pattern'])})")
    if "minimum" in esq and valor < esq["minimum"]:
        raise ErrorComponente(f"{ruta}: mínimo {esq['minimum']}")
    if isinstance(valor, dict) and "properties" in esq:
        for clave in esq.get("required", []):
            if clave not in valor or valor[clave] in ("", None, []):
                raise ErrorComponente(f"{ruta + '.' if ruta else ''}{clave}: falta")
        for clave, v in valor.items():
            if clave not in esq["properties"]:
                raise ErrorComponente(f"{ruta + '.' if ruta else ''}{clave}: no existe en este componente; "
                                      f"las claves son {', '.join(esq['properties'])}")
            validar(v, esq["properties"][clave], f"{ruta + '.' if ruta else ''}{clave}")
    if isinstance(valor, list):
        if len(valor) < esq.get("minItems", 0):
            raise ErrorComponente(f"{ruta}: necesita al menos {esq['minItems']} elemento(s)")
        if "items" in esq:
            for i, v in enumerate(valor):
                validar(v, esq["items"], f"{ruta}[{i}]")


def catalogo_publico() -> list[dict[str, Any]]:
    """Lo que ve el agente: tipo, descripción, variantes y esquema."""
    return [
        {"tipo": tipo, "descripcion": c["descripcion"], "variantes": c["variantes"], "datos": c["esquema"]}
        for tipo, c in CATALOGO.items()
    ]
