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
from .imagenes import MOTIVOS, N_POR_MOTIVO, escribir as escribir_imagenes
from .recetas import ESTILOS, GAMAS

PLANTILLAS = Path(__file__).parent / "plantillas"
_NOMBRE = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")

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
        "motivo": {"type": "string", "enum": list(MOTIVOS),
                   "description": "dibujo de las imágenes de ejemplo; cada componente puede llevar el suyo con 'motivo'"},
    },
    "required": ["sitio", "descripcion"],
}


class ErrorPagina(ValueError):
    """La especificación de la página no es válida."""


def listar_componentes() -> list[dict[str, Any]]:
    return catalogo_publico()


def listar_gamas() -> list[dict[str, str]]:
    return [{"gama": g, "descripcion": d} for g, d in GAMAS.items()]


def listar_estilos() -> list[dict[str, str]]:
    return [{"estilo": e, "descripcion": d} for e, d in ESTILOS.items()]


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


def _campos_formulario(i: int, lista: list[dict[str, Any]], campos: dict[str, Any]) -> None:
    for c in lista:
        if c["nombre"] in campos:
            raise ErrorPagina(f"componente {i}: campo repetido {c['nombre']}")
        tipo_c = c.get("tipo", "text")
        if tipo_c == "select" and not c.get("opciones"):
            raise ErrorPagina(f"componente {i}: el campo {c['nombre']} es select y no tiene opciones")
        campos[c["nombre"]] = {
            "etiqueta": c["etiqueta"], "tipo": tipo_c, "obligatorio": bool(c.get("obligatorio")),
            "max": c.get("max", 2000 if tipo_c == "textarea" else 200), "opciones": c.get("opciones", []),
        }


def _preparar(componentes: list[Any], contexto: dict[str, Any], gama: str) -> tuple[list[tuple[str, dict[str, Any]]], dict[str, Any], _Ejemplos]:
    if not isinstance(componentes, list) or not componentes:
        raise ErrorPagina("la página necesita al menos un componente")
    ej = _Ejemplos(gama)
    salida: list[tuple[str, dict[str, Any]]] = []
    formularios: dict[str, Any] = {}
    for i, comp in enumerate(componentes, start=1):
        if not isinstance(comp, dict) or "tipo" not in comp:
            raise ErrorPagina(f"componente {i}: falta 'tipo'")
        tipo = comp["tipo"]
        if tipo not in CATALOGO:
            raise ErrorPagina(f"componente {i}: tipo desconocido {tipo!r}; los que hay: {', '.join(CATALOGO)}")
        d = copy.deepcopy({k: v for k, v in comp.items() if k not in ("tipo", "motivo")})
        motivo = comp.get("motivo") or contexto.get("motivo") or "paisaje"
        if motivo not in MOTIVOS:
            raise ErrorPagina(f"componente {i}: motivo {motivo!r} no existe; usa {', '.join(MOTIVOS)}")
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
            _campos_formulario(i, d["campos"], campos)
            d["id"], d["campos"] = fid, campos
            formularios[fid] = {"campos": campos}
        elif tipo == "presupuesto":
            fid = f"formulario-{len(formularios) + 1}"
            campos = {}
            precios: dict[str, float] = {}
            for o in d["opciones"]:
                if o["campo"] in campos:
                    raise ErrorPagina(f"componente {i} (presupuesto): opción repetida {o['campo']}")
                cantidad = o.get("tipo", "casilla") == "cantidad"
                campos[o["campo"]] = {"etiqueta": o["nombre"], "tipo": "cantidad" if cantidad else "casilla",
                                      "obligatorio": False, "max": 6, "max_cantidad": o.get("max", 999), "opciones": []}
                precios[o["campo"]] = float(o["precio"])
            _campos_formulario(i, d.get("campos", []), campos)
            contacto = {k: v for k, v in campos.items() if k not in precios}
            d["id"], d["campos"] = fid, contacto
            formularios[fid] = {"campos": campos, "precios": precios}
        _rellenar_imagenes(tipo, d, ej, motivo)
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


def construir_php(contexto: dict[str, Any], componentes: list[Any], nombre: str, gama: str,
                  titulo: str | None = None, estilo: str = "base") -> tuple[str, dict[str, Any]]:
    """Devuelve (código PHP, lo que necesita: motivos de imágenes, galería, presupuesto). No escribe nada."""
    contexto = _validar_contexto(contexto)
    if gama not in GAMAS:
        raise ErrorPagina(f"gama desconocida {gama!r}; las que hay: {', '.join(GAMAS)}")
    if estilo not in ESTILOS:
        raise ErrorPagina(f"estilo desconocido {estilo!r}; los que hay: {', '.join(ESTILOS)}")
    titulo = titulo or contexto["sitio"]
    piezas, formularios, ej = _preparar(componentes, contexto, gama)

    # Lo que va antes de <main>: franjas y cabecera iniciales. Lo que va después: pie final.
    inicio = 0
    while inicio < len(piezas) and (piezas[inicio][0] == "cabecera" or (piezas[inicio][0] == "banner" and piezas[inicio][1].get("variante") == "franja")):
        inicio += 1
    fin = len(piezas)
    while fin > inicio and piezas[fin - 1][0] == "pie":
        fin -= 1

    def llamada(tipo: str, d: dict[str, Any]) -> str:
        extra = ", $estado" if tipo in ("formulario", "presupuesto") else ""
        return f"<?php componente({texto_php(tipo)}, {php_bonito(d)}{extra}); ?>"

    usa_galeria = any(t == "galeria" for t, _ in piezas)
    usa_presupuesto = any(t == "presupuesto" for t, _ in piezas)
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
        *([f'  <link rel="stylesheet" href="assets/css/estilos/{estilo}.css">'] if estilo != "base" else []),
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
    if usa_presupuesto:
        partes.append('<script src="assets/js/presupuesto.js" defer></script>')
    partes += ["</body>", "</html>", ""]
    return "\n".join(partes), {"motivos": set(ej.cuenta), "galeria": usa_galeria, "presupuesto": usa_presupuesto}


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

    codigo, usa = construir_php(contexto, componentes, nombre, gama, titulo, estilo)

    w = _Escritor(base)
    w.copiar(PLANTILLAS / "ayudas.php", "src/ayudas.php")
    for f in sorted((PLANTILLAS / "componentes").glob("*.php")):
        w.copiar(f, f"src/componentes/{f.name}")
    w.copiar(PLANTILLAS / "css" / "base.css", "public/assets/css/base.css")
    css_gama = PLANTILLAS / "css" / "gamas" / f"{gama}.css"
    w.copiar(css_gama, f"public/assets/css/gamas/{gama}.css")
    if estilo != "base":
        w.copiar(PLANTILLAS / "css" / "estilos" / f"{estilo}.css", f"public/assets/css/estilos/{estilo}.css")
    for js in ("galeria", "presupuesto"):
        if usa[js]:
            w.copiar(PLANTILLAS / "js" / f"{js}.js", f"public/assets/js/{js}.js")
    if usa["motivos"]:
        carpeta = base / "public/assets/img"
        nuevos = {m for m in usa["motivos"] if not (carpeta / f"ejemplo-{gama}-{m}-1.svg").exists()}
        for f in escribir_imagenes(carpeta, gama, nuevos, css_gama.read_text(encoding="utf-8")):
            w.escritos.append(f"public/assets/img/{f}")
    w.texto(HTACCESS_PUBLICO, "public/.htaccess")
    w.texto(HTACCESS_PRIVADO, "src/.htaccess")
    w.texto(HTACCESS_PRIVADO, "datos/.htaccess")

    pagina.parent.mkdir(parents=True, exist_ok=True)
    pagina.write_text(codigo, encoding="utf-8")
    w.escritos.insert(0, f"public/{nombre}.php")

    avisos = []
    if usa["motivos"]:
        avisos.append("Hay imágenes de ejemplo (assets/img/ejemplo-*.svg): cámbialas por las reales.")
    return {
        "pagina": str(pagina),
        "archivos_escritos": w.escritos,
        "avisos": avisos,
        "probar": f"php -S localhost:8000 -t {base / 'public'}  y abre http://localhost:8000/{nombre}.php",
        "apache": f"DocumentRoot debe apuntar a {base / 'public'}; src/ y datos/ quedan fuera.",
    }
