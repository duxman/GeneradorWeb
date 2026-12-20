"""Uso:
  python -m generador_php                      arranca el servidor MCP (stdio)
  python -m generador_php generar spec.json /ruta/proyecto [--sobrescribir]
  python -m generador_php proponer "descripción de la página"
  python -m generador_php validar /ruta/proyecto/config/sitio.json
"""

import json
import sys

from .generador import generar_pagina
from .recetas import proponer


def _generar(argv: list[str]) -> None:
    spec = json.loads(open(argv[0], encoding="utf-8").read())
    res = generar_pagina(
        spec["contexto"], spec["componentes"], argv[1], spec.get("gama", "marino"),
        spec.get("nombre"), spec.get("titulo"), "--sobrescribir" in argv, spec.get("estilo", "base"), spec.get("datos"),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if len(sys.argv) > 1 and sys.argv[1] == "generar":
    _generar(sys.argv[2:])
elif len(sys.argv) > 2 and sys.argv[1] == "validar":
    from .config import ErrorConfig, validar_config
    try:
        from pathlib import Path
        from .propios import cargar_propios
        ruta = Path(sys.argv[2]).resolve()
        cfg = validar_config(json.loads(ruta.read_text(encoding="utf-8")), cargar_propios(ruta.parent.parent))
        print("correcto")
        from .seo import revisar_seo
        for aviso in revisar_seo(cfg):
            print(f"SEO: {aviso}")
    except (ErrorConfig, json.JSONDecodeError) as err:
        print(f"error: {err}")
        sys.exit(1)
elif len(sys.argv) > 1 and sys.argv[1] == "proponer":
    print(json.dumps(proponer({"sitio": "", "descripcion": " ".join(sys.argv[2:])}), ensure_ascii=False, indent=2))
else:
    from .servidor import main
    main()
