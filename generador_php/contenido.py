"""Contenido de la web: artículos (ficheros HTML con cabecera), noticias e imágenes de la galería.

Formato de un artículo: contenido/articulos/<slug>.html (fuera de public/)

    <!-- articulo
    titulo: Abrimos también los domingos
    resumen: Desde enero abrimos los domingos por la mañana con pan recién hecho y bollería.
    fecha: 2026-12-20
    autor: Lola Pérez
    categoria: Novedades
    imagen: assets/img/noticias/domingos.jpg
    alt: Escaparate de la panadería con pan recién hecho
    palabra_clave: panadería abierta domingos Huesca
    portada: si
    -->
    <p>Primer párrafo...</p>
    <h2>Subtítulo</h2>
    <p>Texto con <a class="destacado" href="https://...">un enlace resaltado</a>.</p>
    <p><a class="boton" href="contacto.php">Haz tu pedido</a></p>

Se revisa con revisar_articulo() y se da de alta en config/sitio.json (lista "articulos") con registrar_articulo().
La web lo pinta en articulo.php?a=<slug>, limpiando otra vez el HTML (html_seguro en src/web.php).
"""

from __future__ import annotations

import datetime as dt
import json
import re
import struct
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{2,80}$")
CARPETA = "contenido/articulos"
CABECERA = re.compile(r"^\s*<!--\s*articulo\s*\n(.*?)\n\s*-->\s*\n?", re.S)
CLAVES = {"titulo": True, "resumen": True, "fecha": True, "autor": False, "categoria": False, "imagen": False,
          "alt": False, "palabra_clave": False, "portada": False}

VACIAS = {"br", "hr", "img"}
PERMITIDAS: dict[str, set[str]] = {
    "p": set(), "h2": set(), "h3": set(), "h4": set(), "ul": set(), "ol": {"start"}, "li": set(),
    "strong": set(), "em": set(), "b": set(), "i": set(), "mark": set(), "small": set(), "sub": set(), "sup": set(),
    "a": {"href", "title", "class"}, "blockquote": set(), "cite": set(), "q": set(), "figure": set(), "figcaption": set(),
    "img": {"src", "alt", "width", "height"}, "br": set(), "hr": set(), "code": set(), "pre": set(),
    "table": set(), "caption": set(), "thead": set(), "tbody": set(), "tr": set(), "th": {"colspan", "rowspan", "scope"},
    "td": {"colspan", "rowspan"},
}
CLASES_ENLACE = {"destacado": "enlace resaltado", "boton": "botón principal", "boton-secundario": "botón secundario"}
PELIGROSAS = {"script", "style", "iframe", "object", "embed", "form", "input", "button", "select", "textarea", "link",
              "meta", "base", "svg", "math", "video", "audio", "source", "frame", "frameset"}
URL_OK = re.compile(r"^(https?://[^\s\"<>]+|/(?!/)[^\s\"<>]*|#[\w-]*|mailto:[^\s\"<>@]+@[^\s\"<>]+|tel:\+?[0-9 ().-]{6,20}|"
                    r"(?!.*\.\.)(?!.*:)[a-z0-9_\-./?=&%]+)$", re.I)
EXT_IMAGEN = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".svg"}

FORMATO = __doc__.split("Se revisa con")[0].strip()


class ErrorContenido(ValueError):
    """Contenido que no cumple el formato."""


# ---------------------------------------------------------------- artículo

def separar(texto: str) -> tuple[dict[str, str], str]:
    """Cabecera (clave: valor) y cuerpo HTML. Lanza ErrorContenido si no hay cabecera."""
    m = CABECERA.match(texto)
    if not m:
        raise ErrorContenido("falta la cabecera: el fichero empieza por <!-- articulo, una línea por dato y -->")
    meta: dict[str, str] = {}
    for n, linea in enumerate(m.group(1).splitlines(), start=2):
        if not linea.strip():
            continue
        if ":" not in linea:
            raise ErrorContenido(f"línea {n} de la cabecera: se esperaba «clave: valor»")
        k, v = linea.split(":", 1)
        meta[k.strip().lower()] = v.strip()
    return meta, texto[m.end():]


class _Revisor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.errores: list[str] = []
        self.avisos: list[str] = []
        self.pila: list[tuple[str, int]] = []
        self.nivel = 1
        self.parrafos = 0
        self.palabras = 0
        self.enlaces: list[str] = []
        self.imagenes: list[str] = []

    def _linea(self) -> int:
        return self.getpos()[0]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        linea = self._linea()
        if tag in PELIGROSAS:
            self.errores.append(f"línea {linea}: <{tag}> no se permite en un artículo")
            return
        if tag == "h1":
            self.errores.append(f"línea {linea}: <h1> no: el título del artículo ya es el h1; usa <h2>")
        elif tag not in PERMITIDAS:
            self.errores.append(f"línea {linea}: <{tag}> no está en las etiquetas permitidas")
        if tag in ("h2", "h3", "h4"):
            n = int(tag[1])
            if n > self.nivel + 1:
                self.errores.append(f"línea {linea}: <{tag}> sin un <h{n - 1}> antes (no te saltes niveles)")
            self.nivel = n
        if tag == "p":
            self.parrafos += 1
        datos = dict(attrs)
        for nombre, valor in attrs:
            if nombre.startswith("on") or nombre == "style":
                self.errores.append(f"línea {linea}: atributo {nombre} no se permite (ni estilos ni scripts en línea)")
            elif nombre not in PERMITIDAS.get(tag, set()):
                self.errores.append(f"línea {linea}: <{tag}> no admite el atributo {nombre}")
        if tag == "a":
            href = datos.get("href") or ""
            if not href or not URL_OK.match(href):
                self.errores.append(f"línea {linea}: enlace con dirección no válida «{href}»")
            elif href.startswith("http://"):
                self.avisos.append(f"línea {linea}: el enlace {href} no es https")
            self.enlaces.append(href)
            clase = datos.get("class")
            if clase is not None and clase not in CLASES_ENLACE:
                self.errores.append(f"línea {linea}: class=\"{clase}\" no existe; usa {', '.join(CLASES_ENLACE)}")
        if tag == "img":
            src = datos.get("src") or ""
            if not src or not URL_OK.match(src) or src.startswith(("mailto:", "tel:", "#")):
                self.errores.append(f"línea {linea}: imagen con src no válido «{src}»")
            if not (datos.get("alt") or "").strip():
                self.errores.append(f"línea {linea}: imagen sin alt (describe lo que se ve)")
            self.imagenes.append(src)
        if tag not in VACIAS:
            self.pila.append((tag, linea))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VACIAS and self.pila and self.pila[-1][0] == tag:
            self.pila.pop()

    def handle_endtag(self, tag: str) -> None:
        if tag in VACIAS or tag in PELIGROSAS:
            return
        if not self.pila:
            self.errores.append(f"línea {self._linea()}: </{tag}> sin abrir")
            return
        if self.pila[-1][0] == tag:
            self.pila.pop()
            return
        abiertas = [t for t, _ in self.pila]
        if tag in abiertas:
            while self.pila and self.pila[-1][0] != tag:
                t, ln = self.pila.pop()
                self.errores.append(f"línea {ln}: <{t}> sin cerrar")
            self.pila.pop()
        else:
            self.errores.append(f"línea {self._linea()}: </{tag}> sin abrir")

    def handle_data(self, data: str) -> None:
        self.palabras += len(data.split())

    def handle_comment(self, data: str) -> None:
        pass

    def close(self) -> None:
        super().close()
        for t, ln in self.pila:
            self.errores.append(f"línea {ln}: <{t}> sin cerrar")


def _fecha_ok(f: str) -> bool:
    try:
        return dt.date.fromisoformat(f).isoformat() == f
    except ValueError:
        return False


def revisar_articulo(texto: str, slug: str, base: Path | None = None) -> dict[str, Any]:
    """Revisa un artículo. Devuelve {ok, errores, avisos, meta, palabras}. Los errores impiden publicarlo."""
    errores: list[str] = []
    avisos: list[str] = []
    if not SLUG.match(slug):
        errores.append(f"nombre de fichero «{slug}.html»: minúsculas, números y guiones (p. ej. abrimos-los-domingos.html)")
    try:
        meta, cuerpo = separar(texto)
    except ErrorContenido as err:
        return {"ok": False, "errores": [str(err)], "avisos": [], "meta": {}, "palabras": 0}
    desconocidas = set(meta) - set(CLAVES)
    if desconocidas:
        errores.append(f"cabecera: claves desconocidas {', '.join(sorted(desconocidas))}; las válidas son {', '.join(CLAVES)}")
    for k, obligatoria in CLAVES.items():
        if obligatoria and not meta.get(k):
            errores.append(f"cabecera: falta {k}")
    if meta.get("fecha") and not _fecha_ok(meta["fecha"]):
        errores.append("cabecera: fecha con formato AAAA-MM-DD")
    if meta.get("imagen") and not meta.get("alt"):
        errores.append("cabecera: la imagen necesita alt (describe lo que se ve)")
    if meta.get("portada") and meta["portada"].lower() not in ("si", "sí", "no"):
        errores.append("cabecera: portada es si o no")
    titulo = meta.get("titulo", "")
    if len(titulo) > 70:
        avisos.append(f"titulo de {len(titulo)} caracteres: los buscadores cortan hacia los 60")
    resumen = meta.get("resumen", "")
    if resumen and not 70 <= len(resumen) <= 160:
        avisos.append(f"resumen de {len(resumen)} caracteres: lo ideal para buscadores es entre 70 y 160")
    clave = meta.get("palabra_clave", "")
    if not clave:
        avisos.append("sin palabra_clave: indica qué buscaría alguien para encontrar este artículo")
    elif clave.lower() not in (titulo + " " + resumen).lower():
        avisos.append(f"la palabra clave «{clave}» no aparece en el título ni en el resumen")

    r = _Revisor()
    r.feed(cuerpo)
    r.close()
    errores += r.errores
    avisos += r.avisos
    if not cuerpo.strip():
        errores.append("el artículo no tiene texto")
    elif r.parrafos == 0:
        errores.append("el cuerpo necesita al menos un <p>: el texto suelto va dentro de párrafos")
    if 0 < r.palabras < 300:
        avisos.append(f"{r.palabras} palabras: los artículos de más de 300 palabras posicionan mejor")
    if base is not None:
        for src in r.imagenes + ([meta["imagen"]] if meta.get("imagen") else []):
            if src and not src.startswith(("http://", "https://")) and not (base / "public" / src).is_file():
                avisos.append(f"la imagen {src} no está en public/{src}")
    return {"ok": not errores, "errores": errores, "avisos": avisos, "meta": meta, "palabras": r.palabras}


def url_articulo(slug: str) -> str:
    return f"articulo.php?a={slug}"


def _cfg(base: Path) -> tuple[Path, dict[str, Any]]:
    ruta = base / "config" / "sitio.json"
    if not ruta.exists():
        raise ErrorContenido(f"no hay web en {base}: falta config/sitio.json")
    return ruta, json.loads(ruta.read_text(encoding="utf-8"))


def _guardar(ruta: Path, cfg: dict[str, Any], base: Path) -> None:
    from .config import ErrorConfig, validar_config
    from .propios import cargar_propios
    try:
        validar_config(cfg, cargar_propios(base))
    except ErrorConfig as err:
        raise ErrorContenido(f"el JSON quedaría mal: {err}") from err
    ruta.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def registrar_articulo(destino: str, slug: str) -> dict[str, Any]:
    """Revisa contenido/articulos/<slug>.html y lo da de alta (o lo actualiza) en config/sitio.json."""
    base = Path(destino).expanduser()
    archivo = base / CARPETA / f"{slug}.html"
    if not archivo.is_file():
        raise ErrorContenido(f"no existe {archivo}; deja el artículo en {CARPETA}/")
    rev = revisar_articulo(archivo.read_text(encoding="utf-8"), slug, base)
    if not rev["ok"]:
        raise ErrorContenido("El artículo no cumple el formato:\n- " + "\n- ".join(rev["errores"]))
    ruta, cfg = _cfg(base)
    meta = rev["meta"]
    entrada = {"slug": slug, "archivo": f"{CARPETA}/{slug}.html"}
    entrada.update({k: meta[k] for k in ("titulo", "resumen", "fecha", "autor", "categoria", "imagen", "alt", "palabra_clave")
                    if meta.get(k)})
    articulos = [a for a in cfg.get("articulos", []) if a.get("slug") != slug] + [entrada]
    cfg["articulos"] = sorted(articulos, key=lambda a: a["fecha"], reverse=True)
    url = url_articulo(slug)
    portada = meta.get("portada", "").lower()
    # portada: si → la noticia se crea (o rehace) desde el artículo; portada: no → se quita;
    # sin indicar → se deja como esté la que hubiera escrito alguien a mano.
    noticias = [n for n in cfg.get("noticias", []) if n.get("url") != url or portada not in ("si", "sí", "no")]
    if portada in ("si", "sí"):
        noticia = {"titulo": meta["titulo"], "resumen": meta["resumen"], "fecha": meta["fecha"], "url": url}
        noticia.update({k: meta[k] for k in ("categoria", "imagen", "alt") if meta.get(k)})
        noticias.insert(0, noticia)
    cfg["noticias"] = sorted(noticias, key=lambda n: n.get("fecha", ""), reverse=True)
    _guardar(ruta, cfg, base)
    return {"articulo": slug, "url": url, "en_noticias": meta.get("portada", "").lower() in ("si", "sí"),
            "avisos": rev["avisos"]}


def crear_articulo(destino: str, slug: str, meta: dict[str, str], cuerpo_html: str, sobrescribir: bool = False) -> dict[str, Any]:
    """Escribe el fichero del artículo con el formato estándar, lo revisa y lo registra en el JSON."""
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ErrorContenido("'destino' tiene que ser una ruta absoluta")
    archivo = base / CARPETA / f"{slug}.html"
    if archivo.exists() and not sobrescribir:
        raise ErrorContenido(f"ya existe {archivo}; pasa sobrescribir=true para reemplazarlo")
    lineas = [f"{k}: {str(v).replace(chr(10), ' ').strip()}" for k, v in meta.items() if str(v).strip()]
    texto = "<!-- articulo\n" + "\n".join(lineas) + "\n-->\n" + cuerpo_html.strip() + "\n"
    rev = revisar_articulo(texto, slug, base)
    if not rev["ok"]:
        raise ErrorContenido("El artículo no cumple el formato:\n- " + "\n- ".join(rev["errores"]))
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(texto, encoding="utf-8")
    res = registrar_articulo(destino, slug)
    res["archivo"] = str(archivo)
    return res


def revisar_contenido(destino: str) -> dict[str, Any]:
    """Revisa todos los artículos de la carpeta y avisa de los que no están en el JSON o faltan."""
    base = Path(destino).expanduser()
    ruta, cfg = _cfg(base)
    en_json = {a.get("slug") for a in cfg.get("articulos", [])}
    informe: dict[str, Any] = {"articulos": {}, "sin_registrar": [], "sin_fichero": []}
    carpeta = base / CARPETA
    vistos = set()
    for f in sorted(carpeta.glob("*.html")) if carpeta.is_dir() else []:
        vistos.add(f.stem)
        rev = revisar_articulo(f.read_text(encoding="utf-8"), f.stem, base)
        informe["articulos"][f.name] = {k: rev[k] for k in ("ok", "errores", "avisos", "palabras")}
        if f.stem not in en_json:
            informe["sin_registrar"].append(f.name)
    informe["sin_fichero"] = sorted(s for s in en_json - vistos if s)
    informe["galeria"] = [a for img in cfg.get("galeria", []) for a in revisar_imagen(base, img.get("src", ""), img.get("alt", ""))[1]]
    return informe


# ---------------------------------------------------------------- imágenes, galería y noticias

def _dimensiones(f: Path) -> tuple[int, int] | None:
    datos = f.read_bytes()[:65536]
    try:
        if datos[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", datos[16:24])
        if datos[:2] == b"\xff\xd8":
            i = 2
            while i < len(datos) - 9:
                if datos[i] != 0xFF:
                    i += 1
                    continue
                marca = datos[i + 1]
                if marca in (0xC0, 0xC1, 0xC2):
                    alto, ancho = struct.unpack(">HH", datos[i + 5:i + 9])
                    return ancho, alto
                i += 2 + struct.unpack(">H", datos[i + 2:i + 4])[0]
        if datos[:4] == b"RIFF" and datos[8:12] == b"WEBP":
            if datos[12:16] == b"VP8X":
                return 1 + int.from_bytes(datos[24:27], "little"), 1 + int.from_bytes(datos[27:30], "little")
            if datos[12:16] == b"VP8 ":
                ancho, alto = struct.unpack("<HH", datos[26:30])
                return ancho & 0x3FFF, alto & 0x3FFF
    except struct.error:
        return None
    return None


def revisar_imagen(base: Path, src: str, alt: str) -> tuple[list[str], list[str]]:
    """(errores, avisos) de una imagen del proyecto."""
    errores: list[str] = []
    avisos: list[str] = []
    if not alt or len(alt.strip()) < 5:
        errores.append(f"{src}: falta un alt que describa la imagen")
    if src.startswith("https://"):
        return errores, avisos
    if not src.startswith("assets/img/") or ".." in src:
        errores.append(f"{src}: las imágenes van dentro de public/assets/img/ (p. ej. assets/img/galeria/foto.jpg)")
        return errores, avisos
    f = base / "public" / src
    if not f.is_file():
        errores.append(f"{src}: no está en public/{src}")
        return errores, avisos
    if f.suffix.lower() not in EXT_IMAGEN:
        errores.append(f"{src}: formato no admitido; usa jpg, png, webp, avif, gif o svg")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*\.[a-z0-9]+", f.name):
        avisos.append(f"{src}: mejor un nombre en minúsculas, sin espacios ni tildes y descriptivo (pan-de-masa-madre.jpg)")
    peso = f.stat().st_size
    if peso > 500_000 and f.suffix.lower() != ".svg":
        avisos.append(f"{src}: pesa {peso // 1024} KB; comprímela por debajo de 500 KB (mejor en webp) para que la web vaya rápida")
    dim = _dimensiones(f)
    if dim and dim[0] < 800:
        avisos.append(f"{src}: mide {dim[0]}x{dim[1]}; para la galería mejor 1200 px de ancho o más")
    if dim and dim[0] > 3000:
        avisos.append(f"{src}: mide {dim[0]}x{dim[1]}; redúcela a unos 2000 px de ancho")
    return errores, avisos


def anadir_imagen(destino: str, src: str, alt: str, pie: str = "", al_principio: bool = False) -> dict[str, Any]:
    """Revisa una imagen ya copiada en public/assets/img/... y la añade a la galería del JSON."""
    base = Path(destino).expanduser()
    src = src.removeprefix("public/")
    errores, avisos = revisar_imagen(base, src, alt)
    if errores:
        raise ErrorContenido("La imagen no se puede añadir:\n- " + "\n- ".join(errores))
    ruta, cfg = _cfg(base)
    galeria = [g for g in cfg.get("galeria", []) if g.get("src") != src]
    nueva = {"src": src, "alt": alt.strip(), **({"pie": pie.strip()} if pie.strip() else {})}
    galeria.insert(0, nueva) if al_principio else galeria.append(nueva)
    cfg["galeria"] = galeria
    _guardar(ruta, cfg, base)
    return {"galeria": len(galeria), "imagen": nueva, "avisos": avisos}


def anadir_noticia(destino: str, noticia: dict[str, Any]) -> dict[str, Any]:
    """Añade una noticia breve a la lista general (las más recientes primero)."""
    base = Path(destino).expanduser()
    avisos: list[str] = []
    if noticia.get("imagen"):
        errores, avisos = revisar_imagen(base, noticia["imagen"], noticia.get("alt", ""))
        if errores:
            raise ErrorContenido("La noticia no se puede añadir:\n- " + "\n- ".join(errores))
    noticia = {k: v for k, v in noticia.items() if v not in ("", None)}
    noticia.setdefault("fecha", dt.date.today().isoformat())
    ruta, cfg = _cfg(base)
    cfg["noticias"] = sorted([noticia] + cfg.get("noticias", []), key=lambda n: n.get("fecha", ""), reverse=True)
    _guardar(ruta, cfg, base)
    return {"noticias": len(cfg["noticias"]), "avisos": avisos}
