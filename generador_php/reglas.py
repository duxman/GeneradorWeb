"""Fuente única de las reglas que antes estaban copiadas a mano en Python, PHP y JavaScript.

REGLAS es declarativo y se guarda como plantillas/reglas.json (una prueba exige que esté al día). Lo leen:
  - Python: aplicar() en este módulo (validar, revisar el encargo, rellenar con ejemplos);
  - PHP: con_datos_del_sitio() y relieve_de() en web.php, desde src/reglas.json del proyecto;
  - el editor del encargo (JS): datosConDefectos() y claseRelieve(), incrustadas en sus datos.
Los tres intérpretes son pequeños y hacen exactamente lo mismo; pruebas/test_reglas.py compara Python con PHP y JS.

Valores por defecto de una sección (defectos[tipo]): lista de reglas que solo rellenan campos vacíos
(None, "", [] o {}). Rutas con puntos dentro de la configuración del sitio (sitio.nombre, contacto.telefono...).
  {"campo": c, "de": [rutas]}              primer valor no vacío de las rutas; con "max": m, si d[m] es un entero
                                            mayor que 0 y el valor es una lista, se recorta a d[m] elementos
  {"campo": c, "de": [rutas], "si_no_existe": true}   solo si la clave no está (aunque valga false) y el valor es verdadero
  {"grupo": {campo: ruta}, "numerico": true}           todos o ninguno: si todos los campos están vacíos y todas las
                                                        rutas son números (o textos numéricos)
  {"campo": c, "nombres": {"primero": [rutas], "lista": ruta}}  lista [{"nombre": n}] con el primer texto no vacío de
                                                        «primero» seguido de los textos de la lista; sin vacíos, recortados
  {"campo": c, "plantilla": "© {año} {sitio.nombre}"}  {año} = año actual; {ruta} = su texto; espacios sobrantes fuera
  {"campo": c, "elegir": {"de": ruta, "claves": [...]}} objeto con esas claves de la ruta, solo las no vacías
"""

from __future__ import annotations

import copy
import datetime
import json
import re
from pathlib import Path
from typing import Any

ARCHIVO = Path(__file__).parent / "plantillas" / "reglas.json"

REGLAS: dict[str, Any] = {
    "version": 1,
    "defectos": {
        "cabecera": [
            {"campo": "sitio", "de": ["sitio.nombre"]},
            {"campo": "logo", "de": ["sitio.logo"]},
            {"campo": "enlaces", "de": ["menu"]},
            {"campo": "selector_modo", "de": ["apariencia.selector_modo"], "si_no_existe": True},
        ],
        "portada": [
            {"campo": "titulo", "de": ["sitio.titulo", "sitio.nombre"]},
            {"campo": "texto", "de": ["sitio.descripcion"]},
        ],
        "noticias": [{"campo": "elementos", "de": ["noticias"], "max": "max"}],
        "galeria": [{"campo": "imagenes", "de": ["galeria"], "max": "max"}],
        "contacto": [
            *({"campo": k, "de": [f"contacto.{k}"]} for k in ("direccion", "localidad", "telefono", "correo", "horario", "imagen")),
            {"grupo": {"latitud": "sitio.alcance.latitud", "longitud": "sitio.alcance.longitud"}, "numerico": True},
        ],
        "zonas": [
            {"campo": "elementos", "nombres": {"primero": ["sitio.alcance.zona", "contacto.localidad"], "lista": "sitio.alcance.zonas"}},
        ],
        "pie": [
            {"campo": "sitio", "de": ["sitio.nombre"]},
            {"campo": "texto", "plantilla": "© {año} {sitio.nombre}"},
            {"campo": "contacto", "elegir": {"de": "contacto", "claves": ["telefono", "whatsapp", "correo", "direccion"]}},
            {"campo": "redes", "de": ["redes"]},
        ],
    },
    "apariencia": {
        "relieve": "suave",
        # separador por defecto de cada estilo (los que no están: ninguno)
        "separador_por_estilo": {"comercial": "diagonal", "retro": "diagonal", "elegante": "curva", "calido": "curva",
                                 "brutal": "zigzag", "collage": "onda"},
        # secciones que alternan fondo cuando van seguidas (relieve suave o intenso)
        "con_fondo_alterno": ["categorias", "cifras", "contacto", "faq", "formulario", "galeria", "noticias", "pasos",
                              "presupuesto", "productos", "tabla", "tarjetas", "testimonios", "texto", "zonas"],
    },
}


def campos_con_defecto(tipo: str) -> tuple[str, ...]:
    """Los campos de una sección que se pueden dejar vacíos porque salen de los datos generales."""
    campos: list[str] = []
    for r in REGLAS["defectos"].get(tipo, []):
        campos += list(r["grupo"]) if "grupo" in r else [r["campo"]]
    return tuple(campos)


def vacio(v: Any) -> bool:
    return v is None or v == "" or v == [] or v == {}


def _ruta(cfg: Any, ruta: str) -> Any:
    v = cfg
    for parte in ruta.split("."):
        if not isinstance(v, dict):
            return None
        v = v.get(parte)
    return v


def _numero(v: Any) -> bool:
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return True
    if isinstance(v, str):
        return re.fullmatch(r"\s*[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?\s*", v) is not None
    return False


def _texto(v: Any) -> str:
    return v.strip() if isinstance(v, str) else ""


def aplicar(tipo: str, d: dict[str, Any], cfg: dict[str, Any], año: int | None = None) -> dict[str, Any]:
    """Completa una sección con los datos generales del sitio, sin pisar lo que ya tenga."""
    d = copy.deepcopy(d)
    for r in REGLAS["defectos"].get(tipo, []):
        if "grupo" in r:
            fuentes = [_ruta(cfg, ruta) for ruta in r["grupo"].values()]
            if all(vacio(d.get(c)) for c in r["grupo"]) and all(_numero(v) for v in fuentes):
                for c, v in zip(r["grupo"], fuentes):
                    d[c] = copy.deepcopy(v)
            continue
        campo = r["campo"]
        if r.get("si_no_existe"):
            if campo not in d:
                v = next((x for x in (_ruta(cfg, ruta) for ruta in r["de"]) if not vacio(x)), None)
                if v:
                    d[campo] = copy.deepcopy(v)
            continue
        if not vacio(d.get(campo)):
            continue
        if "de" in r:
            v = next((x for x in (_ruta(cfg, ruta) for ruta in r["de"]) if not vacio(x)), None)
            if isinstance(v, list) and "max" in r:
                m = d.get(r["max"])
                if isinstance(m, int) and not isinstance(m, bool) and m > 0:
                    v = v[:m]
        elif "nombres" in r:
            primero = next((_texto(x) for x in (_ruta(cfg, ruta) for ruta in r["nombres"]["primero"]) if _texto(x)), "")
            lista = _ruta(cfg, r["nombres"]["lista"])
            nombres = [primero] + [_texto(x) for x in (lista if isinstance(lista, list) else [])]
            v = [{"nombre": n} for n in nombres if n]
        elif "plantilla" in r:
            texto = r["plantilla"].replace("{año}", str(año or datetime.date.today().year))
            texto = re.sub(r"\{([a-z_.]+)\}", lambda m: _texto(_ruta(cfg, m.group(1))), texto)
            v = " ".join(texto.split())
        elif "elegir" in r:
            origen = _ruta(cfg, r["elegir"]["de"])
            origen = origen if isinstance(origen, dict) else {}
            v = {k: origen[k] for k in r["elegir"]["claves"] if not vacio(origen.get(k))}
        else:
            raise ValueError(f"regla desconocida en {tipo}: {r}")
        if not vacio(v):
            d[campo] = copy.deepcopy(v)
    return d


def texto_reglas() -> str:
    return json.dumps(REGLAS, ensure_ascii=False, indent=1) + "\n"


def escribir() -> None:
    ARCHIVO.write_text(texto_reglas(), encoding="utf-8")


if __name__ == "__main__":
    escribir()
    print(f"escrito {ARCHIVO}")
