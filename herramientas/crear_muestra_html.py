"""Crea una página HTML autocontenida con la muestra de componentes y un selector de gama y modo.

Uso: python herramientas/crear_muestra_html.py salida.html
Genera ejemplos/muestra.json en una carpeta temporal, la ejecuta con php-cli y mete
dentro el CSS de las 10 gamas, las imágenes y el JS. Sirve para verla sin servidor.
"""

from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from generador_php.generador import PLANTILLAS, generar_pagina  # noqa: E402
from generador_php.recetas import GAMAS  # noqa: E402

BARRA = """
<div id="probador" role="region" aria-label="Probar gamas">
  <label for="sel-gama">Gama</label>
  <select id="sel-gama">{opciones}</select>
  <label for="sel-modo">Modo</label>
  <select id="sel-modo"><option value="">Sistema</option><option value="claro">Claro</option><option value="oscuro">Oscuro</option></select>
  <span>Muestra de generador-php · textos e imágenes de ejemplo</span>
</div>
<style>
#probador{position:fixed;z-index:200;left:12px;bottom:12px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;max-width:calc(100% - 24px);
 padding:8px 12px;border-radius:14px;background:var(--c-superficie);color:var(--c-texto);border:1px solid var(--c-borde);box-shadow:var(--sombra-2);font:14px/1.2 var(--f-texto)}
#probador select{font:16px var(--f-texto);padding:6px 8px;min-height:40px;border-radius:8px;border:1px solid var(--c-borde);background:var(--c-fondo);color:var(--c-texto)}
#probador span{color:var(--c-texto-suave);font-size:13px}
@media(max-width:560px){#probador span{display:none}}
</style>
<script>
{
  const estilos = document.querySelectorAll('style[data-gama]');
  const gama = document.getElementById('sel-gama');
  const modo = document.getElementById('sel-modo');
  const raiz = document.documentElement;
  const poner = () => {
    estilos.forEach(s => { s.media = s.dataset.gama === gama.value ? 'all' : 'not all'; });
    if (modo.value) { raiz.dataset.modo = modo.value; } else { delete raiz.dataset.modo; }
  };
  const tema = raiz.dataset.theme;
  if (tema === 'dark') { modo.value = 'oscuro'; } else if (tema === 'light') { modo.value = 'claro'; }
  gama.addEventListener('change', poner);
  modo.addEventListener('change', poner);
  new MutationObserver(() => {
    const t = raiz.dataset.theme;
    modo.value = t === 'dark' ? 'oscuro' : t === 'light' ? 'claro' : '';
    poner();
  }).observe(raiz, { attributes: true, attributeFilter: ['data-theme'] });
  poner();
  document.querySelectorAll('form').forEach(f => f.addEventListener('submit', ev => {
    ev.preventDefault();
    const aviso = document.createElement('p');
    aviso.className = 'ui-aviso ui-aviso--ok';
    aviso.setAttribute('role', 'status');
    aviso.textContent = 'En esta muestra el formulario no se envía. En el servidor PHP se valida y se guarda.';
    f.before(aviso);
  }));
}
</script>
"""


def main(salida: str) -> None:
    spec = json.loads((RAIZ / "ejemplos/muestra.json").read_text(encoding="utf-8"))
    tmp = tempfile.mkdtemp()
    res = generar_pagina(spec["contexto"], spec["componentes"], tmp, spec["gama"], spec["nombre"], spec["titulo"])
    pub = Path(res["pagina"]).parent
    html = subprocess.run(["php", res["pagina"]], capture_output=True, text=True, cwd=str(pub), check=True).stdout

    base = (PLANTILLAS / "css/base.css").read_text(encoding="utf-8")
    gamas = "\n".join(
        f'<style data-gama="{g}" media="{"all" if g == spec["gama"] else "not all"}">\n'
        + (PLANTILLAS / f"css/gamas/{g}.css").read_text(encoding="utf-8") + "</style>"
        for g in GAMAS
    )
    # Primero las gamas y luego la base, una vez cada una: el comentario de base.css contiene <link> de ejemplo.
    html = re.sub(r'<link rel="stylesheet" href="assets/css/gamas/[a-z]+\.css">', lambda _: gamas, html, count=1)
    html = re.sub(r'<link rel="stylesheet" href="assets/css/base.css">', lambda _: f"<style>\n{base}</style>", html, count=1)
    html = html.replace(
        "</title>",
        "</title>\n  <meta name=\"claude:search\" content=\"Muestra de los componentes de un generador de páginas PHP: "
        "cabecera, portada, banners, noticias, artículo, tarjetas, galería de imágenes con visor, testimonios, cifras, "
        "preguntas frecuentes, formulario, tabla y pie. Un selector cambia entre diez gamas de color en modo claro u oscuro. "
        "Plantilla de periódico local con textos de ejemplo.\">",
        1,
    )

    def imagen(m: re.Match[str]) -> str:
        datos = (pub / m.group(1)).read_bytes()
        return "data:image/svg+xml;base64," + base64.b64encode(datos).decode()

    html = re.sub(r"(assets/img/ejemplo-[a-z]+-[a-z]+-\d+\.svg)", imagen, html)
    js = (PLANTILLAS / "js/galeria.js").read_text(encoding="utf-8")
    html = html.replace('<script src="assets/js/galeria.js" defer></script>', f"<script>\n{js}</script>")
    opciones = "".join(f'<option value="{g}"{" selected" if g == spec["gama"] else ""}>{g.capitalize()}</option>' for g in GAMAS)
    hot = (Path(__file__).parent / "claude_hot.js.html").read_text(encoding="utf-8")
    html = html.replace("</body>", BARRA.replace("{opciones}", opciones) + hot + "</body>")
    Path(salida).write_text(html, encoding="utf-8")
    print(salida, len(html), "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
