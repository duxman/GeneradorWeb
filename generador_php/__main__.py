"""Uso:
  python -m generador_php                      arranca el servidor MCP (stdio)
  python -m generador_php generar spec.json /ruta/proyecto [--sobrescribir]
  python -m generador_php proponer "descripción de la página"
"""

import json
import sys

from .generador import generar_pagina
from .recetas import proponer


def _generar(argv: list[str]) -> None:
    spec = json.loads(open(argv[0], encoding="utf-8").read())
    res = generar_pagina(
        spec["contexto"], spec["componentes"], argv[1], spec.get("gama", "marino"),
        spec.get("nombre"), spec.get("titulo"), "--sobrescribir" in argv, spec.get("estilo", "base"),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if len(sys.argv) > 1 and sys.argv[1] == "generar":
    _generar(sys.argv[2:])
elif len(sys.argv) > 1 and sys.argv[1] == "proponer":
    print(json.dumps(proponer({"sitio": "", "descripcion": " ".join(sys.argv[2:])}), ensure_ascii=False, indent=2))
else:
    from .servidor import main
    main()
