"""Servidor MCP (stdio) del generador de páginas PHP.

Sirve igual para Claude Code, GitHub Copilot en VS Code y OpenAI Codex:
los tres lanzan el proceso y hablan MCP por la entrada y salida estándar.

Variable opcional GENERADOR_PHP_RAIZ: si existe, solo se escribe dentro de esa carpeta.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

try:  # SDK de MCP 2.x
    from mcp.server.mcpserver import MCPServer as _Servidor
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:  # SDK de MCP 1.x
    from mcp.server.fastmcp import FastMCP as _Servidor
    from mcp.server.fastmcp.exceptions import ToolError

from .generador import ErrorPagina, construir_php, generar_pagina, listar_componentes, listar_estilos, listar_gamas, nombre_de
from .propuestas import listar_propuestas
from .recetas import proponer

INSTRUCCIONES = """Genera páginas PHP para un servidor LAMP a partir de un contexto y una lista de componentes.
1. Con el contexto del usuario (sitio, descripción, público, tono) llama a proponer_pagina, o mira listar_propuestas (diseños completos de noticias, tienda, presupuestos y negocio) y parte del que más se parezca.
2. Ajusta la propuesta a lo que haya pedido el usuario (sus componentes mandan) y consulta listar_componentes para los datos de cada uno.
3. Rellena los datos de cada componente con textos acordes al contexto y en su idioma. Si no hay imágenes reales, omítelas: se ponen de ejemplo.
4. Llama a generar_pagina con destino = la carpeta del proyecto (ruta absoluta). No uses sobrescribir sin preguntar.
Si la petición necesita algo que ningún componente cubre, dilo en vez de inventarlo."""

mcp = _Servidor("generador-php", instructions=INSTRUCCIONES)


def _comprobar_raiz(destino: str) -> None:
    raiz = os.environ.get("GENERADOR_PHP_RAIZ")
    if not raiz:
        return
    raiz_p = Path(raiz).expanduser().resolve()
    dest_p = Path(destino).expanduser().resolve()
    if dest_p != raiz_p and raiz_p not in dest_p.parents:
        raise ErrorPagina(f"solo se puede escribir dentro de {raiz_p}")


@mcp.tool(name="listar_componentes")
def _listar_componentes() -> list[dict[str, Any]]:
    """Catálogo de componentes (cabecera, portada, banner, noticias, articulo, tarjetas, galeria, testimonios, cifras, faq, llamada, texto, formulario, tabla, pie) con sus variantes y el esquema JSON de sus datos."""
    return listar_componentes()


@mcp.tool(name="listar_gamas")
def _listar_gamas() -> list[dict[str, str]]:
    """Las 10 gamas de color (cada una con modo claro y oscuro) y para qué tipo de sitio encaja cada una."""
    return listar_gamas()


@mcp.tool(name="listar_estilos")
def _listar_estilos() -> list[dict[str, str]]:
    """Estilos visuales (tipografía, formas, maquetación) que se combinan con cualquier gama: editorial, revista, minimal, brutal, elegante, amable, tech, comercial."""
    return listar_estilos()


@mcp.tool(name="listar_propuestas")
def _listar_propuestas(categoria: str | None = None) -> list[dict[str, Any]]:
    """Propuestas de página completas ya diseñadas (noticias, tienda, presupuestos, negocio): estilo, gama y componentes.

    Úsalas como punto de partida: copia sus componentes y cambia los textos por los del usuario.
    """
    return listar_propuestas(categoria)


@mcp.tool(name="proponer_pagina")
def _proponer_pagina(contexto: dict[str, Any]) -> dict[str, Any]:
    """Propone componentes, variantes y gama para el contexto dado.

    contexto: {"sitio": nombre del sitio, "descripcion": de qué va la página, "publico": opcional, "tono": opcional}.
    """
    return proponer(contexto)


@mcp.tool(name="vista_previa")
def _vista_previa(contexto: dict[str, Any], componentes: list[dict[str, Any]], gama: str = "marino", estilo: str = "base") -> str:
    """Devuelve el código PHP de la página sin escribir nada.

    componentes: lista en orden; cada elemento lleva 'tipo', 'variante' si la tiene, y sus datos al mismo nivel.
    """
    try:
        return construir_php(contexto, componentes, nombre_de(str(contexto.get("sitio", "pagina"))), gama, None, estilo)[0]
    except ErrorPagina as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="generar_pagina")
def _generar_pagina(
    contexto: dict[str, Any],
    componentes: list[dict[str, Any]],
    destino: str,
    gama: str = "marino",
    nombre: str | None = None,
    titulo: str | None = None,
    sobrescribir: bool = False,
    estilo: str = "base",
) -> dict[str, Any]:
    """Genera la página PHP y la escribe en la carpeta del proyecto LAMP.

    contexto: {"sitio", "descripcion", "publico", "tono", "idioma"}; sitio y descripcion son obligatorios.
    componentes: lista en orden; cada elemento lleva 'tipo', 'variante' si la tiene, y sus datos al mismo nivel,
      p. ej. {"tipo": "noticias", "variante": "destacada", "titulo": "Actualidad", "elementos": [...]}.
    destino: ruta absoluta de la carpeta del proyecto; se crean public/, src/ y datos/.
    gama: una de listar_gamas. estilo: uno de listar_estilos. nombre: archivo sin .php (por defecto, del título o del sitio).
    titulo: título de la página (por defecto, el sitio). sobrescribir: reemplaza la página si ya existe.
    """
    try:
        _comprobar_raiz(destino)
        return generar_pagina(contexto, componentes, destino, gama, nombre, titulo, sobrescribir, estilo)
    except ErrorPagina as err:
        raise ToolError(str(err)) from err


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
