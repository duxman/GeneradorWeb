#!/usr/bin/env python3
"""Sube la web al hosting. Generado por GeneradorWeb.

Uso:
  desplegar.cmd  (Windows)   o   ./desplegar.sh  (Linux, macOS)
  python desplegar.py --simular     muestra qué subiría y adónde, sin conectar
  python desplegar.py --todo        sube todo otra vez, aunque no haya cambiado

Los datos del hosting están en despliegue.ini. La contraseña no se guarda: se pide al desplegar
(o se toma de la variable GENERADORWEB_CLAVE). Con sftp se usa el ssh del sistema (clave o contraseña).

Qué hace:
  1. Comprueba config/sitio.json (que sea JSON, que tenga sitio.nombre y que cada página tenga su .php).
  2. Sube public/ a la carpeta pública del hosting (public_html) y config/, src/ y datos/ fuera de ella
     (modo "fuera") o a public_html/_privado protegida con .htaccess (modo "dentro").
  3. Solo sube lo nuevo o lo que ha cambiado desde la última subida a ese hosting: recuerda una huella
     (sha256) de cada archivo subido en .despliegue/estado.json. Así un componente, una página, una imagen
     o el JSON que hayas modificado se actualiza, y lo demás no se vuelve a subir.
  4. Nunca borra nada en el hosting ni sube los envíos de formularios (datos/*.jsonl). Si borraste algo
     en local que ya estaba subido, lo avisa para que lo quites a mano si quieres.
Solo usa la biblioteca estándar de Python 3.10+.
"""

from __future__ import annotations

import argparse
import configparser
import ftplib
import getpass
import hashlib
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
ESTADO = RAIZ / ".despliegue" / "estado.json"


# ---------------------------------------------------------------- qué ha cambiado

def destino_id(h: configparser.SectionProxy) -> str:
    """Un hosting = protocolo, usuario, servidor, carpetas y modo: si cambia algo, se considera otro destino."""
    return "{}://{}@{}:{}/{}|{}|{}".format(h.get("protocolo", "sftp"), h.get("usuario", ""), h.get("servidor", ""),
                                         h.get("puerto", ""), h.get("carpeta_publica", "public_html"),
                                         h.get("carpeta_privada", ""), h.get("modo", "fuera"))


def huella(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()


def leer_estado(destino: str) -> dict[str, str]:
    try:
        return json.loads(ESTADO.read_text(encoding="utf-8")).get(destino, {})
    except (OSError, json.JSONDecodeError):
        return {}


def guardar_estado(destino: str, subidos: dict[str, str]) -> None:
    try:
        todo = json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        todo = {}
    todo.setdefault(destino, {}).update(subidos)
    ESTADO.parent.mkdir(exist_ok=True)
    tmp = ESTADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(todo, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    tmp.replace(ESTADO)


def cambios(archivos, estado: dict[str, str], todo: bool):
    """Separa los archivos en nuevos, modificados y sin cambios; y los que ya no existen en local."""
    nuevos, modificados, iguales = [], [], []
    for local, remoto in archivos:
        h = huella(local)
        if remoto not in estado:
            nuevos.append((local, remoto, h))
        elif estado[remoto] != h or todo:
            modificados.append((local, remoto, h))
        else:
            iguales.append((local, remoto, h))
    quitados = sorted(set(estado) - {r for _, r in archivos})
    return nuevos, modificados, iguales, quitados


def leer_ini() -> configparser.SectionProxy:
    ini = configparser.ConfigParser(inline_comment_prefixes=(";", "#"))
    if not ini.read(RAIZ / "despliegue.ini", encoding="utf-8") or "hosting" not in ini:
        sys.exit("Falta despliegue.ini con la sección [hosting].")
    h = ini["hosting"]
    if h.get("protocolo", "sftp") not in ("sftp", "ftps", "ftp", "carpeta"):
        sys.exit("protocolo tiene que ser sftp, ftps, ftp o carpeta.")
    if h.get("protocolo") == "ftp":
        if h.get("permitir_ftp_inseguro", "no").strip().lower() not in ("si", "sí") and "--permitir-ftp-inseguro" not in sys.argv:
            sys.exit("FTP sin cifrar está desactivado: la contraseña y los archivos viajarían en claro. "
                     "Usa sftp o ftps en despliegue.ini. Si tu hosting no admite ninguno, pon permitir_ftp_inseguro = si "
                     "en despliegue.ini o lanza con --permitir-ftp-inseguro.")
        print("\033[31mATENCIÓN: FTP sin cifrar. La contraseña y los archivos viajan en claro.\033[0m")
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
    return archivos, carpetas_de(archivos)


def carpetas_de(archivos) -> list[str]:
    todas: set[str] = set()
    for c in {posixpath.dirname(a[1]) for a in archivos} - {""}:
        partes = c.split("/")
        todas.update("/".join(partes[: i + 1]) for i in range(len(partes)))
    return sorted(todas, key=lambda c: (c.count("/"), c))


def clave(h: configparser.SectionProxy) -> str:
    return os.environ.get("GENERADORWEB_CLAVE") or getpass.getpass(f"Contraseña de {h.get('usuario')}@{h.get('servidor')}: ")


def por_ftp(h, archivos, carpetas, hecho) -> None:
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
    for i, (local, remoto, firma) in enumerate(archivos, 1):
        with local.open("rb") as f:
            ftp.storbinary(f"STOR {posixpath.join(inicio, remoto)}", f)
        hecho(remoto, firma)
        print(f"[{i}/{len(archivos)}] {remoto}")
    ftp.quit()


def por_sftp(h, archivos, carpetas, hecho) -> None:
    if not shutil.which("sftp"):
        sys.exit("No se encuentra el programa sftp (OpenSSH). En Windows 10/11 viene instalado; si no, usa ftps.")
    lote = ["-mkdir " + json.dumps(c, ensure_ascii=False) for c in carpetas]
    lote += [f"put {json.dumps(str(local), ensure_ascii=False)} {json.dumps(remoto, ensure_ascii=False)}" for local, remoto, _ in archivos]
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("\n".join(lote) + "\n")
    destino = f"{h.get('usuario')}@{h.get('servidor')}"
    print(f"Subiendo {len(archivos)} archivos a {destino} por sftp...")
    r = subprocess.run(["sftp", "-P", h.get("puerto", "22"), "-b", f.name, destino])
    os.unlink(f.name)
    if r.returncode:
        sys.exit("sftp terminó con error. No se anota nada como subido: la próxima vez se reintenta todo lo pendiente.")
    for _, remoto, firma in archivos:
        hecho(remoto, firma)


def por_carpeta(h, archivos, carpetas, hecho) -> None:
    base = Path(h.get("servidor")).expanduser()
    for local, remoto, firma in archivos:
        d = base / remoto
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local, d)
        hecho(remoto, firma)
    print(f"Copiados {len(archivos)} archivos a {base}")


def main() -> int:
    p = argparse.ArgumentParser(description="Sube la web al hosting (solo lo nuevo o modificado).")
    p.add_argument("--simular", action="store_true", help="solo muestra qué se subiría")
    p.add_argument("--todo", action="store_true", help="sube todos los archivos aunque no hayan cambiado")
    p.add_argument("-s", "--si", action="store_true", help="no pide confirmación")
    p.add_argument("--permitir-ftp-inseguro", action="store_true", help="permite ftp sin cifrar (no recomendado)")
    a = p.parse_args()
    h = leer_ini()
    comprobar_web()
    archivos, _ = plan(h)
    destino = destino_id(h)
    estado = leer_estado(destino)
    nuevos, modificados, iguales, quitados = cambios(archivos, estado, a.todo)
    subir = nuevos + modificados
    print(f"{h.get('protocolo')}://{h.get('usuario', '')}@{h.get('servidor')} "
          f"(modo {h.get('modo', 'fuera')}, pública: {h.get('carpeta_publica', 'public_html')})")
    if not estado:
        print("Primera subida a este hosting: se sube todo.")
    nombre = lambda f: f.relative_to(RAIZ).as_posix() if f.is_relative_to(RAIZ) else "(.htaccess de protección)"  # noqa: E731
    for titulo, lista in (("Nuevos", nuevos), ("Modificados" if not a.todo else "A subir otra vez", modificados)):
        if lista and estado:
            print(f"{titulo} ({len(lista)}):")
            for local, remoto, _ in lista:
                print(f"  {nombre(local)} -> {remoto}")
    print(f"Sin cambios desde la última subida: {len(iguales)}. A subir: {len(subir)}.")
    if quitados:
        print(f"Aviso: {len(quitados)} archivos ya subidos no existen en local (no se borran en el hosting):")
        for r in quitados:
            print(f"  {r}")
    if not subir:
        print("No hay nada que subir: el hosting ya tiene la última versión.")
        return 0
    if a.simular:
        if not estado:
            for local, remoto, _ in subir:
                print(f"  {nombre(local)} -> {remoto}")
        return 0
    if not a.si and input("¿Subir ahora? Se reemplazan esos archivos en el hosting. [s/N] ").strip().lower() not in ("s", "si", "sí"):
        print("Cancelado.")
        return 1
    hechos: dict[str, str] = {}

    def hecho(remoto: str, firma: str) -> None:
        hechos[remoto] = firma
        if len(hechos) % 20 == 0:
            guardar_estado(destino, hechos)  # si se corta, lo ya subido no se repite

    try:
        {"ftp": por_ftp, "ftps": por_ftp, "sftp": por_sftp, "carpeta": por_carpeta}[h.get("protocolo")](
            h, subir, carpetas_de(subir), hecho)
    finally:
        if hechos:
            guardar_estado(destino, hechos)
    print(f"Hecho: {len(hechos)} archivos subidos. Abre la web y comprueba que se ve bien.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
