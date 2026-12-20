"""Pruebas del generador: sintaxis PHP, escape de valores hostiles, esquemas, recetas y gamas."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from generador_php.generador import ErrorPagina, generar_pagina, listar_componentes, listar_gamas  # noqa: E402
from generador_php.propuestas import CATEGORIAS, listar_propuestas  # noqa: E402
from generador_php.recetas import proponer  # noqa: E402

HOSTIL = "'; ?><?php system('id'); /* \\' <script>alert(1)</script> */ \\"
CTX = {"sitio": "Prueba", "descripcion": "Página de prueba"}


def php(*args: str, cwd: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["php", *args], capture_output=True, text=True, cwd=cwd)


class PruebasGenerador(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.mkdtemp()

    def generar(self, comps, **kw):
        return generar_pagina(kw.pop("contexto", CTX), comps, self.dir, **kw)

    def test_muestra_completa(self) -> None:
        spec = json.loads((RAIZ / "ejemplos/muestra.json").read_text(encoding="utf-8"))
        res = generar_pagina(spec["contexto"], spec["componentes"], self.dir, spec["gama"], spec["nombre"], spec["titulo"])
        self.assertEqual(php("-l", res["pagina"]).returncode, 0)
        salida = php(res["pagina"], cwd=str(Path(res["pagina"]).parent))
        self.assertEqual(salida.returncode, 0, salida.stderr)
        self.assertNotIn("Warning", salida.stdout + salida.stderr)
        for clase in ("ui-noticias-destacada", "ui-galeria--mosaico", "ui-tarjeta--precio", "ui-banner-franja", "ui-articulo"):
            self.assertIn(clase, salida.stdout)
        self.assertTrue((Path(self.dir) / "public/assets/js/galeria.js").exists())
        self.assertTrue(list((Path(self.dir) / "public/assets/img").glob("ejemplo-*.svg")))

    def test_todos_los_componentes_php_validos(self) -> None:
        for f in (RAIZ / "generador_php/plantillas").rglob("*.php"):
            self.assertEqual(php("-l", str(f)).returncode, 0, f)

    def test_valores_hostiles_salen_escapados(self) -> None:
        h = HOSTIL
        comps = [
            {"tipo": "banner", "variante": "franja", "titulo": h, "texto": h, "boton": {"texto": h, "url": "javascript:alert(1)"}},
            {"tipo": "cabecera", "sitio": h, "enlaces": [{"texto": h, "url": "/a?b=\"'"}]},
            {"tipo": "portada", "variante": "dividida", "titulo": h, "texto": h, "alt": h, "botones": [{"texto": h, "url": h}]},
            {"tipo": "noticias", "titulo": h, "elementos": [{"titulo": h, "resumen": h, "categoria": h, "url": h, "imagen": "javascript:x"}]},
            {"tipo": "articulo", "titulo": h, "parrafos": [h], "cita": {"texto": h, "autor": h}},
            {"tipo": "tarjetas", "variante": "precio", "elementos": [{"titulo": h, "precio": h, "ventajas": [h]}]},
            {"tipo": "galeria", "imagenes": [{"alt": h, "pie": h, "src": "data:text/html,x"}]},
            {"tipo": "faq", "elementos": [{"pregunta": h, "respuesta": h}]},
            {"tipo": "formulario", "titulo": h, "campos": [{"nombre": "a", "etiqueta": h, "tipo": "select", "opciones": [h]}]},
            {"tipo": "tabla", "columnas": [h], "filas": [[h]]},
            {"tipo": "pie", "texto": h},
        ]
        res = self.generar(comps, contexto={"sitio": h, "descripcion": h}, nombre="hostil")
        self.assertEqual(php("-l", res["pagina"]).returncode, 0, php("-l", res["pagina"]).stdout)
        salida = php(res["pagina"])
        self.assertEqual(salida.returncode, 0, salida.stderr)
        self.assertNotIn("<script>", salida.stdout)
        self.assertNotIn("uid=", salida.stdout)
        self.assertNotIn("javascript:", salida.stdout)
        self.assertNotIn('src="data:', salida.stdout)
        self.assertIn("&lt;script&gt;", salida.stdout)

    def test_errores_de_especificacion(self) -> None:
        malos = [
            [{"tipo": "carrusel"}],
            [{"tipo": "noticias", "variante": "revista", "elementos": [{"titulo": "x"}]}],
            [{"tipo": "noticias", "elementos": []}],
            [{"tipo": "noticias", "elementos": [{"titulo": "x", "fecha": "ayer"}]}],
            [{"tipo": "tarjetas", "elementos": [{"titulo": "x", "colorr": "rojo"}]}],
            [{"tipo": "formulario", "campos": [{"nombre": "Mal Nombre", "etiqueta": "x"}]}],
            [{"tipo": "formulario", "campos": [{"nombre": "p", "etiqueta": "x", "tipo": "select"}]}],
            [{"tipo": "galeria", "imagenes": [{"pie": "sin alt"}]}],
            [],
        ]
        for comps in malos:
            with self.assertRaises(ErrorPagina, msg=comps):
                self.generar(comps)
        with self.assertRaises(ErrorPagina):
            generar_pagina({"sitio": "x"}, [{"tipo": "pie"}], self.dir)
        with self.assertRaises(ErrorPagina):
            self.generar([{"tipo": "pie"}], gama="arcoiris")

    def test_no_sobrescribe_sin_permiso(self) -> None:
        comps = [{"tipo": "pie"}]
        self.generar(comps)
        with self.assertRaises(ErrorPagina):
            self.generar(comps)
        self.generar(comps, sobrescribir=True)

    def test_destino_relativo_rechazado(self) -> None:
        with self.assertRaises(ErrorPagina):
            generar_pagina(CTX, [{"tipo": "pie"}], "relativo/carpeta")

    def test_catalogo_y_gamas(self) -> None:
        self.assertEqual(len(listar_componentes()), 23)
        gamas = [g["gama"] for g in listar_gamas()]
        self.assertEqual(len(gamas), 12)
        for g in gamas:
            css = (RAIZ / f"generador_php/plantillas/css/gamas/{g}.css").read_text(encoding="utf-8")
            self.assertIn('data-modo="oscuro"', css)

    def test_css_sin_colores_fijos_de_marca(self) -> None:
        base = (RAIZ / "generador_php/plantillas/css/base.css").read_text(encoding="utf-8")
        self.assertNotIn("cen-", base)
        colores = set(re.findall(r"#[0-9a-fA-F]{3,6}\b", base))
        self.assertLessEqual(colores, {"#fff", "#111", "#f1f1f1"}, colores)

    def test_recetas(self) -> None:
        self.assertEqual(proponer({"sitio": "x", "descripcion": "periódico de noticias"})["receta"], "periodico")
        self.assertEqual(proponer({"sitio": "x", "descripcion": "Portfolio de fotografía"})["receta"], "portfolio")
        self.assertEqual(proponer({"sitio": "x", "descripcion": "algo sin pistas"})["receta"], "empresa")
        tipos = {c["tipo"] for c in listar_componentes()}
        for r in ("periodico deporte", "tienda", "evento", "restaurante", "curso", "hotel", "piso", "moda", "blog"):
            for c in proponer({"sitio": "x", "descripcion": r})["componentes"]:
                self.assertIn(c["tipo"], tipos)

    def test_propuestas_se_generan_y_son_distintas(self) -> None:
        props = listar_propuestas()
        self.assertEqual(len(props), 16)
        for cat in CATEGORIAS:
            del_tipo = [p for p in props if p["categoria"] == cat]
            self.assertGreaterEqual(len(del_tipo), 4, cat)
            self.assertEqual(len({(p["estilo"], p["gama"]) for p in del_tipo}), len(del_tipo), cat)
        for p in props:
            dest = tempfile.mkdtemp()
            res = generar_pagina(p["contexto"], p["componentes"], dest, p["gama"], estilo=p["estilo"])
            salida = php(res["pagina"], cwd=str(Path(res["pagina"]).parent))
            self.assertEqual(salida.returncode, 0, (p["id"], salida.stderr))
            self.assertNotIn("Warning", salida.stdout + salida.stderr, p["id"])
            self.assertIn(f"estilos/{p['estilo']}.css", salida.stdout, p["id"])
            self.assertNotIn('style="', salida.stdout, p["id"])  # la CSP no admite estilos en línea


if __name__ == "__main__":
    unittest.main()
