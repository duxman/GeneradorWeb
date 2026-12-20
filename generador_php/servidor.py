"""Servidor MCP (stdio) GeneradorWeb: genera webs PHP configurables con un JSON.

Sirve igual para Claude Code, GitHub Copilot en VS Code y OpenAI Codex:
los tres lanzan el proceso y hablan MCP por la entrada y salida estándar.

Variable opcional GENERADOR_PHP_RAIZ: si existe, solo se escribe dentro de esa carpeta.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

# Solo el SDK de MCP 2.x (probado con 2.3): el 1.x nunca se probó y se dejó de declarar en la 0.9.
from mcp.server.mcpserver import MCPServer as _Servidor
from mcp.server.mcpserver.exceptions import ToolError

from .config import ErrorConfig, esquema_json, validar_config
from .generador import ErrorPagina, construir_config, generar_pagina, listar_componentes, listar_estilos, listar_gamas
from .contenido import FORMATO, ErrorContenido, anadir_imagen, anadir_noticia, crear_articulo, registrar_articulo, revisar_articulo, revisar_contenido
from .despliegue import ErrorDespliegue, preparar_despliegue
from .encargo import ErrorEncargo, buscar_encargo, crear_plantilla, generar_desde_encargo, revisar_encargo
from .encargo_visual import crear_editor, iniciar_encargo
from .encargo_edicion import actualizar_encargo, convertir_encargo
from .contenido_ia import ErrorContenidoIA, editar_imagen, generar_imagenes, plan as plan_contenido
from .ia import ErrorIA
from .muestrario import crear_muestrario
from .propios import GUIA, ErrorPropio, cargar_propios, crear_componente
from .propuestas import listar_propuestas
from .seo import revisar_seo
from .recetas import proponer

INSTRUCCIONES = """Genera webs PHP para un servidor LAMP a partir de un contexto y una lista de componentes.
Todo lo configurable (datos del negocio, contacto, menú, redes, noticias, galería, estilo, gama y secciones) queda en
config/sitio.json, fuera de public/: para cambiar la web solo se edita ese JSON (estándar en esquema_config).
ENCARGO.JSON ES EL ÚNICO ORIGEN AL CREAR UNA WEB: el editor visual y tú (por el chat, con actualizar_encargo) escribís
   en el mismo encargo.json, y la web se crea siempre con generar_desde_encargo. Ya creada, se cambia en config/sitio.json.
PRIMERA VEZ en un proyecto (no hay config/sitio.json, encargo.json ni ENCARGO.md): llama a iniciar_encargo. Crea
   encargo.json en blanco y editor-encargo.html cargado con él. Dile al usuario dónde están los dos archivos y dale,
   paso a paso, como_actualizarlo. Dile también que, si lo prefiere, puede seguir hablando contigo sin el editor.
   Si revisar_encargo devuelve vacio=true, el encargo sigue en blanco: no sueltes la lista de lo que falta; recuérdale
   como_actualizarlo o sigue con él por el chat.
0. Con encargo: revisar_encargo. Si solo hay ENCARGO.md (obsoleto), ofrece convertir_encargo. Si faltan datos, NO
   generes: di exactamente qué falta y qué imágenes hay que entregar (puede completarlo en el editor o decírtelo a ti:
   actualizar_encargo), y ofrece crearla ya con texto de ejemplo (generar_desde_encargo con rellenar_ejemplos=true).
   Si está listo, generar_desde_encargo.
   Tras generar_desde_encargo, si 'siguiente' lo pide: plan_de_contenido. Escribe tú cada sección pedida solo con
   una descripción (rellenar_seccion, con su 'encargo' y 'esquema') y cada artículo pendiente con crear_articulo
   (siguiendo su 'encargo' y el formato). No pidas al usuario los datos de esas secciones: la descripción basta. Para las imágenes con IA, di al usuario cuántas son y que
   cuestan dinero en su cuenta de OpenAI, Gemini u OpenRouter; con su visto bueno, generar_imagenes. Si no hay clave, explica
   cómo añadirla (plan_de_contenido.ia.como_activarlo) y sigue: se quedan las imágenes de ejemplo.
POR EL CHAT, antes de generar nada: llama a opciones_de_inicio y ENSEÑA primero 3 o 4 PROPUESTAS que encajen (estilo,
   gama y secciones). Estilos y gamas sueltos y el catálogo completo, solo si los pide (opción avanzada). PREGUNTA cuál
   prefiere y qué cambiar, y espera. Si pide algo que ningún componente cubre, ofrécele un componente propio
   (guia_componente_propio y crear_componente): siempre con los tokens del estilo elegido.
1. Con el contexto (nombre, de qué va, público, tono) usa proponer_pagina o listar_propuestas como punto de partida.
2. Ajusta la propuesta a lo que pida (sus componentes mandan); listar_componentes da los datos de cada uno.
3. Pide los datos generales que falten (teléfono, correo, dirección, horario, redes). Lo que no tenga, se deja.
4. Guarda todo con actualizar_encargo (sitio, contacto, redes, menu, apariencia con estilo y gama, paginas con sus
   componentes y datos; "generar": "<descripción>" si quiere que la IA escriba una sección). Puedes llamarla varias veces.
5. Cuando revision.listo sea true, generar_desde_encargo (ver 0). No uses sobrescribir sin preguntar. Página nueva en
   una web ya creada: generar_pagina con otro 'nombre'.
6. SEO y posicionamiento: da a cada página titulo, descripcion (70-160 caracteres) y palabra_clave (contexto.palabra_clave),
   pide la URL pública (datos.sitio.url) y a quién va dirigida (datos.sitio.alcance: nivel local, comarcal, provincial,
   regional, nacional o internacional, y zona); ajusta títulos y palabras clave a ese alcance. Si es un negocio local,
   datos.sitio.tipo y la dirección completa.
   Corrige lo que diga 'seo' en la respuesta o revisar_seo.
6b. Diseño: tras generar, llama a revisar_diseno (detector de Impeccable sobre las páginas pintadas) y corrige lo que
   diga por donde indica 'como_arreglar' (textos en sitio.json, otra variante, estilo o gama, o el CSS de un componente
   propio con tokens). Si el cliente tiene las skills frontend-design o impeccable, úsalas para criticar y pulir
   (impeccable critique/audit/polish con la web servida por php -S) y para diseñar componentes propios, pero aplica los
   cambios solo por esas mismas vías: nunca edites src/componentes, base.css, estilos ni gamas del proyecto (se
   sobrescriben al regenerar) ni metas estilos o scripts en línea (la CSP los bloquea).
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
def _listar_componentes(destino: str | None = None) -> list[dict[str, Any]]:
    """Catálogo de componentes (secciones de página) con sus variantes y el esquema JSON de sus datos.

    destino: carpeta del proyecto; si se da, se añaden sus componentes propios (propio: true).
    """
    return listar_componentes(destino)


@mcp.tool(name="opciones_de_inicio")
def _opciones_de_inicio(categoria: str | None = None, destino: str | None = None) -> dict[str, Any]:
    """Lo que hay que enseñar y preguntar al empezar un proyecto: estilos, gamas, propuestas completas y componentes.

    categoria: noticias, tienda, presupuestos o negocio, para filtrar las propuestas. destino: incluye sus componentes propios.
    Enseña esto al usuario de forma breve y pregúntale estilo, gama y componentes antes de generar.
    """
    propios = cargar_propios(Path(destino).expanduser()) if destino else {}
    return {
        "como_ensenarlo": "Primero 3 o 4 propuestas que encajen (estilo, gama y secciones). Estilos, gamas y el "
                          "catálogo completo de componentes son la opción avanzada: solo si los pide o no le convence ninguna.",
        "preguntar": ["¿Qué propuesta se parece más a lo que quieres?",
                      "¿Qué cambiarías: secciones, orden o colores? ¿Hace falta alguna sección a medida?"],
        "propuestas": [{"id": p["id"], "categoria": p["categoria"], "nombre": p["nombre"], "resumen": p["resumen"],
                        "estilo": p["estilo"], "gama": p["gama"], "secciones": [c["tipo"] for c in p["componentes"]]}
                       for p in listar_propuestas(categoria)],
        "avanzado_estilos": listar_estilos(),
        "avanzado_gamas": listar_gamas(),
        "componentes": [{"tipo": c["tipo"], "descripcion": c["descripcion"], "variantes": list(c["variantes"])}
                        for c in listar_componentes()],
        "propios": [{"tipo": t, "descripcion": c["descripcion"]} for t, c in propios.items()],
        "ver_en_el_navegador": "crear_muestrario(destino) deja las propuestas en <destino>/muestrario/index.html",
        "componente_a_medida": "guia_componente_propio y luego crear_componente",
    }


@mcp.tool(name="crear_muestrario")
def _crear_muestrario(destino: str) -> dict[str, Any]:
    """Deja en <destino>/muestrario/ las propuestas pintadas (HTML estático) para que el usuario las vea y elija.

    No se publica: el despliegue solo sube public/, config/, src/ y datos/. Necesita PHP en el equipo.
    """
    try:
        _comprobar_raiz(destino)
        return crear_muestrario(str(Path(destino).expanduser() / "muestrario"))
    except (ErrorPagina, OSError, subprocess.CalledProcessError) as err:
        raise ToolError(f"no se pudo crear el muestrario: {err}") from err


@mcp.tool(name="guia_componente_propio")
def _guia_componente_propio() -> str:
    """Reglas y plantilla para crear un componente a medida que cuadre con el estilo y la gama elegidos."""
    return GUIA


@mcp.tool(name="crear_componente")
def _crear_componente(destino: str, nombre: str, descripcion: str, esquema: dict[str, Any], php: str, css: str = "",
                      variantes: dict[str, str] | None = None, ejemplo: dict[str, Any] | None = None,
                      sobrescribir: bool = False) -> dict[str, Any]:
    """Crea un componente propio del proyecto (lee antes guia_componente_propio).

    nombre: minúsculas y guiones, distinto de los del catálogo. esquema: JSON Schema de sus datos ($d).
    php: el partial; css: su estilo, solo con tokens (--c-*, --f-*, --t-*, --e*, --r-*) y reglas bajo .ui-<nombre>.
    ejemplo: datos de prueba que deben cumplir el esquema. Si algo no cumple las reglas, devuelve todos los fallos.
    """
    try:
        _comprobar_raiz(destino)
        return crear_componente(destino, nombre, descripcion, esquema, php, css, variantes, ejemplo, sobrescribir)
    except ErrorPropio as err:
        raise ToolError(str(err)) from err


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
def _validar_config(config: dict[str, Any], destino: str | None = None) -> str:
    """Comprueba un config/sitio.json (por ejemplo, después de editarlo a mano). Devuelve 'correcto' o el primer error con su ruta.

    destino: carpeta del proyecto, para admitir sus componentes propios.
    """
    try:
        validar_config(config, cargar_propios(Path(destino).expanduser()) if destino else None)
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
                         sobrescribir: bool = False, permitir_ftp_inseguro: bool = False) -> dict[str, Any]:
    """Crea desplegar.cmd (Windows), desplegar.sh y desplegar.py con despliegue.ini para subir la web al hosting. No sube nada.

    servidor: host del hosting (ftp.midominio.es). protocolo: sftp (recomendado), ftps o carpeta (copia local).
    ftp sin cifrar está bloqueado: solo con permitir_ftp_inseguro=true, si el hosting no admite sftp ni ftps y la
    persona lo acepta tras avisarle de que la contraseña viaja en claro.
    carpeta_publica: la del hosting que sirve la web (public_html, www, httpdocs...).
    modo: fuera (config/, src/ y datos/ fuera de la carpeta pública, recomendado) o dentro (en carpeta_publica/_privado
    protegida, para hostings que no dejan subir nada fuera). La contraseña nunca se guarda: se pide al desplegar.
    """
    try:
        _comprobar_raiz(destino)
        return preparar_despliegue(destino, servidor, usuario, protocolo, puerto, carpeta_publica, carpeta_privada, modo, sobrescribir,
                                   permitir_ftp_inseguro)
    except (ErrorDespliegue, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="crear_plantilla_encargo")
def _crear_plantilla_encargo(destino: str, sobrescribir: bool = False) -> dict[str, Any]:
    """OBSOLETO: usa iniciar_encargo (encargo.json y su editor). Deja ENCARGO.md, la plantilla en Markdown, solo para
    quien la pida expresamente; se sigue leyendo, pero ya no se mantiene."""
    try:
        _comprobar_raiz(destino)
        return crear_plantilla(destino, sobrescribir)
    except (ErrorEncargo, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="iniciar_encargo")
def _iniciar_encargo(destino: str) -> dict[str, Any]:
    """Primera vez en un proyecto: deja encargo.json en blanco (nunca pisa uno que exista) y editor-encargo.html ya
    cargado con él. Devuelve las rutas y como_actualizarlo: los pasos que hay que darle al usuario."""
    try:
        _comprobar_raiz(destino)
        return iniciar_encargo(destino)
    except (ValueError, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="actualizar_encargo")
def _actualizar_encargo(destino: str, cambios: dict[str, Any]) -> dict[str, Any]:
    """Guarda en encargo.json lo acordado por el chat (lo crea en blanco si no existe) y rehace el editor para que se
    abra con ello. Devuelve la revisión (qué falta) y el siguiente paso.

    cambios, con las claves de encargo.json: sitio, contacto, apariencia, ia se mezclan clave a clave (null borra;
    un objeto dentro, como sitio.alcance, se sustituye entero); redes, menu, noticias, galeria, articulos sustituyen
    la lista entera; paginas: cada página [{nombre, titulo, descripcion, palabra_clave, componentes: [{tipo, ...datos}]}]
    sustituye a la de su nombre o se añade al final; {"nombre": "x", "borrar": true} la quita.
    Una sección que debe escribir la IA lleva solo {"tipo": ..., "generar": "<descripción>"}."""
    try:
        _comprobar_raiz(destino)
        return actualizar_encargo(destino, cambios)
    except (ErrorEncargo, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="convertir_encargo")
def _convertir_encargo(destino: str, sobrescribir: bool = False) -> dict[str, Any]:
    """Pasa ENCARGO.md (obsoleto) a encargo.json y crea el editor con él. ENCARGO.md no se toca."""
    try:
        _comprobar_raiz(destino)
        return convertir_encargo(destino, sobrescribir)
    except (ErrorEncargo, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="crear_editor_encargo")
def _crear_editor_encargo(destino: str) -> dict[str, Any]:
    """Deja editor-encargo.html en el proyecto (no en public/): una página que el diseñador abre en el navegador y
    rellena con clics (negocio, contacto, estilo y gama con muestras, páginas y componentes) y que dice qué falta.
    Si hay encargo.json, se abre cargado con él (vuelve a crearlo tras cambiar encargo.json). Guarda encargo.json,
    que luego leen revisar_encargo y generar_desde_encargo."""
    try:
        _comprobar_raiz(destino)
        return crear_editor(destino)
    except (ValueError, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="revisar_encargo")
def _revisar_encargo(destino: str, archivo: str = "") -> dict[str, Any]:
    """Revisa el encargo rellenado (encargo.json del editor visual o ENCARGO.md; si no se indica, el que haya).
    faltan: lo que impide crear la web (hay que pedirlo); conviene: lo recomendable;
    imagenes_a_entregar: archivos que aún no están en el proyecto. listo: true si se puede generar."""
    if archivo:
        ruta = Path(archivo) if Path(archivo).is_absolute() else Path(destino).expanduser() / archivo
    else:
        ruta = buscar_encargo(destino) or Path(destino).expanduser() / "encargo.json"
    if not ruta.is_file():
        raise ToolError(f"no existe {ruta}; crea el editor con crear_editor_encargo")
    return revisar_encargo(ruta.read_text(encoding="utf-8"), destino)


@mcp.tool(name="generar_desde_encargo")
def _generar_desde_encargo(destino: str, archivo: str = "", sobrescribir: bool = False,
                           rellenar_ejemplos: bool = False) -> dict[str, Any]:
    """Crea la web (config/sitio.json y una página por página del encargo) a partir de encargo.json o ENCARGO.md,
    si no falta nada. Con rellenar_ejemplos=true, lo que falte se rellena con texto de ejemplo (lorem ipsum) para
    ver ya el formato; 'de_ejemplo' dice qué datos son inventados y hay que cambiar."""
    try:
        _comprobar_raiz(destino)
        return generar_desde_encargo(destino, archivo or None, sobrescribir, rellenar_ejemplos)
    except (ErrorEncargo, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="revisar_diseno")
def _revisar_diseno(destino: str) -> dict[str, Any]:
    """Revisa el diseño de la web ya generada con el detector de Impeccable: contraste, jerarquía de títulos, longitud
    de línea, texto diminuto, imágenes rotas, textos de relleno y los patrones típicos de webs hechas por IA. Pinta cada
    página con php y devuelve los problemas agrupados por regla, las páginas donde salen y cómo arreglarlos aquí.
    Necesita php y Node.js (npx descarga el detector la primera vez)."""
    from .diseno import ErrorDiseno, revisar_diseno

    try:
        return revisar_diseno(destino)
    except (ErrorDiseno, OSError, ValueError, subprocess.SubprocessError) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="plan_de_contenido")
def _plan_de_contenido(destino: str) -> dict[str, Any]:
    """Lo que el encargo pide generar y aún falta: artículos (con su encargo de redacción: escríbelos tú y guárdalos
    con crear_articulo) e imágenes con IA (generar desde un texto o modificar una foto subida). Dice también si hay
    proveedor de imágenes configurado. Llámalo después de generar_desde_encargo."""
    try:
        return plan_contenido(destino)
    except (OSError, ValueError) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="rellenar_seccion")
def _rellenar_seccion(destino: str, id: str, datos: dict[str, Any]) -> dict[str, Any]:
    """Pone el texto que has escrito para una sección o noticia que el encargo pidió solo con una descripción
    ('generar'). id y esquema vienen de plan_de_contenido.secciones; datos son los campos de la sección (sin rutas
    de imagen: sus imágenes quedan pendientes para generar_imagenes con un texto sacado de lo que escribas)."""
    from .contenido_ia import ErrorContenidoIA, rellenar_seccion

    try:
        return rellenar_seccion(destino, id, datos)
    except (ErrorContenidoIA, OSError, ValueError) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="generar_imagenes")
def _generar_imagenes(destino: str, ids: list[int] | None = None, textos: dict[str, str] | None = None) -> dict[str, Any]:
    """Genera con IA (OpenAI, Gemini u OpenRouter, según la clave del entorno) las imágenes pendientes del encargo, o solo las de
    ids, y pone su ruta final en config/sitio.json y en los artículos. textos: {id: descripción nueva} para cambiar
    la descripción o rehacer una. CUESTA DINERO en la cuenta del usuario: di antes cuántas son y espera su visto bueno."""
    try:
        _comprobar_raiz(destino)
        return generar_imagenes(destino, ids, textos)
    except (ErrorPagina, OSError, ValueError) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="editar_imagen")
def _editar_imagen(destino: str, imagen: str, texto: str, proporcion: str = "horizontal") -> dict[str, Any]:
    """Modifica con IA una imagen que ya está en la web (assets/img/...) según el texto («quita el fondo», «más luz»)
    y la cambia en el JSON y los artículos; la original queda en originales/. Cuesta dinero: pide visto bueno.
    proporcion: horizontal, cuadrada, vertical o panoramica."""
    try:
        _comprobar_raiz(destino)
        return editar_imagen(destino, imagen, texto, proporcion)
    except (ErrorPagina, ErrorContenidoIA, ErrorIA, OSError) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="formato_articulo")
def _formato_articulo() -> str:
    """Formato de los ficheros de artículo (contenido/articulos/<slug>.html): cabecera de datos y HTML permitido,
    con enlaces resaltados (class="destacado") y botones (class="boton" o "boton-secundario")."""
    return FORMATO


@mcp.tool(name="crear_articulo")
def _crear_articulo(destino: str, slug: str, titulo: str, resumen: str, cuerpo_html: str, fecha: str = "", autor: str = "",
                    categoria: str = "", imagen: str = "", alt: str = "", palabra_clave: str = "", portada: bool = True,
                    sobrescribir: bool = False) -> dict[str, Any]:
    """Escribe contenido/articulos/<slug>.html con el formato estándar, lo revisa y lo da de alta en config/sitio.json.

    cuerpo_html: solo etiquetas permitidas (formato_articulo); el texto del usuario va en <p>, subtítulos en <h2>/<h3>.
    portada: si es true, sale también en la lista de noticias enlazando al artículo. fecha: AAAA-MM-DD (por defecto hoy).
    """
    import datetime as dt
    meta = {"titulo": titulo, "resumen": resumen, "fecha": fecha or dt.date.today().isoformat(), "autor": autor,
            "categoria": categoria, "imagen": imagen.removeprefix("public/"), "alt": alt, "palabra_clave": palabra_clave,
            "portada": "si" if portada else "no"}
    try:
        _comprobar_raiz(destino)
        return crear_articulo(destino, slug, meta, cuerpo_html, sobrescribir)
    except (ErrorContenido, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="revisar_articulo")
def _revisar_articulo(destino: str, slug: str) -> dict[str, Any]:
    """Revisa contenido/articulos/<slug>.html (por ejemplo, uno que dejó el usuario): errores que impiden publicarlo y avisos."""
    f = Path(destino).expanduser() / "contenido/articulos" / f"{slug}.html"
    if not f.is_file():
        raise ToolError(f"no existe {f}")
    return revisar_articulo(f.read_text(encoding="utf-8"), slug, Path(destino).expanduser())


@mcp.tool(name="registrar_articulo")
def _registrar_articulo(destino: str, slug: str) -> dict[str, Any]:
    """Revisa un artículo ya escrito en contenido/articulos/<slug>.html y lo da de alta o lo actualiza en config/sitio.json."""
    try:
        _comprobar_raiz(destino)
        return registrar_articulo(destino, slug)
    except ErrorContenido as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="anadir_noticia")
def _anadir_noticia(destino: str, titulo: str, resumen: str = "", fecha: str = "", categoria: str = "", imagen: str = "",
                    alt: str = "", url: str = "") -> dict[str, Any]:
    """Añade una noticia breve a la lista general del JSON (sale en las secciones de noticias). imagen: assets/img/noticias/..."""
    try:
        _comprobar_raiz(destino)
        return anadir_noticia(destino, {"titulo": titulo, "resumen": resumen, "fecha": fecha, "categoria": categoria,
                                        "imagen": imagen.removeprefix("public/"), "alt": alt, "url": url})
    except (ErrorContenido, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="anadir_imagen_galeria")
def _anadir_imagen_galeria(destino: str, src: str, alt: str, pie: str = "", al_principio: bool = False) -> dict[str, Any]:
    """Revisa una imagen que el usuario ya dejó en public/assets/img/galeria/ y la añade a la galería del JSON.

    src: assets/img/galeria/<archivo>. alt: lo que se ve en la foto (obligatorio). Avisa si pesa mucho o es pequeña.
    """
    try:
        _comprobar_raiz(destino)
        return anadir_imagen(destino, src, alt, pie, al_principio)
    except (ErrorContenido, ErrorPagina) as err:
        raise ToolError(str(err)) from err


@mcp.tool(name="revisar_contenido")
def _revisar_contenido(destino: str) -> dict[str, Any]:
    """Revisa todos los artículos de contenido/articulos/ y las imágenes de la galería; dice cuáles no cumplen o no están dados de alta."""
    try:
        return revisar_contenido(destino)
    except ErrorContenido as err:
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
