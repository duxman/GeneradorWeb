"""Componentes propios de un proyecto: los que no están en el catálogo y se crean a medida.

Cada uno son tres archivos en el proyecto:
  config/componentes/<nombre>.json      descripción, variantes y esquema de sus datos
  src/componentes_propios/<nombre>.php  el HTML (recibe $d como los del catálogo)
  public/assets/css/propios/<nombre>.css  su estilo (opcional)

Para que siempre cuadren con el estilo y la gama elegidos, revisar_componente() exige que:
  - el CSS use solo los tokens (--c-* colores, --f-* fuentes, --t-* tamaños, --e* espacios, --r-* radios,
    --sombra-*): nada de colores ni fuentes fijas, ni !important, ni @import;
  - todas sus reglas cuelguen de .ui-<nombre> (no tocan al resto de la web);
  - el PHP reutilice las piezas comunes (ui-seccion, ui-contenedor, cabeza de sección, ui-boton...),
    escape todo con e(), no lleve estilos ni scripts en línea (la CSP los bloquea) ni lea peticiones.
Así, al cambiar estilo o gama en el JSON, el componente cambia con el resto.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .componentes import CATALOGO, ErrorComponente, validar

NOMBRE = re.compile(r"^[a-z][a-z0-9-]{2,40}$")
CLAVES_ESQUEMA = {"type", "properties", "required", "items", "enum", "pattern", "description", "minItems", "minimum"}

GUIA = """Componente propio de GeneradorWeb. Reglas para que cuadre con cualquier estilo y gama:

PHP (src/componentes_propios/<nombre>.php), recibe $d con los datos de su sección en config/sitio.json:
  <?php

  declare(strict_types=1);

  /**
   * Qué es. $d: titulo, intro, fondo_alt, elementos [{titulo, texto, imagen, alt}]
   */
  ?>
  <section class="ui-seccion ui-<nombre><?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
    <div class="ui-contenedor">
      <?php require __DIR__ . '/../componentes/_seccion_cabeza.php'; ?>
      <div class="ui-<nombre>__rejilla">
        <?php foreach (lista($d, 'elementos') as $el): ?>
          <article class="ui-<nombre>__item">
            <h3><?= e(txt($el, 'titulo')) ?></h3>
            <p><?= e(txt($el, 'texto')) ?></p>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>
  - Imprime siempre con <?= e(...) ?> (o icono('nombre')); URLs con e(url_segura(...)).
  - Ayudas: txt($d, 'clave'), lista($d, 'clave'), fecha_legible(), dinero(), icono(). Clases comunes: ui-seccion,
    ui-seccion--alt, ui-contenedor, ui-boton, ui-boton--secundario, ui-tarjeta, ui-etiqueta, ui-suave.
  - Prohibido: style="...", <script>, onclick y similares, $_GET/$_POST/$_SERVER, include de otros archivos
    (salvo _seccion_cabeza.php), echo/print, funciones de sistema.

CSS (public/assets/css/propios/<nombre>.css), todas las reglas empiezan por .ui-<nombre>:
  .ui-<nombre>__rejilla { display: grid; gap: var(--e5); grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
  .ui-<nombre>__item { background: var(--c-superficie); border: 1px solid var(--c-borde); border-radius: var(--r-md);
                       padding: var(--e5); box-shadow: var(--sombra-1); }
  .ui-<nombre>__item h3 { font-family: var(--f-titulos); font-size: var(--t-lg); color: var(--c-texto); }
  - Colores: solo var(--c-*) (fondo, superficie, superficie-alt, texto, texto-suave, borde, primario, primario-hover,
    primario-suave, sobre-primario, acento, acento-suave, sobre-acento, portada-1, portada-2, sobre-portada, sombra,
    error, ok), transparent, currentColor o inherit.
  - Fuentes var(--f-texto) / var(--f-titulos); tamaños var(--t-xs..2xl) o em/rem/%; espacios var(--e1..e8);
    radios var(--r-sm|md|lg|full); sombras var(--sombra-1|2).
  - Prohibido: #hex, rgb(), hsl() y nombres de color; font-family fijas; !important; @import; url(http...).

Esquema (config/componentes/<nombre>.json): {"descripcion", "variantes": {}, "esquema": {JSON Schema de $d}}
  con type, properties, required, items, enum, pattern, minItems, minimum y description.
"""

_COLOR_FIJO = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(", re.I)
_NOMBRES_COLOR = re.compile(
    r"(?<![-\w])(?:white|black|red|green|blue|yellow|orange|purple|pink|gray|grey|silver|gold|navy|teal|maroon|olive|"
    r"lime|aqua|fuchsia|brown|beige|coral|crimson|indigo|ivory|khaki|lavender|magenta|salmon|tan|turquoise|violet)(?![-\w])", re.I)
_PROP_COLOR = re.compile(r"(?:^|[;{\s])((?:background|color|border[\w-]*|outline[\w-]*|fill|stroke|box-shadow|text-shadow|"
                         r"text-decoration[\w-]*|caret-color|accent-color|column-rule[\w-]*)\s*:\s*)([^;}]*)", re.I)
_PHP_PROHIBIDO = [
    (re.compile(r"\sstyle\s*=", re.I), "atributo style= (la CSP lo bloquea; usa clases y su CSS)"),
    (re.compile(r"<script", re.I), "<script> (la CSP lo bloquea; los componentes no llevan JavaScript)"),
    (re.compile(r"\son[a-z]+\s*=", re.I), "manejadores onclick=... (la CSP los bloquea)"),
    (re.compile(r"\$_(GET|POST|REQUEST|COOKIE|SERVER|FILES|ENV|SESSION)\b"), "lectura directa de la petición ($_GET, $_POST...)"),
    (re.compile(r"\b(eval|exec|system|shell_exec|passthru|proc_open|popen|file_put_contents|fopen|unlink|curl_exec|"
                r"file_get_contents|mail|header)\s*\(", re.I), "funciones de sistema, archivos o red"),
    (re.compile(r"\b(echo|print)\b"), "echo/print (imprime con <?= e(...) ?>)"),
    (re.compile(r"`"), "comillas invertidas (ejecutan comandos)"),
]
_INCLUDE = re.compile(r"\b(?:include|require)(?:_once)?\b[^;]*;")
_SALIDA = re.compile(r"<\?=(.*?)\?>", re.S)
_TERNARIA = re.compile(r"^!?(?:empty|isset)\(\$[\w\[\]'\"-]+\)\s*\?\s*'[^'<>\"]*'\s*:\s*'[^'<>\"]*'$")


def _salida_segura(expr: str) -> bool:
    """<?= ... ?> solo con e(...), icono(...) o una condición que elige entre dos textos fijos."""
    expr = expr.strip().rstrip(";").strip()
    if _TERNARIA.match(expr):
        return True
    m = re.match(r"^(e|icono)\(", expr)
    if not m:
        return False
    nivel = 0
    for i, ch in enumerate(expr[len(m.group(1)):], start=len(m.group(1))):
        nivel += ch == "("
        nivel -= ch == ")"
        if nivel == 0:
            return i == len(expr) - 1
    return False


class ErrorPropio(ValueError):
    """Componente propio que no cumple las reglas."""


def _sin_comentarios_css(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def revisar_css(nombre: str, css: str) -> list[str]:
    errores: list[str] = []
    limpio = _sin_comentarios_css(css)
    raiz = f".ui-{nombre}"
    if "!important" in limpio:
        errores.append("CSS: sin !important")
    if re.search(r"@import|url\(\s*['\"]?(?:https?:|//)", limpio, re.I):
        errores.append("CSS: sin @import ni imágenes de otros sitios")
    if _COLOR_FIJO.search(limpio):
        errores.append("CSS: colores fijos (#hex, rgb(), hsl()...): usa var(--c-*) para que siga a la gama")
    for _, valor in _PROP_COLOR.findall(limpio):
        if _NOMBRES_COLOR.search(valor):
            errores.append(f"CSS: color por nombre en «{valor.strip()}»: usa var(--c-*)")
            break
    for m in re.finditer(r"font-family\s*:\s*([^;}]*)", limpio, re.I):
        if not re.fullmatch(r"\s*(var\(--f-[a-z]+\)|inherit)\s*", m.group(1)):
            errores.append("CSS: font-family solo var(--f-texto) o var(--f-titulos), para que siga al estilo")
            break
    for m in re.finditer(r"font-size\s*:\s*([^;}]*)", limpio, re.I):
        if re.search(r"\d(px|pt)\b", m.group(1)):
            errores.append("CSS: font-size con var(--t-*), em, rem o %, no px")
            break
    # Selectores: cada uno debe colgar de .ui-<nombre> (los @media se recorren por dentro).
    for selectores in re.findall(r"([^{}@;]+)\{", re.sub(r"@media[^{]*\{", "", limpio)):
        for sel in selectores.split(","):
            sel = sel.strip()
            if sel and not re.match(rf"^{re.escape(raiz)}(?![\w])|^{re.escape(raiz)}__|^{re.escape(raiz)}--", sel):
                errores.append(f"CSS: el selector «{sel}» no empieza por {raiz} (los propios no cambian el resto de la web)")
                break
    return errores


def revisar_php(nombre: str, php: str) -> list[str]:
    errores: list[str] = []
    if not php.lstrip().startswith("<?php") or "declare(strict_types=1);" not in php:
        errores.append("PHP: empieza por <?php y declare(strict_types=1);")
    if f"ui-{nombre}" not in php:
        errores.append(f"PHP: el elemento principal lleva la clase ui-{nombre} (y mejor ui-seccion y ui-contenedor)")
    for patron, motivo in _PHP_PROHIBIDO:
        if patron.search(php):
            errores.append(f"PHP: no se permite {motivo}")
    for inc in _INCLUDE.findall(php):
        if "_seccion_cabeza.php" not in inc or "__DIR__" not in inc:
            errores.append("PHP: solo se puede incluir __DIR__ . '/../componentes/_seccion_cabeza.php'")
            break
    for m in _SALIDA.finditer(php):
        if not _salida_segura(m.group(1)):
            errores.append(f"PHP: «<?= {m.group(1).strip()[:50]} ?>» imprime sin escapar: usa <?= e(...) ?>")
            break
    php_bin = shutil.which("php")
    if php_bin and not errores:
        r = subprocess.run([php_bin, "-l"], input=php, capture_output=True, text=True)
        if r.returncode:
            errores.append("PHP: error de sintaxis: " + (r.stdout or r.stderr).strip().splitlines()[0])
    return errores


def _revisar_esquema(esq: Any, ruta: str = "esquema") -> None:
    if not isinstance(esq, dict):
        raise ErrorPropio(f"{ruta}: tiene que ser un objeto")
    raros = set(esq) - CLAVES_ESQUEMA
    if raros:
        raise ErrorPropio(f"{ruta}: claves no admitidas {', '.join(sorted(raros))}; usa {', '.join(sorted(CLAVES_ESQUEMA))}")
    for k, v in esq.get("properties", {}).items():
        _revisar_esquema(v, f"{ruta}.properties.{k}")
    if "items" in esq:
        _revisar_esquema(esq["items"], f"{ruta}.items")


def revisar_componente(nombre: str, php: str, css: str = "", esquema: Any = None) -> list[str]:
    """Todos los incumplimientos, para corregirlos de una vez. Lista vacía = cumple."""
    errores: list[str] = []
    if not NOMBRE.match(nombre):
        errores.append("nombre: minúsculas, números y guiones; de 3 a 41 caracteres; empieza por letra")
    elif nombre in CATALOGO:
        errores.append(f"nombre: {nombre!r} ya es un componente del catálogo; elige otro")
    if esquema is not None:
        try:
            _revisar_esquema(esquema)
            if esquema.get("type") != "object" or "properties" not in esquema:
                errores.append("esquema: type object con properties")
        except ErrorPropio as err:
            errores.append(str(err))
    errores += revisar_php(nombre, php)
    if css.strip():
        errores += revisar_css(nombre, css)
    return errores


def cargar_propios(base: Path) -> dict[str, dict[str, Any]]:
    """Catálogo de componentes propios del proyecto (config/componentes/*.json con su PHP)."""
    propios: dict[str, dict[str, Any]] = {}
    carpeta = base / "config" / "componentes"
    if not carpeta.is_dir():
        return propios
    for f in sorted(carpeta.glob("*.json")):
        nombre = f.stem
        if not NOMBRE.match(nombre) or nombre in CATALOGO or not (base / "src/componentes_propios" / f"{nombre}.php").exists():
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            _revisar_esquema(d["esquema"])
        except (json.JSONDecodeError, KeyError, ErrorPropio):
            continue
        propios[nombre] = {"descripcion": d.get("descripcion", ""), "variantes": d.get("variantes", {}),
                           "esquema": d["esquema"], "propio": True}
    return propios


def crear_componente(destino: str, nombre: str, descripcion: str, esquema: dict[str, Any], php: str, css: str = "",
                     variantes: dict[str, str] | None = None, ejemplo: dict[str, Any] | None = None,
                     sobrescribir: bool = False) -> dict[str, Any]:
    """Revisa y guarda un componente propio en el proyecto. Si hay ejemplo, comprueba que lo pinta sin errores."""
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ErrorPropio("'destino' tiene que ser una ruta absoluta")
    errores = revisar_componente(nombre, php, css, esquema)
    if ejemplo is not None and not errores:
        try:
            validar(ejemplo, esquema, "ejemplo")
        except ErrorComponente as err:
            errores.append(str(err))
    if errores:
        raise ErrorPropio("El componente no cumple las reglas:\n- " + "\n- ".join(errores))
    rutas = {
        "json": base / "config/componentes" / f"{nombre}.json",
        "php": base / "src/componentes_propios" / f"{nombre}.php",
        "css": base / "public/assets/css/propios" / f"{nombre}.css",
    }
    if rutas["php"].exists() and not sobrescribir:
        raise ErrorPropio(f"ya existe {rutas['php']}; pasa sobrescribir=true para reemplazarlo")
    for r in rutas.values():
        r.parent.mkdir(parents=True, exist_ok=True)
    rutas["json"].write_text(json.dumps({"descripcion": descripcion, "variantes": variantes or {}, "esquema": esquema},
                                        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rutas["php"].write_text(php if php.endswith("\n") else php + "\n", encoding="utf-8")
    escritos = [str(rutas["json"].relative_to(base)), str(rutas["php"].relative_to(base))]
    if css.strip():
        rutas["css"].write_text(css if css.endswith("\n") else css + "\n", encoding="utf-8")
        escritos.append(str(rutas["css"].relative_to(base)))
    elif rutas["css"].exists():
        rutas["css"].unlink()
    if (base / "config/sitio.schema.json").exists():
        from .config import esquema_json
        (base / "config/sitio.schema.json").write_text(
            json.dumps(esquema_json(cargar_propios(base)), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        escritos.append("config/sitio.schema.json")
    return {"componente": nombre, "archivos_escritos": escritos,
            "uso": f'Añade a una página de config/sitio.json la sección {{"tipo": "{nombre}", ...sus datos}}.'}
