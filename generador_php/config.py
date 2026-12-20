"""El JSON de configuración de la web (config/sitio.json, fuera de public/).

Es lo único que se edita para cambiar la web: datos del negocio, contacto, menú, redes,
noticias, galería, estilo, gama y las secciones de cada página. Las páginas PHP lo leen en
cada petición (src/web.php). Este módulo lo construye, lo valida y publica su esquema.
Las reglas de aplicar_defectos() son las mismas que con_datos_del_sitio() en web.php.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from .componentes import CATALOGO, ENLACE, IMAGEN, LISTA, OBJ, T, ErrorComponente, validar
from .recetas import ESTILOS, GAMAS

VERSION = 1
TIPOS_NEGOCIO = ["Organization", "LocalBusiness", "Store", "OnlineStore", "Restaurant", "Bakery", "CafeOrCoffeeShop",
                 "BeautySalon", "HairSalon", "BookStore", "JewelryStore", "ToyStore", "HardwareStore", "ClothingStore",
                 "ProfessionalService", "AccountingService", "LegalService", "HomeAndConstructionBusiness",
                 "FoodEstablishment", "NewsMediaOrganization", "EducationalOrganization", "MedicalBusiness",
                 "LodgingBusiness", "SportsActivityLocation", "AutomotiveBusiness", "TravelAgency"]
# Lo que ve el diseñador en el editor: el tipo solo sirve a los buscadores (schema.org), no cambia el aspecto.
TIPOS_NEGOCIO_ES = {
    "Organization": "Empresa u organización sin local al público", "LocalBusiness": "Negocio local (otro)",
    "Store": "Tienda física", "OnlineStore": "Tienda online", "Restaurant": "Restaurante", "Bakery": "Panadería o pastelería",
    "CafeOrCoffeeShop": "Cafetería", "BeautySalon": "Centro de estética", "HairSalon": "Peluquería",
    "BookStore": "Librería", "JewelryStore": "Joyería", "ToyStore": "Juguetería", "HardwareStore": "Ferretería",
    "ClothingStore": "Tienda de ropa", "ProfessionalService": "Servicios profesionales",
    "AccountingService": "Asesoría o gestoría", "LegalService": "Abogados", "HomeAndConstructionBusiness": "Reformas y construcción",
    "FoodEstablishment": "Comida y bebida (otro)", "NewsMediaOrganization": "Medio de comunicación",
    "EducationalOrganization": "Academia o centro educativo", "MedicalBusiness": "Clínica o consulta médica",
    "LodgingBusiness": "Alojamiento (hotel, casa rural)", "SportsActivityLocation": "Gimnasio o centro deportivo",
    "AutomotiveBusiness": "Taller o concesionario", "TravelAgency": "Agencia de viajes",
}
assert set(TIPOS_NEGOCIO_ES) == set(TIPOS_NEGOCIO)

NOMBRE_PAGINA = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")
NOMBRE_CAMPO = re.compile(r"^[a-z][a-z0-9_]{0,40}$")

NOTICIA = CATALOGO["noticias"]["esquema"]["properties"]["elementos"]["items"]
FOTO = CATALOGO["galeria"]["esquema"]["properties"]["imagenes"]["items"]
HORARIO = CATALOGO["contacto"]["esquema"]["properties"]["horario"]
FECHA_ART = NOTICIA["properties"]["fecha"]

# SEO geográfico: a quién va dirigida la web. Cambia la ficha schema.org (areaServed, geo), las etiquetas geo
# y los avisos de revisar_seo (palabras clave con la zona, ficha de negocio local...).
NIVELES_ALCANCE = ["local", "comarcal", "provincial", "regional", "nacional", "internacional"]
NIVELES_ALCANCE_ES = {"local": "Local (una ciudad o pueblo)", "comarcal": "Comarcal (varios pueblos cercanos)",
                      "provincial": "Provincial", "regional": "Regional (comunidad autónoma)",
                      "nacional": "Nacional (todo el país)", "internacional": "Internacional (varios países)"}
ALCANCE = OBJ({
    "nivel": {"type": "string", "enum": NIVELES_ALCANCE, "x-etiquetas": NIVELES_ALCANCE_ES,
              "description": "hasta dónde quieres salir en Google: cambia la ficha para buscadores y los consejos de SEO"},
    "zona": T("el sitio principal: la ciudad, la comarca, la provincia, la comunidad o el país (p. ej. Huesca)"),
    "zonas": LISTA(T(), ),
    "paises": LISTA(T()),
    "codigo_region": T("código ISO de la provincia o comunidad, p. ej. ES-HU (Huesca) o ES-AR (Aragón); opcional",
                       pattern=r"^([A-Z]{2}(-[A-Z0-9]{1,3})?)?$"),
    "latitud": {"type": "number", "minimum": -90, "maximum": 90, "description": "del local, para mapas (opcional)"},
    "longitud": {"type": "number", "minimum": -180, "maximum": 180, "description": "del local, para mapas (opcional)"},
})
ALCANCE["properties"]["zonas"]["description"] = "otras localidades o zonas a las que das servicio"
ALCANCE["properties"]["paises"]["description"] = "países a los que te diriges (internacional)"

# Datos de una sección que, si faltan, salen de los datos generales del sitio.
DEFECTOS: dict[str, tuple[str, ...]] = {
    "cabecera": ("sitio", "logo", "enlaces"),
    "portada": ("titulo", "texto"),
    "noticias": ("elementos",),
    "galeria": ("imagenes",),
    "contacto": ("direccion", "localidad", "telefono", "correo", "horario", "imagen"),
    "zonas": ("elementos",),
    "pie": ("sitio", "texto", "contacto", "redes"),
}

BLOQUES: dict[str, Any] = {
    "$schema": T("ruta al esquema, para que el editor ayude al escribir"),
    "version": {"type": "integer", "enum": [VERSION]},
    "sitio": OBJ({
        "nombre": T("nombre del negocio o de la web; sale en la cabecera y el pie"),
        "titulo": T("título de la pestaña y titular de la portada si no lleva otro"),
        "descripcion": T("de qué va el proyecto; sale en la portada y en buscadores"),
        "idioma": T("código de idioma, por defecto es"),
        "logo": IMAGEN,
        "url": T("dirección pública de la web, https://midominio.es (para canónicas, sitemap y redes)",
                 pattern=r"^(https?://[^\s\"<>]+)?$"),
        "imagen_social": T("imagen al compartir en redes, 1200x630 (assets/img/social.jpg)"),
        "favicon": T("icono de la pestaña (assets/img/logo/favicon.png)"),
        "tipo": {"type": "string", "enum": TIPOS_NEGOCIO, "description": "tipo schema.org del negocio, para buscadores"},
        "rango_precios": T("para la ficha del negocio en buscadores: €, €€, €€€"),
        "alcance": ALCANCE,
    }, ["nombre"]),
    "contacto": OBJ({
        "telefono": T(), "whatsapp": T("número de WhatsApp con prefijo, p. ej. +34 600 000 000"),
        "correo": T(), "direccion": T("calle y número"), "localidad": T(), "codigo_postal": T(),
        "provincia": T(), "pais": T("código de país, por defecto ES"), "horario": HORARIO,
        "imagen": T("foto del local o plano (opcional)"),
    }),
    "redes": LISTA(ENLACE),
    "menu": LISTA(ENLACE),
    "apariencia": OBJ({
        "estilo": {"type": "string", "enum": list(ESTILOS)},
        "gama": {"type": "string", "enum": list(GAMAS)},
        "modo": {"type": "string", "enum": ["auto", "claro", "oscuro"], "description": "auto sigue al sistema"},
        "relieve": {"type": "string", "enum": ["plano", "suave", "intenso"],
                    "description": "suave (por defecto): fondos alternos entre secciones y portada con luces; "
                                   "intenso: más contraste y trama; plano: sin nada de eso"},
        "separador": {"type": "string", "enum": ["ninguno", "curva", "diagonal", "onda", "zigzag"],
                      "description": "forma del borde de las secciones con fondo; por defecto, la del estilo"},
        "selector_modo": {"type": "boolean", "description": "botón en la cabecera para cambiar entre modo claro y oscuro"},
        "movimiento": {"type": "string", "enum": ["suave", "ninguno"],
                       "description": "suave (por defecto): la portada entra al cargar y las secciones aparecen al "
                                      "llegar a ellas; ninguno: todo quieto"},
    }),
    "noticias": LISTA(NOTICIA),
    "articulos": LISTA(OBJ({
        "slug": T("nombre del fichero sin .html", pattern=r"^[a-z0-9][a-z0-9-]{2,80}$"),
        "archivo": T("contenido/articulos/<slug>.html", pattern=r"^contenido/articulos/[a-z0-9][a-z0-9-]{2,80}\.html$"),
        "titulo": T(), "resumen": T(), "fecha": FECHA_ART, "autor": T(), "categoria": T(), "imagen": IMAGEN, "alt": T(),
        "palabra_clave": T(),
    }, ["slug", "archivo", "titulo", "resumen", "fecha"])),
    "galeria": LISTA(FOTO),
    "paginas": {"type": "object", "description": "clave = nombre del archivo en public/ (index, contacto...)"},
}
OBLIGATORIOS = ["version", "sitio", "paginas"]
PAGINA = OBJ({
    "titulo": T("título para buscadores, hasta 60 caracteres"),
    "descripcion": T("resumen para buscadores, entre 70 y 160 caracteres"),
    "palabra_clave": T("lo que buscaría un cliente para llegar aquí, p. ej. 'panadería en Huesca'"),
    "imagen": T("imagen al compartir esta página en redes"),
    "indexar": {"type": "boolean", "description": "false para que los buscadores no la muestren (aviso legal, gracias...)"},
    "secciones": LISTA({"type": "object"}, 1),
}, ["secciones"])


class ErrorConfig(ValueError):
    """config/sitio.json no cumple el estándar."""


def _vacio(d: dict[str, Any], k: str) -> bool:
    return d.get(k) in (None, "", [], {})


def aplicar_defectos(tipo: str, d: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    """Completa una sección con los datos generales, sin pisar los suyos."""
    d = copy.deepcopy(d)
    sitio, contacto = cfg.get("sitio") or {}, cfg.get("contacto") or {}
    poner = lambda k, v: d.__setitem__(k, v) if _vacio(d, k) and v not in (None, "", [], {}) else None  # noqa: E731
    if tipo == "cabecera":
        poner("sitio", sitio.get("nombre"))
        poner("logo", sitio.get("logo"))
        poner("enlaces", cfg.get("menu"))
        if "selector_modo" not in d and (cfg.get("apariencia") or {}).get("selector_modo"):
            d["selector_modo"] = True
    elif tipo == "portada":
        poner("titulo", sitio.get("titulo") or sitio.get("nombre"))
        poner("texto", sitio.get("descripcion"))
    elif tipo in ("noticias", "galeria"):
        clave = "elementos" if tipo == "noticias" else "imagenes"
        todo = cfg.get(tipo) or []
        poner(clave, todo[: d["max"]] if d.get("max") else todo)
    elif tipo == "contacto":
        for k in DEFECTOS["contacto"]:
            poner(k, contacto.get(k))
        alcance = sitio.get("alcance") or {}
        if _vacio(d, "latitud") and _vacio(d, "longitud"):
            poner("latitud", alcance.get("latitud"))
            poner("longitud", alcance.get("longitud"))
    elif tipo == "zonas":
        alcance = sitio.get("alcance") or {}
        nombres = [alcance.get("zona") or contacto.get("localidad"), *(alcance.get("zonas") or [])]
        poner("elementos", [{"nombre": n} for n in nombres if isinstance(n, str) and n.strip()])
    elif tipo == "pie":
        poner("sitio", sitio.get("nombre"))
        poner("texto", f"© {sitio.get('nombre', '')}")
        poner("contacto", {k: contacto[k] for k in ("telefono", "whatsapp", "correo", "direccion") if contacto.get(k)})
        poner("redes", cfg.get("redes"))
    return d


def _validar_formulario(donde: str, d: dict[str, Any]) -> None:
    vistos: set[str] = set()
    for c in d.get("campos", []):
        if not NOMBRE_CAMPO.match(c["nombre"]):
            raise ErrorConfig(f"{donde}: nombre de campo no válido {c['nombre']!r} (minúsculas, números y _)")
        if c["nombre"] in vistos:
            raise ErrorConfig(f"{donde}: campo repetido {c['nombre']}")
        if c.get("tipo") == "select" and not c.get("opciones"):
            raise ErrorConfig(f"{donde}: el campo {c['nombre']} es select y no tiene opciones")
        vistos.add(c["nombre"])
    for o in d.get("opciones", []):
        if not NOMBRE_CAMPO.match(o["campo"]) or o["campo"] in vistos:
            raise ErrorConfig(f"{donde}: opción {o['campo']!r} repetida o con nombre no válido")
        vistos.add(o["campo"])


def validar_config(cfg: Any, propios: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Comprueba el JSON entero. Devuelve el mismo objeto o lanza ErrorConfig con la ruta del fallo.

    propios: componentes propios del proyecto (propios.cargar_propios), que se admiten como tipos de sección.
    """
    catalogo = {**CATALOGO, **(propios or {})}
    if not isinstance(cfg, dict):
        raise ErrorConfig("la configuración tiene que ser un objeto JSON")
    try:
        validar(cfg, {"type": "object", "properties": BLOQUES, "required": OBLIGATORIOS})
    except ErrorComponente as err:
        raise ErrorConfig(str(err)) from err
    if not cfg["paginas"]:
        raise ErrorConfig("paginas: hace falta al menos una (index)")
    for nombre, pagina in cfg["paginas"].items():
        donde = f"paginas.{nombre}"
        if not NOMBRE_PAGINA.match(nombre):
            raise ErrorConfig(f"{donde}: nombre no válido (minúsculas, números y guiones)")
        try:
            validar(pagina, PAGINA, donde)
        except ErrorComponente as err:
            raise ErrorConfig(str(err)) from err
        for i, s in enumerate(pagina["secciones"]):
            ds = f"{donde}.secciones[{i}]"
            tipo = s.get("tipo")
            if tipo not in catalogo:
                raise ErrorConfig(f"{ds}: tipo desconocido {tipo!r}; los que hay: {', '.join(catalogo)} "
                                  "(o créalo como componente propio)")
            d = aplicar_defectos(tipo, {k: v for k, v in s.items() if k != "tipo"}, cfg)
            try:
                validar(d, catalogo[tipo]["esquema"], f"{ds} ({tipo})")
            except ErrorComponente as err:
                pista = ""
                if tipo in ("noticias", "galeria"):
                    pista = f" (o añade elementos a la lista general '{tipo}')"
                raise ErrorConfig(f"{err}{pista}") from err
            if tipo in ("formulario", "presupuesto"):
                _validar_formulario(ds, d)
    return cfg


def esquema_json(propios: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """JSON Schema de config/sitio.json para que VS Code y otros editores completen y avisen."""
    catalogo = {**CATALOGO, **(propios or {})}
    secciones = []
    for tipo, c in catalogo.items():
        esq = copy.deepcopy(c["esquema"])
        esq["properties"] = {"tipo": {"const": tipo}, **esq["properties"]}
        esq["required"] = ["tipo"] + [r for r in esq.get("required", []) if r not in DEFECTOS.get(tipo, ())]
        esq["additionalProperties"] = False
        esq["description"] = c["descripcion"]
        secciones.append({"if": {"properties": {"tipo": {"const": tipo}}}, "then": esq})
    pagina = copy.deepcopy(PAGINA)
    pagina["properties"]["secciones"]["items"] = {
        "type": "object", "required": ["tipo"],
        "properties": {"tipo": {"enum": list(catalogo)}}, "allOf": secciones,
    }
    bloques = copy.deepcopy(BLOQUES)
    bloques["paginas"]["additionalProperties"] = pagina
    bloques["paginas"]["propertyNames"] = {"pattern": NOMBRE_PAGINA.pattern}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Configuración de la web (GeneradorWeb)",
        "type": "object", "properties": bloques, "required": OBLIGATORIOS, "additionalProperties": False,
    }


def nueva_config(contexto: dict[str, Any], estilo: str, gama: str, datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Esqueleto de config/sitio.json a partir del contexto y de los datos generales que se tengan."""
    datos = copy.deepcopy(datos or {})
    sitio = {"nombre": contexto["sitio"], "titulo": contexto["sitio"], "descripcion": contexto["descripcion"],
             "idioma": contexto.get("idioma") or "es", "logo": "", "url": "", "imagen_social": "", "favicon": "",
             "tipo": "Organization"}
    sitio.update(datos.pop("sitio", {}) or {})
    cfg: dict[str, Any] = {
        "$schema": "./sitio.schema.json",
        "version": VERSION,
        "sitio": sitio,
        "contacto": {"telefono": "", "correo": "", "direccion": "", "localidad": "", "codigo_postal": "",
                     "provincia": "", "pais": "ES", "horario": []},
        "redes": [],
        "menu": [],
        "apariencia": {"estilo": estilo, "gama": gama, "modo": "auto"},
        "noticias": [],
        "galeria": [],
        "paginas": {},
    }
    cfg["contacto"].update(datos.pop("contacto", {}) or {})
    for k in ("redes", "menu", "noticias", "galeria"):
        if datos.get(k):
            cfg[k] = datos.pop(k)
    if datos:
        raise ErrorConfig(f"datos: claves desconocidas {', '.join(datos)}; usa sitio, contacto, redes, menu, noticias, galeria")
    return cfg


def subir_datos_generales(cfg: dict[str, Any], secciones: list[dict[str, Any]]) -> None:
    """Pasa a los bloques generales lo que es del sitio: menú, contacto, noticias y fotos de la galería.

    Así se editan en un solo sitio. La sección queda sin esos datos y los toma de ahí al pintarse.
    """
    for s in secciones:
        tipo = s["tipo"]
        if tipo == "cabecera" and s.get("enlaces") and (not cfg["menu"] or cfg["menu"] == s["enlaces"]):
            cfg["menu"] = s.pop("enlaces")
        elif tipo in ("noticias", "galeria"):
            clave = "elementos" if tipo == "noticias" else "imagenes"
            if s.get(clave) and not cfg[tipo]:
                cfg[tipo] = s.pop(clave)
        elif tipo == "contacto":
            for k in DEFECTOS["contacto"]:
                if s.get(k) and _vacio(cfg["contacto"], k):
                    cfg["contacto"][k] = s.pop(k)
                elif s.get(k) == cfg["contacto"].get(k):
                    s.pop(k, None)
        elif tipo in ("cabecera", "pie") and s.get("sitio") == cfg["sitio"]["nombre"]:
            s.pop("sitio")


def usa(cfg: dict[str, Any]) -> set[str]:
    """Tipos de sección que usa alguna página."""
    return {s["tipo"] for p in cfg["paginas"].values() for s in p["secciones"]}


__all__ = ["ErrorConfig", "VERSION", "aplicar_defectos", "esquema_json", "nueva_config", "subir_datos_generales",
           "usa", "validar_config"]
