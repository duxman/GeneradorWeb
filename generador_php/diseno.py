"""Revisión de diseño de la web generada con el detector de Impeccable (https://impeccable.style, Apache 2.0).

Pinta cada página con PHP, la guarda como HTML en una carpeta temporal y pasa `impeccable detect --json`
(reglas deterministas: contraste, jerarquía de títulos, longitud de línea, texto diminuto, imágenes rotas y los
patrones típicos de webs hechas por IA). Devuelve los hallazgos agrupados por regla, con la página donde aparecen y
cómo se arregla dentro de GeneradorWeb. Necesita php y Node.js (npx); el detector se descarga la primera vez.
GENERADORWEB_IMPECCABLE cambia el comando (por ejemplo "impeccable detect" si está instalado).
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

from .recetas import ESTILOS

COMANDO = ["npx", "--yes", "impeccable@4", "detect"]

# Dónde se arregla cada cosa en una web de GeneradorWeb.
TEXTOS = "los textos de config/sitio.json o del artículo"
CONSEJOS = {
    "low-contrast": "Elige otra gama o el modo (apariencia.gama / apariencia.modo); en un componente propio usa los tokens --c-*.",
    "gray-on-color": "Texto gris sobre color: en un componente propio usa --c-sobre-primario o --c-texto.",
    "broken-image": "La ruta de la imagen no existe: revisa la ruta en config/sitio.json o sube el archivo a public/assets/img/.",
    "skipped-heading": "Se salta un nivel de título: revisa el orden de las secciones de la página.",
    "heading-rhythm": "Títulos muy seguidos o sin texto entre ellos: añade una entradilla o junta secciones.",
    "line-length": "Líneas de texto demasiado largas: usa una variante más estrecha o divide el texto.",
    "em-dash-overuse": f"Demasiadas rayas (—): reescribe {TEXTOS}.",
    "marketing-buzzword": f"Frases hechas de marketing: reescribe {TEXTOS} con datos concretos del negocio.",
    "aphoristic-cadence": f"Frases cortas tipo eslogan encadenadas: reescribe {TEXTOS}.",
    "oversized-h1": "Titular demasiado largo para su tamaño: acórtalo en config/sitio.json.",
    "straggler": "Una palabra sola en la última línea del título: ajusta el texto.",
    "tiny-text": "Texto demasiado pequeño: avísame si viene de un componente estándar; en uno propio usa --t-sm o mayor.",
    "undersized-ui-text": "Texto de botones o controles pequeño: en un componente propio usa --t-sm o mayor.",
    "cramped-padding": "Texto pegado al borde: en un componente propio usa los espacios --e3/--e4.",
    "overused-font": "Tipografía muy repetida en webs de IA: prueba otro estilo.",
    "flat-type-hierarchy": "Poca diferencia entre tamaños de títulos y texto: prueba otro estilo.",
    "ai-color-palette": "Paleta típica de webs hechas por IA: prueba otra gama.",
}
OTRO = "Si sale en un componente estándar, cámbialo con otra variante, estilo o gama; si es un componente propio, ajusta su CSS con tokens."
# Cosas que el detector marca pero que en GeneradorWeb son a propósito o no aplican.
# Rasgos que el detector marca pero son el sello de un estilo: sombra dura (brutal, retro), brillo, rejilla y rayas (retro).
INTENCIONADO = {"hard-offset-shadow": {"brutal", "retro"}, "dark-glow": {"retro"}, "codex-grid-background": {"retro"},
                "repeating-stripes-gradient": {"retro"}}


class ErrorDiseno(RuntimeError):
    pass


def _puerto() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _pintar(base: Path, salida: Path) -> list[tuple[str, str]]:
    """Guarda cada página y artículo como HTML en salida. Devuelve [(archivo, url de la web)]."""
    if not shutil.which("php"):
        raise ErrorDiseno("hace falta php en el PATH para pintar las páginas")
    cfg = json.loads((base / "config/sitio.json").read_text(encoding="utf-8"))
    paginas = list(cfg.get("paginas") or {})
    rutas = [(f"{p}.php", f"{p}.html") for p in paginas]
    rutas += [(f"articulo.php?a={a['slug']}", f"articulo-{a['slug']}.html") for a in cfg.get("articulos", []) if a.get("slug")]
    puerto = _puerto()
    srv = subprocess.Popen(["php", "-S", f"127.0.0.1:{puerto}", "-t", str(base / "public")],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    hechas = []
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", puerto), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        if (base / "public/assets").is_dir():
            shutil.copytree(base / "public/assets", salida / "assets")
        for url, nombre in rutas:
            with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/{url}", timeout=30) as r:
                html = r.read().decode("utf-8", "replace")
            (salida / nombre).write_text(html, encoding="utf-8")
            hechas.append((nombre, url))
    finally:
        srv.terminate()
        srv.wait(timeout=10)
    return hechas


def _detector() -> list[str]:
    propio = os.environ.get("GENERADORWEB_IMPECCABLE", "").strip()
    if propio:
        return shlex.split(propio)
    if not shutil.which("npx"):
        raise ErrorDiseno("hace falta Node.js 18 o superior (npx) para el detector de Impeccable: "
                          "instálalo desde https://nodejs.org y vuelve a pedirlo")
    return COMANDO


def revisar_diseno(destino: str) -> dict[str, Any]:
    base = Path(destino).expanduser()
    if not (base / "config/sitio.json").is_file():
        raise ErrorDiseno(f"{base} no tiene config/sitio.json: crea antes la web")
    cfg = json.loads((base / "config/sitio.json").read_text(encoding="utf-8"))
    estilo = (cfg.get("apariencia") or {}).get("estilo", "base")
    comando = _detector()
    with tempfile.TemporaryDirectory(prefix="generadorweb-diseno-") as t:
        tmp = Path(t)
        hechas = dict(_pintar(base, tmp))
        r = subprocess.run([*comando, "--json", str(tmp)], capture_output=True, text=True, timeout=600)
        try:
            hallazgos = json.loads(r.stdout or "[]")
        except json.JSONDecodeError as err:
            raise ErrorDiseno(f"el detector no respondió bien: {(r.stderr or r.stdout)[-400:]}") from err
        lineas = {n: (tmp / n).read_text(encoding="utf-8").splitlines() for n in hechas}
    reglas: dict[str, dict[str, Any]] = {}
    omitidos = 0
    for h in hallazgos if isinstance(hallazgos, list) else hallazgos.get("findings", []):
        regla = h.get("antipattern") or h.get("rule") or "?"
        archivo = Path(h.get("file", "")).name
        linea = ""
        if archivo in lineas and isinstance(h.get("line"), int) and 0 < h["line"] <= len(lineas[archivo]):
            linea = " ".join(lineas[archivo][max(0, h["line"] - 3):h["line"]])  # la línea y las dos de antes
        if (archivo.endswith(".css") and archivo[:-4] in ESTILOS and archivo[:-4] != estilo) \
                or estilo in INTENCIONADO.get(regla, ()) or (regla == "low-contrast" and "ui-categoria" in linea) \
                or (regla == "cramped-padding" and re.search(r'"ui-(portada|seccion|ventajas|llamada-franja)', h.get("snippet", ""))) \
                or (regla == "icon-tile-stack" and "ui-tarjeta__insignia" in linea):  # insignia montada sobre la foto
            omitidos += 1
            continue
        pagina = hechas.get(archivo, archivo if archivo.endswith(".html") else "CSS")
        g = reglas.setdefault(regla, {"regla": regla, "nombre": h.get("name", regla), "gravedad": h.get("severity", ""),
                                      "veces": 0, "paginas": [], "ejemplo": h.get("snippet", "")[:200],
                                      "que_es": h.get("description", "")[:300],
                                      "como_arreglar": CONSEJOS.get(regla, OTRO)})
        g["veces"] += 1
        if pagina not in g["paginas"]:
            g["paginas"].append(pagina)
    orden = {"error": 0, "warning": 1}
    lista = sorted(reglas.values(), key=lambda g: (orden.get(g["gravedad"], 2), -g["veces"]))
    return {"paginas_revisadas": len(hechas), "problemas": sum(g["veces"] for g in lista), "por_regla": lista,
            "omitidos_a_proposito": omitidos, "detector": " ".join(comando),
            "resumen": "Sin problemas de diseño detectados." if not lista else
            f"{len(lista)} tipos de problema en {len({p for g in lista for p in g['paginas']})} páginas."}
