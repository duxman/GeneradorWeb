"""Crea una web estática con las 16 propuestas de página y un índice con miniaturas.

Uso: python herramientas/crear_galeria.py carpeta_salida [--sin-miniaturas]
Genera cada propuesta con el generador, la ejecuta con php-cli y deja el HTML junto a sus
assets. Las miniaturas se hacen con Google Chrome en modo headless si está instalado.
Sirve para enseñar las propuestas sin servidor PHP (los formularios no se envían).
"""

from __future__ import annotations

import html
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from generador_php.generador import generar_pagina  # noqa: E402
from generador_php.propuestas import CATEGORIAS, PROPUESTAS  # noqa: E402
from generador_php.recetas import ESTILOS, GAMAS  # noqa: E402

NOMBRES = {"noticias": "Noticias", "tienda": "Tienda online", "presupuestos": "Presupuestos", "negocio": "Publicitar un negocio"}

SHIM = """/* Solo para la galería: los formularios no se envían porque no hay servidor PHP. */
document.querySelectorAll('form').forEach(function (f) {
  f.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var p = document.createElement('p');
    p.className = 'ui-aviso ui-aviso--ok';
    p.setAttribute('role', 'status');
    p.textContent = 'En esta muestra no se envía nada. En el servidor PHP se valida, se calcula y se guarda.';
    f.before(p);
  });
});
"""

BARRA = ('<div class="volver"><a href="index.html">← Todas las propuestas</a><span>{nombre} · estilo {estilo} · gama {gama}</span></div>'
         '<style>.volver{{position:fixed;z-index:300;left:12px;bottom:12px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;'
         'max-width:calc(100% - 24px);padding:10px 14px;border-radius:12px;background:#111;color:#eee;font:14px/1.3 system-ui,sans-serif;'
         'box-shadow:0 6px 24px rgb(0 0 0 / .3)}}.volver a{{color:#fff;font-weight:700}}.volver span{{color:#bbb}}</style>')

INDICE = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Propuestas de página web</title>
<meta name="claude:search" content="Galería de dieciséis propuestas de página web generadas en PHP, cuatro por tipo: noticias, tienda online, presupuestos y negocio. Cada tarjeta muestra una miniatura de la página con su estilo y su gama de color, y abre la página completa. Catálogo de plantillas web.">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#f6f5f2,#141414);--ink:light-dark(#141414,#f1efe9);--soft:light-dark(#5b5a55,#b4b1a8);--card:light-dark(#fff,#1f1f1f);--line:light-dark(#e2dfd7,#333);--acc:light-dark(#d4321c,#ff7a5c)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Helvetica Neue",Arial,system-ui,sans-serif;overflow-x:clip}}
header{{padding:clamp(28px,5vw,64px) max(5vw,16px) 12px;max-width:1300px;margin:auto}}
h1{{font-size:clamp(2rem,1.2rem + 3.4vw,3.4rem);line-height:1.05;margin:0 0 12px;letter-spacing:-.02em}}
header p{{color:var(--soft);max-width:62ch;margin:0}}
nav{{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);display:flex;gap:6px;overflow-x:auto;padding:10px max(5vw,16px)}}
nav a{{flex:none;padding:8px 14px;border-radius:999px;border:1px solid var(--line);color:var(--ink);text-decoration:none;font-weight:600;font-size:15px}}
nav a:hover{{border-color:var(--acc);color:var(--acc)}}
section{{max-width:1300px;margin:auto;padding:32px max(5vw,16px) 8px;scroll-margin-top:60px}}
h2{{font-size:1.6rem;margin:0 0 16px;letter-spacing:-.01em}}
.rej{{display:grid;gap:20px;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr))}}
.p{{display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;color:inherit;text-decoration:none;transition:transform .2s}}
.p:hover{{transform:translateY(-3px)}}
.p img{{width:100%;height:auto;flex:none;aspect-ratio:4/5;object-fit:cover;object-position:top;display:block;border-bottom:1px solid var(--line);background:var(--line)}}
.p div{{padding:14px 16px 18px;display:grid;gap:6px}}
.p strong{{font-size:1.1rem}}
.p small{{color:var(--soft);font-size:14px}}
.chips{{display:flex;gap:6px;flex-wrap:wrap}}
.chips span{{font-size:13px;padding:2px 10px;border-radius:999px;background:light-dark(#efece5,#2a2a2a)}}
footer{{max-width:1300px;margin:auto;padding:40px max(5vw,16px);color:var(--soft);font-size:14px}}
@media (prefers-reduced-motion:reduce){{.p{{transition:none}}}}
</style>
</head>
<body>
<header>
<h1>16 propuestas de página, 4 por tipo de web</h1>
<p>Cada una combina un estilo (tipografía, formas, maquetación), una gama de color y una estructura de componentes distinta. Todas salen del mismo generador PHP. Pulsa una para verla completa. Nombres, textos, precios y opiniones son de ejemplo.</p>
</header>
<nav aria-label="Tipos de página">{nav}</nav>
{secciones}
<footer>Estilos: {estilos}. Gamas: {gamas}. Cada propuesta se puede generar con cualquier otra combinación.</footer>
</body>
</html>
"""


def main(salida: str, miniaturas: bool = True) -> None:
    out = Path(salida)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    proyecto = Path(tempfile.mkdtemp())
    hot = (Path(__file__).parent / "claude_hot.js.html").read_text(encoding="utf-8")
    for p in PROPUESTAS:
        generar_pagina(p["contexto"], p["componentes"], str(proyecto), p["gama"], p["id"], p["contexto"]["sitio"], False, p["estilo"])
    pub = proyecto / "public"
    shutil.copytree(pub / "assets", out / "assets")
    (out / "assets/js/muestra.js").write_text(SHIM, encoding="utf-8")
    for p in PROPUESTAS:
        pagina = subprocess.run(["php", f"{p['id']}.php"], capture_output=True, text=True, cwd=str(pub), check=True).stdout
        barra = BARRA.format(nombre=html.escape(p["nombre"]), estilo=p["estilo"], gama=p["gama"])
        pagina = pagina.replace("</title>", f"</title>\n  <meta name=\"claude:search\" content=\"Propuesta de página web de ejemplo: {html.escape(p['resumen'])}\">", 1)
        pagina = pagina.replace("</body>", f'{barra}\n<script src="assets/js/muestra.js"></script>\n{hot}</body>')
        (out / f"{p['id']}.html").write_text(pagina, encoding="utf-8")

    if miniaturas and shutil.which("google-chrome"):
        servidor = subprocess.Popen(["php", "-S", "127.0.0.1:8799", "-t", str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            import time
            time.sleep(1)
            (out / "img").mkdir()
            for p in PROPUESTAS:
                png = Path(tempfile.mktemp(suffix=".png"))
                subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                                "--window-size=1200,1500", f"--screenshot={png}", f"http://127.0.0.1:8799/{p['id']}.html"],
                               capture_output=True, timeout=60)
                from PIL import Image
                Image.open(png).convert("RGB").resize((480, 600)).save(out / "img" / f"{p['id']}.jpg", quality=82)
        finally:
            servidor.terminate()

    nav = "".join(f'<a href="#{c}">{NOMBRES[c]}</a>' for c in CATEGORIAS)
    secciones = []
    for c in CATEGORIAS:
        tarjetas = "".join(
            f'<a class="p" href="{p["id"]}.html"><img src="img/{p["id"]}.jpg" alt="Miniatura de {html.escape(p["nombre"])}" loading="lazy" width="480" height="600">'
            f'<div><strong>{html.escape(p["nombre"])}: {html.escape(p["contexto"]["sitio"])}</strong><small>{html.escape(p["resumen"])}</small>'
            f'<span class="chips"><span>Estilo {p["estilo"]}</span><span>Gama {p["gama"]}</span></span></div></a>'
            for p in PROPUESTAS if p["categoria"] == c)
        secciones.append(f'<section id="{c}"><h2>{NOMBRES[c]}</h2><div class="rej">{tarjetas}</div></section>')
    (out / "index.html").write_text(INDICE.format(nav=nav, secciones="\n".join(secciones),
                                                  estilos=", ".join(e for e in ESTILOS if e != "base"), gamas=", ".join(GAMAS)), encoding="utf-8")
    print(out, sum(1 for _ in out.rglob("*") if _.is_file()), "archivos")


if __name__ == "__main__":
    main(sys.argv[1], "--sin-miniaturas" not in sys.argv)
