"""Imágenes con IA: crear una imagen a partir de un texto, o modificar una foto con un texto.

Proveedores (se elige con la clave que haya en el entorno del servidor MCP, o con GENERADORWEB_IMAGENES):
  openai  OPENAI_API_KEY   POST /v1/images/generations y /v1/images/edits   (modelo por defecto gpt-image-2.6-flare)
  gemini  GEMINI_API_KEY   POST /v1beta/models/<modelo>:generateContent     (modelo por defecto gemini-3.1-flash-image)
  openrouter  OPENROUTER_API_KEY   POST /api/v1/images   (modelo por defecto openai/gpt-image-2, el mejor
              valorado y de los más baratos en sep. 2026; vale cualquiera de su lista de modelos de imagen, p. ej. sourceful/riverflow-v2.5-pro o google/gemini-3.1-flash-image)
GENERADORWEB_MODELO_IMAGEN cambia el modelo. GENERADORWEB_IA_URL cambia la dirección base (para pruebas).
Las claves nunca se guardan en el proyecto. Cada imagen generada cuesta dinero en la cuenta del proveedor.
Solo usa la biblioteca estándar.
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

PROVEEDORES = {
    "openai": {"clave": "OPENAI_API_KEY", "modelo": "gpt-image-2.6-flare", "url": "https://api.openai.com"},
    "gemini": {"clave": "GEMINI_API_KEY", "modelo": "gemini-3.1-flash-image",
               "url": "https://generativelanguage.googleapis.com"},
    "openrouter": {"clave": "OPENROUTER_API_KEY", "modelo": "openai/gpt-image-2",
                   "url": "https://openrouter.ai"},
}
# proporción → tamaño de OpenAI y aspectRatio de Gemini
PROPORCIONES = {"horizontal": ("1536x1024", "3:2"), "cuadrada": ("1024x1024", "1:1"), "vertical": ("1024x1536", "2:3"),
                "panoramica": ("1536x1024", "16:9")}
EXTENSIONES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}


class ErrorIA(RuntimeError):
    """No se pudo generar la imagen (sin clave, error del proveedor...)."""


def _de_keyring(variable: str) -> str | None:
    """La clave guardada en el gestor de claves del sistema (instalar_global.py la deja ahí si se elige),
    solo si GENERADORWEB_CLAVE_EN=keyring. Sin el paquete keyring o sin clave, None."""
    if os.environ.get("GENERADORWEB_CLAVE_EN", "").strip().lower() != "keyring":
        return None
    try:
        import keyring  # opcional: solo se instala si se elige guardar la clave así
        return keyring.get_password("generadorweb", variable) or None
    except Exception:  # noqa: BLE001  cualquier fallo del gestor equivale a no tener clave
        return None


def proveedor() -> dict[str, Any] | None:
    """El proveedor configurado, o None si no hay ninguna clave (en el entorno o en el gestor de claves)."""
    elegido = os.environ.get("GENERADORWEB_IMAGENES", "").strip().lower()
    orden = [elegido] if elegido else list(PROVEEDORES)
    for nombre in orden:
        p = PROVEEDORES.get(nombre)
        clave = p and (os.environ.get(p["clave"]) or _de_keyring(p["clave"]))
        if clave:
            return {"nombre": nombre, "clave": clave,
                    "modelo": os.environ.get("GENERADORWEB_MODELO_IMAGEN") or p["modelo"],
                    "url": (os.environ.get("GENERADORWEB_IA_URL") or p["url"]).rstrip("/")}
    return None


def estado() -> dict[str, Any]:
    p = proveedor()
    if p:
        return {"disponible": True, "proveedor": p["nombre"], "modelo": p["modelo"]}
    return {"disponible": False,
            "como_activarlo": "En la carpeta donde descargaste GeneradorWeb, ejecuta: python3 instalar_global.py "
                              "--configurar-ia. Es un asistente paso a paso: eliges proveedor (OpenRouter recomendado), "
                              "pegas la clave (no se ve en pantalla), eliges modelo y puedes probarla con una imagen. "
                              "Después reinicia el cliente. Mientras tanto las imágenes siguen siendo las de ejemplo."}


def _pedir(url: str, datos: bytes, cabeceras: dict[str, str]) -> dict[str, Any]:
    req = urllib.request.Request(url, data=datos, headers=cabeceras, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        cuerpo = err.read().decode("utf-8", "replace")[:500]
        raise ErrorIA(f"el proveedor respondió {err.code}: {cuerpo}") from err
    except (urllib.error.URLError, TimeoutError) as err:
        raise ErrorIA(f"no se pudo conectar con el proveedor: {err}") from err


def _multipart(campos: dict[str, str], archivos: list[tuple[str, Path]]) -> tuple[bytes, str]:
    limite = uuid.uuid4().hex
    partes: list[bytes] = []
    for k, v in campos.items():
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, ruta in archivos:
        tipo = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{k}"; filename="{ruta.name}"\r\n'
                      f"Content-Type: {tipo}\r\n\r\n".encode() + ruta.read_bytes() + b"\r\n")
    partes.append(f"--{limite}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={limite}"


def _openai(p: dict[str, Any], texto: str, proporcion: str, base: Path | None) -> tuple[bytes, str]:
    tam = PROPORCIONES.get(proporcion, PROPORCIONES["horizontal"])[0]
    auth = {"Authorization": f"Bearer {p['clave']}"}
    if base is None:
        cuerpo = json.dumps({"model": p["modelo"], "prompt": texto, "size": tam, "n": 1, "output_format": "jpeg"}).encode()
        r = _pedir(f"{p['url']}/v1/images/generations", cuerpo, {**auth, "Content-Type": "application/json"})
    else:
        cuerpo, tipo = _multipart({"model": p["modelo"], "prompt": texto, "size": tam,
                                   "output_format": "jpeg"}, [("image[]", base)])
        r = _pedir(f"{p['url']}/v1/images/edits", cuerpo, {**auth, "Content-Type": tipo})
    try:
        return base64.b64decode(r["data"][0]["b64_json"]), "image/jpeg"
    except (KeyError, IndexError, TypeError, ValueError) as err:
        raise ErrorIA(f"respuesta inesperada de OpenAI: {str(r)[:300]}") from err


def _gemini(p: dict[str, Any], texto: str, proporcion: str, base: Path | None) -> tuple[bytes, str]:
    partes: list[dict[str, Any]] = []
    if base is not None:
        tipo = mimetypes.guess_type(base.name)[0] or "image/jpeg"
        partes.append({"inline_data": {"mime_type": tipo, "data": base64.b64encode(base.read_bytes()).decode()}})
    partes.append({"text": texto})
    cuerpo = json.dumps({"contents": [{"parts": partes}], "generationConfig": {
        "responseModalities": ["TEXT", "IMAGE"],
        "imageConfig": {"aspectRatio": PROPORCIONES.get(proporcion, PROPORCIONES["horizontal"])[1]}}}).encode()
    r = _pedir(f"{p['url']}/v1beta/models/{p['modelo']}:generateContent", cuerpo,
               {"x-goog-api-key": p["clave"], "Content-Type": "application/json"})
    for c in r.get("candidates", []):
        for parte in (c.get("content") or {}).get("parts", []):
            datos = parte.get("inlineData") or parte.get("inline_data")
            if datos and datos.get("data"):
                return base64.b64decode(datos["data"]), datos.get("mimeType") or datos.get("mime_type") or "image/png"
    raise ErrorIA(f"Gemini no devolvió ninguna imagen: {str(r)[:300]}")


def _openrouter(p: dict[str, Any], texto: str, proporcion: str, base: Path | None) -> tuple[bytes, str]:
    datos: dict[str, Any] = {"model": p["modelo"], "prompt": texto, "n": 1,
                             "aspect_ratio": PROPORCIONES.get(proporcion, PROPORCIONES["horizontal"])[1]}
    if base is not None:
        tipo = mimetypes.guess_type(base.name)[0] or "image/jpeg"
        url = f"data:{tipo};base64," + base64.b64encode(base.read_bytes()).decode()
        datos["input_references"] = [{"type": "image_url", "image_url": {"url": url}}]
    r = _pedir(f"{p['url']}/api/v1/images", json.dumps(datos).encode(),
               {"Authorization": f"Bearer {p['clave']}", "Content-Type": "application/json", "X-Title": "GeneradorWeb"})
    try:
        img = r["data"][0]
        return base64.b64decode(img["b64_json"]), img.get("media_type") or "image/png"
    except (KeyError, IndexError, TypeError, ValueError) as err:
        raise ErrorIA(f"respuesta inesperada de OpenRouter: {str(r)[:300]}") from err


def crear_imagen(texto: str, destino_sin_extension: Path, proporcion: str = "horizontal",
                 base: Path | None = None) -> Path:
    """Genera (o, con base, modifica) una imagen y la guarda. Devuelve la ruta final, con su extensión."""
    p = proveedor()
    if p is None:
        raise ErrorIA(estado()["como_activarlo"])
    if not texto.strip():
        raise ErrorIA("falta el texto que describe la imagen o el cambio")
    if base is not None and not base.is_file():
        raise ErrorIA(f"no existe la foto de partida {base}")
    datos, tipo = {"openai": _openai, "gemini": _gemini, "openrouter": _openrouter}[p["nombre"]](p, texto, proporcion, base)
    final = destino_sin_extension.with_suffix(EXTENSIONES.get(tipo, ".png"))
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_bytes(datos)
    return final
