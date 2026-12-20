"""encargo.json como único origen al crear una web: el editor visual y el chat escriben en el mismo archivo.

actualizar_encargo aplica a encargo.json los cambios que acuerda el asistente con la persona por el chat, y vuelve a
crear el editor para que se abra con ellos. convertir_encargo pasa un ENCARGO.md (obsoleto) a encargo.json.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .encargo import ARCHIVO, ARCHIVO_JSON, ErrorEncargo, leer_encargo, leer_encargo_json, revisar_encargo
from .encargo_visual import ENCARGO_VACIO, crear_editor

OBJETOS = ("sitio", "contacto", "apariencia", "ia")
LISTAS = ("redes", "menu", "noticias", "galeria", "articulos")


def _base(destino: str) -> Path:
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ErrorEncargo("'destino' tiene que ser una ruta absoluta")
    return base


def _escribir(base: Path, encargo: dict[str, Any]) -> dict[str, Any]:
    """Comprueba el formato, guarda encargo.json, rehace el editor y devuelve la revisión."""
    errores = leer_encargo_json(copy.deepcopy(encargo))["errores_de_formato"]
    if errores:
        raise ErrorEncargo("No se ha guardado nada; el encargo quedaría mal:\n- " + "\n- ".join(errores))
    base.mkdir(parents=True, exist_ok=True)
    (base / ARCHIVO_JSON).write_text(json.dumps(encargo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    editor = crear_editor(str(base))
    rev = revisar_encargo(encargo, str(base))
    return {"encargo": str(base / ARCHIVO_JSON), "editor": editor["editor"], "revision": rev,
            "siguiente": ("generar_desde_encargo" if rev["listo"] else
                          "Pregunta a la persona lo que falta (revision.faltan) y vuelve a llamar a actualizar_encargo.")}


def actualizar_encargo(destino: str, cambios: dict[str, Any]) -> dict[str, Any]:
    """Aplica cambios a encargo.json (lo crea en blanco si no existe).

    cambios, con las mismas claves que encargo.json:
      sitio, contacto, apariencia, ia: se mezclan clave a clave (null borra la clave; un objeto dentro, como
        sitio.alcance, se sustituye entero);
      redes, menu, noticias, galeria, articulos: la lista entera se sustituye;
      paginas: lista de páginas; cada una sustituye a la que tenga su nombre o se añade al final;
        {"nombre": "x", "borrar": true} la quita.
    """
    base = _base(destino)
    if not isinstance(cambios, dict) or not cambios:
        raise ErrorEncargo("cambios tiene que ser un objeto con lo que cambia (sitio, contacto, paginas...)")
    desconocidas = set(cambios) - set(OBJETOS) - set(LISTAS) - {"paginas"}
    if desconocidas:
        raise ErrorEncargo(f"claves que no existen en el encargo: {', '.join(sorted(desconocidas))}")
    ruta = base / ARCHIVO_JSON
    if ruta.is_file():
        try:
            encargo = json.loads(ruta.read_text(encoding="utf-8"))
        except json.JSONDecodeError as err:
            raise ErrorEncargo(f"{ruta} no es JSON válido (línea {err.lineno}); arréglalo o bórralo") from err
    elif (base / ARCHIVO).is_file():
        raise ErrorEncargo("Este proyecto tiene ENCARGO.md (obsoleto): conviértelo antes con convertir_encargo")
    else:
        encargo = copy.deepcopy(ENCARGO_VACIO)
    for k in OBJETOS:
        if k not in cambios:
            continue
        if not isinstance(cambios[k], dict):
            raise ErrorEncargo(f"{k}: tiene que ser un objeto")
        actual = encargo.get(k) if isinstance(encargo.get(k), dict) else {}
        for clave, valor in cambios[k].items():
            if valor is None:
                actual.pop(clave, None)
            else:
                actual[clave] = valor
        encargo[k] = actual
    for k in LISTAS:
        if k in cambios:
            if not isinstance(cambios[k], list):
                raise ErrorEncargo(f"{k}: tiene que ser una lista")
            encargo[k] = cambios[k]
    if "paginas" in cambios:
        if not isinstance(cambios["paginas"], list):
            raise ErrorEncargo("paginas: tiene que ser una lista")
        paginas = [p for p in encargo.get("paginas") or [] if isinstance(p, dict)]
        for p in cambios["paginas"]:
            if not isinstance(p, dict) or not isinstance(p.get("nombre"), str) or not p["nombre"].strip():
                raise ErrorEncargo("cada página de cambios.paginas necesita su nombre")
            nombre = p["nombre"].strip().lower()
            i = next((n for n, x in enumerate(paginas) if str(x.get("nombre", "")).lower() == nombre), None)
            if p.get("borrar"):
                if i is not None:
                    paginas.pop(i)
                continue
            nueva = {**{k: v for k, v in p.items() if k != "borrar"}, "nombre": nombre}
            if i is None:
                paginas.append(nueva)
            else:
                paginas[i] = nueva
        encargo["paginas"] = paginas
    encargo["version"] = 1
    return _escribir(base, encargo)


def a_json(e: dict[str, Any]) -> dict[str, Any]:
    """Un encargo ya leído (de ENCARGO.md) en el formato de encargo.json."""
    paginas = [{**{k: v for k, v in p.items() if k != "componentes"},
                "componentes": [{k: v for k, v in c.items() if not k.startswith("_")} for c in p["componentes"]]}
               for p in e["paginas"]]
    salida = {"version": 1, "generado_por": "convertido-de-ENCARGO.md",
              **{k: e[k] for k in ("sitio", "contacto", "apariencia", "redes", "menu", "noticias", "galeria") if e.get(k)},
              "paginas": paginas}
    return salida


def convertir_encargo(destino: str, sobrescribir: bool = False) -> dict[str, Any]:
    """Pasa ENCARGO.md (obsoleto) a encargo.json y crea el editor con él. ENCARGO.md no se toca."""
    base = _base(destino)
    md = base / ARCHIVO
    if not md.is_file():
        raise ErrorEncargo(f"no existe {md}")
    if (base / ARCHIVO_JSON).exists() and not sobrescribir:
        raise ErrorEncargo(f"ya existe {base / ARCHIVO_JSON}; pasa sobrescribir=true para cambiarlo por el de ENCARGO.md")
    e = leer_encargo(md.read_text(encoding="utf-8"))
    if e["errores_de_formato"]:
        raise ErrorEncargo("ENCARGO.md tiene errores de formato:\n- " + "\n- ".join(e["errores_de_formato"]))
    r = _escribir(base, a_json(e))
    r["nota"] = "ENCARGO.md se queda como estaba, pero ya no se usa: a partir de ahora manda encargo.json."
    return r
