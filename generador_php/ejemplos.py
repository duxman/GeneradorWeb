"""Datos de ejemplo (lorem ipsum variado) para lo que falte en un encargo: sirven para ver el formato de la web
antes de tener los textos reales. El editor visual tiene la misma regla en JavaScript (rellenarEjemplos).

Solo se inventa lo que hace falta para que la sección se vea completa: los datos obligatorios que no
aportan ni la sección ni los datos generales, el título de la sección, y en los elementos nuevos sus textos visibles.
Nunca se inventan imágenes (ya se ponen de ejemplo), enlaces reales, ni datos de contacto.
"""

from __future__ import annotations

from typing import Any

from .componentes import CATALOGO
from .config import aplicar_defectos

PALABRAS = ("lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et "
            "dolore magna aliqua enim ad minim veniam quis nostrud exercitation ullamco laboris nisi aliquip ex ea "
            "commodo consequat duis aute irure in reprehenderit voluptate velit esse cillum fugiat nulla pariatur "
            "excepteur sint occaecat cupidatat non proident sunt culpa qui officia deserunt mollit anim id est "
            "laborum").split()
CORTOS = {"titulo", "nombre", "categoria", "cargo", "pregunta"}
LARGOS = {"texto", "resumen", "intro", "descripcion", "respuesta", "entradilla", "detalle", "nota"}
NO_INVENTAR = {"imagen", "src", "grande", "logo", "foto", "alt", "url", "correo", "telefono", "direccion", "icono",
               "schema", "variante", "pie_imagen", "mensaje_ok", "texto_vacia"}
VACIO = (None, "", [], {})


class Lorem:
    """Generador determinista: el mismo encargo da los mismos textos, pero variados entre sí."""

    def __init__(self, semilla: int = 7) -> None:
        self.n = semilla

    def _sig(self) -> int:
        self.n = (self.n * 1103515245 + 12345) % 2**31
        return self.n

    def palabras(self, minimo: int, maximo: int) -> list[str]:
        cuantas = minimo + (self._sig() >> 8) % (maximo - minimo + 1)
        return [PALABRAS[(self._sig() >> 8) % len(PALABRAS)] for _ in range(cuantas)]

    def titulo(self) -> str:
        p = self.palabras(2, 4)
        return " ".join(p).capitalize()

    def frase(self, minimo: int = 8, maximo: int = 16) -> str:
        return " ".join(self.palabras(minimo, maximo)).capitalize() + "."

    def parrafo(self) -> str:
        return " ".join(self.frase() for _ in range(2 + (self._sig() >> 8) % 2))

    def numero(self, minimo: int, maximo: int) -> int:
        return minimo + (self._sig() >> 8) % (maximo - minimo + 1)


def _texto(clave: str, esq: dict[str, Any], i: int, l: Lorem) -> Any:
    if esq.get("enum"):
        return esq["enum"][0]
    if esq.get("pattern") and "\\d{4}" in esq["pattern"] or clave == "fecha":
        return f"2026-{12 - i % 12:02d}-{l.numero(1, 28):02d}"
    if esq.get("pattern"):  # identificadores tipo campo o nombre de formulario
        return f"{clave}_{i + 1}"
    if clave == "valor":
        return str(l.numero(5, 950))
    if clave in LARGOS:
        return l.frase(10, 22) if clave != "texto" else l.frase(8, 18)
    return l.titulo()


def _valor(clave: str, esq: dict[str, Any], i: int, l: Lorem) -> Any:
    t = esq.get("type")
    if t == "object":
        return _nuevo_elemento(esq, i, l)
    if t == "array":
        cuantos = max(esq.get("minItems", 0), 3)
        return [_valor(clave, esq.get("items", {}), j, l) for j in range(cuantos)]
    if t in ("number", "integer"):
        if clave in ("precio", "precio_anterior"):
            return l.numero(9, 149) + (0 if t == "integer" else 0.9)
        return max(esq.get("minimum", 1), min(esq.get("maximum", 5), l.numero(1, 5)))
    if t == "boolean":
        return False
    if isinstance(t, list):  # celdas de tabla
        return l.titulo()
    return l.parrafo() if clave == "parrafos" else _texto(clave, esq, i, l)


def _nuevo_elemento(esq: dict[str, Any], i: int, l: Lorem) -> dict[str, Any]:
    """Un elemento nuevo de una lista: sus obligatorios y sus textos visibles."""
    req = set(esq.get("required", []))
    d = {}
    for k, s in (esq.get("properties") or {}).items():
        if k in NO_INVENTAR and k not in req:
            continue
        if k in req or (s.get("type") == "string" and not s.get("enum") and (k in CORTOS or k in LARGOS or k == "fecha")):
            d[k] = _valor(k, s, i, l)
    return d


def _rellenar_dentro(esq: dict[str, Any], valor: Any, ruta: str, l: Lorem, cambios: list[str]) -> None:
    """Completa los obligatorios que falten dentro de lo que ya aportó el diseñador."""
    if esq.get("type") == "object" and isinstance(valor, dict):
        for k in esq.get("required", []):
            if valor.get(k) in VACIO and k in esq.get("properties", {}):
                valor[k] = _valor(k, esq["properties"][k], 0, l)
                cambios.append(f"{ruta}.{k}")
        for k, s in (esq.get("properties") or {}).items():
            if valor.get(k) not in VACIO:
                _rellenar_dentro(s, valor[k], f"{ruta}.{k}", l, cambios)
    elif esq.get("type") == "array" and isinstance(valor, list):
        for i, v in enumerate(valor):
            _rellenar_dentro(esq.get("items", {}), v, f"{ruta}[{i + 1}]", l, cambios)


def rellenar_componente(tipo: str, datos: dict[str, Any], cfg: dict[str, Any], donde: str, l: Lorem,
                        cambios: list[str]) -> None:
    """Modifica datos (los de la sección, sin los generales) para que la sección se vea completa."""
    esq = CATALOGO[tipo]["esquema"]
    con_generales = aplicar_defectos(tipo, datos, cfg)
    for k in [*esq.get("required", []), *(["titulo"] if "titulo" in esq.get("properties", {}) else [])]:
        if con_generales.get(k) in VACIO and datos.get(k) in VACIO:
            datos[k] = _valor(k, esq["properties"][k], 0, l)
            cambios.append(f"{donde} › {k}")
    if tipo == "tabla" and datos.get("columnas") and not datos.get("filas"):
        datos["filas"] = [[l.titulo() for _ in datos["columnas"]] for _ in range(3)]
        cambios.append(f"{donde} › filas")
    if tipo == "formulario" and any(c.get("nombre", "").startswith("nombre_") for c in datos.get("campos", [])):
        datos["campos"] = [{"nombre": "nombre", "etiqueta": "Nombre", "obligatorio": True},
                           {"nombre": "correo", "etiqueta": "Correo", "tipo": "email", "obligatorio": True},
                           {"nombre": "mensaje", "etiqueta": "Mensaje", "tipo": "textarea"}]
    for k, s in esq.get("properties", {}).items():
        if datos.get(k) not in VACIO:
            _rellenar_dentro(s, datos[k], f"{donde} › {k}", l, cambios)


def rellenar_encargo(e: dict[str, Any]) -> list[str]:
    """Rellena con ejemplos lo que falte en un encargo ya leído (leer_encargo / leer_encargo_json).
    Devuelve qué se ha inventado, para decírselo al usuario."""
    from .config import nueva_config

    l = Lorem()
    cambios: list[str] = []
    if not e["sitio"].get("nombre"):
        e["sitio"]["nombre"] = "Lorem Ipsum"
        cambios.append("Negocio › nombre")
    if not e["sitio"].get("descripcion"):
        e["sitio"]["descripcion"] = l.frase(12, 20)
        cambios.append("Negocio › descripcion")
    for clave, defecto in (("estilo", "base"), ("gama", "marino")):
        if not e["apariencia"].get(clave):
            e["apariencia"][clave] = defecto
            cambios.append(f"Apariencia › {clave} ({defecto})")
    if not e["paginas"]:
        e["paginas"].append({"nombre": "index", "componentes": [
            {"tipo": t, "_donde": f"Página index › {t}"} for t in ("cabecera", "portada", "tarjetas", "pie")]})
        cambios.append("Página index (cabecera, portada, tarjetas, pie)")
    generales = {k: e[k] for k in ("redes", "menu", "noticias", "galeria") if e.get(k)}
    cfg = nueva_config({"sitio": e["sitio"]["nombre"], "descripcion": e["sitio"]["descripcion"]}, "base", "marino",
                       {"sitio": {k: v for k, v in e["sitio"].items() if k not in ("nombre", "descripcion")},
                        "contacto": e.get("contacto") or {}, **generales})
    for p in e["paginas"]:
        for c in p["componentes"]:
            datos = {k: v for k, v in c.items() if k not in ("tipo", "_donde")}
            rellenar_componente(c["tipo"], datos, cfg, c.get("_donde", f"Página {p['nombre']} › {c['tipo']}"), l, cambios)
            c.update(datos)
    return cambios

