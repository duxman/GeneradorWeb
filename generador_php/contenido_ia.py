"""Contenido que se genera desde el encargo: imágenes (con IA, a partir de un texto o modificando una foto subida)
y artículos (los escribe el asistente a partir de las ideas del encargo).

En el encargo.json, cualquier objeto con un campo de imagen puede llevar al lado una clave "ia":
  "ia": {"imagen": {"modo": "generar", "texto": "Mostrador con pan recién hecho, luz de mañana"}}
  "ia": {"imagen": {"modo": "editar", "texto": "Quita los cables y da luz cálida", "foto": "data:image/jpeg;base64,..."}}
  "ia": {"imagen": {"modo": "archivo", "foto": "data:image/jpeg;base64,...", "nombre": "horno.jpg"}}   (foto subida tal cual)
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
    e["ia"] = {"opciones": opciones, "imagenes": peticiones, "articulos": articulos}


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
        if not a["titulo"] or not a["idea"]:
            faltan.append(f"{a['donde']}: cada artículo necesita título e idea")
    generar = sum(p["modo"] in ("generar", "editar") for p in ia["imagenes"])
    resumen = {"imagenes_con_ia": generar, "fotos_subidas": sum(p["modo"] == "archivo" for p in ia["imagenes"]),
               "todas_con_ia": ia["opciones"].get("imagenes") == "generar", "articulos_a_escribir": len(ia["articulos"])}
    if (generar or resumen["todas_con_ia"]) and not estado()["disponible"]:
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
                  foto_base: str | None) -> None:
        r = ruta(tipo, donde.rsplit("›", 1)[0], ".svg")
        obj[campo] = f"{r}.svg"
        pendientes.append({"provisional": f"{r}.svg", "destino": r, "modo": modo, "texto": texto, "base": foto_base,
                           "proporcion": PROPORCION.get(campo if campo == "logo" else tipo, "horizontal"),
                           "donde": donde, "estado": "pendiente"})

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
                tipo = c["tipo"]
                variante = c.get("variante") or next(iter(CATALOGO[tipo]["variantes"] or {"": 0}))
                for lista, clave, variantes, _ in CATALOGO[tipo].get("imagenes", []):
                    if variantes and variante not in variantes:
                        continue
                    if lista and not c.get(lista) and tipo in ("noticias", "galeria"):
                        continue  # usan la lista general, ya cubierta arriba
                    for j, item in enumerate(c.get(lista, []) if lista else [c]):
                        nombre = item.get("titulo") or item.get("nombre") or item.get("alt") or j + 1 if isinstance(item, dict) else j
                        hueco(item, clave, tipo, f"{p['nombre']} › {tipo} › {nombre}")
    return pendientes


def articulos_pendientes(e: dict[str, Any], imagenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Las ideas de artículos, con su slug y su imagen (provisional si hay que generarla)."""
    ia = e.get("ia") or {"opciones": {}, "articulos": []}
    salida = []
    for a in ia["articulos"]:
        slug = _slug(a["titulo"])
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
                             "proporcion": "horizontal", "donde": f"Artículo «{a['titulo']}» › imagen", "estado": "pendiente"})
            art["imagen"] = f"{r}.svg"
        salida.append(art)
    return salida


def guardar_pendiente(base: Path, imagenes: list[dict[str, Any]], articulos: list[dict[str, Any]],
                      css_gama: str) -> dict[str, Any]:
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
    datos = {"imagenes": imagenes, "articulos": articulos}
    if imagenes or articulos:
        (base / PENDIENTE).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"imagenes_pendientes": len(imagenes), "articulos_pendientes": len(articulos)}


# ---------------------------------------------------------------- después: plan y generación

def _leer_pendiente(base: Path) -> dict[str, Any]:
    f = base / PENDIENTE
    if not f.is_file():
        return {"imagenes": [], "articulos": []}
    return json.loads(f.read_text(encoding="utf-8"))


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
        articulos.append({**a, "imagen": imagen, "encargo": (
            f"Escribe el artículo «{a['titulo']}» para la web de {sitio.get('nombre', '')} "
            f"({sitio.get('descripcion', '')}). Idea: {a['idea']}. "
            + (f"Palabra clave: {a['palabra_clave']} (en el título, el resumen y el primer párrafo). " if a.get("palabra_clave") else "")
            + "Entre 500 y 900 palabras, en el idioma de la web, con subtítulos h2, alguna lista y un enlace "
              "destacado a contacto.php al final. Nada inventado sobre el negocio que no esté en el encargo.")})
    imagenes = [i for i in pend["imagenes"] if i["estado"] != "hecha"]
    return {"articulos": articulos, "imagenes": imagenes, "ia": estado(),
            "pasos": ["Escribe cada artículo con crear_articulo(slug, meta, cuerpo_html): meta con titulo, resumen "
                      "(70-160 caracteres), fecha de hoy, palabra_clave, categoria, imagen y alt; portada: si si lo pide.",
                      "Antes de generar imágenes, di al usuario cuántas son: cada una cuesta dinero en su cuenta del "
                      "proveedor. Con su visto bueno, generar_imagenes.",
                      "Si una imagen no gusta, generar_imagenes con ids=[n] y otro texto, o editar_imagen."],
            "formato_articulo": FORMATO}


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
            if not hechas and "OPENAI_API_KEY" in str(err):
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
