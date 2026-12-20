"""Convierte valores de Python en literales PHP seguros."""

from __future__ import annotations

from typing import Any


def texto_php(valor: str) -> str:
    """Literal PHP entre comillas simples: solo hay que escapar \\ y '."""
    return "'" + valor.replace("\\", "\\\\").replace("'", "\\'") + "'"


def literal(valor: Any) -> str:
    """Literal PHP de un texto, número, booleano, lista o diccionario."""
    if valor is None:
        return "null"
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)):
        return repr(valor)
    if isinstance(valor, str):
        return texto_php(valor)
    if isinstance(valor, list):
        return "[" + ", ".join(literal(v) for v in valor) + "]"
    if isinstance(valor, dict):
        return "[" + ", ".join(f"{texto_php(str(k))} => {literal(v)}" for k, v in valor.items()) + "]"
    raise TypeError(f"no sé convertir {type(valor).__name__} a PHP")
