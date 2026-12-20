"""Prueba de humo en TU ordenador: comprueba lo que no se puede probar en el entorno de desarrollo.

Se lanza desde la carpeta de GeneradorWeb, después de instalarlo:

  Windows:  py pruebas/humo.py
  macOS:    python3 pruebas/humo.py

Con --imagen crea además UNA imagen real con tu clave (cuesta unos céntimos; pregunta antes).

Comprueba:
  1. Python y la instalación global (~/.generadorweb y la configuración de cada cliente).
  2. Que cada cliente arranca de verdad el servidor MCP instalado y responde (como lo hará Claude Code, Copilot o Codex).
  3. PHP: versión, mbstring y que la web de ejemplo se ve con php -S (con el mismo arreglo de mbstring que ver-web.cmd).
  4. Formularios: un envío real se guarda en datos/, que queda fuera de public/ y no se puede pedir desde el navegador;
     y sigue funcionando con un archivo de envíos grande.

Escribe el resultado en humo-resultado.txt (sin claves ni contraseñas) para compartirlo.
"""

from __future__ import annotations

import asyncio
import html.parser
import http.cookiejar
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
INSTALADO = Path.home() / ".generadorweb"
LINEAS: list[str] = []
FALLOS = 0


def informe(estado: str, que: str, detalle: str = "") -> None:
    global FALLOS
    if estado == "FALLO":
        FALLOS += 1
    linea = f"[{estado:5}] {que}" + (f": {detalle}" if detalle else "")
    print(linea)
    LINEAS.append(linea)


def titulo(texto: str) -> None:
    print(f"\n== {texto} ==")
    LINEAS.append(f"\n== {texto} ==")


# ---------- 1. Python e instalación ----------

def comprobar_instalacion() -> list[dict]:
    titulo("1. Python e instalación")
    v = sys.version_info
    informe("OK" if v >= (3, 10) else "FALLO", "Python", f"{platform.python_version()} en {platform.system()} {platform.release()}")
    man = INSTALADO / "manifiesto.json"
    if not man.is_file():
        informe("FALLO", "Instalación global", f"no existe {man}: ejecuta instalar_global.py")
        return []
    m = json.loads(man.read_text(encoding="utf-8"))
    informe("OK", "Instalación global", str(INSTALADO))
    servidores = []
    for j in m.get("json", []):
        ruta = Path(j["ruta"])
        try:
            s = json.loads(ruta.read_text(encoding="utf-8"))[j["seccion"]]["GeneradorWeb"]
        except (OSError, KeyError, json.JSONDecodeError) as err:
            informe("FALLO", f"Registro en {ruta}", f"no se encuentra GeneradorWeb ({err.__class__.__name__})")
            continue
        servidores.append({"cliente": ruta.name if ruta.name != "mcp.json" else "VS Code (mcp.json)", "ruta": ruta, **s})
    for t in m.get("toml", []):
        ruta = Path(t)
        try:
            import tomllib
        except ImportError:
            informe("AVISO", f"Registro en {ruta}", "Python 3.10 no lee TOML; no se comprueba Codex")
            continue
        try:
            s = tomllib.loads(ruta.read_text(encoding="utf-8"))["mcp_servers"]["GeneradorWeb"]
        except (OSError, KeyError, tomllib.TOMLDecodeError) as err:
            informe("FALLO", f"Registro en {ruta}", f"no se encuentra [mcp_servers.GeneradorWeb] ({err.__class__.__name__})")
            continue
        servidores.append({"cliente": "Codex (config.toml)", "ruta": ruta, **s})
    for s in servidores:
        ok = Path(s.get("command", "")).exists() or shutil.which(s.get("command", ""))
        informe("OK" if ok else "FALLO", f"Registro {s['cliente']}", s.get("command", "sin command"))
    return servidores


# ---------- 2. Servidor MCP instalado ----------

async def _probar_mcp(s: dict) -> str:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    params = StdioServerParameters(command=s["command"], args=list(s.get("args", [])), env=s.get("env") or None,
                                   cwd=tempfile.gettempdir())
    destino = tempfile.mkdtemp(prefix="humo-mcp-")
    async with stdio_client(params) as (leer, escribir):
        async with ClientSession(leer, escribir) as sesion:
            await sesion.initialize()
            nombres = {h.name for h in (await sesion.list_tools()).tools}
            for imprescindible in ("iniciar_encargo", "revisar_encargo", "generar_desde_encargo", "generar_pagina"):
                if imprescindible not in nombres:
                    raise RuntimeError(f"falta la herramienta {imprescindible} (¿instalación antigua?)")
            r = await sesion.call_tool("iniciar_encargo", {"destino": destino})
            if r.is_error or not (Path(destino) / "editor-encargo.html").is_file():
                raise RuntimeError("iniciar_encargo no creó el editor")
            return f"{len(nombres)} herramientas; iniciar_encargo crea encargo.json y el editor"


def comprobar_mcp(servidores: list[dict]) -> None:
    titulo("2. Servidor MCP instalado (como lo arranca cada cliente)")
    try:
        import mcp  # noqa: F401
    except ImportError:
        informe("AVISO", "Cliente MCP de prueba", "este Python no tiene 'mcp'; lanza la prueba con el Python de "
                f"{INSTALADO / 'venv'} o instala mcp>=2.3")
        return
    if not servidores:
        informe("FALLO", "Servidor MCP", "no hay ningún cliente registrado")
        return
    hechos: dict[str, str] = {}
    for s in servidores:
        clave = json.dumps([s.get("command"), s.get("args")])
        if clave in hechos:  # mismo servidor en varios clientes: basta arrancarlo una vez
            informe("OK", f"MCP {s['cliente']}", hechos[clave])
            continue
        try:
            res = asyncio.run(asyncio.wait_for(_probar_mcp(s), 90))
            hechos[clave] = res
            informe("OK", f"MCP {s['cliente']}", res)
        except Exception as err:  # noqa: BLE001  cualquier fallo del servidor es un FALLO de la prueba
            informe("FALLO", f"MCP {s['cliente']}", f"{err.__class__.__name__}: {err}"[:300])


# ---------- 3. PHP ----------

def buscar_php() -> tuple[str | None, list[str]]:
    php = shutil.which("php")
    if not php and os.name == "nt" and Path(r"C:\xampp\php\php.exe").is_file():
        php = r"C:\xampp\php\php.exe"
    if not php:
        return None, []
    extra: list[str] = []
    con_mb = ["-r", "exit(extension_loaded('mbstring')?0:1);"]
    if subprocess.run([php, *con_mb], capture_output=True).returncode != 0:
        extra = ["-d", f"extension_dir={Path(php).parent / 'ext'}", "-d", "extension=mbstring"]  # como ver-web.cmd
    return php, extra


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class _Campos(html.parser.HTMLParser):
    """Campos del primer formulario con _formulario: nombre -> (tipo, primera opción)."""

    def __init__(self) -> None:
        super().__init__()
        self.campos: dict[str, list[str]] = {}
        self._select: str | None = None
        self._dentro = False

    def handle_starttag(self, tag, attrs):  # noqa: ANN001
        a = dict(attrs)
        if tag == "form" and "ui-formulario" in (a.get("class") or ""):
            self._dentro = not self.campos
        if not self._dentro or not a.get("name"):
            if tag == "option" and self._select and len(self.campos[self._select]) == 1 and a.get("value"):
                self.campos[self._select].append(a["value"])
            return
        if tag == "input":
            self.campos[a["name"]] = [a.get("type", "text"), a.get("value") or ""]
        elif tag == "textarea":
            self.campos[a["name"]] = ["textarea"]
        elif tag == "select":
            self.campos[a["name"]] = ["select"]
            self._select = a["name"]

    def handle_endtag(self, tag):  # noqa: ANN001
        if tag == "form":
            self._dentro = False
        if tag == "select":
            self._select = None


def _valor(tipo: list[str]) -> str:
    return {"hidden": tipo[1] if len(tipo) > 1 else "", "email": "humo@example.com", "tel": "600000000",
            "number": "1", "date": time.strftime("%Y-%m-%d"), "select": tipo[1] if len(tipo) > 1 else "",
            "checkbox": "1"}.get(tipo[0], "Prueba de humo de GeneradorWeb")


def comprobar_php() -> None:
    titulo("3. PHP y la web en local")
    php, extra = buscar_php()
    if not php:
        informe("FALLO", "PHP", "no se encuentra (ni en el PATH ni en C:\\xampp\\php). Mira el apartado 5 del README")
        return
    ver = subprocess.run([php, *extra, "-r", "echo PHP_VERSION;"], capture_output=True, text=True).stdout.strip()
    informe("OK" if tuple(map(int, ver.split(".")[:2])) >= (8, 1) else "FALLO", "PHP", f"{ver} en {php}")
    mb = subprocess.run([php, *extra, "-r", "exit(extension_loaded('mbstring')?0:1);"], capture_output=True).returncode == 0
    informe("OK" if mb else "FALLO", "mbstring", "activada al arrancar, como hace ver-web.cmd" if extra and mb else
            ("activada" if mb else "no se puede cargar: instala PHP con XAMPP o php-mbstring"))
    if not mb:
        return

    from generador_php.encargo import generar_desde_encargo
    base = Path(tempfile.mkdtemp(prefix="humo-web-"))
    shutil.copyfile(RAIZ / "ejemplos/panaderia/encargo.json", base / "encargo.json")
    generar_desde_encargo(str(base))
    for f in ("ver-web.cmd", "ver-web.command"):
        informe("OK" if (base / f).is_file() else "FALLO", f"Lanzador {f}")
    puerto = puerto_libre()
    srv = subprocess.Popen([php, *extra, "-S", f"127.0.0.1:{puerto}", "-t", str(base / "public")],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=base)
    url = f"http://127.0.0.1:{puerto}"
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(url + "/", timeout=2)
                break
            except OSError:
                time.sleep(0.1)
        for pagina in ("/", "/contacto.php", "/sitemap.php", "/robots.php"):  # .xml y .txt: los reescribe Apache
            try:
                cod = urllib.request.urlopen(url + pagina, timeout=10).status
                informe("OK" if cod == 200 else "FALLO", f"GET {pagina}", str(cod))
            except urllib.error.HTTPError as err:
                informe("FALLO", f"GET {pagina}", str(err.code))
        comprobar_formulario(url, base)
    finally:
        srv.terminate()
        srv.wait()


# ---------- 4. Formularios y datos/ ----------

def _enviar(abridor, url: str, pagina: str) -> tuple[bool, str]:  # noqa: ANN001
    html_ = abridor.open(url + pagina, timeout=10).read().decode("utf-8")
    p = _Campos()
    p.feed(html_)
    if "_formulario" not in p.campos:
        return False, "la página no tiene formulario"
    datos = {n: _valor(t) for n, t in p.campos.items()}
    r = abridor.open(urllib.request.Request(url + pagina, data=urllib.parse.urlencode(datos).encode(), method="POST"),
                     timeout=10).read().decode("utf-8")
    return "ui-aviso--ok" in r, re.sub(r"\s+", " ", re.findall(r'ui-aviso[^"]*"[^>]*>([^<]*)', r)[0]) if "ui-aviso" in r else "sin aviso"


def comprobar_formulario(url: str, base: Path) -> None:
    titulo("4. Formularios y la carpeta datos/")
    cfg = json.loads((base / "config/sitio.json").read_text(encoding="utf-8"))
    pagina = next((n for n, p in cfg["paginas"].items() if any(s.get("tipo") == "formulario" for s in p["secciones"])), None)
    if not pagina:
        informe("AVISO", "Formulario", "el ejemplo no tiene formulario")
        return
    ruta = "/" if pagina == "index" else f"/{pagina}.php"
    abridor = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    ok, msg = _enviar(abridor, url, ruta)
    archivos = list((base / "datos").glob("*.jsonl"))
    informe("OK" if ok and archivos else "FALLO", f"Envío del formulario de {ruta}", msg)
    if not archivos:
        return
    linea = archivos[0].read_text(encoding="utf-8").splitlines()[-1]
    try:
        json.loads(linea)
        informe("OK", "Envío guardado como JSON", archivos[0].name)
    except json.JSONDecodeError:
        informe("FALLO", "Envío guardado como JSON", "la última línea no es JSON válido")
    informe("OK" if (base / "datos/.htaccess").is_file() else "FALLO", "datos/.htaccess (protección en Apache)")
    for intento in ("/../datos/" + archivos[0].name, "/datos/" + archivos[0].name):
        try:
            cod = urllib.request.urlopen(url + intento, timeout=5).status
        except urllib.error.HTTPError as err:
            cod = err.code
        informe("OK" if cod == 404 else "FALLO", f"datos/ no se sirve ({intento})", str(cod))
    escribible = os.access(base / "datos", os.W_OK)
    informe("OK" if escribible else "FALLO", "datos/ se puede escribir")
    # Archivo grande: 20 000 envíos (unos 6 MB); el siguiente envío debe seguir siendo rápido y válido
    with archivos[0].open("a", encoding="utf-8") as f:
        for _ in range(20000):
            f.write(linea + "\n")
    t = time.time()
    ok, msg = _enviar(abridor, url, ruta)
    dur = time.time() - t
    tam = archivos[0].stat().st_size / 1e6
    informe("OK" if ok and dur < 3 else "FALLO", f"Envío con {tam:.1f} MB de envíos previos", f"{dur:.2f} s; {msg}")
    try:
        json.loads(archivos[0].read_text(encoding="utf-8").splitlines()[-1])
        informe("OK", "El archivo grande sigue siendo válido")
    except json.JSONDecodeError:
        informe("FALLO", "El archivo grande sigue siendo válido", "la última línea está rota")


# ---------- 5. Imagen real (opcional) ----------

def comprobar_imagen(servidores: list[dict]) -> None:
    titulo("5. Imagen real con IA")
    env = next((s.get("env") for s in servidores if s.get("env")), None) or {}
    for k, v in env.items():
        if k.startswith(("OPENAI_", "GEMINI_", "OPENROUTER_", "GENERADORWEB_")):
            os.environ.setdefault(k, v)
    from generador_php import ia
    est = ia.estado()
    if not est["disponible"]:
        informe("AVISO", "Imagen real", "no hay clave configurada (instalar_global.py --configurar-ia)")
        return
    print(f"Se va a crear UNA imagen con {est['proveedor']} ({est['modelo']}). Cuesta unos céntimos en tu cuenta.")
    if input("¿Seguir? [s/N] ").strip().lower() not in ("s", "si", "sí"):
        informe("AVISO", "Imagen real", "cancelada por ti")
        return
    destino = Path(tempfile.mkdtemp(prefix="humo-img-")) / "prueba"
    try:
        f = ia.crear_imagen("Foto sencilla de una taza de café sobre una mesa de madera, luz de mañana", destino)
        informe("OK", "Imagen real", f"{est['proveedor']} {est['modelo']}: {f} ({f.stat().st_size // 1024} KB)")
    except Exception as err:  # noqa: BLE001
        informe("FALLO", "Imagen real", f"{err.__class__.__name__}: {err}"[:300])


def _con_python_del_instalador() -> None:
    """El Python del sistema no suele tener el paquete mcp: entonces se relanza con el del entorno de GeneradorWeb."""
    try:
        import mcp.client.stdio  # noqa: F401
        return
    except ImportError:
        pass
    py = INSTALADO / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if py.is_file() and os.environ.get("GENERADORWEB_HUMO") != "1":
        r = subprocess.run([str(py), __file__, *sys.argv[1:]], env={**os.environ, "GENERADORWEB_HUMO": "1"})
        sys.exit(r.returncode)


def main() -> None:
    _con_python_del_instalador()
    servidores = comprobar_instalacion()
    comprobar_mcp(servidores)
    comprobar_php()
    if "--imagen" in sys.argv:
        comprobar_imagen(servidores)
    resumen = f"\n{'TODO BIEN' if FALLOS == 0 else f'{FALLOS} FALLO(S)'}"
    print(resumen)
    LINEAS.append(resumen)
    Path("humo-resultado.txt").write_text("\n".join(LINEAS) + "\n", encoding="utf-8")
    print("Resultado guardado en humo-resultado.txt: compártelo si algo falla (no contiene claves).")
    sys.exit(1 if FALLOS else 0)


if __name__ == "__main__":
    main()
