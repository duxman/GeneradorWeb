"""Crea la página de muestra que el editor del encargo pinta con cada estilo y gama (miniaturas y vista previa).

Uso: python herramientas/crear_muestra_editor.py   (hace falta php-cli)
Escribe generador_php/plantillas/encargo/muestra.html: el <body> de una página generada de verdad, sin scripts,
con las imágenes cambiadas por __IMG_1__.. __IMG_6__ para que el editor ponga las de cada gama.
Vuelve a lanzarlo si cambian los componentes PHP o sus clases.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from generador_php.generador import generar_pagina  # noqa: E402

SALIDA = RAIZ / "generador_php/plantillas/encargo/muestra.html"
ENLACE = "#"
CONTEXTO = {"sitio": "Tu negocio", "descripcion": "Así se verá tu web con este estilo y esta gama de color."}
COMPONENTES = [
    {"tipo": "cabecera", "enlaces": [{"texto": t, "url": ENLACE} for t in ("Inicio", "Servicios", "Noticias", "Contacto")],
     "boton": {"texto": "Pide cita", "url": ENLACE}},
    {"tipo": "portada", "titulo": "Así se verá tu web",
     "texto": "Titulares, textos, botones y tarjetas con el estilo y la gama que elijas.",
     "botones": [{"texto": "Botón principal", "url": ENLACE}, {"texto": "Secundario", "url": ENLACE}]},
    {"tipo": "tarjetas", "titulo": "Servicios", "variante": "imagen", "elementos": [
        {"titulo": "Primer servicio", "texto": "Una descripción corta del servicio."},
        {"titulo": "Segundo servicio", "texto": "Otra descripción corta."},
        {"titulo": "Tercer servicio", "texto": "Y una más para ver la rejilla."}]},
    {"tipo": "cifras", "elementos": [{"valor": "25", "texto": "años de oficio"}, {"valor": "1.200", "texto": "clientes"},
                                     {"valor": "4,9", "texto": "valoración media"}]},
    {"tipo": "noticias", "titulo": "Últimas noticias", "elementos": [
        {"titulo": "Una noticia de ejemplo", "resumen": "Resumen breve de la noticia.", "fecha": "2026-12-01", "categoria": "Novedades"},
        {"titulo": "Otra noticia", "resumen": "Otro resumen breve.", "fecha": "2026-11-20", "categoria": "Eventos"},
        {"titulo": "Tercera noticia", "resumen": "Más texto de ejemplo.", "fecha": "2026-11-02", "categoria": "Blog"}]},
    {"tipo": "llamada", "titulo": "¿Hablamos?", "texto": "Un bloque para invitar a contactar.",
     "boton": {"texto": "Contactar", "url": ENLACE}},
    {"tipo": "pie"},
]


def main() -> None:
    with tempfile.TemporaryDirectory() as t:
        generar_pagina(CONTEXTO, COMPONENTES, t, "marino", "index", "Tu negocio", False, "base")
        html = subprocess.run(["php", "index.php"], cwd=f"{t}/public", capture_output=True, text=True, check=True).stdout
    cuerpo = re.split(r"<body[^>]*>", html, maxsplit=1)[1].rsplit("</body>", 1)[0]
    cuerpo = re.sub(r"<script\b.*?</script>\s*", "", cuerpo, flags=re.S)
    cuerpo = re.sub(r'<a class="ui-saltar"[^>]*>.*?</a>\s*', "", cuerpo, flags=re.S)
    n = iter(range(1, 100))
    cuerpo = re.sub(r"assets/img/ejemplo-[a-z]+-[a-z]+-\d+\.svg", lambda m: f"__IMG_{(next(n) - 1) % 6 + 1}__", cuerpo)
    if "assets/" in cuerpo:
        raise SystemExit("la muestra enlaza a archivos que el editor no tiene: " + ", ".join(set(re.findall(r"assets/[^\"']+", cuerpo))))
    cuerpo = cuerpo.replace('href="./"', 'href="#"')
    SALIDA.write_text(cuerpo.strip() + "\n", encoding="utf-8")
    print(f"escrito {SALIDA.relative_to(RAIZ)} ({len(cuerpo)} bytes)")


if __name__ == "__main__":
    main()
