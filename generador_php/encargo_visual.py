"""Editor visual del encargo: una página HTML autónoma que el diseñador rellena con clics y que descarga encargo.json.

Los datos (componentes con sus esquemas, estilos, gamas, bloques generales) se incrustan al crear la página,
así que no necesita servidor ni internet. Las reglas de "falta" son las mismas que revisar_encargo, que es
quien decide al final.
"""

from __future__ import annotations

import json
import re
from urllib.parse import quote
from pathlib import Path
from typing import Any

from .componentes import CATALOGO
from .config import BLOQUES, TIPOS_NEGOCIO, TIPOS_NEGOCIO_ES
from .imagenes import svg
from .recetas import ESTILOS, GAMAS

ARCHIVO = "editor-encargo.html"
_PLANTILLAS = Path(__file__).parent / "plantillas"
_COLORES = ("fondo", "superficie", "superficie-alt", "texto", "texto-suave", "borde", "primario", "sobre-primario",
            "acento", "portada-1", "portada-2", "sobre-portada")


def _tokens(css: str, prefijo: str) -> dict[str, str]:
    """Variables CSS del primer bloque :root (el modo claro)."""
    m = re.search(r":root\s*\{(.*?)\}", css, re.S)
    if not m:
        return {}
    return {k: v.strip() for k, v in re.findall(rf"--{prefijo}([a-z0-9-]+)\s*:\s*([^;]+);", m.group(1))}


def datos_editor() -> dict[str, Any]:
    css = _PLANTILLAS / "css"
    base = _tokens((css / "base.css").read_text(encoding="utf-8"), "")
    estilos, css_estilos, css_gamas = {}, {}, {}
    for nombre, desc in ESTILOS.items():
        f = css / "estilos" / f"{nombre}.css"
        css_estilos[nombre] = f.read_text(encoding="utf-8") if f.is_file() else ""
        t = _tokens(css_estilos[nombre], "")
        estilos[nombre] = {"descripcion": desc, "fuente": t.get("f-titulos", base.get("f-titulos", "serif")),
                           "radio": t.get("r-md", base.get("r-md", "12px"))}
    gamas = {}
    for nombre, desc in GAMAS.items():
        css_gamas[nombre] = (css / "gamas" / f"{nombre}.css").read_text(encoding="utf-8")
        t = _tokens(css_gamas[nombre], "c-")
        gamas[nombre] = {"descripcion": desc, "colores": {k: t.get(k, "#888") for k in _COLORES},
                         "imagenes": ["data:image/svg+xml," + quote(svg("paisaje", n, css_gamas[nombre]), safe=" =:/;,'()-.")
                                      for n in range(1, 7)]}
    sitio = json.loads(json.dumps(BLOQUES["sitio"]))
    sitio["properties"]["tipo"] = {"type": "string", "enum": TIPOS_NEGOCIO, "x-etiquetas": TIPOS_NEGOCIO_ES,
                                   "description": "No cambia el aspecto de la web: le dice a Google qué clase de negocio es, "
                                                  "para salir en búsquedas locales y en Google Maps."}
    return {
        "componentes": {k: {"descripcion": v["descripcion"], "variantes": v["variantes"] or {}, "esquema": v["esquema"]}
                        for k, v in CATALOGO.items()},
        "imagenes": {k: [[lista, clave, list(variantes or [])] for lista, clave, variantes, _ in v.get("imagenes", [])]
                     for k, v in CATALOGO.items()},
        "bloques": {"sitio": sitio, **{k: BLOQUES[k] for k in ("contacto", "redes", "menu", "noticias", "galeria")}},
        "estilos": estilos,
        "gamas": gamas,
        # Para las miniaturas y la vista previa: una página generada de verdad pintada con el CSS real.
        "css": {"base": (css / "base.css").read_text(encoding="utf-8"), "estilos": css_estilos, "gamas": css_gamas},
        "muestra": (_PLANTILLAS / "encargo" / "muestra.html").read_text(encoding="utf-8"),
    }


def editor_html() -> str:
    plantilla = (_PLANTILLAS / "encargo" / "editor.html").read_text(encoding="utf-8")
    datos = json.dumps(datos_editor(), ensure_ascii=False, separators=(",", ":"))
    datos = datos.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return plantilla.replace("/*__DATOS__*/null", datos, 1)


def crear_editor(destino: str) -> dict[str, Any]:
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ValueError("'destino' tiene que ser una ruta absoluta")
    base.mkdir(parents=True, exist_ok=True)
    f = base / ARCHIVO
    f.write_text(editor_html(), encoding="utf-8")
    return {"editor": str(f),
            "como_usarlo": "Ábrelo con doble clic en el navegador, rellénalo con clics y pulsa «Descargar encargo.json». "
                           "Deja encargo.json en la carpeta del proyecto y pide crear la web desde el encargo.",
            "nota": "Es una herramienta para el diseñador: no se sube al hosting (no está en public/)."}
