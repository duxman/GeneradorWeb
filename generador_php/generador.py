"""Genera una página PHP a partir del contexto y de la lista de componentes elegidos."""

from __future__ import annotations

import copy
import re
import shutil
import unicodedata
from pathlib import Path
from typing import Any

from .componentes import CATALOGO, ErrorComponente, catalogo_publico, validar
from .php import texto_php
from .recetas import GAMAS

PLANTILLAS = Path(__file__).parent / "plantillas"
_NOMBRE = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")
N_EJEMPLOS = 8

HTACCESS_PUBLICO = """# Generado por generador-php
Options -Indexes
<FilesMatch "^\\.">
    Require all denied
</FilesMatch>
"""
HTACCESS_PRIVADO = "# Carpeta privada: Apache no debe servirla nunca.\nRequire all denied\n"

CONTEXTO_ESQUEMA = {
    "type": "object",
    "properties": {
        "sitio": {"type": "string", "description": "nombre del sitio o de la marca"},
        "descripcion": {"type": "string", "description": "de qué va la página y para qué sirve"},
        "publico": {"type": "string", "description": "a quién va dirigida (opcional)"},
        "tono": {"type": "string", "description": "cercano, formal, juvenil... (opcional)"},
        "idioma": {"type": "string", "description": "código de idioma, por defecto es"},
    },
    "required": ["sitio", "descripcion"],
}


class ErrorPagina(ValueError):
    """La especificación de la página no es válida."""


def listar_componentes() -> list[dict[str, Any]]:
    return catalogo_publico()


def listar_gamas() -> list[dict[str, str]]:
    return [{"gama": g, "descripcion": d} for g, d in GAMAS.items()]


def nombre_de(titulo: str) -> str:
    """'Alta de Clientes' -> 'alta-de-clientes'."""
    sin_tildes = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes.lower()).strip("-")[:60] or "pagina"


# ---------------------------------------------------------------- PHP legible

def php_bonito(valor: Any, nivel: int = 0) -> str:
    """Literal PHP con sangría, para que la página generada se pueda leer y editar."""
    pre, pre2 = "    " * nivel, "    " * (nivel + 1)
    if isinstance(valor, dict):
        if not valor:
            return "[]"
        filas = [f"{pre2}{texto_php(str(k))} => {php_bonito(v, nivel + 1)}," for k, v in valor.items()]
        return "[\n" + "\n".join(filas) + f"\n{pre}]"
    if isinstance(valor, list):
        if not valor:
            return "[]"
        if all(not isinstance(v, (dict, list)) for v in valor) and sum(len(str(v)) for v in valor) < 70:
            return "[" + ", ".join(php_bonito(v) for v in valor) + "]"
        return "[\n" + "\n".join(f"{pre2}{php_bonito(v, nivel + 1)}," for v in valor) + f"\n{pre}]"
    if valor is None:
        return "null"
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)):
        return repr(valor)
    return texto_php(str(valor))


# ---------------------------------------------------------------- preparación de datos

class _Ejemplos:
    """Reparte imágenes de ejemplo (assets/img/ejemplo-N.svg) donde faltan."""

    def __init__(self) -> None:
        self.n = 0
        self.usadas = False

    def siguiente(self) -> str:
        self.usadas = True
        self.n = self.n % N_EJEMPLOS + 1
        return f"assets/img/ejemplo-{self.n}.svg"


def _rellenar_imagenes(tipo: str, d: dict[str, Any], ej: _Ejemplos) -> None:
    for lista, clave, variantes in CATALOGO[tipo].get("imagenes", []):
        variante = d.get("variante") or next(iter(CATALOGO[tipo]["variantes"] or {"": 0}))
        if variantes and variante not in variantes:
            continue
        destinos = d.get(lista, []) if lista else [d]
        for item in destinos:
            if isinstance(item, dict) and not item.get(clave):
                item[clave] = ej.siguiente()


def _preparar(componentes: list[Any], contexto: dict[str, Any]) -> tuple[list[tuple[str, dict[str, Any]]], dict[str, Any], _Ejemplos]:
    if not isinstance(componentes, list) or not componentes:
        raise ErrorPagina("la página necesita al menos un componente")
    ej = _Ejemplos()
    salida: list[tuple[str, dict[str, Any]]] = []
    formularios: dict[str, Any] = {}
    for i, comp in enumerate(componentes, start=1):
        if not isinstance(comp, dict) or "tipo" not in comp:
            raise ErrorPagina(f"componente {i}: falta 'tipo'")
        tipo = comp["tipo"]
        if tipo not in CATALOGO:
            raise ErrorPagina(f"componente {i}: tipo desconocido {tipo!r}; los que hay: {', '.join(CATALOGO)}")
        d = copy.deepcopy({k: v for k, v in comp.items() if k != "tipo"})
        if tipo in ("cabecera", "pie") and not d.get("sitio"):
            d["sitio"] = contexto["sitio"]
        if tipo == "pie" and not d.get("texto"):
            d["texto"] = f"© {contexto['sitio']}"
        try:
            validar(d, CATALOGO[tipo]["esquema"])
        except ErrorComponente as err:
            raise ErrorPagina(f"componente {i} ({tipo}): {err}") from err
        if tipo == "formulario":
            fid = f"formulario-{len(formularios) + 1}"
            campos: dict[str, Any] = {}
            for c in d["campos"]:
                if c["nombre"] in campos:
                    raise ErrorPagina(f"componente {i} (formulario): campo repetido {c['nombre']}")
                tipo_c = c.get("tipo", "text")
                if tipo_c == "select" and not c.get("opciones"):
                    raise ErrorPagina(f"componente {i} (formulario): el campo {c['nombre']} es select y no tiene opciones")
                campos[c["nombre"]] = {
                    "etiqueta": c["etiqueta"], "tipo": tipo_c, "obligatorio": bool(c.get("obligatorio")),
                    "max": c.get("max", 2000 if tipo_c == "textarea" else 200), "opciones": c.get("opciones", []),
                }
            d["id"] = fid
            d["campos"] = campos
            formularios[fid] = {"campos": campos}
        _rellenar_imagenes(tipo, d, ej)
        salida.append((tipo, d))
    return salida, formularios, ej


def _validar_contexto(contexto: Any) -> dict[str, Any]:
    if not isinstance(contexto, dict):
        raise ErrorPagina("'contexto' es un objeto {sitio, descripcion, publico, tono}")
    try:
        validar(contexto, CONTEXTO_ESQUEMA, "contexto")
    except ErrorComponente as err:
        raise ErrorPagina(str(err)) from err
    return contexto


def construir_php(contexto: dict[str, Any], componentes: list[Any], nombre: str, gama: str, titulo: str | None = None) -> tuple[str, bool, bool]:
    """Devuelve (código PHP, usa imágenes de ejemplo, usa galería). No escribe nada."""
    contexto = _validar_contexto(contexto)
    if gama not in GAMAS:
        raise ErrorPagina(f"gama desconocida {gama!r}; las que hay: {', '.join(GAMAS)}")
    titulo = titulo or contexto["sitio"]
    piezas, formularios, ej = _preparar(componentes, contexto)

    # Lo que va antes de <main>: franjas y cabecera iniciales. Lo que va después: pie final.
    inicio = 0
    while inicio < len(piezas) and (piezas[inicio][0] == "cabecera" or (piezas[inicio][0] == "banner" and piezas[inicio][1].get("variante") == "franja")):
        inicio += 1
    fin = len(piezas)
    while fin > inicio and piezas[fin - 1][0] == "pie":
        fin -= 1

    def llamada(tipo: str, d: dict[str, Any]) -> str:
        extra = ", $estado" if tipo == "formulario" else ""
        return f"<?php componente({texto_php(tipo)}, {php_bonito(d)}{extra}); ?>"

    usa_galeria = any(t == "galeria" for t, _ in piezas)
    procesar = (f"$estado = procesar_formularios({texto_php(nombre)}, {php_bonito(formularios)});"
                if formularios else "$estado = [];")
    seguro = lambda s: s.replace("*/", "* /")  # noqa: E731
    partes = [
        "<?php",
        "",
        "declare(strict_types=1);",
        "",
        "/**",
        f" * {seguro(titulo)}, generada por generador-php.",
        f" * Contexto: {seguro(contexto['descripcion'])}",
        " * Cada bloque es una llamada a componente() con sus datos: cambia los textos aquí mismo.",
        " * Los componentes están en src/componentes/ y el estilo en assets/css/.",
        " */",
        "",
        "require __DIR__ . '/../src/ayudas.php';",
        "",
        "iniciar_sesion_segura();",
        "enviar_cabeceras_seguridad();",
        procesar,
        "?>",
        "<!DOCTYPE html>",
        f"<html lang=\"<?= e({texto_php(contexto.get('idioma') or 'es')}) ?>\">",
        "<head>",
        '  <meta charset="utf-8">',
        '  <meta name="viewport" content="width=device-width, initial-scale=1">',
        f"  <title><?= e({texto_php(titulo)}) ?></title>",
        f"  <meta name=\"description\" content=\"<?= e({texto_php(contexto['descripcion'])}) ?>\">",
        '  <link rel="stylesheet" href="assets/css/base.css">',
        f'  <link rel="stylesheet" href="assets/css/gamas/{gama}.css">',
        "</head>",
        "<body>",
    ]
    partes += [llamada(t, d) for t, d in piezas[:inicio]]
    partes.append('<main id="contenido">')
    partes += [llamada(t, d) for t, d in piezas[inicio:fin]]
    partes.append("</main>")
    partes += [llamada(t, d) for t, d in piezas[fin:]]
    if usa_galeria:
        partes.append('<script src="assets/js/galeria.js" defer></script>')
    partes += ["</body>", "</html>", ""]
    return "\n".join(partes), ej.usadas, usa_galeria


# ---------------------------------------------------------------- escritura

def svg_ejemplo(n: int) -> str:
    """Imagen de ejemplo: paisaje sencillo con un tono distinto para cada n."""
    tono = (n * 47 + 200) % 360
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800" role="img" aria-label="Imagen de ejemplo {n}">
  <defs><linearGradient id="c" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="hsl({tono} 70% 72%)"/><stop offset="1" stop-color="hsl({(tono + 40) % 360} 60% 45%)"/>
  </linearGradient></defs>
  <rect width="1200" height="800" fill="url(#c)"/>
  <circle cx="{300 + n * 70}" cy="230" r="90" fill="hsl({(tono + 180) % 360} 90% 88%)" opacity=".9"/>
  <path d="M0 620 L260 380 L460 560 L700 300 L1200 700 L1200 800 L0 800 Z" fill="hsl({tono} 45% 28%)" opacity=".85"/>
  <path d="M0 700 L340 520 L620 680 L900 500 L1200 640 L1200 800 L0 800 Z" fill="hsl({tono} 40% 18%)"/>
</svg>
"""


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
) -> dict[str, Any]:
    """Escribe la página y lo que necesita en la carpeta del proyecto LAMP.

    destino/
      public/<nombre>.php          la página (DocumentRoot de Apache = public/)
      public/assets/css/           base.css y gamas/<gama>.css, en local
      public/assets/js/galeria.js  visor de la galería (si hay galería)
      public/assets/img/           imágenes de ejemplo (si faltó alguna)
      src/ayudas.php, src/componentes/*.php   piezas reutilizables
      datos/                       envíos de formularios, fuera de public/
    """
    contexto = _validar_contexto(contexto)
    nombre = nombre or nombre_de(titulo or contexto["sitio"])
    if not _NOMBRE.match(nombre):
        raise ErrorPagina(f"nombre de archivo no válido: {nombre!r} (minúsculas, números y guiones)")
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ErrorPagina("'destino' tiene que ser una ruta absoluta")
    base = base.resolve()
    if base.exists() and not base.is_dir():
        raise ErrorPagina(f"{base} existe y no es una carpeta")
    pagina = base / "public" / f"{nombre}.php"
    if pagina.exists() and not sobrescribir:
        raise ErrorPagina(f"ya existe {pagina}; pasa sobrescribir=true para reemplazarla")

    codigo, usa_ejemplos, usa_galeria = construir_php(contexto, componentes, nombre, gama, titulo)

    w = _Escritor(base)
    w.copiar(PLANTILLAS / "ayudas.php", "src/ayudas.php")
    for f in sorted((PLANTILLAS / "componentes").glob("*.php")):
        w.copiar(f, f"src/componentes/{f.name}")
    w.copiar(PLANTILLAS / "css" / "base.css", "public/assets/css/base.css")
    w.copiar(PLANTILLAS / "css" / "gamas" / f"{gama}.css", f"public/assets/css/gamas/{gama}.css")
    if usa_galeria:
        w.copiar(PLANTILLAS / "js" / "galeria.js", "public/assets/js/galeria.js")
    if usa_ejemplos:
        for n in range(1, N_EJEMPLOS + 1):
            w.texto(svg_ejemplo(n), f"public/assets/img/ejemplo-{n}.svg")
    w.texto(HTACCESS_PUBLICO, "public/.htaccess")
    w.texto(HTACCESS_PRIVADO, "src/.htaccess")
    w.texto(HTACCESS_PRIVADO, "datos/.htaccess")

    pagina.parent.mkdir(parents=True, exist_ok=True)
    pagina.write_text(codigo, encoding="utf-8")
    w.escritos.insert(0, f"public/{nombre}.php")

    avisos = []
    if usa_ejemplos:
        avisos.append("Hay imágenes de ejemplo (assets/img/ejemplo-N.svg): cámbialas por las reales.")
    return {
        "pagina": str(pagina),
        "archivos_escritos": w.escritos,
        "avisos": avisos,
        "probar": f"php -S localhost:8000 -t {base / 'public'}  y abre http://localhost:8000/{nombre}.php",
        "apache": f"DocumentRoot debe apuntar a {base / 'public'}; src/ y datos/ quedan fuera.",
    }
