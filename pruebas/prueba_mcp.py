"""Prueba de punta a punta: arranca el servidor por stdio, como hacen Claude Code, Copilot y Codex."""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

RAIZ = Path(__file__).resolve().parent.parent


async def main() -> None:
    destino = tempfile.mkdtemp()
    params = StdioServerParameters(command=sys.executable, args=["-m", "generador_php"], cwd=str(RAIZ))
    async with stdio_client(params) as (leer, escribir):
        async with ClientSession(leer, escribir) as sesion:
            await sesion.initialize()
            herramientas = await sesion.list_tools()
            print("herramientas:", [h.name for h in herramientas.tools])
            spec = json.loads((RAIZ / "ejemplos/muestra.json").read_text(encoding="utf-8"))
            res = await sesion.call_tool("generar_pagina", {
                "contexto": spec["contexto"], "gama": spec["gama"],
                "componentes": spec["componentes"], "destino": destino,
            })
            print("error:", res.is_error)
            print(res.content[0].text[:400])
            mal = await sesion.call_tool("generar_pagina", {
                "contexto": {"sitio": "x", "descripcion": "y"}, "componentes": [{"tipo": "carrusel"}], "destino": destino})
            print("error esperado:", mal.is_error, mal.content[0].text[:160])


asyncio.run(main())
