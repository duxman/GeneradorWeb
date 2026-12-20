"""Uso:
  python -m generador_php                      arranca el servidor MCP (stdio)
  python -m generador_php generar spec.json /ruta/proyecto [--sobrescribir]
  python -m generador_php proponer "descripción de la página"
  python -m generador_php validar /ruta/proyecto/config/sitio.json
  python -m generador_php encargo > ENCARGO.md         plantilla en blanco para el diseñador
  python -m generador_php iniciar /ruta/proyecto         primera vez: encargo.json en blanco y su editor
  python -m generador_php editor-encargo /ruta/proyecto  editor visual (editor-encargo.html) para el diseñador
  python -m generador_php revisar-encargo encargo.json  qué falta y qué imágenes hay que entregar (o ENCARGO.md)
  python -m generador_php revisar-contenido /ruta/proyecto   artículos y galería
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
elif len(sys.argv) > 1 and sys.argv[1] == "encargo":
    from .encargo import plantilla_encargo
    sys.stdout.write(plantilla_encargo())
elif len(sys.argv) > 2 and sys.argv[1] == "iniciar":
    from pathlib import Path
    from .encargo_visual import iniciar_encargo
    print(json.dumps(iniciar_encargo(str(Path(sys.argv[2]).resolve())), ensure_ascii=False, indent=2))
elif len(sys.argv) > 2 and sys.argv[1] == "editor-encargo":
    from pathlib import Path
    from .encargo_visual import crear_editor
    print(json.dumps(crear_editor(str(Path(sys.argv[2]).resolve())), ensure_ascii=False, indent=2))
elif len(sys.argv) > 2 and sys.argv[1] == "revisar-encargo":
    from pathlib import Path
    from .encargo import revisar_encargo
    ruta = Path(sys.argv[2]).resolve()
    res = revisar_encargo(ruta.read_text(encoding="utf-8"), str(ruta.parent))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["listo"] else 1)
elif len(sys.argv) > 2 and sys.argv[1] == "revisar-contenido":
    from .contenido import revisar_contenido
    print(json.dumps(revisar_contenido(sys.argv[2]), ensure_ascii=False, indent=2))
elif len(sys.argv) > 1 and sys.argv[1] == "proponer":
    print(json.dumps(proponer({"sitio": "", "descripcion": " ".join(sys.argv[2:])}), ensure_ascii=False, indent=2))
else:
    from .servidor import main
    main()
