"""Genera la web: config/sitio.json con todo lo configurable y páginas PHP que lo leen."""

from __future__ import annotations

import copy
import json
import re
import shutil
import unicodedata
from pathlib import Path
from typing import Any

from .componentes import CATALOGO, ErrorComponente, catalogo_publico, validar
from .config import ErrorConfig, esquema_json, nueva_config, subir_datos_generales, validar_config
from .propios import cargar_propios
from .seo import revisar_seo
from .imagenes import MOTIVOS, N_POR_MOTIVO, escribir as escribir_imagenes
from .recetas import ESTILOS, GAMAS

PLANTILLAS = Path(__file__).parent / "plantillas"
_NOMBRE = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")

HTACCESS_PUBLICO = """# Generado por GeneradorWeb
Options -Indexes
<FilesMatch "^\\.">
    Require all denied
</FilesMatch>

# robots.txt y sitemap.xml salen de config/sitio.json
<IfModule mod_rewrite.c>
    RewriteEngine On
    RewriteRule ^robots\\.txt$ robots.php [L]
    RewriteRule ^sitemap\\.xml$ sitemap.php [L]
</IfModule>

# Caché del navegador para estilos, scripts e imágenes (velocidad, que también cuenta para el posicionamiento)
<IfModule mod_expires.c>
    ExpiresActive On
    ExpiresByType text/css "access plus 1 month"
    ExpiresByType application/javascript "access plus 1 month"
    ExpiresByType text/javascript "access plus 1 month"
    ExpiresByType image/svg+xml "access plus 1 month"
    ExpiresByType image/jpeg "access plus 1 month"
    ExpiresByType image/png "access plus 1 month"
    ExpiresByType image/webp "access plus 1 month"
</IfModule>
<IfModule mod_deflate.c>
    AddOutputFilterByType DEFLATE text/html text/css application/javascript text/javascript image/svg+xml application/xml text/plain
</IfModule>
"""
CARPETAS_CONTENIDO = ("logo", "portada", "galeria", "noticias", "productos", "equipo")
REQUIERE = ("require is_file(__DIR__ . '/../src/web.php')\n"
            "    ? __DIR__ . '/../src/web.php'\n"
            "    : __DIR__ . '/_privado/src/web.php'; // hosting sin carpetas fuera de public_html\n")
HTACCESS_PRIVADO = "# Carpeta privada: Apache no debe servirla nunca.\nRequire all denied\n"

CONTEXTO_ESQUEMA = {
    "type": "object",
    "properties": {
        "sitio": {"type": "string", "description": "nombre del sitio o de la marca"},
        "descripcion": {"type": "string", "description": "de qué va la página y para qué sirve"},
        "publico": {"type": "string", "description": "a quién va dirigida (opcional)"},
        "tono": {"type": "string", "description": "cercano, formal, juvenil... (opcional)"},
        "idioma": {"type": "string", "description": "código de idioma, por defecto es"},
        "palabra_clave": {"type": "string", "description": "lo que buscaría un cliente para llegar a esta página (SEO)"},
        "motivo": {"type": "string", "enum": list(MOTIVOS),
                   "description": "dibujo de las imágenes de ejemplo; cada componente puede llevar el suyo con 'motivo'"},
    },
    "required": ["sitio", "descripcion"],
}


class ErrorPagina(ValueError):
    """La especificación de la página no es válida."""


def listar_componentes(destino: str | None = None) -> list[dict[str, Any]]:
    """Catálogo común y, si se da la carpeta del proyecto, sus componentes propios (marcados con propio: true)."""
    lista = catalogo_publico()
    if destino:
        for tipo, c in cargar_propios(Path(destino).expanduser()).items():
            lista.append({"tipo": tipo, "descripcion": c["descripcion"], "variantes": c["variantes"], "datos": c["esquema"],
                          "propio": True})
    return lista


def listar_gamas() -> list[dict[str, str]]:
    return [{"gama": g, "descripcion": d} for g, d in GAMAS.items()]


def listar_estilos() -> list[dict[str, str]]:
    return [{"estilo": e, "descripcion": d} for e, d in ESTILOS.items()]


def nombre_de(titulo: str) -> str:
    """'Alta de Clientes' -> 'alta-de-clientes'."""
    sin_tildes = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes.lower()).strip("-")[:60] or "pagina"


# ---------------------------------------------------------------- preparación de datos

class _Ejemplos:
    """Reparte imágenes de ejemplo (assets/img/ejemplo-<gama>-<motivo>-N.svg) donde faltan."""

    def __init__(self, gama: str) -> None:
        self.gama = gama
        self.cuenta: dict[str, int] = {}

    @property
    def usadas(self) -> bool:
        return bool(self.cuenta)

    def siguiente(self, motivo: str) -> str:
        n = self.cuenta.get(motivo, 0) % N_POR_MOTIVO + 1
        self.cuenta[motivo] = n
        return f"assets/img/ejemplo-{self.gama}-{motivo}-{n}.svg"


def _rellenar_imagenes(tipo: str, d: dict[str, Any], ej: _Ejemplos, motivo: str) -> None:
    for lista, clave, variantes, fijo in CATALOGO[tipo].get("imagenes", []):
        variante = d.get("variante") or next(iter(CATALOGO[tipo]["variantes"] or {"": 0}))
        if variantes and variante not in variantes:
            continue
        destinos = d.get(lista, []) if lista else [d]
        for item in destinos:
            if isinstance(item, dict) and not item.get(clave):
                item[clave] = ej.siguiente(fijo or motivo)


def _validar_contexto(contexto: Any) -> dict[str, Any]:
    if not isinstance(contexto, dict):
        raise ErrorPagina("'contexto' es un objeto {sitio, descripcion, publico, tono}")
    try:
        validar(contexto, CONTEXTO_ESQUEMA, "contexto")
    except ErrorComponente as err:
        raise ErrorPagina(str(err)) from err
    return contexto


def _secciones(componentes: list[Any], contexto: dict[str, Any], ej: _Ejemplos,
               propios: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    if not isinstance(componentes, list) or not componentes:
        raise ErrorPagina("la página necesita al menos un componente")
    salida = []
    for i, comp in enumerate(componentes, start=1):
        if not isinstance(comp, dict) or "tipo" not in comp:
            raise ErrorPagina(f"componente {i}: falta 'tipo'")
        tipo = comp["tipo"]
        if tipo not in CATALOGO and tipo not in propios:
            raise ErrorPagina(f"componente {i}: tipo desconocido {tipo!r}; los que hay: {', '.join([*CATALOGO, *propios])}. "
                              "Si hace falta uno nuevo, créalo con crear_componente.")
        motivo = comp.get("motivo") or contexto.get("motivo") or "paisaje"
        if motivo not in MOTIVOS:
            raise ErrorPagina(f"componente {i}: motivo {motivo!r} no existe; usa {', '.join(MOTIVOS)}")
        d = {"tipo": tipo, **copy.deepcopy({k: v for k, v in comp.items() if k not in ("tipo", "motivo")})}
        if tipo in CATALOGO:
            _rellenar_imagenes(tipo, d, ej, motivo)
        salida.append(d)
    return salida


def construir_config(contexto: dict[str, Any], componentes: list[Any], gama: str = "marino", estilo: str = "base",
                     nombre: str = "index", titulo: str | None = None, datos: dict[str, Any] | None = None,
                     actual: dict[str, Any] | None = None,
                     propios: dict[str, dict[str, Any]] | None = None) -> tuple[dict[str, Any], set[str]]:
    """Devuelve (config/sitio.json con la página añadida, motivos de imágenes de ejemplo usados). No escribe nada.

    Si ya hay una configuración (actual), la página se añade a ella y se respetan sus datos generales y su apariencia.
    """
    contexto = _validar_contexto(contexto)
    if gama not in GAMAS:
        raise ErrorPagina(f"gama desconocida {gama!r}; las que hay: {', '.join(GAMAS)}")
    if estilo not in ESTILOS:
        raise ErrorPagina(f"estilo desconocido {estilo!r}; los que hay: {', '.join(ESTILOS)}")
    if not _NOMBRE.match(nombre):
        raise ErrorPagina(f"nombre de página no válido: {nombre!r} (minúsculas, números y guiones)")
    try:
        if actual is not None:
            cfg = copy.deepcopy(actual)
            gama = cfg.get("apariencia", {}).get("gama", gama)
        else:
            cfg = nueva_config(contexto, estilo, gama, datos)
        ej = _Ejemplos(gama)
        secciones = _secciones(componentes, contexto, ej, propios or {})
        subir_datos_generales(cfg, secciones)
        motivo = contexto.get("motivo") or "paisaje"
        for lista, clave in (("galeria", "src"), ("noticias", "imagen")):  # listas generales sin imagen
            for item in cfg.get(lista) or []:
                if isinstance(item, dict) and not item.get(clave):
                    item[clave] = ej.siguiente(motivo)
        cfg["paginas"][nombre] = {"titulo": titulo or cfg["sitio"].get("titulo") or contexto["sitio"], "descripcion": contexto["descripcion"],
                                  "palabra_clave": contexto.get("palabra_clave", ""), "secciones": secciones}
        validar_config(cfg, propios)
    except ErrorConfig as err:
        raise ErrorPagina(str(err)) from err
    return cfg, set(ej.cuenta)


def json_bonito(cfg: dict[str, Any]) -> str:
    return json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"


def stub_php(nombre: str) -> str:
    return (
        "<?php\n\ndeclare(strict_types=1);\n\n"
        f"// Página \"{nombre}\". Su contenido está en config/sitio.json, en paginas.{nombre}:\n"
        "// para cambiar la web se edita ese JSON, no este archivo.\n"
        + REQUIERE + "\n"
        f"pintar_pagina('{nombre}', __DIR__);\n"
    )


def stub_articulo() -> str:
    return ("<?php\n\ndeclare(strict_types=1);\n\n"
            "// Artículos: articulo.php?a=<slug> pinta contenido/articulos/<slug>.html si está en config/sitio.json.\n"
            + REQUIERE + "\npintar_articulo(__DIR__);\n")


def stub_especial(funcion: str, que: str) -> str:
    return ("<?php\n\ndeclare(strict_types=1);\n\n"
            f"// {que}, generado desde config/sitio.json.\n" + REQUIERE + f"\n{funcion}();\n")


# ---------------------------------------------------------------- escritura

class _Escritor:
    def __init__(self, base: Path) -> None:
        self.base = base
        self.escritos: list[str] = []

    def copiar(self, origen: Path, destino: str, siempre: bool = False) -> None:
        d = self.base / destino
        if d.exists() and not siempre:
            return
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origen, d)
        self.escritos.append(destino)

    def escribir(self, contenido: str, destino: str) -> None:
        d = self.base / destino
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_text(contenido, encoding="utf-8")
        self.escritos.append(destino)

    def texto(self, contenido: str, destino: str) -> None:
        d = self.base / destino
        if d.exists():
            return
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_text(contenido, encoding="utf-8")
        self.escritos.append(destino)


def generar_pagina(
    contexto: dict[str, Any],
    componentes: list[Any],
    destino: str,
    gama: str = "marino",
    nombre: str | None = None,
    titulo: str | None = None,
    sobrescribir: bool = False,
    estilo: str = "base",
    datos: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Escribe (o amplía) la web en la carpeta del proyecto LAMP.

    destino/
      config/sitio.json            TODO lo configurable: datos, contacto, menú, noticias, galería, páginas
      config/sitio.schema.json     esquema para que el editor ayude; config/LEEME.md, el estándar
      public/<nombre>.php          tres líneas: pinta paginas.<nombre> del JSON (DocumentRoot = public/)
      public/assets/               css (base, 8 estilos, 10 gamas), js e imágenes
      src/                         web.php, ayudas.php y componentes/*.php
      datos/                       envíos de formularios
    Si config/sitio.json ya existe, la página se añade a él.
    """
    nombre = nombre or "index"
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ErrorPagina("'destino' tiene que ser una ruta absoluta")
    base = base.resolve()
    if base.exists() and not base.is_dir():
        raise ErrorPagina(f"{base} existe y no es una carpeta")
    ruta_cfg = base / "config" / "sitio.json"
    actual = None
    if ruta_cfg.exists():
        try:
            actual = json.loads(ruta_cfg.read_text(encoding="utf-8"))
        except json.JSONDecodeError as err:
            raise ErrorPagina(f"{ruta_cfg} no es un JSON válido: {err}") from err
        if nombre in actual.get("paginas", {}) and not sobrescribir:
            raise ErrorPagina(f"la página {nombre!r} ya está en {ruta_cfg}; pasa sobrescribir=true para reemplazarla")
    propios = cargar_propios(base)
    cfg, motivos = construir_config(contexto, componentes, gama, estilo, nombre, titulo, datos, actual, propios)
    gama = cfg["apariencia"]["gama"]

    w = _Escritor(base)
    for f in ("ayudas.php", "web.php", "reglas.json"):  # reglas.json va con web.php: se copian juntos
        w.copiar(PLANTILLAS / f, f"src/{f}", siempre=sobrescribir)
    for f in sorted((PLANTILLAS / "componentes").glob("*.php")):
        w.copiar(f, f"src/componentes/{f.name}", siempre=sobrescribir)
    for f in sorted((PLANTILLAS / "css").rglob("*.css")):
        w.copiar(f, f"public/assets/css/{f.relative_to(PLANTILLAS / 'css').as_posix()}")
    for f in sorted((PLANTILLAS / "js").glob("*.js")):
        w.copiar(f, f"public/assets/js/{f.name}")
    if motivos:
        carpeta = base / "public/assets/img"
        css_gama = (PLANTILLAS / "css" / "gamas" / f"{gama}.css").read_text(encoding="utf-8")
        nuevos = {m for m in motivos if not (carpeta / f"ejemplo-{gama}-{m}-1.svg").exists()}
        for f in escribir_imagenes(carpeta, gama, nuevos, css_gama):
            w.escritos.append(f"public/assets/img/{f}")
    w.texto(HTACCESS_PUBLICO, "public/.htaccess")
    for privada in ("src", "datos", "config", "contenido"):
        w.texto(HTACCESS_PRIVADO, f"{privada}/.htaccess")
    w.copiar(Path(__file__).parent / "ESTANDAR.md", "config/LEEME.md", siempre=True)
    for f in ("ver-web.cmd", "ver-web.command"):  # doble clic (Windows, macOS) para ver la web con php -S
        w.copiar(PLANTILLAS / "local" / f, f, siempre=True)
    (base / "ver-web.command").chmod(0o755)
    for c in CARPETAS_CONTENIDO:
        w.texto("", f"public/assets/img/{c}/.gitkeep")
    w.texto("", "public/assets/docs/.gitkeep")
    w.texto("", "contenido/articulos/.gitkeep")
    w.escribir(stub_especial("pintar_robots", "robots.txt"), "public/robots.php")
    w.escribir(stub_especial("pintar_sitemap", "sitemap.xml"), "public/sitemap.php")
    w.escribir(stub_articulo(), "public/articulo.php")
    w.escribir(json_bonito(esquema_json(propios)), "config/sitio.schema.json")
    w.escribir(json_bonito(cfg), "config/sitio.json")
    pagina = base / "public" / f"{nombre}.php"
    w.escribir(stub_php(nombre), f"public/{nombre}.php")

    avisos = ["Para cambiar la web edita config/sitio.json (ver config/LEEME.md). Las páginas PHP no se tocan."]
    if motivos:
        avisos.append("Hay imágenes de ejemplo (assets/img/ejemplo-*.svg): cámbialas en el JSON por las reales.")
    seo = revisar_seo(cfg)
    if actual is not None:
        avisos.append("La página se añadió a la configuración que ya había; se mantuvieron sus datos y su apariencia.")
    return {
        "pagina": str(pagina),
        "config": str(ruta_cfg),
        "archivos_escritos": w.escritos,
        "avisos": avisos,
        "seo": seo,
        "carpetas_de_contenido": [f"public/assets/img/{c}/" for c in CARPETAS_CONTENIDO] + ["public/assets/docs/"],
        "probar": f"Doble clic en ver-web.cmd (Windows) o ver-web.command (macOS; en Linux sh ver-web.command); o php -S localhost:8000 -t {base / 'public'}"
                  f" y abre http://localhost:8000/{nombre}.php",
        "apache": f"DocumentRoot debe apuntar a {base / 'public'}; config/, src/ y datos/ quedan fuera.",
    }
