"""revisar_diseno: pinta las páginas con php y agrupa lo que dice el detector de Impeccable (aquí, uno simulado)."""

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from generador_php.diseno import ErrorDiseno, revisar_diseno  # noqa: E402

FALSO = r'''
import json, sys, pathlib
d = pathlib.Path(sys.argv[-1])
assert sys.argv[1] == "--json"
html = sorted(p.name for p in d.glob("*.html"))
out = [
  {"antipattern": "marketing-buzzword", "name": "Buzzword", "severity": "warning", "description": "x",
   "file": str(d / html[0]), "line": 1, "snippet": "soluciones integrales"},
  {"antipattern": "marketing-buzzword", "name": "Buzzword", "severity": "warning", "description": "x",
   "file": str(d / html[-1]), "line": 2, "snippet": "sinergias"},
  {"antipattern": "hard-offset-shadow", "name": "Hard shadow", "severity": "advisory", "description": "x",
   "file": str(d / "assets/css/base.css"), "line": 3, "snippet": "box-shadow: 4px 4px 0"},
  {"antipattern": "cramped-padding", "name": "Cramped", "severity": "warning", "description": "x",
   "file": str(d / html[0]), "line": 1, "snippet": '<section> "ui-portada": children flush'},
]
print(json.dumps(out))
'''


@unittest.skipUnless(shutil.which("php"), "sin php")
class Diseno(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        shutil.copytree(RAIZ / "ejemplos/taller", self.t / "web", ignore=shutil.ignore_patterns("datos", ".despliegue"))
        (self.t / "falso.py").write_text(FALSO, encoding="utf-8")
        self.cmd = f'"{sys.executable}" "{self.t / "falso.py"}"'

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def test_agrupa_y_quita_lo_intencionado(self):
        with mock.patch.dict(os.environ, {"GENERADORWEB_IMPECCABLE": self.cmd}):
            r = revisar_diseno(str(self.t / "web"))
        cfg = json.loads((self.t / "web/config/sitio.json").read_text(encoding="utf-8"))
        self.assertEqual(r["paginas_revisadas"], len(cfg["paginas"]) + len(cfg.get("articulos", [])))
        self.assertEqual([g["regla"] for g in r["por_regla"]], ["marketing-buzzword"])
        g = r["por_regla"][0]
        self.assertEqual(g["veces"], 2)
        self.assertTrue(all(p.endswith(".php") or "articulo.php" in p for p in g["paginas"]))
        self.assertIn("sitio.json", g["como_arreglar"])
        self.assertEqual(r["omitidos_a_proposito"], 2)  # sombra dura en estilo brutal y portada con fondo

    def test_sin_web(self):
        with self.assertRaises(ErrorDiseno):
            revisar_diseno(str(self.t))

    @unittest.skipUnless(os.environ.get("GENERADORWEB_IMPECCABLE_REAL"), "detector real: GENERADORWEB_IMPECCABLE_REAL=1")
    def test_con_el_detector_de_verdad(self):
        r = revisar_diseno(str(self.t / "web"))
        self.assertIn("por_regla", r)


if __name__ == "__main__":
    unittest.main()
