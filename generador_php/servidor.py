"""Servidor MCP (stdio) GeneradorWeb: genera webs PHP configurables con un JSON.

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

from .config import ErrorConfig, esquema_json, validar_config
from .generador import ErrorPagina, construir_config, generar_pagina, listar_componentes, listar_estilos, listar_gamas
from .despliegue import ErrorDespliegue, preparar_despliegue
from .propuestas import listar_propuestas
from .seo import revisar_seo
from .recetas import proponer

INSTRUCCIONES = """Genera webs PHP para un servidor LAMP a partir de un contexto y una lista de componentes.
Todo lo configurable (datos del negocio, contacto, menú, redes, noticias, galería, estilo, gama y secciones) queda en
config/sitio.json, fuera de public/: para cambiar la web solo se edita ese JSON (estándar en esquema_config).
1. Con el contexto del usuario (sitio, descripción, público, tono) llama a proponer_pagina, o mira listar_propuestas (diseños completos de noticias, tienda, presupuestos y negocio) y parte del que más se parezca.
2. Ajusta la propuesta a lo que haya pedido el usuario (sus componentes mandan) y consulta listar_componentes para los datos de cada uno.
3. Rellena los datos de cada componente con textos acordes al contexto y en su idioma. Si no hay imágenes reales, omítelas: se ponen de ejemplo.
4. Pide al usuario los datos generales que falten (teléfono, correo, dirección, horario, redes) y pásalos en 'datos'.
5. Llama a generar_pagina con destino = la carpeta del proyecto (ruta absoluta). No uses sobrescribir sin preguntar.
   Para otra página del mismo sitio, vuelve a llamarla con otro 'nombre': se añade al mismo JSON.
6. SEO y posicionamiento: da a cada página titulo, descripcion (70-160 caracteres) y palabra_clave (contexto.palabra_clave),
   pide la URL pública (datos.sitio.url) y, si es un negocio local, datos.sitio.tipo y la dirección completa.
   Corrige lo que diga 'seo' en la respuesta o revisar_seo.
7. Cuando el usuario dé la web por terminada, pídele los datos del hosting y llama a preparar_despliegue.
   No despliegues tú: subir a producción lo lanza el usuario con desplegar.cmd o desplegar.sh.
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
    """Catálogo de componentes (secciones de página) con sus variantes y el esquema JSON de sus datos."""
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


@mcp.tool(name="esquema_config")
def _esquema_config() -> dict[str, Any]:
    """JSON Schema de config/sitio.json: el estándar de lo que hay que aportar (sitio, contacto, redes, menu,
    apariencia, noticias, galeria y paginas con sus secciones)."""
    return esquema_json()


@mcp.tool(name="validar_config")
def _validar_config(config: dict[str, Any]) -> str:
    """Comprueba un config/sitio.json (por ejemplo, después de editarlo a mano). Devuelve 'correcto' o el primer error con su ruta."""
    try:
        validar_config(config)
    except ErrorConfig as err:
        raise ToolError(str(err)) from err
    return "correcto"


@mcp.tool(name="revisar_seo")
def _revisar_seo(config: dict[str, Any]) -> list[str]:
    """Avisos de SEO y posicionamiento de un config/sitio.json (URL, títulos, descripciones, palabra clave, SEO local, imágenes)."""
    try:
        validar_config(config)
    except ErrorConfig as err:
        raise ToolError(str(err)) from err
    return revisar_seo(config) or ["Sin avisos."]


@mcp.tool(name="preparar_despliegue")
def _preparar_despliegue(destino: str, servidor: str, usuario: str = "", protocolo: str = "sftp", puerto: int | None = None,
                         carpeta_publica: str = "public_html", carpeta_privada: str = "", modo: str = "fuera",
                         sobrescribir: bool = False) -> dict[str, Any]:
    """Crea desplegar.cmd (Windows), desplegar.sh y desplegar.py con despliegue.ini para subir la web al hosting. No sube nada.

    servidor: host del hosting (ftp.midominio.es). protocolo: sftp (recomendado), ftps, ftp o carpeta (copia local).
    carpeta_publica: la del hosting que sirve la web (public_html, www, httpdocs...).
    modo: fuera (config/, src/ y datos/ fuera de la carpeta pública, recomendado) o dentro (en carpeta_publica/_privado
    protegida, para hostings que no dejan subir nada fuera). La contraseña nunca se guarda: se pide al desplegar.
    """
    try:
        _comprobar_raiz(destino)
        return preparar_despliegue(destino, servidor, usuario, protocolo, puerto, carpeta_publica, carpeta_privada, modo, sobrescribir)
    except (ErrorDespliegue, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="vista_previa")
def _vista_previa(contexto: dict[str, Any], componentes: list[dict[str, Any]], gama: str = "marino", estilo: str = "base",
                  datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Devuelve el config/sitio.json que se escribiría, sin escribir nada."""
    try:
        return construir_config(contexto, componentes, gama, estilo, "index", None, datos)[0]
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
    datos: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Genera la web en la carpeta del proyecto LAMP: config/sitio.json con todo lo configurable y public/<nombre>.php que lo lee.

    contexto: {"sitio", "descripcion", "publico", "tono", "idioma"}; sitio y descripcion son obligatorios.
    componentes: secciones en orden; cada una lleva 'tipo', 'variante' si la tiene, y sus datos al mismo nivel.
      Cabecera, portada, noticias, galeria, contacto y pie toman de los datos generales lo que no lleven.
    datos: datos generales del sitio: {"sitio": {"titulo", "descripcion", "logo"}, "contacto": {"telefono", "correo",
      "direccion", "horario": [{"dias", "horas"}]}, "redes": [{"texto", "url"}], "menu": [{"texto", "url"}],
      "noticias": [...], "galeria": [{"src", "alt", "pie"}]}.
    destino: ruta absoluta del proyecto; se crean config/, public/, src/ y datos/.
    gama: una de listar_gamas. estilo: uno de listar_estilos (si ya hay config, manda la suya).
    nombre: página sin .php (por defecto index). sobrescribir: reemplaza la página si ya está en el JSON.
    """
    try:
        _comprobar_raiz(destino)
        return generar_pagina(contexto, componentes, destino, gama, nombre, titulo, sobrescribir, estilo, datos)
    except ErrorPagina as err:
        raise ToolError(str(err)) from err


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
