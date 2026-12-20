"""Contenido que se genera desde el encargo: imágenes (con IA, a partir de un texto o modificando una foto subida)
y artículos (los escribe el asistente a partir de las ideas del encargo).

En el encargo.json, cualquier objeto con un campo de imagen puede llevar al lado una clave "ia":
  "ia": {"imagen": {"modo": "generar", "texto": "Mostrador con pan recién hecho, luz de mañana"}}
  "ia": {"imagen": {"modo": "editar", "texto": "Quita los cables y da luz cálida", "foto": "data:image/jpeg;base64,..."}}
  "ia": {"imagen": {"modo": "archivo", "foto": "data:image/jpeg;base64,...", "nombre": "horno.jpg"}}   (foto subida tal cual)
Una sección entera, una noticia o una foto de la galería pueden pedirse solo con una descripción:
  {"tipo": "portada", "generar": "Portada para una panadería artesana de Huesca, con el obrador al amanecer"}
  "noticias": [{"generar": "Noticia: este año hacemos roscón de Reyes sin gluten"}]
  "galeria": [{"generar": "El horno de leña encendido de noche"}]
Al crear la web esas secciones llevan texto provisional; el asistente escribe el definitivo (rellenar_seccion) y la
IA crea sus imágenes desde la misma descripción.
Y arriba del todo:
  "ia": {"imagenes": "generar", "estilo": "fotografía natural, luz cálida"}   → todas las imágenes sin indicar se generan
  "articulos": [{"titulo": "...", "idea": "...", "palabra_clave": "...", "portada": true, "ia": {...}}]

Al crear la web, cada imagen pendiente se marca con una imagen de ejemplo provisional (assets/img/<carpeta>/<nombre>.svg)
y se apunta en contenido-pendiente.json (raíz del proyecto, no se sube). generar_imagenes las crea con la IA y cambia
en config/sitio.json y en los artículos la ruta provisional por la final.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from .componentes import CATALOGO

NOTICIA_ESQ = CATALOGO["noticias"]["esquema"]["properties"]["elementos"]["items"]
from .ia import ErrorIA, crear_imagen, estado

PENDIENTE = "contenido-pendiente.json"
CAMPOS_IMAGEN = ("imagen", "src", "foto", "logo", "imagen_social")
CARPETAS = {"portada": "portada", "banner": "portada", "noticias": "noticias", "articulo": "noticias",
            "galeria": "galeria", "productos": "productos", "categorias": "productos", "testimonios": "equipo",
            "tarjetas": "portada", "contacto": "portada", "cabecera": "logo"}
PROPORCION = {"portada": "panoramica", "banner": "panoramica", "productos": "cuadrada", "categorias": "cuadrada",
              "testimonios": "cuadrada", "logo": "cuadrada"}
TIPOS_FOTO = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_FOTO = 8 * 1024 * 1024


class ErrorContenidoIA(ValueError):
    pass


def _slug(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:50] or "imagen"


def _foto(dato_url: str) -> tuple[bytes, str]:
    m = re.match(r"^data:(image/(?:jpeg|png|webp));base64,(.+)$", dato_url or "", re.S)
    if not m:
        raise ErrorContenidoIA("la foto subida no es una imagen jpeg, png o webp válida")
    try:
        datos = base64.b64decode(m.group(2), validate=True)
    except (binascii.Error, ValueError) as err:
        raise ErrorContenidoIA("la foto subida está dañada") from err
    if len(datos) > MAX_FOTO:
        raise ErrorContenidoIA("la foto subida pasa de 8 MB")
    return datos, TIPOS_FOTO[m.group(1)]


# ---------------------------------------------------------------- leer las peticiones del encargo

def extraer(dato: dict[str, Any], e: dict[str, Any]) -> None:
    """Saca las claves "ia" del encargo ya leído (e) y deja en e["ia"] las peticiones: así el resto del encargo
    se valida con los esquemas de siempre. dato es el encargo.json tal cual (para las opciones y los artículos)."""
    opciones = dato.get("ia") if isinstance(dato.get("ia"), dict) else {}
    peticiones: list[dict[str, Any]] = []

    def recorrer(v: Any, donde: str, tipo: str) -> None:
        if isinstance(v, list):
            for i, x in enumerate(v):
                recorrer(x, f"{donde}[{i + 1}]", tipo)
        elif isinstance(v, dict):
            ia = v.pop("ia", None)
            if isinstance(ia, dict):
                for campo, spec in ia.items():
                    if campo in CAMPOS_IMAGEN and isinstance(spec, dict) and spec.get("modo") in ("generar", "editar", "archivo"):
                        peticiones.append({"obj": v, "campo": campo, "tipo": tipo, "donde": f"{donde} › {campo}", **spec})
            for k, x in v.items():
                if isinstance(x, (dict, list)):
                    recorrer(x, f"{donde} › {k}", tipo)

    recorrer(e["sitio"], "Negocio", "logo")
    recorrer(e["noticias"], "Noticias", "noticias")
    recorrer(e["galeria"], "Galería", "galeria")
    for p in e["paginas"]:
        for c in p["componentes"]:
            recorrer(c, c.get("_donde", p["nombre"]), c["tipo"])
    articulos = []
    for i, a in enumerate(dato.get("articulos") or []):
        if not isinstance(a, dict):
            continue
        ia = (a.get("ia") or {}).get("imagen") if isinstance(a.get("ia"), dict) else None
        articulos.append({"titulo": str(a.get("titulo", "")).strip(), "idea": str(a.get("idea", "")).strip(),
                          **{k: a[k] for k in ("palabra_clave", "categoria", "autor", "fecha", "imagen") if a.get(k)},
                          **({"portada": bool(a["portada"])} if "portada" in a else {}),
                          "imagen_ia": ia if isinstance(ia, dict) else None, "donde": f"Artículo {i + 1}"})
    secciones: list[dict[str, Any]] = []
    for p in e["paginas"]:
        for pos, c in enumerate(p["componentes"]):
            g = c.pop("generar", None)
            if isinstance(g, str) and g.strip():
                secciones.append({"pagina": p["nombre"], "posicion": pos, "tipo": c["tipo"], "prompt": g.strip(),
                                  "donde": c.get("_donde", f"Página {p['nombre']} › {c['tipo']}"), "obj": c})
    for lista, nombre in (("noticias", "Noticia"), ("galeria", "Galería")):
        for i, it in enumerate(e[lista]):
            g = it.pop("generar", None) if isinstance(it, dict) else None
            if isinstance(g, str) and g.strip():
                secciones.append({"lista": lista, "indice": i, "tipo": lista, "prompt": g.strip(),
                                  "donde": f"{nombre} {i + 1}", "obj": it})
    e["ia"] = {"opciones": opciones, "imagenes": peticiones, "articulos": articulos, "secciones": secciones}
    _provisionales(e)


def _provisionales(e: dict[str, Any]) -> None:
    """Texto provisional en lo que se genera desde una descripción, para que la web se pueda crear ya."""
    from .config import NOTICIA, nueva_config
    from .ejemplos import Lorem, _nuevo_elemento, rellenar_componente

    secciones = e["ia"]["secciones"]
    if not secciones:
        return
    l, cambios = Lorem(), []
    sitio = e["sitio"]
    cfg = nueva_config({"sitio": sitio.get("nombre") or "Lorem Ipsum", "descripcion": sitio.get("descripcion") or "Lorem"},
                       "base", "marino", {"contacto": e.get("contacto") or {},
                                          **{k: e[k] for k in ("redes", "menu") if e.get(k)}})
    for s in secciones:
        obj = s["obj"]
        if s["tipo"] == "noticias" and "lista" in s:
            for k, v in _nuevo_elemento(NOTICIA, s["indice"], l).items():
                obj.setdefault(k, v)
        elif s["tipo"] == "galeria" and "lista" in s:
            obj.setdefault("alt", s["prompt"][:120])
        else:
            datos = {k: v for k, v in obj.items() if k not in ("tipo", "_donde")}
            rellenar_componente(s["tipo"], datos, cfg, s["donde"], l, cambios)
            obj.update(datos)


def revisar(e: dict[str, Any]) -> tuple[list[str], list[str], dict[str, Any]]:
    """(faltan, conviene, resumen) de lo que se pide a la IA."""
    ia = e.get("ia") or {"opciones": {}, "imagenes": [], "articulos": []}
    faltan, conviene = [], []
    for p in ia["imagenes"]:
        if p["modo"] in ("generar", "editar") and not str(p.get("texto", "")).strip():
            faltan.append(f"{p['donde']}: describe la imagen o el cambio que quieres")
        if p["modo"] in ("editar", "archivo"):
            try:
                _foto(p.get("foto", ""))
            except ErrorContenidoIA as err:
                faltan.append(f"{p['donde']}: {err}" if p.get("foto") else f"{p['donde']}: falta subir la foto")
    for a in ia["articulos"]:
        if not a["idea"]:
            faltan.append(f"{a['donde']}: describe de qué trata el artículo (el título lo puede poner la IA)")
    generar = sum(p["modo"] in ("generar", "editar") for p in ia["imagenes"])
    resumen = {"imagenes_con_ia": generar, "fotos_subidas": sum(p["modo"] == "archivo" for p in ia["imagenes"]),
               "todas_con_ia": ia["opciones"].get("imagenes") == "generar", "articulos_a_escribir": len(ia["articulos"]),
               "secciones_a_escribir": sum("lista" not in x or x["tipo"] == "noticias" for x in ia.get("secciones", []))}
    if (generar or resumen["todas_con_ia"] or ia.get("secciones")) and not estado()["disponible"]:
        conviene.append("Imágenes con IA: no hay clave de OpenAI, Gemini ni OpenRouter en el servidor; hasta que la haya se "
                        "quedan las de ejemplo (generar_imagenes las crea después)")
    return faltan, conviene, resumen


# ---------------------------------------------------------------- preparar al crear la web

def _texto_auto(e: dict[str, Any], obj: dict[str, Any], tipo: str) -> str:
    sitio = e["sitio"]
    detalle = ". ".join(str(obj[k]) for k in ("titulo", "nombre", "alt", "texto", "resumen", "descripcion", "pie")
                        if isinstance(obj.get(k), str) and obj[k].strip())[:400]
    estilo = (e.get("ia") or {}).get("opciones", {}).get("estilo") or "fotografía realista y natural, bien iluminada"
    return (f"{estilo}. Imagen para la web de «{sitio.get('nombre', '')}»: {sitio.get('descripcion', '')} "
            f"Sección: {tipo}. {detalle}. Sin textos, letras ni logotipos dentro de la imagen.")


def _texto_prompt(e: dict[str, Any], prompt: str, tipo: str, detalle: str = "") -> str:
    """Texto para la IA de imágenes de una sección que se pidió con una sola descripción."""
    sitio = e.get("sitio") or {}
    estilo = ((e.get("ia") or {}).get("opciones") or {}).get("estilo") or "fotografía realista y natural, bien iluminada"
    return (f"{estilo}. Web de «{sitio.get('nombre', '')}»: {sitio.get('descripcion', '')} Sección {tipo}: {prompt.rstrip('. ')}."
            + (f" Esta imagen: {detalle.rstrip('. ')}." if detalle else "") + " Sin textos, letras ni logotipos dentro de la imagen.")


def huecos_de_imagen(tipo: str, c: dict[str, Any]) -> list[tuple[dict[str, Any], str, str]]:
    """(objeto, campo, nombre) de cada imagen que usa una sección según su variante."""
    variante = c.get("variante") or next(iter(CATALOGO[tipo]["variantes"] or {"": 0}))
    out = []
    for lista, clave, variantes, _ in CATALOGO[tipo].get("imagenes", []):
        if variantes and variante not in variantes:
            continue
        if lista and not c.get(lista) and tipo in ("noticias", "galeria"):
            continue  # usan la lista general
        for j, item in enumerate(c.get(lista, []) if lista else [c]):
            if isinstance(item, dict):
                out.append((item, clave, str(item.get("titulo") or item.get("nombre") or item.get("alt") or j + 1)))
    return out


def preparar(e: dict[str, Any], base: Path) -> list[dict[str, Any]]:
    """Antes de crear la web: guarda las fotos subidas, pone rutas provisionales a lo que hay que generar y devuelve
    la lista de imágenes pendientes (para contenido-pendiente.json). Modifica e."""
    ia = e.get("ia") or {"opciones": {}, "imagenes": [], "articulos": []}
    pendientes: list[dict[str, Any]] = []
    usados: set[str] = set()

    def ruta(tipo: str, nombre: str, ext: str) -> str:
        carpeta = CARPETAS.get(tipo, tipo if tipo in ("logo", "galeria", "noticias") else "portada")
        raiz = f"assets/img/{carpeta}/{_slug(nombre)}"
        r, n = raiz, 2
        while r in usados or (base / "public" / f"{r}{ext}").exists() and ext != ".svg":
            r, n = f"{raiz}-{n}", n + 1
        usados.add(r)
        return r

    def pendiente(obj: dict[str, Any], campo: str, tipo: str, donde: str, modo: str, texto: str,
                  foto_base: str | None, seccion: str | None = None) -> None:
        r = ruta(tipo, donde.rsplit("›", 1)[0], ".svg")
        obj[campo] = f"{r}.svg"
        pendientes.append({"provisional": f"{r}.svg", "destino": r, "modo": modo, "texto": texto, "base": foto_base,
                           "proporcion": PROPORCION.get(campo if campo == "logo" else tipo, "horizontal"),
                           "donde": donde, "estado": "pendiente", **({"seccion": seccion} if seccion else {})})

    for p in ia["imagenes"]:
        obj, campo = p["obj"], p["campo"]
        if p["modo"] == "archivo":
            datos, ext = _foto(p["foto"])
            r = ruta(p["tipo"], Path(p.get("nombre") or p["donde"]).stem, ext)
            (base / "public" / f"{r}{ext}").parent.mkdir(parents=True, exist_ok=True)
            (base / "public" / f"{r}{ext}").write_bytes(datos)
            obj[campo] = f"{r}{ext}"
        elif p["modo"] == "editar":
            datos, ext = _foto(p["foto"])
            original = base / "originales" / f"{_slug(p.get('nombre') or p['donde'])}{ext}"
            original.parent.mkdir(parents=True, exist_ok=True)
            original.write_bytes(datos)
            pendiente(obj, campo, p["tipo"], p["donde"], "editar", p["texto"], original.relative_to(base).as_posix())
        else:
            pendiente(obj, campo, p["tipo"], p["donde"], "generar", p["texto"], None)

    for k, sec in enumerate(ia.get("secciones", []), 1):  # lo pedido con una sola descripción
        sec["id"] = f"s{k}"
        if "lista" in sec:
            campo = "imagen" if sec["tipo"] == "noticias" else "src"
            if not sec["obj"].get(campo):
                pendiente(sec["obj"], campo, sec["tipo"], f"{sec['donde']} › {campo}", "generar",
                          _texto_prompt(e, sec["prompt"], sec["tipo"]), None, sec["id"])
            continue
        for item, clave, nombre in huecos_de_imagen(sec["tipo"], sec["obj"]):
            if not item.get(clave):
                pendiente(item, clave, sec["tipo"], f"{sec['donde']} › {nombre} › {clave}", "generar",
                          _texto_prompt(e, sec["prompt"], sec["tipo"]), None, sec["id"])

    if ia["opciones"].get("imagenes") == "generar":  # el resto de huecos de imagen, sección por sección
        def hueco(obj: Any, campo: str, tipo: str, donde: str) -> None:
            if isinstance(obj, dict) and not obj.get(campo):
                pendiente(obj, campo, tipo, f"{donde} › {campo}", "generar", _texto_auto(e, obj, tipo), None)
        for i, n in enumerate(e["noticias"]):
            hueco(n, "imagen", "noticias", f"Noticias › {n.get('titulo') or i + 1}")
        for i, g in enumerate(e["galeria"]):
            hueco(g, "src", "galeria", f"Galería › {g.get('alt') or i + 1}")
        for p in e["paginas"]:
            for c in p["componentes"]:
                for item, clave, nombre in huecos_de_imagen(c["tipo"], c):
                    hueco(item, clave, c["tipo"], f"{p['nombre']} › {c['tipo']} › {nombre}")
    return pendientes


def articulos_pendientes(e: dict[str, Any], imagenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Las ideas de artículos, con su slug y su imagen (provisional si hay que generarla)."""
    ia = e.get("ia") or {"opciones": {}, "articulos": []}
    salida = []
    for a in ia["articulos"]:
        slug = _slug(a["titulo"] or " ".join(a["idea"].split()[:8]))
        art = {k: v for k, v in a.items() if k not in ("imagen_ia", "donde")}
        art.update({"slug": slug, "estado": "pendiente"})
        spec = a.get("imagen_ia") or ({"modo": "generar", "texto": ""} if ia["opciones"].get("imagenes") == "generar" and not a.get("imagen") else None)
        if spec and spec.get("modo") == "archivo" and spec.get("foto"):
            _, ext = _foto(spec["foto"])
            art["imagen"] = f"assets/img/noticias/{slug}{ext}"
            art["_foto"] = spec["foto"]
        elif spec and spec.get("modo") in ("generar", "editar"):
            r = f"assets/img/noticias/{slug}"
            texto = spec.get("texto") or _texto_auto(e, {"titulo": a["titulo"], "texto": a["idea"]}, "artículo")
            base_rel = None
            if spec["modo"] == "editar" and spec.get("foto"):
                datos, ext = _foto(spec["foto"])
                base_rel = f"originales/{slug}{ext}"
            imagenes.append({"provisional": f"{r}.svg", "destino": r, "modo": spec["modo"], "texto": texto,
                             "base": base_rel, "_foto": spec.get("foto") if base_rel else None,
                             "proporcion": "horizontal", "donde": f"Artículo «{a['titulo'] or slug}» › imagen", "estado": "pendiente"})
            art["imagen"] = f"{r}.svg"
        salida.append(art)
    return salida


def secciones_pendientes(e: dict[str, Any]) -> list[dict[str, Any]]:
    """Las secciones y noticias pedidas con una descripción, para que el asistente escriba su texto."""
    out = []
    for sec in (e.get("ia") or {}).get("secciones", []):
        if sec["tipo"] == "galeria" and "lista" in sec:
            continue  # una foto de la galería solo necesita la imagen
        d = {k: sec[k] for k in ("id", "tipo", "prompt", "donde", "pagina", "posicion", "lista", "indice") if k in sec}
        if "lista" not in sec and sec["obj"].get("variante"):
            d["variante"] = sec["obj"]["variante"]
        out.append({**d, "estado": "pendiente"})
    return out


def guardar_pendiente(base: Path, imagenes: list[dict[str, Any]], articulos: list[dict[str, Any]],
                      css_gama: str, secciones: list[dict[str, Any]] | None = None,
                      opciones: dict[str, Any] | None = None) -> dict[str, Any]:
    """Escribe las imágenes provisionales y contenido-pendiente.json."""
    from .imagenes import svg

    for n, im in enumerate(imagenes, 1):
        if im.get("_foto"):
            datos, _ = _foto(im.pop("_foto"))
            (base / im["base"]).parent.mkdir(parents=True, exist_ok=True)
            (base / im["base"]).write_bytes(datos)
        im.pop("_foto", None)
        f = base / "public" / im["provisional"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(svg("paisaje", (n - 1) % 6 + 1, css_gama), encoding="utf-8")
        im["id"] = n
    for a in articulos:
        if a.get("_foto"):
            f = base / "public" / a["imagen"]
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(_foto(a.pop("_foto"))[0])
    secciones = secciones or []
    datos = {"imagenes": imagenes, "articulos": articulos, "secciones": secciones, "opciones": opciones or {}}
    if imagenes or articulos or secciones:
        (base / PENDIENTE).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"imagenes_pendientes": len(imagenes), "articulos_pendientes": len(articulos),
            "secciones_pendientes": len(secciones)}


# ---------------------------------------------------------------- después: plan y generación

def _leer_pendiente(base: Path) -> dict[str, Any]:
    f = base / PENDIENTE
    if not f.is_file():
        return {"imagenes": [], "articulos": [], "secciones": [], "opciones": {}}
    datos = json.loads(f.read_text(encoding="utf-8"))
    for k, v in (("imagenes", []), ("articulos", []), ("secciones", []), ("opciones", {})):
        datos.setdefault(k, v)
    return datos


def _guardar(base: Path, pend: dict[str, Any]) -> None:
    (base / PENDIENTE).write_text(json.dumps(pend, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def plan(destino: str) -> dict[str, Any]:
    """Qué falta por generar: artículos que tiene que escribir el asistente e imágenes para la IA."""
    from .contenido import CARPETA, FORMATO

    base = Path(destino).expanduser()
    pend = _leer_pendiente(base)
    cfg = json.loads((base / "config/sitio.json").read_text(encoding="utf-8")) if (base / "config/sitio.json").is_file() else {}
    sitio = cfg.get("sitio", {})
    articulos = []
    for a in pend["articulos"]:
        hecho = (base / CARPETA / f"{a['slug']}.html").is_file()
        if hecho:
            continue
        imagen = a.get("imagen")
        im = next((i for i in pend["imagenes"] if i["provisional"] == imagen), None)
        if im and im["estado"] == "hecha":
            imagen = im["final"]
        titulo = f"«{a['titulo']}»" if a.get("titulo") else "(ponle tú un título claro, de hasta 60 caracteres)"
        articulos.append({**a, "imagen": imagen, "encargo": (
            f"Escribe el artículo {titulo} para la web de {sitio.get('nombre', '')} "
            f"({sitio.get('descripcion', '')}). Idea: {a['idea']}. "
            + (f"Palabra clave: {a['palabra_clave']} (en el título, el resumen y el primer párrafo). " if a.get("palabra_clave") else "")
            + "Entre 500 y 900 palabras, en el idioma de la web, con subtítulos h2, alguna lista y un enlace "
              "destacado a contacto.php al final. Nada inventado sobre el negocio que no esté en el encargo.")})
    imagenes = [i for i in pend["imagenes"] if i["estado"] != "hecha"]
    alcance = sitio.get("alcance") or {}
    zona = alcance.get("zona") or cfg.get("contacto", {}).get("localidad", "")
    secciones = []
    for sec in pend["secciones"]:
        if sec["estado"] == "hecha":
            continue
        if "lista" in sec:
            esquema = NOTICIA_ESQ
            clave = ""
        else:
            esquema = CATALOGO[sec["tipo"]]["esquema"]
            clave = (cfg.get("paginas", {}).get(sec["pagina"]) or {}).get("palabra_clave", "")
        secciones.append({**sec, "esquema": esquema, "encargo": (
            f"Escribe los datos de esta sección ({sec['donde']}) para la web de {sitio.get('nombre', '')} "
            f"({sitio.get('descripcion', '')}) a partir de esta descripción: {sec['prompt']}. "
            + (f"Palabra clave de la página: {clave}. " if clave else "")
            + (f"La web va dirigida a nivel {alcance['nivel']}" + (f" ({zona})" if zona else "") + ". " if alcance.get("nivel") else "")
            + "Devuelve solo los campos del esquema, sin rutas de imagen (las crea la IA) y sin inventar datos del "
              "negocio (precios, años, premios) que no estén en el encargo.")})
    return {"secciones": secciones, "articulos": articulos, "imagenes": imagenes, "ia": estado(),
            "pasos": ["Escribe cada sección pendiente con rellenar_seccion(id, datos), siguiendo su 'encargo' y su "
                      "'esquema'; las imágenes de la sección quedan pendientes con un texto sacado de lo que escribas.",
                      "Escribe cada artículo con crear_articulo(slug, meta, cuerpo_html): meta con titulo, resumen "
                      "(70-160 caracteres), fecha de hoy, palabra_clave, categoria, imagen y alt; portada: si si lo pide.",
                      "Antes de generar imágenes, di al usuario cuántas son: cada una cuesta dinero en su cuenta del "
                      "proveedor. Con su visto bueno, generar_imagenes.",
                      "Si una imagen no gusta, generar_imagenes con ids=[n] y otro texto, o editar_imagen."],
            "formato_articulo": FORMATO}


def rellenar_seccion(destino: str, id: str, datos: dict[str, Any]) -> dict[str, Any]:
    """Pone en config/sitio.json el texto que ha escrito el asistente para una sección (o noticia) pedida con una
    descripción. Las imágenes de la sección quedan pendientes para generar_imagenes, con un texto sacado de lo escrito."""
    from .config import ErrorConfig, validar_config
    from .imagenes import svg

    base = Path(destino).expanduser()
    pend = _leer_pendiente(base)
    sec = next((x for x in pend["secciones"] if x["id"] == id), None)
    if sec is None:
        raise ErrorContenidoIA(f"no hay ninguna sección pendiente con id {id!r}; mira plan_de_contenido")
    if not isinstance(datos, dict) or not datos:
        raise ErrorContenidoIA("datos tiene que ser un objeto con los campos de la sección")
    f = base / "config/sitio.json"
    cfg = json.loads(f.read_text(encoding="utf-8"))
    nuevo = {k: v for k, v in datos.items() if k not in ("tipo", "generar")}
    if "lista" in sec:
        destino_lista = cfg.get(sec["lista"]) or []
        if sec["indice"] >= len(destino_lista):
            raise ErrorContenidoIA(f"{sec['donde']}: ya no está en config/sitio.json")
        destino_lista[sec["indice"]] = nuevo
        huecos = [(nuevo, "imagen", str(nuevo.get("titulo", "")))]
    else:
        secciones = (cfg.get("paginas", {}).get(sec["pagina"]) or {}).get("secciones", [])
        if sec["posicion"] >= len(secciones) or secciones[sec["posicion"]].get("tipo") != sec["tipo"]:
            raise ErrorContenidoIA(f"{sec['donde']}: la sección ya no está en su sitio en config/sitio.json")
        anterior = secciones[sec["posicion"]]
        if anterior.get("variante") and "variante" not in nuevo:
            nuevo["variante"] = anterior["variante"]
        nuevo = {"tipo": sec["tipo"], **nuevo}
        secciones[sec["posicion"]] = nuevo
        huecos = huecos_de_imagen(sec["tipo"], nuevo)

    # Las imágenes: se reutilizan las provisionales de la sección y se crean o quitan las que hagan falta.
    mias = [im for im in pend["imagenes"] if im.get("seccion") == id and im["estado"] != "hecha"]
    libres = list(mias)
    e = {"sitio": cfg.get("sitio", {}), "ia": {"opciones": pend.get("opciones", {})}}
    gama = (cfg.get("apariencia") or {}).get("gama", "marino")
    css = (base / f"public/assets/css/gamas/{gama}.css")
    css_gama = css.read_text(encoding="utf-8") if css.is_file() else ""
    siguiente = max([im["id"] for im in pend["imagenes"]] or [0]) + 1
    usadas = []
    for item, clave, nombre in huecos:
        if item.get(clave):
            continue
        detalle = ". ".join(str(item[k]) for k in ("titulo", "nombre", "alt", "texto", "resumen") if isinstance(item.get(k), str))[:300]
        texto = _texto_prompt(e, sec["prompt"], sec["tipo"], detalle)
        if libres:
            im = libres.pop(0)
            im.update({"texto": texto, "donde": f"{sec['donde']} › {nombre} › {clave}"})
        else:
            carpeta = CARPETAS.get(sec["tipo"], "portada")
            r = f"assets/img/{carpeta}/{_slug(sec['donde'] + ' ' + nombre)}-{siguiente}"
            im = {"id": siguiente, "provisional": f"{r}.svg", "destino": r, "modo": "generar", "texto": texto,
                  "base": None, "proporcion": PROPORCION.get(sec["tipo"], "horizontal"),
                  "donde": f"{sec['donde']} › {nombre} › {clave}", "estado": "pendiente", "seccion": id}
            siguiente += 1
            (base / "public" / im["provisional"]).parent.mkdir(parents=True, exist_ok=True)
            (base / "public" / im["provisional"]).write_text(svg("paisaje", im["id"] % 6 + 1, css_gama), encoding="utf-8")
            pend["imagenes"].append(im)
        item[clave] = im["provisional"]
        usadas.append(im)
    try:
        validar_config(cfg)
    except ErrorConfig as err:
        raise ErrorContenidoIA(f"{sec['donde']}: {err}") from err
    for im in libres:  # provisionales que ya no hacen falta
        pend["imagenes"].remove(im)
        if im["provisional"] not in json.dumps(cfg):
            (base / "public" / im["provisional"]).unlink(missing_ok=True)
    f.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sec["estado"] = "hecha"
    _guardar(base, pend)
    return {"seccion": id, "donde": sec["donde"],
            "imagenes_pendientes": [{"id": im["id"], "donde": im["donde"], "texto": im["texto"]} for im in usadas],
            "quedan_secciones": sum(x["estado"] != "hecha" for x in pend["secciones"])}


def _reemplazar(base: Path, viejo: str, nuevo: str) -> None:
    from .contenido import CARPETA

    for f in [base / "config/sitio.json", *sorted((base / CARPETA).glob("*.html"))]:
        if f.is_file():
            t = f.read_text(encoding="utf-8")
            if viejo in t:
                f.write_text(t.replace(viejo, nuevo), encoding="utf-8")


def generar_imagenes(destino: str, ids: list[int] | None = None, textos: dict[str, str] | None = None) -> dict[str, Any]:
    """Genera con la IA las imágenes pendientes (o solo las de ids) y pone su ruta final en el JSON y los artículos.
    textos: {id: texto nuevo} para cambiar la descripción antes de generar (o regenerar una ya hecha)."""
    base = Path(destino).expanduser()
    pend = _leer_pendiente(base)
    if not pend["imagenes"]:
        return {"hechas": [], "errores": [], "nota": "No hay imágenes pendientes (contenido-pendiente.json)."}
    textos = {str(k): v for k, v in (textos or {}).items()}
    hechas, errores = [], []
    for im in pend["imagenes"]:
        if ids is not None and im["id"] not in ids:
            continue
        if ids is None and im["estado"] == "hecha":
            continue
        if str(im["id"]) in textos:
            im["texto"] = textos[str(im["id"])]
        try:
            final = crear_imagen(im["texto"], base / "public" / im["destino"], im.get("proporcion", "horizontal"),
                                 base / im["base"] if im.get("base") else None)
        except ErrorIA as err:
            errores.append({"id": im["id"], "donde": im["donde"], "error": str(err)})
            if not estado()["disponible"]:
                break  # sin clave: no tiene sentido seguir
            continue
        rel = final.relative_to(base / "public").as_posix()
        anterior = im.get("final") or im["provisional"]
        _reemplazar(base, anterior, rel)
        if anterior != rel and anterior == im["provisional"]:
            (base / "public" / im["provisional"]).unlink(missing_ok=True)
        im.update({"estado": "hecha", "final": rel})
        hechas.append({"id": im["id"], "donde": im["donde"], "imagen": rel})
    (base / PENDIENTE).write_text(json.dumps(pend, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"hechas": hechas, "errores": errores,
            "quedan": sum(i["estado"] != "hecha" for i in pend["imagenes"])}


def editar_imagen(destino: str, imagen: str, texto: str, proporcion: str = "horizontal") -> dict[str, Any]:
    """Modifica con la IA una imagen que ya está en la web (ruta bajo assets/img) y la cambia en el JSON y los
    artículos. La original se guarda en originales/."""
    base = Path(destino).expanduser()
    rel = imagen.removeprefix("public/").lstrip("/")
    if not rel.startswith("assets/img/") or ".." in rel:
        raise ErrorContenidoIA("la imagen tiene que estar bajo assets/img/")
    origen = base / "public" / rel
    if not origen.is_file():
        raise ErrorContenidoIA(f"no existe {origen}")
    copia = base / "originales" / origen.name
    copia.parent.mkdir(parents=True, exist_ok=True)
    if not copia.exists():
        copia.write_bytes(origen.read_bytes())
    nuevo = origen.with_name(origen.stem + "-ia")
    final = crear_imagen(texto, nuevo, proporcion, copia)
    rel_final = final.relative_to(base / "public").as_posix()
    _reemplazar(base, rel, rel_final)
    return {"imagen": rel_final, "original": copia.relative_to(base).as_posix()}
