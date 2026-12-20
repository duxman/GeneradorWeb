"""Contenido (artículos HTML, noticias, galería) y encargo del diseñador."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from generador_php.contenido import (ErrorContenido, anadir_imagen, anadir_noticia, crear_articulo,  # noqa: E402
                                     registrar_articulo, revisar_articulo, revisar_contenido)
from generador_php.encargo import ErrorEncargo, generar_desde_encargo, plantilla_encargo, revisar_encargo  # noqa: E402
from generador_php.generador import generar_pagina  # noqa: E402

ENCARGO = (RAIZ / "ejemplos/ENCARGO-panaderia.md").read_text(encoding="utf-8")
CUERPO = ("<p>" + "Pan hecho despacio en Huesca. " * 70 + "</p>\n<h2>Cómo llegar</h2>\n"
          '<p>Mira <a class="destacado" href="https://maps.example.com">el mapa</a>.</p>\n'
          '<p><a class="boton" href="contacto.php">Haz tu pedido</a></p>')
META = {"titulo": "Abrimos los domingos en Huesca", "fecha": "2026-12-20", "portada": "si", "palabra_clave": "domingos",
        "resumen": "Desde enero la panadería abre los domingos por la mañana con pan recién hecho, bollería y tartas."}
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000004b0000003200806000000") + b"\0" * 40  # 1200x800


def pagina(base: Path, archivo: str, get: str = "") -> str:
    codigo = (f'$_GET["a"]="{get}";' if get else "") + f'require "public/{archivo}";'
    return subprocess.run(["php", "-r", codigo], capture_output=True, text=True, cwd=base).stdout


class PruebasContenido(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())
        generar_pagina({"sitio": "Lola", "descripcion": "Panadería"},
                       [{"tipo": "cabecera"}, {"tipo": "portada"}, {"tipo": "noticias", "elementos": [{"titulo": "Vieja", "fecha": "2020-01-01"}]},
                        {"tipo": "galeria", "imagenes": [{"alt": "Ejemplo de foto"}]}, {"tipo": "pie"}],
                       str(self.base), datos={"sitio": {"url": "https://lola.es"}})

    def cfg(self) -> dict:
        return json.loads((self.base / "config/sitio.json").read_text())

    def test_articulo_completo(self) -> None:
        r = crear_articulo(str(self.base), "abrimos-los-domingos", META, CUERPO)
        self.assertTrue(r["en_noticias"])
        cfg = self.cfg()
        self.assertEqual(cfg["articulos"][0]["archivo"], "contenido/articulos/abrimos-los-domingos.html")
        self.assertEqual(cfg["noticias"][0]["url"], "articulo.php?a=abrimos-los-domingos")
        html = pagina(self.base, "articulo.php", "abrimos-los-domingos")
        self.assertIn("<h1>Abrimos los domingos en Huesca</h1>", html)
        self.assertIn('class="ui-enlace-destacado" rel="noopener noreferrer"', html)
        self.assertIn('<a href="contacto.php" class="ui-boton">', html)
        self.assertIn("https://lola.es/articulo.php?a=abrimos-los-domingos", html)
        self.assertIn('"@type":"Article"', html)
        self.assertIn("articulo.php?a=abrimos-los-domingos", pagina(self.base, "index.php"))
        self.assertIn("abrimos-los-domingos", pagina(self.base, "sitemap.php"))

    def test_el_html_se_limpia_aunque_se_edite_despues(self) -> None:
        crear_articulo(str(self.base), "abrimos-los-domingos", META, CUERPO)
        f = self.base / "contenido/articulos/abrimos-los-domingos.html"
        f.write_text(f.read_text() + '<script>alert(1)</script><p onclick="x()" style="color:red">'
                     '<a href="javascript:alert(1)">mal</a><img src="x.jpg" onerror="x()"></p><iframe src="//e"></iframe>')
        html = pagina(self.base, "articulo.php", "abrimos-los-domingos")
        for malo in ("<script>alert", "onclick", "onerror", "javascript:", "<iframe", 'style="color'):
            self.assertNotIn(malo, html)
        self.assertFalse(revisar_contenido(str(self.base))["articulos"]["abrimos-los-domingos.html"]["ok"])

    def test_formato_y_errores(self) -> None:
        malos = {
            "sin cabecera": "<p>hola</p>",
            "sin titulo": "<!-- articulo\nresumen: x\nfecha: 2026-01-01\n-->\n<p>x</p>",
            "fecha mal": "<!-- articulo\ntitulo: t\nresumen: r\nfecha: 20/12/2026\n-->\n<p>x</p>",
            "h1": "<!-- articulo\ntitulo: t\nresumen: r\nfecha: 2026-01-01\n-->\n<h1>x</h1><p>y</p>",
            "salto de nivel": "<!-- articulo\ntitulo: t\nresumen: r\nfecha: 2026-01-01\n-->\n<p>y</p><h3>x</h3>",
            "sin cerrar": "<!-- articulo\ntitulo: t\nresumen: r\nfecha: 2026-01-01\n-->\n<p>y <strong>z</p>",
            "clase rara": '<!-- articulo\ntitulo: t\nresumen: r\nfecha: 2026-01-01\n-->\n<p><a class="rojo" href="/">y</a></p>',
            "img sin alt": '<!-- articulo\ntitulo: t\nresumen: r\nfecha: 2026-01-01\n-->\n<p><img src="assets/img/a.jpg"></p>',
            "texto suelto": "<!-- articulo\ntitulo: t\nresumen: r\nfecha: 2026-01-01\n-->\nsolo texto",
            "clave rara": "<!-- articulo\ntitulo: t\nresumen: r\nfecha: 2026-01-01\ncolor: rojo\n-->\n<p>y</p>",
        }
        for motivo, texto in malos.items():
            self.assertFalse(revisar_articulo(texto, "uno-dos")["ok"], motivo)
        self.assertFalse(revisar_articulo("<!-- articulo\ntitulo: t\nresumen: r\nfecha: 2026-01-01\n-->\n<p>y</p>", "Mal Nombre")["ok"])
        bueno = revisar_articulo("<!-- articulo\ntitulo: t\nresumen: r\nfecha: 2026-01-01\n-->\n<p>y<br>z</p><ul><li>a</li></ul>", "uno-dos")
        self.assertTrue(bueno["ok"], bueno["errores"])
        self.assertTrue(any("palabras" in a for a in bueno["avisos"]))
        with self.assertRaises(ErrorContenido):
            crear_articulo(str(self.base), "otro", META, "<p onclick='x'>hola</p>")
        with self.assertRaises(ErrorContenido):
            registrar_articulo(str(self.base), "no-existe")

    def test_galeria_y_noticia(self) -> None:
        img = self.base / "public/assets/img/galeria/hogaza.png"
        img.write_bytes(PNG)
        with self.assertRaises(ErrorContenido):
            anadir_imagen(str(self.base), "assets/img/galeria/hogaza.png", "")
        with self.assertRaises(ErrorContenido):
            anadir_imagen(str(self.base), "assets/img/galeria/no-esta.jpg", "Una foto")
        with self.assertRaises(ErrorContenido):
            anadir_imagen(str(self.base), "../config/sitio.json", "Una foto")
        r = anadir_imagen(str(self.base), "public/assets/img/galeria/hogaza.png", "Hogaza recién hecha", al_principio=True)
        self.assertEqual(r["avisos"], [])
        self.assertEqual(self.cfg()["galeria"][0]["src"], "assets/img/galeria/hogaza.png")
        (self.base / "public/assets/img/galeria/Foto Grande.png").write_bytes(PNG[:16] + bytes.fromhex("000001f4000001f4") + PNG[24:])
        avisos = anadir_imagen(str(self.base), "assets/img/galeria/Foto Grande.png", "Otra foto del obrador")["avisos"]
        self.assertTrue(any("minúsculas" in a for a in avisos) and any("500x500" in a for a in avisos), avisos)
        anadir_noticia(str(self.base), {"titulo": "Nueva", "fecha": "2026-12-21"})
        self.assertEqual(self.cfg()["noticias"][0]["titulo"], "Nueva")
        self.assertIn("Nueva", pagina(self.base, "index.php"))


class PruebasEncargo(unittest.TestCase):
    def test_plantilla_vacia_dice_lo_que_falta(self) -> None:
        r = revisar_encargo(plantilla_encargo())
        self.assertFalse(r["listo"])
        texto = " ".join(r["faltan"])
        for k in ("nombre", "descripcion", "estilo", "gama", "marca con [x]"):
            self.assertIn(k, texto)

    def test_faltan_datos_de_un_componente(self) -> None:
        t = ENCARGO.replace("- titulo*: Panadería en Huesca con masa madre\n", "- titulo*:\n").replace(
            "- titulo: Panadería en Huesca\n", "").replace("- [ ] banner", "- [x] banner")
        r = revisar_encargo(t)
        self.assertFalse(r["listo"])
        self.assertTrue(any("banner" in f and "titulo" in f for f in r["faltan"]), r["faltan"])
        d = tempfile.mkdtemp()
        Path(d, "ENCARGO.md").write_text(t)
        with self.assertRaises(ErrorEncargo):
            generar_desde_encargo(d)
        self.assertFalse(Path(d, "config/sitio.json").exists())

    def test_encargo_completo_crea_la_web(self) -> None:
        d = Path(tempfile.mkdtemp())
        (d / "ENCARGO.md").write_text(ENCARGO)
        r = revisar_encargo(ENCARGO, str(d))
        self.assertTrue(r["listo"], r["faltan"])
        self.assertIn("public/assets/img/portada/principal.jpg", r["imagenes_a_entregar"])
        generar_desde_encargo(str(d))
        cfg = json.loads((d / "config/sitio.json").read_text())
        self.assertEqual(set(cfg["paginas"]), {"index", "contacto"})
        self.assertEqual(cfg["apariencia"], {"estilo": "amable", "gama": "terracota", "modo": "auto"})
        self.assertEqual(cfg["sitio"]["tipo"], "Bakery")
        self.assertEqual(len(cfg["galeria"]), 2)
        tarjetas = next(s for s in cfg["paginas"]["index"]["secciones"] if s["tipo"] == "tarjetas")
        self.assertEqual(tarjetas["elementos"][0]["icono"], "hoja")
        form = next(s for s in cfg["paginas"]["contacto"]["secciones"] if s["tipo"] == "formulario")
        self.assertTrue(form["campos"][0]["obligatorio"])
        self.assertIn("Pan de masa madre", pagina(d, "index.php"))
        self.assertIn("Haz tu pedido", pagina(d, "contacto.php"))


if __name__ == "__main__":
    unittest.main()
