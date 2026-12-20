"""Las webs de ejemplo de ejemplos/<negocio>/ se generan desde su encargo.json y se pintan sin errores."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "herramientas"))

from crear_ejemplos import crear  # noqa: E402

EJEMPLOS = sorted(p.parent for p in (RAIZ / "ejemplos").glob("*/encargo.json"))


class Ejemplos(unittest.TestCase):
    def test_hay_cinco(self):
        self.assertGreaterEqual(len(EJEMPLOS), 5)

    def test_se_generan_y_pintan(self):
        for ej in EJEMPLOS:
            with self.subTest(ej.name), tempfile.TemporaryDirectory() as t:
                d = Path(t) / ej.name
                d.mkdir()
                shutil.copy(ej / "encargo.json", d)
                shutil.copytree(ej / "articulos-fuente", d / "articulos-fuente")
                crear(d)
                cfg = json.loads((d / "config/sitio.json").read_text(encoding="utf-8"))
                for pagina in cfg["paginas"]:
                    html = subprocess.run(["php", f"{pagina}.php"], cwd=d / "public", capture_output=True, text=True)
                    self.assertEqual(html.returncode, 0, html.stderr)
                    self.assertNotRegex(html.stdout + html.stderr, r"Warning|Notice|Fatal|Deprecated")
                    actual = "./" if pagina == "index" else f"{pagina}.php"
                    if f'href="{actual}"' in html.stdout:
                        self.assertIn(f'href="{actual}" aria-current="page"', html.stdout, f"{ej.name}/{pagina}")
                self.assertTrue(cfg.get("articulos"), ej.name)

    def test_lo_subido_esta_al_dia(self):
        for ej in EJEMPLOS:
            with self.subTest(ej.name):
                self.assertTrue((ej / "config/sitio.json").is_file(), "lanza herramientas/crear_ejemplos.py")


if __name__ == "__main__":
    unittest.main()
