#!/usr/bin/env python3
"""Quita GeneradorWeb de Claude Code, Copilot y Codex usando ~/.generadorweb/manifiesto.json.

Uso: python3 desinstalar_global.py [--home RUTA] [--simular]
Las copias *.antes-generadorweb se conservan: bórralas a mano si ya no las quieres.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import os
import sys
from pathlib import Path

from instalar_global import MARCA, NOMBRE, quitar_bloque_toml


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Desinstala GeneradorWeb.")
    p.add_argument("--home", type=Path, default=Path.home())
    p.add_argument("--simular", action="store_true")
    a = p.parse_args(argv)
    home = a.home.expanduser().resolve()
    base = home / ".generadorweb"
    pre = "[simulación] " if a.simular else ""
    man_ruta = base / "manifiesto.json"
    if not man_ruta.exists():
        print(f"No hay instalación de {NOMBRE} en {base}.")
        return 1
    man = json.loads(man_ruta.read_text(encoding="utf-8"))

    for e in man.get("json", []):
        ruta = Path(e["ruta"])
        if not ruta.exists():
            continue
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print(f"{pre}OMITIDO {ruta}: no es JSON válido, quita {NOMBRE} a mano")
            continue
        if datos.get(e["seccion"], {}).pop(NOMBRE, None) is not None:
            print(f"{pre}quita {e['seccion']}.{NOMBRE} de {ruta}")
            if not a.simular:
                ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for r in man.get("toml", []):
        ruta = Path(r)
        if ruta.exists():
            print(f"{pre}quita [mcp_servers.{NOMBRE}] de {ruta}")
            if not a.simular:
                ruta.write_text(quitar_bloque_toml(ruta.read_text(encoding="utf-8")), encoding="utf-8")

    for r in man.get("archivos", []):
        ruta = Path(r)
        if ruta.exists() and MARCA in ruta.read_text(encoding="utf-8", errors="replace"):
            print(f"{pre}borra {ruta}")
            if not a.simular:
                ruta.unlink()
                if ruta.name == "SKILL.md" and not any(ruta.parent.iterdir()):
                    ruta.parent.rmdir()

    python = base / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if python.exists():  # claves de IA guardadas en el gestor de claves del sistema, si se eligió así
        print(f"{pre}borra las claves de GeneradorWeb del gestor de claves (si las hay)")
        if not a.simular:
            subprocess.run([str(python), "-c", "import keyring\nfor v in ('OPENROUTER_API_KEY', 'OPENAI_API_KEY', "
                            "'GEMINI_API_KEY'):\n    try:\n        keyring.delete_password('generadorweb', v)\n"
                            "    except Exception:\n        pass"], capture_output=True)
    print(f"{pre}borra {base}")
    if not a.simular:
        shutil.rmtree(base)
    if man.get("copias"):
        print("Copias de seguridad conservadas:\n  " + "\n  ".join(man["copias"]))
    print(f"{NOMBRE} desinstalado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
