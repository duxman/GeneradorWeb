"""Revisión de SEO y posicionamiento de config/sitio.json.

No bloquea nada: devuelve avisos ordenados por importancia para que la persona los corrija en el JSON.
Lo técnico (canónicas, Open Graph, datos estructurados, sitemap, robots, un h1 por página) ya lo pone src/web.php.
"""

from __future__ import annotations

import json
import unicodedata
from typing import Any

LOCALES = {"LocalBusiness", "Store", "Restaurant", "Bakery", "CafeOrCoffeeShop", "BeautySalon", "HairSalon", "BookStore",
           "JewelryStore", "ToyStore", "HardwareStore", "ClothingStore", "ProfessionalService", "AccountingService",
           "LegalService", "HomeAndConstructionBusiness", "FoodEstablishment", "MedicalBusiness", "LodgingBusiness",
           "SportsActivityLocation", "AutomotiveBusiness", "TravelAgency"}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return " ".join(t.split())


def _titulo(pagina: dict[str, Any], sitio: dict[str, Any]) -> str:
    t = pagina.get("titulo") or sitio.get("titulo") or sitio.get("nombre", "")
    nombre = sitio.get("nombre", "")
    return t if not nombre or _norm(nombre) in _norm(t) else f"{t} · {nombre}"


def _h1(pagina: dict[str, Any], sitio: dict[str, Any]) -> str:
    for s in pagina["secciones"]:
        if s["tipo"] == "portada":
            return s.get("titulo") or sitio.get("titulo") or sitio.get("nombre", "")
        if s["tipo"] == "articulo":
            return s.get("titulo", "")
    return pagina.get("titulo", "")


def _texto(pagina: dict[str, Any]) -> str:
    return json.dumps(pagina["secciones"], ensure_ascii=False)


CERCANOS = ("local", "comarcal", "provincial", "regional")


def _avisos_alcance(nivel: str, zona: str, alcance: dict[str, Any], sitio: dict[str, Any],
                    contacto: dict[str, Any], cfg: dict[str, Any]) -> list[str]:
    """Consejos según hasta dónde quiere posicionarse la web (sitio.alcance.nivel)."""
    av: list[str] = []
    if not nivel:
        return ["sitio.alcance.nivel: di si la web va dirigida a tu ciudad, comarca, provincia, comunidad, a todo el país "
                "o a varios países; cambia la ficha para buscadores y lo que conviene poner en títulos y palabras clave."]
    paginas = {n: p for n, p in (cfg.get("paginas") or {}).items() if p.get("indexar") is not False}
    claves = [_norm(p.get("palabra_clave", "")) for p in paginas.values()]
    if nivel in CERCANOS:
        if not zona:
            av.append(f"sitio.alcance.zona: con alcance {nivel}, indica la zona (ciudad, comarca, provincia o comunidad).")
        elif not any(_norm(zona) in k for k in claves):
            av.append(f"palabra_clave: con alcance {nivel}, incluye la zona en la palabra clave de la portada y de las "
                      f"páginas de servicios (p. ej. «<lo que haces> en {zona}»).")
        if nivel in ("local", "comarcal") and sitio.get("tipo", "Organization") in ("Organization", "OnlineStore"):
            av.append("sitio.tipo: para salir en Google Maps y en el «paquete local», elige el tipo de negocio local que "
                      "corresponda y crea o reclama tu ficha de Google Business Profile con los mismos datos que la web.")
        if nivel in ("comarcal", "provincial", "regional") and not alcance.get("zonas"):
            av.append("sitio.alcance.zonas: añade las localidades o zonas principales a las que das servicio; salen en la "
                      "ficha para buscadores (areaServed). Si son importantes, dedica a las principales una página propia "
                      "con contenido de verdad para esa zona, no copias cambiando el nombre.")
        if nivel in ("provincial", "regional") and not alcance.get("codigo_region"):
            av.append("sitio.alcance.codigo_region: pon el código de la provincia o comunidad (p. ej. ES-HU o ES-AR).")
        if nivel == "local" and contacto.get("direccion") and not (alcance.get("latitud") and alcance.get("longitud")):
            av.append("sitio.alcance.latitud/longitud: las coordenadas del local ayudan a los mapas (opcional).")
    elif nivel == "nacional":
        if zona and any(_norm(zona) in k for k in claves) and len(paginas) > 1:
            av.append(f"palabra_clave: con alcance nacional no limites las palabras clave a «{zona}»; usa la zona solo en la "
                      "página de contacto o en páginas de delegaciones.")
        if not cfg.get("articulos"):
            av.append("articulos: a nivel nacional se compite por contenido; publica artículos útiles sobre lo que busca tu cliente.")
    elif nivel == "internacional":
        if not alcance.get("paises"):
            av.append("sitio.alcance.paises: indica a qué países te diriges; salen en la ficha para buscadores.")
        av.append("Alcance internacional: cada idioma necesita su propia versión de la web (con hreflang). GeneradorWeb crea "
                  "una web por idioma; avísame si quieres preparar otra en otro idioma.")
    return av


def revisar_seo(cfg: dict[str, Any]) -> list[str]:
    """Avisos de SEO y posicionamiento, de más a menos importantes."""
    av: list[str] = []
    sitio, contacto = cfg.get("sitio", {}), cfg.get("contacto", {})
    if not sitio.get("url"):
        av.append("sitio.url: pon la dirección pública (https://...). Sin ella no hay canónicas, sitemap.xml ni enlaces para redes.")
    elif sitio["url"].startswith("http://"):
        av.append("sitio.url: usa https://; los buscadores lo prefieren.")
    if not sitio.get("descripcion"):
        av.append("sitio.descripcion: describe el negocio en una o dos frases; es la descripción por defecto.")
    tipo = sitio.get("tipo", "Organization")
    alcance = sitio.get("alcance") or {}
    nivel, zona = alcance.get("nivel", ""), (alcance.get("zona") or contacto.get("localidad") or "").strip()
    av += _avisos_alcance(nivel, zona, alcance, sitio, contacto, cfg)
    if tipo == "Organization" and nivel in ("", "provincial", "regional") and (contacto.get("direccion") or contacto.get("telefono")):
        av.append("sitio.tipo: si atiendes en un local o una zona, usa LocalBusiness o uno más concreto (Bakery, Store...) "
                  "para salir en búsquedas locales y en mapas.")
    if tipo in LOCALES:
        for k in ("direccion", "localidad", "codigo_postal", "telefono"):
            if not contacto.get(k):
                av.append(f"contacto.{k}: un negocio local necesita nombre, dirección y teléfono completos e iguales "
                          "en la web, en Google Business Profile y en los directorios.")
                break
        if contacto.get("horario") and not all(h.get("schema") for h in contacto["horario"]):
            av.append("contacto.horario: añade 'schema' a cada horario (p. ej. \"Mo-Sa 07:30-14:00\") para que los buscadores lo entiendan.")
    if not sitio.get("imagen_social") and not sitio.get("logo"):
        av.append("sitio.imagen_social: añade una imagen de 1200x630 para cuando se comparta la web en redes.")
    if not cfg.get("redes"):
        av.append("redes: enlazar los perfiles del negocio ayuda a que los buscadores lo identifiquen.")

    titulos: dict[str, str] = {}
    descripciones: dict[str, str] = {}
    for nombre, p in cfg.get("paginas", {}).items():
        if p.get("indexar") is False:
            continue
        donde = f"paginas.{nombre}"
        titulo = _titulo(p, sitio)
        desc = p.get("descripcion") or sitio.get("descripcion", "")
        clave = p.get("palabra_clave", "")
        if len(titulo) > 60:
            av.append(f"{donde}.titulo: «{titulo}» tiene {len(titulo)} caracteres; los buscadores cortan a partir de 60.")
        if not desc:
            av.append(f"{donde}.descripcion: falta; es el texto que sale bajo el título en los resultados.")
        elif not 70 <= len(desc) <= 160:
            av.append(f"{donde}.descripcion: tiene {len(desc)} caracteres; lo ideal es entre 70 y 160.")
        if titulo in titulos:
            av.append(f"{donde}.titulo: igual que el de paginas.{titulos[titulo]}; cada página necesita el suyo.")
        titulos.setdefault(titulo, nombre)
        if desc and desc in descripciones:
            av.append(f"{donde}.descripcion: igual que la de paginas.{descripciones[desc]}; cada página necesita la suya.")
        descripciones.setdefault(desc, nombre)
        if not clave:
            av.append(f"{donde}.palabra_clave: indica lo que buscaría un cliente para llegar aquí (p. ej. «panadería en Huesca»).")
        else:
            k = _norm(clave)
            faltan = [que for que, txt in (("titulo", titulo), ("descripcion", desc), ("titular (h1)", _h1(p, sitio)))
                      if k not in _norm(txt)]
            if faltan:
                av.append(f"{donde}: la palabra clave «{clave}» no aparece en {', '.join(faltan)}. Inclúyela de forma natural.")
            if _norm(_texto(p)).count(k) == 0:
                av.append(f"{donde}: la palabra clave «{clave}» no aparece en el contenido de la página.")
        n_palabras = len(_texto(p).split())
        if n_palabras < 150:
            av.append(f"{donde}: hay poco texto ({n_palabras} palabras aprox.). Las páginas con contenido propio y útil posicionan mejor.")
        for i, s in enumerate(p["secciones"]):
            for item in s.get("elementos", []) if s["tipo"] == "noticias" else []:
                if item.get("imagen") and not item.get("alt"):
                    av.append(f"{donde}.secciones[{i}]: la noticia «{item.get('titulo', '')}» tiene imagen sin 'alt'.")
    for item in cfg.get("noticias", []):
        if item.get("imagen") and not item.get("alt"):
            av.append(f"noticias: «{item.get('titulo', '')}» tiene imagen sin 'alt' (texto que describe la imagen).")
    if any("ejemplo-" in json.dumps(x) for x in (cfg.get("galeria"), cfg.get("noticias"), cfg.get("paginas"))):
        av.append("Hay imágenes de ejemplo: cámbialas por fotos reales y propias, con nombres descriptivos (pan-masa-madre.jpg).")
    return av
