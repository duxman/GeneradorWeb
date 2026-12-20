"""Prueba de punta a punta: arranca el servidor por stdio, como hacen Claude Code, Copilot y Codex.

  python pruebas/prueba_mcp.py                       usa el código de este repositorio
  python pruebas/prueba_mcp.py --config ~/.claude.json   arranca el GeneradorWeb instalado
"""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

RAIZ = Path(__file__).resolve().parent.parent


def parametros() -> StdioServerParameters:
    if "--config" in sys.argv:
        conf = json.loads(Path(sys.argv[sys.argv.index("--config") + 1]).expanduser().read_text(encoding="utf-8"))
        s = (conf.get("mcpServers") or conf.get("servers"))["GeneradorWeb"]
        # desde otra carpeta, como lo arranca el cliente en cualquier proyecto
        return StdioServerParameters(command=s["command"], args=s["args"], env=s.get("env") or None,
                                     cwd=tempfile.gettempdir())
    return StdioServerParameters(command=sys.executable, args=["-m", "generador_php"], cwd=str(RAIZ))


async def main() -> None:
    destino = tempfile.mkdtemp()
    async with stdio_client(parametros()) as (leer, escribir):
        async with ClientSession(leer, escribir) as sesion:
            await sesion.initialize()
            herramientas = await sesion.list_tools()
            print("herramientas:", [h.name for h in herramientas.tools])
            inicio = await sesion.call_tool("opciones_de_inicio", {"categoria": "negocio"})
            datos_inicio = json.loads(inicio.content[0].text)
            print("inicio:", len(datos_inicio["avanzado_estilos"]), "estilos,", len(datos_inicio["propuestas"]), "propuestas,",
                  len(datos_inicio["componentes"]), "componentes")
            props = await sesion.call_tool("listar_propuestas", {"categoria": "tienda"})
            print("propuestas tienda:", [json.loads(c.text)["id"] for c in props.content])
            spec = json.loads((RAIZ / "ejemplos/muestra.json").read_text(encoding="utf-8"))
            res = await sesion.call_tool("generar_pagina", {
                "contexto": spec["contexto"], "gama": spec["gama"], "estilo": "revista",
                "componentes": spec["componentes"], "destino": destino,
            })
            print("error:", res.is_error)
            print(res.content[0].text[:300])
            mal = await sesion.call_tool("generar_pagina", {
                "contexto": {"sitio": "x", "descripcion": "y"}, "componentes": [{"tipo": "carrusel"}], "destino": destino, "nombre": "mala"})
            print("error esperado:", mal.is_error, mal.content[0].text[:160])


asyncio.run(main())
