#!/usr/bin/env python3
"""Instalador global de GeneradorWeb para Claude Code, GitHub Copilot y OpenAI Codex.

Instala el servidor MCP en ~/.generadorweb y lo registra para el usuario (no por proyecto),
junto con el comando /GeneradorWeb en cada cliente.

Uso:
  python3 instalar_global.py                 instala en todos los clientes
  python3 instalar_global.py --simular       muestra lo que haría sin tocar nada
  python3 instalar_global.py --clientes claude,codex
  python3 instalar_global.py --sin-venv      usa este Python (necesita `pip install "mcp>=2.3,<3"`)
  python3 instalar_global.py --forzar        sobrescribe comandos que no son de GeneradorWeb
  python3 instalar_global.py --configurar-ia  asistente paso a paso para crear imágenes con IA (clave y modelo)
  python3 instalar_global.py --complementos  instala las skills de diseño frontend-design (Anthropic) e Impeccable
  python3 instalar_global.py --claves-ia     copia OPENROUTER_API_KEY, OPENAI_API_KEY o GEMINI_API_KEY de tu entorno
                                             a la configuración MCP de cada cliente (para crear imágenes con IA)

Para quitarlo: python3 desinstalar_global.py
"""

from __future__ import annotations

import argparse
import getpass
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

NOMBRE = "GeneradorWeb"
SKILL = "generadorweb"  # el estándar de skills solo admite minúsculas
MARCA = "<!-- instalado por GeneradorWeb -->"
TOML_INI = "# >>> GeneradorWeb (no editar este bloque, lo gestiona instalar_global.py)"
TOML_FIN = "# <<< GeneradorWeb"
COPIA = ".antes-generadorweb"
CLIENTES = ("claude", "copilot", "vscode", "codex")
RAIZ_REPO = Path(__file__).resolve().parent


# ---------- utilidades ----------

class Instalador:
    def __init__(self, home: Path, simular: bool, forzar: bool):
        self.home = home
        self.simular = simular
        self.forzar = forzar
        self.base = home / ".generadorweb"
        self.manifiesto = {"version": 1, "archivos": [], "json": [], "toml": [], "copias": []}
        self.previas: set[str] = set()  # lo que tocó una instalación anterior: no se vuelve a copiar
        anterior = self.base / "manifiesto.json"
        if anterior.exists():
            m = json.loads(anterior.read_text(encoding="utf-8"))
            self.previas = set(m.get("archivos", [])) | set(m.get("toml", [])) | {e["ruta"] for e in m.get("json", [])}
            self.manifiesto["copias"] = m.get("copias", [])

    def log(self, msg: str) -> None:
        print(("[simulación] " if self.simular else "") + msg)

    def copia_seguridad(self, ruta: Path) -> None:
        copia = ruta.with_name(ruta.name + COPIA)
        if ruta.exists() and not copia.exists() and str(ruta) not in self.previas:
            if not self.simular:
                shutil.copy2(ruta, copia)
            if str(copia) not in self.manifiesto["copias"]:
                self.manifiesto["copias"].append(str(copia))

    def escribir_archivo(self, ruta: Path, texto: str) -> None:
        if ruta.exists() and MARCA not in ruta.read_text(encoding="utf-8", errors="replace"):
            if not self.forzar:
                self.log(f"OMITIDO {ruta}: ya existe y no es de {NOMBRE} (usa --forzar)")
                return
            self.copia_seguridad(ruta)
        self.log(f"escribe {ruta}")
        if not self.simular:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(texto, encoding="utf-8")
        self.manifiesto["archivos"].append(str(ruta))

    def poner_json(self, ruta: Path, seccion: str, valor: dict) -> None:
        datos: dict = {}
        if ruta.exists():
            try:
                datos = json.loads(ruta.read_text(encoding="utf-8") or "{}")
            except json.JSONDecodeError:
                self.log(f"OMITIDO {ruta}: no es JSON válido (¿tiene comentarios?). Añade a mano "
                         f'"{seccion}": {{"{NOMBRE}": ...}}')
                return
            self.copia_seguridad(ruta)
        datos.setdefault(seccion, {})[NOMBRE] = valor
        self.log(f"registra {seccion}.{NOMBRE} en {ruta}")
        if not self.simular:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.manifiesto["json"].append({"ruta": str(ruta), "seccion": seccion})

    def poner_toml(self, ruta: Path, bloque: str) -> None:
        texto = ruta.read_text(encoding="utf-8") if ruta.exists() else ""
        texto = quitar_bloque_toml(texto)
        if f"[mcp_servers.{NOMBRE}]" in texto:
            self.log(f"OMITIDO {ruta}: ya tiene [mcp_servers.{NOMBRE}] fuera del bloque gestionado")
            return
        if ruta.exists():
            self.copia_seguridad(ruta)
        nuevo = texto.rstrip("\n") + ("\n\n" if texto.strip() else "") + bloque
        self.log(f"registra [mcp_servers.{NOMBRE}] en {ruta}")
        if not self.simular:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(nuevo, encoding="utf-8")
        self.manifiesto["toml"].append(str(ruta))


def quitar_bloque_toml(texto: str) -> str:
    if TOML_INI not in texto:
        return texto
    antes, resto = texto.split(TOML_INI, 1)
    despues = resto.split(TOML_FIN, 1)[1] if TOML_FIN in resto else ""
    partes = [t for t in (antes.strip("\n"), despues.strip("\n")) if t.strip()]
    return "\n\n".join(partes) + "\n" if partes else ""


def toml_cadena(s: str) -> str:
    return json.dumps(s)  # una cadena JSON es una cadena básica TOML válida


def carpeta_vscode(home: Path) -> Path:
    sistema = platform.system()
    if sistema == "Darwin":
        return home / "Library/Application Support/Code/User"
    if sistema == "Windows":
        return Path(os.environ.get("APPDATA", home / "AppData/Roaming")) / "Code/User"
    return home / ".config/Code/User"


# ---------- textos de los comandos ----------

COMANDOS = [
    # (comando, skill en minúsculas, instrucciones, descripción, pista de argumentos)
    (NOMBRE, SKILL, "instrucciones.md",
     "Crea webs PHP (LAMP) eligiendo estilo, gama y componentes, o a partir de un encargo (ENCARGO.md). "
     "Úsala cuando pidan /GeneradorWeb o una web PHP.", "<de qué va la web, o el ENCARGO.md rellenado>"),
    (f"{NOMBRE}Contenido", f"{SKILL}-contenido", "contenido.md",
     "Crea y da de alta artículos, noticias e imágenes de la galería en una web de GeneradorWeb y revisa su formato. "
     "Úsala cuando pidan /GeneradorWebContenido o añadir contenido.", "<artículo, noticia o imagen>"),
]


def instrucciones(archivo: str, argumentos: str) -> str:
    texto = (RAIZ_REPO / "instalador" / archivo).read_text(encoding="utf-8")
    return texto.replace("$ARGUMENTS", argumentos)


def texto_skill(cmd: tuple) -> str:
    nombre, skill, archivo, desc, _ = cmd
    return (f"---\nname: {skill}\ndescription: {desc}\n---\n{MARCA}\n\n"
            + instrucciones(archivo, f"lo que el usuario pidió junto a /{nombre} o en su mensaje."))


def texto_comando_claude(cmd: tuple) -> str:
    nombre, _, archivo, desc, pista = cmd
    return f"---\ndescription: {desc}\nargument-hint: {pista}\n---\n{MARCA}\n\n" + instrucciones(archivo, "$ARGUMENTS")


def texto_prompt_vscode(cmd: tuple) -> str:
    nombre, _, archivo, desc, pista = cmd
    return (f"---\nname: {nombre}\ndescription: {desc}\nargument-hint: {pista}\nagent: agent\n---\n"
            f"{MARCA}\n\n" + instrucciones(archivo, f"el texto escrito tras /{nombre}."))


def texto_prompt_codex(cmd: tuple) -> str:
    nombre, _, archivo, desc, pista = cmd
    return f"---\ndescription: {desc}\nargument-hint: {pista}\n---\n{MARCA}\n\n" + instrucciones(archivo, "$ARGUMENTS")


# ---------- instalación del código ----------

def instalar_codigo(ins: Instalador, sin_venv: bool) -> tuple[str, dict]:
    """Devuelve (python, env) con los que arrancar el servidor."""
    if sin_venv:
        destino = ins.base / "codigo"
        ins.log(f"copia generador_php a {destino}")
        if not ins.simular:
            if destino.exists():
                shutil.rmtree(destino)
            shutil.copytree(RAIZ_REPO / "generador_php", destino / "generador_php",
                            ignore=shutil.ignore_patterns("__pycache__"))
        try:
            import mcp.server.mcpserver  # noqa: F401  (solo existe en el SDK 2.x)
        except ImportError:
            ins.log("AVISO: este Python no tiene el paquete 'mcp' 2.x. Instálalo: pip install \"mcp>=2.3,<3\"")
        return sys.executable, {"PYTHONPATH": str(destino)}

    venv = ins.base / "venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if python.exists():
        ins.log(f"actualiza el paquete en el entorno {venv}")
    else:
        ins.log(f"crea el entorno {venv} e instala el paquete")
    if not ins.simular:
        try:
            if not python.exists():  # reutilizar el entorno: recrearlo falla si un cliente tiene el servidor abierto
                subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
            subprocess.run([str(python), "-m", "pip", "install", "--quiet", "--upgrade", str(RAIZ_REPO)], check=True)
        except (subprocess.CalledProcessError, OSError) as ex:
            raise SystemExit(
                f"\nNo se pudo preparar {venv} ({ex}).\n"
                "Seguramente el servidor de GeneradorWeb está abierto en Claude Code, VS Code, Copilot o Codex y "
                "Windows bloquea sus archivos. Cierra esos programas (o recarga la ventana de VS Code) y vuelve a "
                "lanzar el instalador. Tus claves de IA no se pierden.") from None
    return str(python), {}


# ---------- clientes ----------

VARIABLES_IA = ("OPENROUTER_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GENERADORWEB_IMAGENES",
                "GENERADORWEB_MODELO_IMAGEN", "GENERADORWEB_CLAVE_EN")
KEYRING = "_guardar_en_keyring"  # marca interna: (variable, clave) que hay que guardar en el gestor de claves


IA_OPCIONES = [
    # (proveedor, variable de la clave, cómo conseguirla, empieza por, modelos [(id, explicación)])
    ("openrouter", "OPENROUTER_API_KEY", "https://openrouter.ai/settings/keys", "sk-or-", [
        ("openai/gpt-image-2", "recomendado: el mejor valorado y de los más baratos (unos 0,006 $ por imagen)"),
        ("sourceful/riverflow-v2.5-pro", "aún mejor en imágenes difíciles, unas 10 veces más caro (0,064 $)"),
        ("google/gemini-3.1-flash-image", "bueno retocando fotos (0,067 $)"),
        ("black-forest-labs/flux.2-pro", "fotos realistas a buen precio (0,03 $)")]),
    ("openai", "OPENAI_API_KEY", "https://platform.openai.com/api-keys", "sk-", [
        ("gpt-image-2.6-flare", "recomendado")]),
    ("gemini", "GEMINI_API_KEY", "https://aistudio.google.com/apikey", "", [
        ("gemini-3.1-flash-image", "recomendado")]),
]


def _cargar_ia():
    spec = importlib.util.spec_from_file_location("generadorweb_ia", RAIZ_REPO / "generador_php/ia.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def env_ia_anterior(ins: Instalador) -> dict:
    """Las variables de IA que ya tenía GeneradorWeb registradas, para no perderlas al reinstalar."""
    for ruta, seccion in ((ins.home / ".claude.json", "mcpServers"), (ins.home / ".copilot/mcp-config.json", "mcpServers"),
                          (carpeta_vscode(ins.home) / "mcp.json", "servers")):
        try:
            env = json.loads(ruta.read_text(encoding="utf-8"))[seccion][NOMBRE].get("env") or {}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
        ia = {k: v for k, v in env.items() if k in VARIABLES_IA}
        if ia:
            return ia
    return {}


def asistente_ia(ins: Instalador, preguntar=input, secreto=getpass.getpass) -> dict | None:
    """Pregunta paso a paso proveedor, clave (sin mostrarla) y modelo, y permite probarla con una imagen.
    Devuelve las variables para el entorno del servidor MCP, {} para no usar IA o None para dejarlo como estaba."""
    def elegir(texto: str, opciones: list[str], defecto: int = 1) -> int:
        for i, o in enumerate(opciones, 1):
            print(f"   {i}. {o}")
        while True:
            r = preguntar(f"{texto} [{defecto}]: ").strip() or str(defecto)
            if r.isdigit() and 1 <= int(r) <= len(opciones):
                return int(r)
            print(f"   Escribe un número del 1 al {len(opciones)}.")

    print("\n=== Imágenes con IA (paso 1 de 4) ===")
    print("GeneradorWeb puede crear el banner, las fotos de noticias, galería y artículos, y retocar tus fotos.")
    print("Cada imagen cuesta dinero en tu cuenta del proveedor; el asistente siempre te dirá cuántas son antes.")
    anterior = env_ia_anterior(ins)
    opciones = ["Sí, configurarla ahora", "No, usar imágenes de ejemplo"]
    if anterior:
        donde = ("en el gestor de claves del sistema" if anterior.get("GENERADORWEB_CLAVE_EN") == "keyring"
                 else ", ".join(k for k in anterior if k.endswith("_KEY")))
        opciones.append(f"Dejar la que ya tengo ({donde})")
    r = elegir("¿Quieres crear imágenes con IA?", opciones, 3 if anterior else 1)
    if r == 2:
        return {}
    if r == 3:
        return None

    print("\n=== Paso 2 de 4: proveedor ===")
    n = elegir("¿Con qué cuenta?", ["OpenRouter (recomendado: muchos modelos con una sola clave)", "OpenAI", "Google Gemini"])
    nombre, var, web, prefijo, modelos = IA_OPCIONES[n - 1]

    print(f"\n=== Paso 3 de 4: clave de {nombre} ===")
    print(f"Si no la tienes, créala en {web} (y añade saldo a la cuenta).")
    print("Pégala aquí; no se verá en pantalla ni se guarda en ningún proyecto.")
    while True:
        clave = secreto(f"{var}: ").strip()
        if not clave:
            print("   No has escrito nada. Pégala otra vez (o pulsa Ctrl+C para salir).")
            continue
        if prefijo and not clave.startswith(prefijo):
            if elegir(f"   Las claves de {nombre} suelen empezar por {prefijo}. ¿Usarla igualmente?", ["No, la pego otra vez", "Sí"]) == 1:
                continue
        break

    print("\n=== Paso 4 de 4: modelo ===")
    m = elegir("¿Qué modelo?", [f"{mid}: {txt}" for mid, txt in modelos] + ["Otro (lo escribo yo)"])
    modelo = modelos[m - 1][0] if m <= len(modelos) else (preguntar("Identificador del modelo: ").strip() or modelos[0][0])
    env = {var: clave, "GENERADORWEB_IMAGENES": nombre, "GENERADORWEB_MODELO_IMAGEN": modelo}

    print("\n=== ¿Dónde guardo la clave? ===")
    donde = elegir("Elige", [
        "En la configuración de Claude Code, Copilot y Codex (lo más sencillo; queda en un archivo de tu carpeta personal)",
        "En el gestor de claves del sistema (Administrador de credenciales en Windows, Llavero en Mac): más seguro "
        "si compartes el ordenador. Instala el paquete keyring"])

    if not ins.simular and elegir("\n¿Probarla ahora creando una imagen pequeña? (cuesta lo que una imagen)", ["Sí", "No"], 2) == 1:
        ia = _cargar_ia()
        destino = ins.base / "prueba-ia" / "prueba"
        viejo = {k: os.environ.get(k) for k in VARIABLES_IA}
        try:
            for k in VARIABLES_IA:
                os.environ.pop(k, None)
            os.environ.update(env)
            f = ia.crear_imagen("Una barra de pan recién hecha sobre una mesa de madera, luz de mañana", destino, "cuadrada")
            print(f"   Funciona. Imagen de prueba en {f}")
        except ia.ErrorIA as err:
            print(f"   No ha funcionado: {err}")
            if elegir("   ¿Guardarla igualmente?", ["No, salir sin cambiar nada", "Sí"]) == 1:
                return None
        finally:
            for k, v in viejo.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    if donde == 2:  # la clave no va a la configuración MCP: se guarda en el gestor al instalar (main)
        env = {k: v for k, v in env.items() if k != var}
        env["GENERADORWEB_CLAVE_EN"] = "keyring"
        env[KEYRING] = (var, clave)
    return env


def guardar_en_keyring(ins: Instalador, python: str, var: str, clave: str) -> bool:
    """Instala keyring en el entorno de GeneradorWeb y guarda la clave (pasada por la entrada estándar, nunca en la
    línea de órdenes). Devuelve False si no se pudo."""
    ins.log(f"guarda {var} en el gestor de claves del sistema (servicio generadorweb)")
    if ins.simular:
        return True
    try:
        subprocess.run([python, "-m", "pip", "install", "--quiet", "keyring"], check=True)
        subprocess.run([python, "-c", "import sys, keyring; keyring.set_password('generadorweb', sys.argv[1], "
                        "sys.stdin.read().strip())", var], input=clave, text=True, check=True)
        return True
    except (subprocess.CalledProcessError, OSError) as ex:
        print(f"   No se pudo guardar en el gestor de claves ({ex}).")
        return False


# Skills de diseño de terceros que /GeneradorWeb aprovecha si están instaladas (se instalan con npx, a nivel de usuario).
AGENTES_SKILLS = {"claude": "claude-code", "copilot": "github-copilot", "vscode": "github-copilot", "codex": "codex"}
COMPLEMENTOS = [
    ("frontend-design", "de Anthropic: criterios para diseños con personalidad (tipografía, color, composición)",
     lambda agentes: ["npx", "--yes", "skills", "add", "anthropics/claude-plugins-official", "--skill", "frontend-design",
                      "--global", "--yes", "--agent", ",".join(agentes)]),
    ("impeccable", "de Paul Bakaus (Apache 2.0): critique, audit, polish... y el detector que usa revisar_diseno",
     lambda agentes: ["npx", "--yes", "impeccable", "install", "--global", "--yes"]),
]


def asistente_complementos(ins: Instalador, clientes: list[str], preguntar=input, ejecutar=subprocess.run) -> list[str]:
    """Ofrece instalar las skills de diseño, una a una. Devuelve las que se instalaron."""
    print("\n=== Complementos de diseño ===")
    print("GeneradorWeb funciona sin ellos. Con ellos, el asistente puede criticar y pulir el diseño de tus webs.")
    if not shutil.which("npx"):
        print("Hace falta Node.js 18 o superior (https://nodejs.org). Instálalo y ejecuta: "
              "python3 instalar_global.py --complementos")
        return []
    agentes = sorted({AGENTES_SKILLS[c] for c in clientes if c in AGENTES_SKILLS})
    hechos = []
    for nombre, que, comando in COMPLEMENTOS:
        r = (preguntar(f"¿Instalar {nombre} ({que})? [S/n]: ").strip().lower() or "s")
        if not r.startswith("s"):
            continue
        cmd = comando(agentes)
        ins.log("ejecuta " + " ".join(cmd))
        if ins.simular:
            continue
        try:
            fin = ejecutar(cmd, env={**os.environ, "HOME": str(ins.home)} if ins.home != Path.home() else None)
        except OSError as err:
            print(f"   No se pudo ejecutar: {err}")
            continue
        if getattr(fin, "returncode", 1) == 0:
            hechos.append(nombre)
        else:
            print(f"   {nombre} no se instaló (mira el mensaje de arriba). Puedes repetirlo con --complementos.")
    return hechos


def claves_ia(ins: Instalador) -> dict:
    """Las variables de IA que haya en el entorno de quien instala. Nunca se muestran ni se guardan en un proyecto."""
    env = {k: os.environ[k] for k in VARIABLES_IA if os.environ.get(k)}
    if env:
        ins.log("añade a la configuración MCP: " + ", ".join(env))
    else:
        ins.log("AVISO: --claves-ia sin ninguna variable en el entorno (p. ej. export OPENROUTER_API_KEY=...)")
    return env


def instalar_clientes(ins: Instalador, clientes: list[str], python: str, env: dict) -> None:
    h = ins.home
    args = ["-m", "generador_php"]

    if "claude" in clientes:
        ins.poner_json(h / ".claude.json", "mcpServers",
                       {"type": "stdio", "command": python, "args": args, "env": env})
        for cmd in COMANDOS:
            ins.escribir_archivo(h / f".claude/skills/{cmd[1]}/SKILL.md", texto_skill(cmd))
            ins.escribir_archivo(h / f".claude/commands/{cmd[0]}.md", texto_comando_claude(cmd))

    if "copilot" in clientes:
        ins.poner_json(h / ".copilot/mcp-config.json", "mcpServers",
                       {"type": "local", "command": python, "args": args, "env": env, "tools": ["*"]})
        for cmd in COMANDOS:
            ins.escribir_archivo(h / f".copilot/skills/{cmd[1]}/SKILL.md", texto_skill(cmd))

    if "vscode" in clientes:
        usuario = carpeta_vscode(h)
        if usuario.exists() or ins.forzar:
            ins.poner_json(usuario / "mcp.json", "servers",
                           {"type": "stdio", "command": python, "args": args, "env": env})
            for cmd in COMANDOS:
                ins.escribir_archivo(usuario / f"prompts/{cmd[0]}.prompt.md", texto_prompt_vscode(cmd))
        else:
            ins.log(f"OMITIDO VS Code: no existe {usuario}")

    if "codex" in clientes:
        lineas = [TOML_INI, f"[mcp_servers.{NOMBRE}]", f"command = {toml_cadena(python)}",
                  "args = [" + ", ".join(toml_cadena(a) for a in args) + "]"]
        if env:
            lineas.append(f"[mcp_servers.{NOMBRE}.env]")
            lineas += [f"{k} = {toml_cadena(v)}" for k, v in env.items()]
        lineas.append(TOML_FIN)
        ins.poner_toml(h / ".codex/config.toml", "\n".join(lineas) + "\n")
        for cmd in COMANDOS:
            ins.escribir_archivo(h / f".agents/skills/{cmd[1]}/SKILL.md", texto_skill(cmd))
            ins.escribir_archivo(h / f".codex/prompts/{cmd[0]}.md", texto_prompt_codex(cmd))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Instala GeneradorWeb para el usuario en Claude Code, Copilot y Codex.")
    p.add_argument("--home", type=Path, default=Path.home(), help="carpeta personal (para pruebas)")
    p.add_argument("--clientes", default=",".join(CLIENTES), help="lista separada por comas: " + ",".join(CLIENTES))
    p.add_argument("--simular", action="store_true", help="no escribe nada, solo informa")
    p.add_argument("--forzar", action="store_true", help="sobrescribe comandos ajenos (con copia de seguridad)")
    p.add_argument("--sin-venv", action="store_true", help="usa este Python en vez de crear un entorno")
    p.add_argument("--configurar-ia", action="store_true",
                   help="asistente paso a paso para las imágenes con IA (también se ofrece al instalar)")
    p.add_argument("--complementos", action="store_true",
                   help="ofrece instalar las skills de diseño frontend-design e Impeccable (necesita Node.js)")
    p.add_argument("--sin-preguntas", action="store_true", help="no pregunta nada (instalaciones automáticas)")
    p.add_argument("--claves-ia", action="store_true",
                   help="copia las claves de IA de imágenes de tu entorno a la configuración MCP de los clientes")
    a = p.parse_args(argv)

    clientes = [c.strip() for c in a.clientes.split(",") if c.strip()]
    malos = [c for c in clientes if c not in CLIENTES]
    if malos:
        p.error("clientes desconocidos: " + ", ".join(malos))

    ins = Instalador(a.home.expanduser().resolve(), a.simular, a.forzar)
    ia_env = env_ia_anterior(ins)
    if a.claves_ia:
        ia_env = {**ia_env, **claves_ia(ins)}
    elif a.configurar_ia or (not a.sin_preguntas and not a.simular and sys.stdin.isatty()):
        try:
            nuevo = asistente_ia(ins)
        except (KeyboardInterrupt, EOFError):
            print("\nCancelado: las imágenes con IA se quedan como estaban.")
            nuevo = None
        if nuevo is not None:
            ia_env = nuevo
    python, env = instalar_codigo(ins, a.sin_venv)
    pendiente = ia_env.pop(KEYRING, None)
    if pendiente and not guardar_en_keyring(ins, python, *pendiente):
        print("   La guardo en la configuración de tus programas, como antes.")
        ia_env.pop("GENERADORWEB_CLAVE_EN", None)
        ia_env[pendiente[0]] = pendiente[1]
    env = {**env, **ia_env}
    instalar_clientes(ins, clientes, python, env)
    if a.complementos or (not a.sin_preguntas and not a.simular and not a.configurar_ia and sys.stdin.isatty()):
        try:
            hechos = asistente_complementos(ins, clientes)
            if hechos:
                print("Complementos instalados: " + ", ".join(hechos))
        except (KeyboardInterrupt, EOFError):
            print("\nComplementos: cancelado.")

    if not ins.simular:
        ins.base.mkdir(parents=True, exist_ok=True)
        (ins.base / "manifiesto.json").write_text(json.dumps(ins.manifiesto, ensure_ascii=False, indent=2),
                                                 encoding="utf-8")
    if ia_env:
        print(f"Imágenes con IA: {ia_env.get('GENERADORWEB_IMAGENES') or 'según la clave'}"
              f"{' · ' + ia_env['GENERADORWEB_MODELO_IMAGEN'] if ia_env.get('GENERADORWEB_MODELO_IMAGEN') else ''}. "
              "Para cambiarlo: python3 instalar_global.py --configurar-ia")
    else:
        print("Imágenes con IA: sin configurar (se usan imágenes de ejemplo). Para activarlas: "
              "python3 instalar_global.py --configurar-ia")
    print(f"\n{NOMBRE} instalado. Reinicia el cliente y escribe /{NOMBRE} <de qué va la página>.")
    print("  Claude Code: /GeneradorWeb   ·   Copilot (VS Code): /GeneradorWeb   ·   "
          "Copilot CLI: /generadorweb   ·   Codex: $generadorweb o /prompts:GeneradorWeb")
    print(f"Para artículos, noticias y galería: /{NOMBRE}Contenido (Copilot CLI /generadorweb-contenido, "
          "Codex $generadorweb-contenido).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
