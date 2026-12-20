#!/usr/bin/env python3
"""Sube la web al hosting. Generado por GeneradorWeb.

Uso:
  desplegar.cmd  (Windows)   o   ./desplegar.sh  (Linux, macOS)
  python desplegar.py --simular     muestra qué subiría y adónde, sin conectar

Los datos del hosting están en despliegue.ini. La contraseña no se guarda: se pide al desplegar
(o se toma de la variable GENERADORWEB_CLAVE). Con sftp se usa el ssh del sistema (clave o contraseña).

Qué hace:
  1. Comprueba config/sitio.json (que sea JSON, que tenga sitio.nombre y que cada página tenga su .php).
  2. Sube public/ a la carpeta pública del hosting (public_html) y config/, src/ y datos/ fuera de ella
     (modo "fuera") o a public_html/_privado protegida con .htaccess (modo "dentro").
  3. Nunca borra nada en el hosting ni sube los envíos de formularios (datos/*.jsonl).
Solo usa la biblioteca estándar de Python 3.10+.
"""

from __future__ import annotations

import argparse
import configparser
import ftplib
import getpass
import json
import os
import posixpath
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PRIVADAS = ("config", "src", "datos", "contenido")
DENEGAR = "# Carpeta privada: Apache no debe servirla nunca.\nRequire all denied\n"


def leer_ini() -> configparser.SectionProxy:
    ini = configparser.ConfigParser(inline_comment_prefixes=(";", "#"))
    if not ini.read(RAIZ / "despliegue.ini", encoding="utf-8") or "hosting" not in ini:
        sys.exit("Falta despliegue.ini con la sección [hosting].")
    h = ini["hosting"]
    if h.get("protocolo", "sftp") not in ("sftp", "ftps", "ftp", "carpeta"):
        sys.exit("protocolo tiene que ser sftp, ftps, ftp o carpeta.")
    if h.get("modo", "fuera") not in ("fuera", "dentro"):
        sys.exit("modo tiene que ser fuera o dentro.")
    return h


def comprobar_web() -> None:
    ruta = RAIZ / "config/sitio.json"
    try:
        cfg = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        sys.exit(f"config/sitio.json no se puede leer o no es JSON válido: {err}")
    if not isinstance(cfg.get("sitio"), dict) or not cfg["sitio"].get("nombre") or not cfg.get("paginas"):
        sys.exit("config/sitio.json necesita sitio.nombre y al menos una página.")
    faltan = [p for p in cfg["paginas"] if not (RAIZ / "public" / f"{p}.php").exists()]
    if faltan:
        sys.exit("Faltan las páginas " + ", ".join(f"public/{p}.php" for p in faltan) + " (copia public/index.php).")
    ejemplos = sorted({f.name for f in (RAIZ / "public/assets/img").glob("ejemplo-*.svg")}
                      if (RAIZ / "public/assets/img").exists() else set())
    texto = ruta.read_text(encoding="utf-8")
    if any(n in texto for n in ejemplos):
        print("Aviso: el JSON aún usa imágenes de ejemplo (assets/img/ejemplo-*.svg).")


def subir_este(rel: Path) -> bool:
    partes = rel.parts
    if any(p.startswith(".") and p != ".htaccess" for p in partes):
        return False
    if partes[0] == "datos" and rel.name != ".htaccess":
        return False  # los envíos de formularios viven en el hosting: no se pisan
    return not rel.name.endswith((".antes-generadorweb", ".pyc"))


def plan(h: configparser.SectionProxy) -> tuple[list[tuple[Path, str]], list[str]]:
    """Lista (archivo local, ruta remota) y carpetas remotas a crear."""
    publica = h.get("carpeta_publica", "public_html").strip().strip("/") or "public_html"
    if h.get("modo", "fuera") == "dentro":
        privada = posixpath.join(publica, "_privado")
    else:
        privada = h.get("carpeta_privada", "").strip().rstrip("/")
    archivos: list[tuple[Path, str]] = []
    for origen, destino in [("public", publica)] + [(p, posixpath.join(privada, p) if privada else p) for p in PRIVADAS]:
        base = RAIZ / origen
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            rel = f.relative_to(RAIZ)
            if f.is_file() and subir_este(rel):
                archivos.append((f, posixpath.join(destino, f.relative_to(base).as_posix())))
    if h.get("modo", "fuera") == "dentro":
        protector = Path(tempfile.mkdtemp()) / ".htaccess"
        protector.write_text(DENEGAR, encoding="utf-8")
        archivos.append((protector, posixpath.join(privada, ".htaccess")))
    carpetas = sorted({posixpath.dirname(r) for _, r in archivos} - {""})
    todas: set[str] = set()
    for c in carpetas:
        partes = c.split("/")
        todas.update("/".join(partes[: i + 1]) for i in range(len(partes)))
    return archivos, sorted(todas, key=lambda c: (c.count("/"), c))


def clave(h: configparser.SectionProxy) -> str:
    return os.environ.get("GENERADORWEB_CLAVE") or getpass.getpass(f"Contraseña de {h.get('usuario')}@{h.get('servidor')}: ")


def por_ftp(h, archivos, carpetas) -> None:
    seguro = h.get("protocolo") == "ftps"
    ftp = ftplib.FTP_TLS() if seguro else ftplib.FTP()
    ftp.connect(h.get("servidor"), h.getint("puerto", 21), timeout=60)
    ftp.login(h.get("usuario"), clave(h))
    if seguro:
        ftp.prot_p()
    inicio = ftp.pwd()
    for c in carpetas:
        try:
            ftp.mkd(posixpath.join(inicio, c))
        except ftplib.error_perm:
            pass  # ya existe
    for i, (local, remoto) in enumerate(archivos, 1):
        with local.open("rb") as f:
            ftp.storbinary(f"STOR {posixpath.join(inicio, remoto)}", f)
        print(f"[{i}/{len(archivos)}] {remoto}")
    ftp.quit()


def por_sftp(h, archivos, carpetas) -> None:
    if not shutil.which("sftp"):
        sys.exit("No se encuentra el programa sftp (OpenSSH). En Windows 10/11 viene instalado; si no, usa ftps.")
    lote = ["-mkdir " + json.dumps(c, ensure_ascii=False) for c in carpetas]
    lote += [f"put {json.dumps(str(local), ensure_ascii=False)} {json.dumps(remoto, ensure_ascii=False)}" for local, remoto in archivos]
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("\n".join(lote) + "\n")
    destino = f"{h.get('usuario')}@{h.get('servidor')}"
    print(f"Subiendo {len(archivos)} archivos a {destino} por sftp...")
    r = subprocess.run(["sftp", "-P", h.get("puerto", "22"), "-b", f.name, destino])
    os.unlink(f.name)
    if r.returncode:
        sys.exit("sftp terminó con error.")


def por_carpeta(h, archivos, carpetas) -> None:
    base = Path(h.get("servidor")).expanduser()
    for local, remoto in archivos:
        d = base / remoto
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local, d)
    print(f"Copiados {len(archivos)} archivos a {base}")


def main() -> int:
    p = argparse.ArgumentParser(description="Sube la web al hosting.")
    p.add_argument("--simular", action="store_true", help="solo muestra qué se subiría")
    p.add_argument("-s", "--si", action="store_true", help="no pide confirmación")
    a = p.parse_args()
    h = leer_ini()
    comprobar_web()
    archivos, carpetas = plan(h)
    print(f"{len(archivos)} archivos → {h.get('protocolo')}://{h.get('usuario', '')}@{h.get('servidor')} "
          f"(modo {h.get('modo', 'fuera')}, pública: {h.get('carpeta_publica', 'public_html')})")
    if a.simular:
        for local, remoto in archivos:
            print(f"  {local.relative_to(RAIZ).as_posix() if local.is_relative_to(RAIZ) else '(.htaccess)'} -> {remoto}")
        return 0
    if not a.si and input("¿Subir ahora? Se reemplazan los archivos que ya estén. [s/N] ").strip().lower() not in ("s", "si", "sí"):
        print("Cancelado.")
        return 1
    {"ftp": por_ftp, "ftps": por_ftp, "sftp": por_sftp, "carpeta": por_carpeta}[h.get("protocolo")](h, archivos, carpetas)
    print("Hecho. Abre la web y comprueba que se ve bien.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
