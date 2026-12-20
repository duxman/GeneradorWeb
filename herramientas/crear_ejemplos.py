"""Regenera las webs de ejemplo de ejemplos/<negocio>/ a partir de su encargo.json.

Uso: python herramientas/crear_ejemplos.py [negocio ...]
Para cada carpeta con encargo.json: borra lo generado (config, public, src, datos, contenido), crea la web con
generar_desde_encargo, copia los artículos de articulos-fuente/ a contenido/articulos/, los revisa y los registra.
Después se prueba con:  php -S localhost:8000 -t ejemplos/<negocio>/public
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from generador_php.contenido import registrar_articulo, revisar_articulo  # noqa: E402
from generador_php.encargo import generar_desde_encargo  # noqa: E402

GENERADO = ("config", "public", "src", "datos", "contenido")


def crear(carpeta: Path) -> None:
    for g in GENERADO:
        shutil.rmtree(carpeta / g, ignore_errors=True)
    r = generar_desde_encargo(str(carpeta), "encargo.json")
    destino = carpeta / "contenido/articulos"
    for f in sorted((carpeta / "articulos-fuente").glob("*.html")):
        rev = revisar_articulo(f.read_text(encoding="utf-8"), f.stem, str(carpeta))
        if not rev["ok"]:
            raise SystemExit(f"{f}: " + "; ".join(rev["errores"]))
        shutil.copyfile(f, destino / f.name)
        registrar_articulo(str(carpeta), f.stem)
    print(f"{carpeta.name}: {', '.join(Path(p).name for p in r['paginas'])} + "
          f"{len(list(destino.glob('*.html')))} artículo(s)")


def main() -> None:
    nombres = sys.argv[1:] or sorted(p.parent.name for p in (RAIZ / "ejemplos").glob("*/encargo.json"))
    for n in nombres:
        crear(RAIZ / "ejemplos" / n)


if __name__ == "__main__":
    main()
