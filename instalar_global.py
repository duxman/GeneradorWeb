#!/usr/bin/env python3
"""Instalador global de GeneradorWeb para Claude Code, GitHub Copilot y OpenAI Codex.

Instala el servidor MCP en ~/.generadorweb y lo registra para el usuario (no por proyecto),
junto con el comando /GeneradorWeb en cada cliente.

Uso:
  python3 instalar_global.py                 instala en todos los clientes
  python3 instalar_global.py --simular       muestra lo que haría sin tocar nada
  python3 instalar_global.py --clientes claude,codex
  python3 instalar_global.py --sin-venv      usa este Python (necesita `pip install mcp`)
  python3 instalar_global.py --forzar        sobrescribe comandos que no son de GeneradorWeb
  python3 instalar_global.py --claves-ia     copia OPENROUTER_API_KEY, OPENAI_API_KEY o GEMINI_API_KEY de tu entorno
                                             a la configuración MCP de cada cliente (para crear imágenes con IA)

Para quitarlo: python3 desinstalar_global.py
"""

from __future__ import annotations

import argparse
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
            import mcp  # noqa: F401
        except ImportError:
            ins.log("AVISO: este Python no tiene el paquete 'mcp'. Instálalo: pip install mcp")
        return sys.executable, {"PYTHONPATH": str(destino)}

    venv = ins.base / "venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    ins.log(f"crea el entorno {venv} e instala el paquete")
    if not ins.simular:
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        subprocess.run([str(python), "-m", "pip", "install", "--quiet", "--upgrade", str(RAIZ_REPO)], check=True)
    return str(python), {}


# ---------- clientes ----------

VARIABLES_IA = ("OPENROUTER_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GENERADORWEB_IMAGENES",
                "GENERADORWEB_MODELO_IMAGEN")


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
    p.add_argument("--claves-ia", action="store_true",
                   help="copia las claves de IA de imágenes de tu entorno a la configuración MCP de los clientes")
    a = p.parse_args(argv)

    clientes = [c.strip() for c in a.clientes.split(",") if c.strip()]
    malos = [c for c in clientes if c not in CLIENTES]
    if malos:
        p.error("clientes desconocidos: " + ", ".join(malos))

    ins = Instalador(a.home.expanduser().resolve(), a.simular, a.forzar)
    python, env = instalar_codigo(ins, a.sin_venv)
    if a.claves_ia:
        env = {**env, **claves_ia(ins)}
    instalar_clientes(ins, clientes, python, env)

    if not ins.simular:
        ins.base.mkdir(parents=True, exist_ok=True)
        (ins.base / "manifiesto.json").write_text(json.dumps(ins.manifiesto, ensure_ascii=False, indent=2),
                                                 encoding="utf-8")
    print(f"\n{NOMBRE} instalado. Reinicia el cliente y escribe /{NOMBRE} <de qué va la página>.")
    print("  Claude Code: /GeneradorWeb   ·   Copilot (VS Code): /GeneradorWeb   ·   "
          "Copilot CLI: /generadorweb   ·   Codex: $generadorweb o /prompts:GeneradorWeb")
    print(f"Para artículos, noticias y galería: /{NOMBRE}Contenido (Copilot CLI /generadorweb-contenido, "
          "Codex $generadorweb-contenido).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
