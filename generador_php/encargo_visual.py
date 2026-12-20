"""Editor visual del encargo: una página HTML autónoma que el diseñador rellena con clics y que guarda encargo.json.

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
from .reglas import REGLAS
from .propuestas import listar_propuestas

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
        "reglas": REGLAS,
        # lo primero que se enseña: diseños completos (estilo + gama + secciones); estilos y gamas sueltos, en «Avanzado»
        "propuestas": [{"id": p["id"], "categoria": p["categoria"], "nombre": p["nombre"], "resumen": p["resumen"],
                        "estilo": p["estilo"], "gama": p["gama"], "secciones": [c["tipo"] for c in p["componentes"]]}
                       for p in listar_propuestas()],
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


ENCARGO = "encargo.json"
# El encargo en blanco: lo mismo que el editor al empezar (portada con cabecera y pie, modo automático).
ENCARGO_VACIO: dict[str, Any] = {
    "version": 1, "generado_por": "generadorweb", "sitio": {}, "contacto": {}, "apariencia": {"modo": "auto"},
    "paginas": [{"nombre": "index", "componentes": [{"tipo": "cabecera"}, {"tipo": "portada"}, {"tipo": "pie"}]}],
}


def _js(dato: Any) -> str:
    texto = json.dumps(dato, ensure_ascii=False, separators=(",", ":"))
    return texto.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def editor_html(encargo: dict[str, Any] | None = None, proyecto: str = "") -> str:
    """La página del editor. Con encargo, se abre ya cargada con él; proyecto separa lo guardado en el navegador
    de cada proyecto (si no, todos los editores abiertos con doble clic compartirían el mismo borrador)."""
    plantilla = (_PLANTILLAS / "encargo" / "editor.html").read_text(encoding="utf-8")
    html = plantilla.replace("/*__DATOS__*/null", _js(datos_editor()), 1)
    if encargo is not None:
        html = html.replace("/*__ENCARGO__*/null", _js(encargo), 1)
    if proyecto:
        html = html.replace('/*__PROYECTO__*/""', _js(proyecto), 1)
    return html


def _leer_encargo(base: Path) -> dict[str, Any] | None:
    f = base / ENCARGO
    try:
        dato = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dato if isinstance(dato, dict) and dato.get("version") == 1 and isinstance(dato.get("paginas"), list) else None


def como_actualizarlo(base: Path) -> list[str]:
    return [
        f"Abre {base / ARCHIVO} con doble clic: se abre en el navegador, ya cargado con {ENCARGO}.",
        "Rellénalo con clics. Un contador dice lo que falta; lo que escribes se guarda solo en el navegador.",
        f"Pulsa «Guardar encargo.json» y guárdalo en {base}, sustituyendo el que hay. "
        "En Chrome y Edge se elige la carpeta; en otros navegadores se descarga y hay que moverlo a mano desde Descargas.",
        "Vuelve al asistente y pide: «/GeneradorWeb revisa el encargo». Te dirá lo que falte o creará la web.",
        f"Si el asistente cambia {ENCARGO}, pídele que actualice el editor (crear_editor_encargo) para abrirlo con los cambios.",
    ]


def crear_editor(destino: str) -> dict[str, Any]:
    """Deja editor-encargo.html en el proyecto, cargado con su encargo.json si lo hay."""
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ValueError("'destino' tiene que ser una ruta absoluta")
    base.mkdir(parents=True, exist_ok=True)
    f = base / ARCHIVO
    encargo = _leer_encargo(base)
    f.write_text(editor_html(encargo, str(base)), encoding="utf-8")
    return {"editor": str(f),
            "con_encargo": encargo is not None,
            "como_actualizarlo": como_actualizarlo(base),
            "nota": "Es una herramienta para el diseñador: no se sube al hosting (no está en public/)."}


def iniciar_encargo(destino: str) -> dict[str, Any]:
    """Primera vez en un proyecto: crea encargo.json en blanco (si no existe; nunca lo pisa) y el editor cargado con él."""
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ValueError("'destino' tiene que ser una ruta absoluta")
    base.mkdir(parents=True, exist_ok=True)
    f = base / ENCARGO
    nuevo = not f.exists()
    if nuevo:
        f.write_text(json.dumps(ENCARGO_VACIO, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    r = crear_editor(destino)
    return {"encargo": str(f), "encargo_nuevo": nuevo, "editor": r["editor"],
            "como_actualizarlo": r["como_actualizarlo"],
            "tambien": "Si prefiere no usar el editor, puede seguir hablando con el asistente: le preguntará el estilo, "
                       "los colores y las secciones.",
            "nota": r["nota"]}
