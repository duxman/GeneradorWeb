"""Crea la galería estática de las propuestas (la del artifact), con miniaturas si hay Chrome.

Uso: python herramientas/crear_galeria.py carpeta_salida [--sin-miniaturas]
La lógica está en generador_php/muestrario.py; aquí solo se añade el fragmento del artifact.
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from generador_php.muestrario import crear_muestrario  # noqa: E402

if __name__ == "__main__":
    hot = (Path(__file__).parent / "claude_hot.js.html").read_text(encoding="utf-8")
    res = crear_muestrario(sys.argv[1], "--sin-miniaturas" not in sys.argv, hot)
    print(sys.argv[1], res["archivos"], "archivos")
