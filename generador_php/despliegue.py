"""Prepara el despliegue al hosting: desplegar.py, desplegar.cmd, desplegar.sh y despliegue.ini.

No sube nada: subir la web a producción lo decide y lo lanza la persona (desplegar.cmd o ./desplegar.sh).
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

from .config import ErrorConfig, validar_config
from .propios import cargar_propios

PLANTILLA = Path(__file__).parent / "plantillas" / "despliegue"
PROTOCOLOS = {"sftp": 22, "ftps": 21, "ftp": 21, "carpeta": 0}
_SEGURO = re.compile(r"^[A-Za-z0-9._@:/~ -]*$")


class ErrorDespliegue(ValueError):
    """Datos de despliegue no válidos o web sin terminar."""


def _limpio(nombre: str, valor: str) -> str:
    if not _SEGURO.match(valor) or "\n" in valor:
        raise ErrorDespliegue(f"{nombre}: caracteres no permitidos")
    return valor.strip()


def texto_ini(servidor: str, usuario: str, protocolo: str, puerto: int | None, carpeta_publica: str,
              carpeta_privada: str, modo: str) -> str:
    inseguro = ("; FTP sin cifrar: la contraseña y los archivos viajan en claro. Se permitió a propósito.\n"
                "permitir_ftp_inseguro = si\n") if protocolo == "ftp" else ""
    return f"""; Datos del hosting para desplegar.cmd / desplegar.sh. Generado por GeneradorWeb.
; La contraseña NO se guarda aquí: se pide al desplegar (o variable GENERADORWEB_CLAVE).
[hosting]
; sftp (recomendado) o ftps (FTP cifrado). ftp sin cifrar solo con permitir_ftp_inseguro = si
protocolo = {protocolo}
{inseguro}servidor = {servidor}
puerto = {puerto or PROTOCOLOS[protocolo]}
usuario = {usuario}
; carpeta pública del hosting (DocumentRoot), relativa a la carpeta inicial de la cuenta
carpeta_publica = {carpeta_publica}
; dónde van config/, src/ y datos/ (fuera de la pública). Vacío = la carpeta inicial de la cuenta
carpeta_privada = {carpeta_privada}
; fuera (recomendado) o dentro: si el hosting no deja subir nada fuera de la carpeta pública,
; van a {carpeta_publica}/_privado, protegida con .htaccess
modo = {modo}
"""


def preparar_despliegue(destino: str, servidor: str, usuario: str = "", protocolo: str = "sftp",
                        puerto: int | None = None, carpeta_publica: str = "public_html",
                        carpeta_privada: str = "", modo: str = "fuera", sobrescribir: bool = False,
                        permitir_ftp_inseguro: bool = False) -> dict[str, Any]:
    base = Path(destino).expanduser()
    if not base.is_absolute():
        raise ErrorDespliegue("'destino' tiene que ser una ruta absoluta")
    ruta_cfg = base / "config" / "sitio.json"
    if not ruta_cfg.exists():
        raise ErrorDespliegue(f"no hay web en {base}: falta config/sitio.json (genera antes la página)")
    try:
        cfg = validar_config(json.loads(ruta_cfg.read_text(encoding="utf-8")), cargar_propios(base))
    except (ErrorConfig, json.JSONDecodeError) as err:
        raise ErrorDespliegue(f"config/sitio.json no es válido, arréglalo antes de desplegar: {err}") from err
    if protocolo not in PROTOCOLOS:
        raise ErrorDespliegue(f"protocolo: usa {', '.join(PROTOCOLOS)}")
    if protocolo == "ftp" and not permitir_ftp_inseguro:
        raise ErrorDespliegue("FTP sin cifrar manda la contraseña y los archivos en claro: usa sftp o ftps. "
                              "Solo si el hosting no admite ninguno de los dos y la persona lo acepta, "
                              "pasa permitir_ftp_inseguro=true.")
    if modo not in ("fuera", "dentro"):
        raise ErrorDespliegue("modo: fuera o dentro")
    if protocolo != "carpeta" and not usuario:
        raise ErrorDespliegue("falta el usuario del hosting")
    datos = {k: _limpio(k, v) for k, v in {"servidor": servidor, "usuario": usuario, "carpeta_publica": carpeta_publica,
                                            "carpeta_privada": carpeta_privada}.items()}
    if not datos["servidor"]:
        raise ErrorDespliegue("falta el servidor del hosting")
    ini = base / "despliegue.ini"
    if ini.exists() and not sobrescribir:
        raise ErrorDespliegue(f"ya existe {ini}; pasa sobrescribir=true para cambiar los datos del hosting")
    ini.write_text(texto_ini(datos["servidor"], datos["usuario"], protocolo, puerto, datos["carpeta_publica"] or "public_html",
                             datos["carpeta_privada"], modo), encoding="utf-8")
    escritos = ["despliegue.ini"]
    for f in ("desplegar.py", "desplegar.cmd", "desplegar.sh"):
        shutil.copyfile(PLANTILLA / f, base / f)
        escritos.append(f)
    (base / "desplegar.sh").chmod(0o755)
    gi = base / ".gitignore"
    lineas = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    nuevas = [x for x in ("datos/*.jsonl", "datos/*.sqlite", "datos/cache/", "despliegue.ini", ".despliegue/", "contenido-pendiente.json", "originales/") if x not in lineas]
    if nuevas:
        gi.write_text("\n".join(lineas + nuevas) + "\n", encoding="utf-8")
        escritos.append(".gitignore")
    avisos = []
    if protocolo == "ftp":
        avisos.append("ATENCIÓN: FTP sin cifrar manda la contraseña y los archivos en claro. Cámbialo a sftp o ftps "
                      "en despliegue.ini en cuanto el hosting lo permita.")
    if any("ejemplo-" in json.dumps(s) for p in cfg["paginas"].values() for s in p["secciones"]) or \
            "ejemplo-" in json.dumps(cfg.get("galeria", [])) + json.dumps(cfg.get("noticias", [])):
        avisos.append("La web aún usa imágenes de ejemplo: cámbialas en config/sitio.json antes de publicar.")
    return {
        "archivos_escritos": escritos,
        "probar": f"cd {base} && python3 desplegar.py --simular",
        "desplegar": "Windows: doble clic en desplegar.cmd. Linux o macOS: ./desplegar.sh",
        "avisos": avisos,
        "nota": "No se ha subido nada. El despliegue lo lanza la persona cuando quiera.",
    }
