"""Encargo de web: plantilla en Markdown que rellena el diseñador eligiendo los componentes estándar.

Flujo: crear_plantilla(destino) deja ENCARGO.md en el proyecto → el diseñador marca componentes y rellena datos →
revisar_encargo() dice qué falta (lo que bloquea), qué conviene y qué imágenes hay que entregar →
generar_desde_encargo() crea la web (config/sitio.json y páginas) cuando no falta nada.

Formato de los datos (lo explica también la propia plantilla):
  - clave: valor                        un dato
  - clave:                              una lista, un elemento por línea:
    - titulo: Pan | resumen: Rico         elemento con varios datos separados por |
    - Un párrafo de texto                 elemento que es solo texto
  - boton: texto: Pide cita | url: contacto.php        un dato con partes
  dentro de un elemento, una lista va separada por ; (ventajas: Envío gratis ; Garantía)
  y los enlaces como Texto -> url (enlaces: Inicio -> ./ ; Contacto -> contacto.php)
Lo que va entre <!-- y --> son ayudas y se ignora.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

from .componentes import CATALOGO, ErrorComponente, validar
from .config import BLOQUES, DEFECTOS, TIPOS_NEGOCIO, aplicar_defectos, nueva_config
from .recetas import ESTILOS, GAMAS

ARCHIVO = "ENCARGO.md"
ARCHIVO_JSON = "encargo.json"
CLAVES_IMAGEN = {"imagen", "src", "logo", "imagen_social", "favicon", "grande"}
_COMENTARIO = re.compile(r"<!--.*?-->", re.S)
_PAGINA = re.compile(r"^##\s+P[áa]gina:\s*([a-z0-9][a-z0-9-]*)\s*$", re.I)
_SECCION = re.compile(r"^##\s+(\d+)\.")
_MARCA = re.compile(r"^-\s*\[([ xX])\]\s*([a-z][a-z0-9-]*)")
_DATOS = re.compile(r"^####\s+([a-z][a-z0-9-]*)(?:\s*\((\d+)\))?\s*$")
_LINEA = re.compile(r"^(\s*)-\s+(.*)$")


class ErrorEncargo(ValueError):
    """El encargo no se puede usar todavía."""


# ---------------------------------------------------------------- plantilla

def _ayuda(esq: dict[str, Any]) -> str:
    partes = []
    if "enum" in esq:
        partes.append(" | ".join(esq["enum"]))
    elif esq.get("type") == "boolean":
        partes.append("si o no")
    elif esq.get("type") in ("integer", "number"):
        partes.append("número")
    if esq.get("description"):
        partes.append(esq["description"])
    return f"  <!-- {'; '.join(partes)} -->" if partes else ""


def _campos_item(esq: dict[str, Any]) -> str:
    props = esq.get("properties", {})
    req = set(esq.get("required", []))
    return " | ".join(f"{k}{'*' if k in req else ''}: " for k in props).rstrip()


def _bloque_campos(esq: dict[str, Any], omitir: tuple[str, ...] = ()) -> list[str]:
    lineas = []
    req = set(esq.get("required", []))
    for k, sub in esq.get("properties", {}).items():
        if k in omitir:
            continue
        estrella = "*" if k in req else ""
        if sub.get("type") == "array":
            items = sub.get("items", {})
            lineas.append(f"- {k}{estrella}:{_ayuda(sub)}")
            if items.get("type") == "object":
                lineas.append(f"  - {_campos_item(items)}")
            elif items.get("type") == "array":
                lineas.append("  - celda ; celda ; celda")
            else:
                lineas.append("  - ")
        elif sub.get("type") == "object":
            lineas.append(f"- {k}{estrella}: {_campos_item(sub)}")
        else:
            lineas.append(f"- {k}{estrella}: {_ayuda(sub).strip()}")
    return lineas


def plantilla_encargo() -> str:
    """El ENCARGO.md en blanco, generado desde el catálogo para que siempre esté al día."""
    sitio = BLOQUES["sitio"]
    contacto = BLOQUES["contacto"]
    L = [
        "# Encargo de web · GeneradorWeb",
        "",
        "> **Obsoleto desde la 0.9.** El encargo es ahora `encargo.json`, que se rellena con `editor-encargo.html` o hablando",
        "> con el asistente. Esta plantilla se sigue leyendo, pero ya no se mantiene: pide «convierte ENCARGO.md a encargo.json».",
        "",
        "<!--",
        "Cómo rellenarlo:",
        "1. Escribe después de los dos puntos. Lo marcado con * es obligatorio. Lo que va entre estas marcas es ayuda.",
        "2. En cada página, marca con [x] los componentes que quieras, en el orden en que se verán",
        "   (puedes mover las líneas). Rellena después sus datos en «Datos de los componentes».",
        "3. Listas: un elemento por línea empezando por «  - ». Varios datos de un elemento se separan con |.",
        "   Dentro de un elemento, una lista va separada por ; y un enlace es «Texto -> dirección».",
        "4. Imágenes: pon la ruta donde estará (assets/img/galeria/foto.jpg) y entrega el archivo con ese nombre.",
        "   Si no hay imagen todavía, déjalo vacío y se pondrá una de ejemplo.",
        "5. Para otra página, copia todo el bloque «## Página: index» y cambia el nombre (contacto, servicios...).",
        "Cuando esté listo, pide /GeneradorWeb usar ENCARGO.md: lo revisará y te dirá qué falta.",
        "-->",
        "",
        "## 1. Negocio",
    ]
    L += [l.replace("- descripcion:", "- descripcion*:") for l in _bloque_campos(sitio) if not l.startswith("- tipo")]
    L.append(f"- tipo:  <!-- {' | '.join(TIPOS_NEGOCIO)} -->")
    L += ["", "## 2. Contacto, redes y menú"]
    L += _bloque_campos(contacto)
    L += ["- redes:", "  - texto: Instagram | url: https://", "- menu:", "  - texto: Inicio | url: ./", ""]
    L += ["## 3. Apariencia", f"- estilo*:  <!-- {' | '.join(ESTILOS)} -->", f"- gama*:  <!-- {' | '.join(GAMAS)} -->",
          "- modo: auto  <!-- auto | claro | oscuro -->",
          "- relieve: suave  <!-- suave | intenso | plano -->",
          "- movimiento: suave  <!-- suave | ninguno -->",
          "- separador:  <!-- curva | diagonal | onda | zigzag | ninguno; vacío = el del estilo -->", ""]
    L += ["## 4. Listas generales (las usan las secciones de noticias y galería)", "- noticias:",
          f"  - {_campos_item(BLOQUES['noticias']['items'])}", "- galeria:",
          f"  - {_campos_item(BLOQUES['galeria']['items'])}", ""]
    L += ["## Página: index", "- titulo:  <!-- hasta 60 caracteres -->", "- descripcion:  <!-- 70 a 160 caracteres -->",
          "- palabra_clave:  <!-- lo que buscaría un cliente para llegar aquí -->", "", "### Componentes",
          "<!-- Marca con [x] y ordena. Para repetir uno, duplica su línea y su bloque de datos con (2), (3)... -->"]
    for tipo, c in CATALOGO.items():
        variantes = f" (variantes: {', '.join(c['variantes'])})" if c["variantes"] else ""
        L.append(f"- [ ] {tipo}  <!-- {c['descripcion']}{variantes} -->")
    L += ["", "### Datos de los componentes",
          "<!-- Solo cuentan los de los componentes marcados. Lo que esté vacío en cabecera, portada, noticias, galería,",
          "     contacto y pie se toma de los apartados 1 a 4. -->"]
    for tipo, c in CATALOGO.items():
        L += ["", f"#### {tipo}"]
        L += _bloque_campos(c["esquema"])
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- lectura

def _pares(texto: str) -> dict[str, str]:
    salida = {}
    for parte in texto.split("|"):
        if ":" in parte:
            k, v = parte.split(":", 1)
            k = k.strip().rstrip("*").strip()
            if k:
                salida[k] = v.strip()
    return salida


def _enlace(txt: str) -> dict[str, str] | None:
    if "->" in txt:
        t, u = txt.split("->", 1)
        return {"texto": t.strip(), "url": u.strip()} if t.strip() and u.strip() else None
    p = _pares(txt)
    return {"texto": p.get("texto", ""), "url": p.get("url", "")} if p.get("texto") and p.get("url") else None


def _valor(txt: str, esq: dict[str, Any], donde: str, errores: list[str]) -> Any:
    tipo = esq.get("type")
    txt = txt.strip()
    if txt == "":
        return None
    if tipo == "boolean":
        if txt.lower() in ("si", "sí", "x", "true"):
            return True
        if txt.lower() in ("no", "false"):
            return False
        errores.append(f"{donde}: pon si o no")
        return None
    if tipo in ("integer", "number"):
        try:
            n = float(txt.replace(".", "").replace(",", ".")) if "," in txt else float(txt)
            return int(n) if tipo == "integer" else n
        except ValueError:
            errores.append(f"{donde}: «{txt}» no es un número")
            return None
    if tipo == "object":
        if set(esq.get("properties", {})) == {"texto", "url"} and "->" in txt:
            return _enlace(txt)
        p = {k: v for k, v in _pares(txt).items() if v}
        return {k: _valor(v, esq["properties"].get(k, {"type": "string"}), f"{donde}.{k}", errores) for k, v in p.items()} or None
    if tipo == "array":
        partes = [x.strip() for x in txt.split(";") if x.strip()]
        items = esq.get("items", {})
        if items.get("type") == "object":
            lista = [_enlace(x) if set(items.get("properties", {})) >= {"texto", "url"} else _pares(x) for x in partes]
            return [x for x in lista if x] or None
        return partes or None
    return txt


def _item(txt: str, esq: dict[str, Any], donde: str, errores: list[str]) -> Any:
    tipo = esq.get("type")
    if tipo == "object":
        props = esq.get("properties", {})
        if set(props) == {"texto", "url"}:
            return _enlace(txt)
        d = {}
        for k, v in _pares(txt).items():
            val = _valor(v, props.get(k, {"type": "string"}), f"{donde}.{k}", errores)
            if val not in (None, "", []):
                d[k] = val
        return d or None
    if tipo == "array":
        return [x.strip() for x in txt.split(";")] if txt.strip() else None
    return _valor(txt, esq, donde, errores)


def _leer_bloque(lineas: list[str], esq: dict[str, Any], donde: str, errores: list[str]) -> dict[str, Any]:
    """Convierte las líneas «- clave: valor» (y sus sublistas) en datos según el esquema."""
    props = esq.get("properties", {})
    datos: dict[str, Any] = {}
    actual: str | None = None
    for linea in lineas:
        m = _LINEA.match(linea)
        if not m:
            continue
        sangria, resto = len(m.group(1)), m.group(2)
        if sangria == 0:
            if ":" not in resto:
                continue
            k, v = resto.split(":", 1)
            k = k.strip().rstrip("*").strip()
            actual = k
            if k not in props:
                if v.strip():
                    errores.append(f"{donde}: «{k}» no es un dato de este bloque; los que hay: {', '.join(props)}")
                continue
            val = _valor(v, props[k], f"{donde}.{k}", errores)
            if val not in (None, "", []):
                datos[k] = val
        elif actual in props and props[actual].get("type") == "array":
            val = _item(resto, props[actual].get("items", {}), f"{donde}.{actual}", errores)
            if val not in (None, "", [], {}):
                datos.setdefault(actual, [])
                if not isinstance(datos[actual], list):
                    datos[actual] = []
                datos[actual].append(val)
    return datos


def leer_encargo(texto: str) -> dict[str, Any]:
    """Estructura del encargo: negocio, contacto, redes, menu, apariencia, listas y páginas con sus componentes."""
    errores: list[str] = []
    texto = _COMENTARIO.sub("", texto)
    bloques: dict[str, list[str]] = {}
    paginas: list[dict[str, Any]] = []
    clave = None
    sub = None
    for linea in texto.splitlines():
        if m := _SECCION.match(linea):
            clave, sub = f"s{m.group(1)}", None
            bloques[clave] = []
            continue
        if m := _PAGINA.match(linea):
            paginas.append({"nombre": m.group(1).lower(), "cabeza": [], "marcados": [], "datos": {}})
            clave, sub = "pagina", "cabeza"
            continue
        if clave == "pagina":
            p = paginas[-1]
            if linea.startswith("### "):
                sub = "componentes" if "omponentes" in linea and "atos" not in linea else "datos"
                continue
            if m := _DATOS.match(linea):
                sub = ("datos", f"{m.group(1)}#{m.group(2) or 1}")
                p["datos"][sub[1]] = []
                continue
            if sub == "cabeza":
                p["cabeza"].append(linea)
            elif sub == "componentes" and (m := _MARCA.match(linea.strip())) and m.group(1).lower() == "x":
                p["marcados"].append(m.group(2))
            elif isinstance(sub, tuple):
                p["datos"][sub[1]].append(linea)
        elif clave:
            bloques[clave].append(linea)

    sitio = _leer_bloque(bloques.get("s1", []), {**BLOQUES["sitio"], "properties": {**BLOQUES["sitio"]["properties"]}},
                         "Negocio", errores)
    esq_contacto = {"type": "object", "properties": {**BLOQUES["contacto"]["properties"], "redes": BLOQUES["redes"],
                                                      "menu": BLOQUES["menu"]}}
    contacto = _leer_bloque(bloques.get("s2", []), esq_contacto, "Contacto", errores)
    apariencia = _leer_bloque(bloques.get("s3", []), BLOQUES["apariencia"] | {"properties": {
        "estilo": {"type": "string"}, "gama": {"type": "string"}, "modo": {"type": "string"},
        "relieve": {"type": "string"}, "separador": {"type": "string"}, "movimiento": {"type": "string"},
        "selector_modo": {"type": "boolean"}}}, "Apariencia", errores)
    listas = _leer_bloque(bloques.get("s4", []), {"type": "object", "properties": {
        "noticias": BLOQUES["noticias"], "galeria": BLOQUES["galeria"]}}, "Listas generales", errores)
    esq_pagina = {"type": "object", "properties": {"titulo": {"type": "string"}, "descripcion": {"type": "string"},
                                                   "palabra_clave": {"type": "string"}}}
    salida_paginas = []
    for p in paginas:
        cuenta: dict[str, int] = {}
        componentes = []
        for tipo in p["marcados"]:
            cuenta[tipo] = cuenta.get(tipo, 0) + 1
            donde = f"Página {p['nombre']} › {tipo}" + (f" ({cuenta[tipo]})" if cuenta[tipo] > 1 else "")
            if tipo not in CATALOGO:
                errores.append(f"{donde}: no es un componente estándar")
                continue
            d = _leer_bloque(p["datos"].get(f"{tipo}#{cuenta[tipo]}", []), CATALOGO[tipo]["esquema"], donde, errores)
            componentes.append({"tipo": tipo, **d, "_donde": donde})
        salida_paginas.append({"nombre": p["nombre"], **_leer_bloque(p["cabeza"], esq_pagina, f"Página {p['nombre']}", errores),
                               "componentes": componentes})
    redes = contacto.pop("redes", [])
    menu = contacto.pop("menu", [])
    return {"sitio": sitio, "contacto": contacto, "redes": redes, "menu": menu, "apariencia": apariencia,
            "noticias": listas.get("noticias", []), "galeria": listas.get("galeria", []), "paginas": salida_paginas,
            "errores_de_formato": errores}


def _limpiar(v: Any) -> Any:
    """Quita lo vacío ("", [], {}, null) a cualquier nivel: el editor deja huecos sin rellenar."""
    if isinstance(v, list):
        return [y for y in (_limpiar(x) for x in v) if y not in (None, "", [], {})]
    if isinstance(v, dict):
        return {k: y for k, x in v.items() if not str(k).startswith("_")
                for y in [_limpiar(x)] if y not in (None, "", [], {})}
    return v.strip() if isinstance(v, str) else v


def leer_encargo_json(dato: Any) -> dict[str, Any]:
    """Lo mismo que leer_encargo, para el encargo.json que descarga el editor visual."""
    errores: list[str] = []
    if isinstance(dato, str):
        try:
            dato = json.loads(dato)
        except json.JSONDecodeError as err:
            dato = {}
            errores.append(f"encargo.json no es JSON válido (línea {err.lineno}): {err.msg}")
    if not isinstance(dato, dict):
        dato, errores = {}, errores + ["encargo.json tiene que ser un objeto"]
    dato = _limpiar(dato)

    def obj(k: str) -> dict[str, Any]:
        v = dato.get(k) or {}
        if not isinstance(v, dict):
            errores.append(f"{k}: tiene que ser un objeto")
            return {}
        return {a: b for a, b in v.items() if b not in (None, "", [], {})}

    def lst(k: str) -> list[Any]:
        v = dato.get(k) or []
        if not isinstance(v, list):
            errores.append(f"{k}: tiene que ser una lista")
            return []
        return v

    paginas = []
    for i, p in enumerate(lst("paginas")):
        if not isinstance(p, dict) or not isinstance(p.get("nombre"), str):
            errores.append(f"paginas[{i + 1}]: falta el nombre")
            continue
        nombre = p["nombre"].strip().lower()
        cuenta: dict[str, int] = {}
        componentes = []
        for c in p.get("componentes") or []:
            tipo = c.get("tipo") if isinstance(c, dict) else None
            cuenta[str(tipo)] = cuenta.get(str(tipo), 0) + 1
            donde = f"Página {nombre} › {tipo}" + (f" ({cuenta[str(tipo)]})" if cuenta[str(tipo)] > 1 else "")
            if tipo not in CATALOGO:
                errores.append(f"{donde}: no es un componente estándar")
                continue
            datos = {k: v for k, v in c.items() if k != "tipo" and not k.startswith("_") and v not in (None, "", [], {})}
            componentes.append({"tipo": tipo, **datos, "_donde": donde})
        paginas.append({"nombre": nombre, **{k: p[k] for k in ("titulo", "descripcion", "palabra_clave")
                                            if isinstance(p.get(k), str) and p[k].strip()},
                        "componentes": componentes})
    e = {"sitio": obj("sitio"), "contacto": obj("contacto"), "redes": lst("redes"), "menu": lst("menu"),
         "apariencia": obj("apariencia"), "noticias": lst("noticias"), "galeria": lst("galeria"),
         "paginas": paginas, "errores_de_formato": errores}
    from .contenido_ia import extraer
    extraer(dato, e)  # imágenes con IA, fotos subidas e ideas de artículos
    return e


def _leer(encargo: Any) -> dict[str, Any]:
    """Acepta el Markdown de ENCARGO.md, el texto de encargo.json o el JSON ya leído."""
    if isinstance(encargo, dict) and "errores_de_formato" in encargo:  # ya leído (y quizá rellenado con ejemplos)
        return encargo
    if isinstance(encargo, dict) or (isinstance(encargo, str) and encargo.lstrip().startswith("{")):
        return leer_encargo_json(encargo)
    return leer_encargo(encargo)


# ---------------------------------------------------------------- revisión

def _imagenes(valor: Any, ruta: str = "") -> list[tuple[str, str]]:
    if isinstance(valor, dict):
        return [x for k, v in valor.items() for x in (
            [(f"{ruta}.{k}", v)] if k in CLAVES_IMAGEN and isinstance(v, str) and v else _imagenes(v, f"{ruta}.{k}"))]
    if isinstance(valor, list):
        return [x for i, v in enumerate(valor) for x in _imagenes(v, f"{ruta}[{i}]")]
    return []


def revisar_encargo(texto: Any, destino: str | None = None) -> dict[str, Any]:
    """Qué falta para poder crear la web (bloquea), qué conviene añadir y qué imágenes hay que entregar.

    texto: el Markdown de ENCARGO.md o el encargo.json del editor visual (texto o ya leído)."""
    from .contenido_ia import revisar as revisar_ia

    e = _leer(texto)
    faltan = list(e["errores_de_formato"])
    conviene: list[str] = []
    if isinstance(texto, str) and not texto.lstrip().startswith("{"):
        conviene.append("ENCARGO.md está obsoleto: pásalo a encargo.json con convertir_encargo (se sigue leyendo, "
                        "pero ya no se mantiene y se quitará en una versión futura)")
    faltan_ia, conviene_ia, resumen_ia = revisar_ia(e)
    faltan += faltan_ia
    conviene += conviene_ia
    if not e["sitio"].get("nombre"):
        faltan.append("Negocio › nombre: el nombre del negocio o de la web")
    if not e["sitio"].get("descripcion"):
        faltan.append("Negocio › descripcion: de qué va el negocio, en una o dos frases")
    estilo, gama = e["apariencia"].get("estilo", ""), e["apariencia"].get("gama", "")
    if estilo not in ESTILOS:
        faltan.append(f"Apariencia › estilo: elige uno de {', '.join(ESTILOS)}" + (f" («{estilo}» no existe)" if estilo else ""))
    if gama not in GAMAS:
        faltan.append(f"Apariencia › gama: elige una de {', '.join(GAMAS)}" + (f" («{gama}» no existe)" if gama else ""))
    if e["apariencia"].get("modo", "auto") not in ("auto", "claro", "oscuro"):
        faltan.append("Apariencia › modo: auto, claro u oscuro")
    if e["apariencia"].get("relieve", "suave") not in ("plano", "suave", "intenso"):
        faltan.append("Apariencia › relieve: plano, suave o intenso")
    if e["apariencia"].get("movimiento", "suave") not in ("suave", "ninguno"):
        faltan.append("Apariencia › movimiento: suave o ninguno")
    if e["apariencia"].get("separador", "curva") not in ("ninguno", "curva", "diagonal", "onda", "zigzag"):
        faltan.append("Apariencia › separador: ninguno, curva, diagonal, onda o zigzag")
    if not e["paginas"]:
        faltan.append("Falta al menos un bloque «## Página: index»")
    for p in e["paginas"]:
        if not p["componentes"]:
            faltan.append(f"Página {p['nombre']}: marca con [x] al menos un componente")
    nombres = [p["nombre"] for p in e["paginas"]]
    if nombres and "index" not in nombres:
        faltan.append("Tiene que haber una página llamada index (la portada)")

    cfg = None
    if e["sitio"].get("nombre") and e["sitio"].get("descripcion"):
        try:
            cfg = nueva_config({"sitio": e["sitio"]["nombre"], "descripcion": e["sitio"]["descripcion"]},
                               estilo if estilo in ESTILOS else "base", gama if gama in GAMAS else "marino",
                               _datos(e))
        except ValueError as err:
            faltan.append(f"Datos generales: {err}")
    if cfg is not None:
        con_ia = {(id(x["obj"]), x["campo"]) for x in (e.get("ia") or {}).get("imagenes", [])}
        todas_ia = resumen_ia["todas_con_ia"]
        for p in e["paginas"]:
            for c in p["componentes"]:
                tipo, donde = c["tipo"], c["_donde"]
                d = aplicar_defectos(tipo, {k: v for k, v in c.items() if k not in ("tipo", "_donde")}, cfg)
                for k in _imagenes_que_faltan(tipo, d):
                    if todas_ia or (id(c), k) in con_ia:
                        continue
                    conviene.append(f"{donde}: sin {k}; se pondrá una imagen de ejemplo hasta que la entreguéis")
                d = _con_ejemplos(tipo, d)
                try:
                    validar(d, CATALOGO[tipo]["esquema"], donde)
                except ErrorComponente as err:
                    faltan.append(_explicar(str(err), tipo))
    if not e["sitio"].get("url"):
        conviene.append("Negocio › url: la dirección pública (https://...) para buscadores y redes")
    for p in e["paginas"]:
        for k in ("titulo", "descripcion", "palabra_clave"):
            if not p.get(k):
                conviene.append(f"Página {p['nombre']} › {k}: hace falta para buscadores")
    if not (e["contacto"].get("telefono") or e["contacto"].get("correo")):
        conviene.append("Contacto: al menos teléfono o correo")
    if e["sitio"].get("tipo", "Organization") == "Organization" and e["contacto"].get("direccion"):
        conviene.append("Negocio › tipo: con local físico, mejor LocalBusiness o uno concreto (SEO local)")

    entregar = []
    base = Path(destino).expanduser() if destino else None
    for ruta, src in _imagenes({"negocio": e["sitio"], "listas": {"noticias": e["noticias"], "galeria": e["galeria"]},
                                "paginas": [{p["nombre"]: p["componentes"]} for p in e["paginas"]]}):
        if src.startswith(("http://", "https://")):
            continue
        existe = bool(base and (base / "public" / src.removeprefix("public/")).is_file())
        if not existe:
            entregar.append(f"public/{src.removeprefix('public/')}")
    return {"listo": not faltan, "faltan": faltan, "conviene": conviene,
            "imagenes_a_entregar": sorted(set(entregar)),
            "resumen": {p["nombre"]: [c["tipo"] for c in p["componentes"]] for p in e["paginas"]},
            "estilo": estilo, "gama": gama, "contenido_con_ia": resumen_ia,
            # Sin rellenar todavía (el que deja iniciar_encargo): no hay que soltar la lista entera, sino explicar cómo se rellena.
            "vacio": not (e["sitio"] or e["contacto"] or estilo or gama or e["noticias"] or e["galeria"]
                          or any(k != "tipo" and not k.startswith("_") for p in e["paginas"] for c in p["componentes"] for k in c))}


def _imagenes_que_faltan(tipo: str, d: dict[str, Any]) -> list[str]:
    faltan = []
    for lista, clave, variantes, _ in CATALOGO[tipo].get("imagenes", []):
        variante = d.get("variante") or next(iter(CATALOGO[tipo]["variantes"] or {"": 0}))
        if variantes and variante not in variantes:
            continue
        items = d.get(lista, []) if lista else [d]
        if any(isinstance(i, dict) and not i.get(clave) for i in items):
            faltan.append(f"{lista + '.' if lista else ''}{clave}")
    return faltan


def _con_ejemplos(tipo: str, d: dict[str, Any]) -> dict[str, Any]:
    d = copy.deepcopy(d)
    for lista, clave, _, _ in CATALOGO[tipo].get("imagenes", []):
        for i in (d.get(lista, []) if lista else [d]):
            if isinstance(i, dict) and not i.get(clave):
                i[clave] = "assets/img/ejemplo.svg"
    return d


def _explicar(msg: str, tipo: str) -> str:
    msg = msg.replace(": falta", ": falta este dato")
    if tipo in DEFECTOS and ("elementos" in msg or "imagenes" in msg):
        msg += " (o rellena la lista general del apartado 4)"
    return msg


def _datos(e: dict[str, Any]) -> dict[str, Any]:
    sitio = {k: v for k, v in e["sitio"].items() if k not in ("nombre", "descripcion")}
    datos: dict[str, Any] = {"sitio": sitio} if sitio else {}
    if e["contacto"]:
        datos["contacto"] = e["contacto"]
    for k in ("redes", "menu", "noticias", "galeria"):
        if e[k]:
            datos[k] = e[k]
    return datos


# ---------------------------------------------------------------- creación

def crear_plantilla(destino: str, sobrescribir: bool = False) -> dict[str, Any]:
    """OBSOLETO desde la 0.9: el encargo es encargo.json (iniciar_encargo). Se mantiene solo por compatibilidad."""
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ErrorEncargo("'destino' tiene que ser una ruta absoluta")
    f = base / ARCHIVO
    if f.exists() and not sobrescribir:
        raise ErrorEncargo(f"ya existe {f}; pasa sobrescribir=true para empezar uno en blanco")
    base.mkdir(parents=True, exist_ok=True)
    f.write_text(plantilla_encargo(), encoding="utf-8")
    return {"encargo": str(f), "obsoleto": "ENCARGO.md ya no es el camino recomendado: usa iniciar_encargo (encargo.json "
            "y su editor visual). Este archivo se puede pasar a encargo.json con convertir_encargo.",
            "siguiente": "Que el diseñador lo rellene y luego revisar_encargo para ver qué falta."}


def buscar_encargo(destino: str) -> Path | None:
    """encargo.json (editor visual) si existe; si no, ENCARGO.md."""
    base = Path(destino).expanduser()
    return next((base / a for a in (ARCHIVO_JSON, ARCHIVO) if (base / a).is_file()), None)


def generar_desde_encargo(destino: str, archivo: str | None = None, sobrescribir: bool = False,
                          rellenar_ejemplos: bool = False) -> dict[str, Any]:
    """Crea la web a partir del encargo (encargo.json o ENCARGO.md). Si falta algo, no crea nada y lo dice.

    rellenar_ejemplos: en vez de pararse, pone texto de ejemplo (lorem ipsum) en lo que falte, para ver ya el
    formato; la lista 'de_ejemplo' dice qué hay que cambiar luego en config/sitio.json."""
    from .ejemplos import rellenar_encargo
    from .generador import generar_pagina

    base = Path(destino).expanduser()
    if not archivo:
        encontrado = buscar_encargo(destino)
        archivo = str(encontrado) if encontrado else ARCHIVO_JSON
    ruta = (base / archivo) if not Path(archivo).is_absolute() else Path(archivo)
    if not ruta.is_file():
        raise ErrorEncargo(f"no existe {ruta}; créalo con iniciar_encargo")
    e = _leer(ruta.read_text(encoding="utf-8"))
    de_ejemplo = rellenar_encargo(e) if rellenar_ejemplos else []
    rev = revisar_encargo(e, str(base))
    if not rev["listo"]:
        raise ErrorEncargo("Faltan datos para crear la web:\n- " + "\n- ".join(rev["faltan"]) +
                           ("" if rellenar_ejemplos else "\n(o créala con rellenar_ejemplos=true para verla ya con texto de ejemplo)"))
    from .contenido_ia import articulos_pendientes, guardar_pendiente, preparar, secciones_pendientes

    imagenes_ia = preparar(e, base)  # fotos subidas a su carpeta; lo que genera la IA, con imagen provisional
    articulos_ia = articulos_pendientes(e, imagenes_ia)
    paginas = sorted(e["paginas"], key=lambda p: p["nombre"] != "index")
    resultados = []
    for i, p in enumerate(paginas):
        contexto = {"sitio": e["sitio"]["nombre"], "descripcion": p.get("descripcion") or e["sitio"]["descripcion"],
                    "idioma": e["sitio"].get("idioma") or "es", "palabra_clave": p.get("palabra_clave", "")}
        comps = [{k: v for k, v in c.items() if k != "_donde"} for c in p["componentes"]]
        resultados.append(generar_pagina(contexto, comps, str(base), rev["gama"], p["nombre"], p.get("titulo"),
                                         sobrescribir, rev["estilo"], _datos(e) if i == 0 else None))
    from .generador import PLANTILLAS
    css_gama = (PLANTILLAS / "css" / "gamas" / f"{rev['gama']}.css").read_text(encoding="utf-8")
    pendiente = guardar_pendiente(base, imagenes_ia, articulos_ia, css_gama, secciones_pendientes(e),
                                  (e.get("ia") or {}).get("opciones"))
    extra = {k: v for k, v in e["apariencia"].items() if k in ("relieve", "separador", "movimiento", "selector_modo") and v}
    if e["apariencia"].get("modo") in ("claro", "oscuro"):
        extra["modo"] = e["apariencia"]["modo"]
    if extra:
        f = base / "config/sitio.json"
        cfg = json.loads(f.read_text(encoding="utf-8"))
        cfg["apariencia"].update(extra)
        f.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"paginas": [r["pagina"] for r in resultados], "config": resultados[0]["config"],
            "seo": resultados[-1]["seo"], "conviene": rev["conviene"], "imagenes_a_entregar": rev["imagenes_a_entregar"],
            "de_ejemplo": de_ejemplo, "contenido_pendiente": pendiente,
            "siguiente": ("plan_de_contenido: escribir las secciones y los artículos pedidos y generar las imágenes con IA"
                          if any(pendiente.values()) else "")}
