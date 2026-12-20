"""Componentes propios: se crean, siguen al estilo y la gama elegidos y no se saltan las reglas."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from generador_php.generador import ErrorPagina, generar_pagina, listar_componentes  # noqa: E402
from generador_php.propios import ErrorPropio, crear_componente, revisar_componente  # noqa: E402

PHP = """<?php

declare(strict_types=1);

/**
 * Horario de hornadas. $d: titulo, intro, fondo_alt, elementos [{hora, pan}]
 */
?>
<section class="ui-seccion ui-hornadas<?= !empty($d['fondo_alt']) ? ' ui-seccion--alt' : '' ?>">
  <div class="ui-contenedor">
    <?php require __DIR__ . '/../componentes/_seccion_cabeza.php'; ?>
    <ol class="ui-hornadas__lista">
      <?php foreach (lista($d, 'elementos') as $h): ?>
        <li class="ui-hornadas__item"><?= icono('reloj') ?><strong><?= e(txt($h, 'hora')) ?></strong> <?= e(txt($h, 'pan')) ?></li>
      <?php endforeach; ?>
    </ol>
  </div>
</section>
"""
CSS = """/* Hornadas: solo tokens, para seguir al estilo y la gama */
.ui-hornadas__lista { list-style: none; padding: 0; display: grid; gap: var(--e3); }
.ui-hornadas__item { display: flex; gap: var(--e3); align-items: center; padding: var(--e4); background: var(--c-superficie);
  border: 1px solid var(--c-borde); border-radius: var(--r-md); font-family: var(--f-texto); color: var(--c-texto); }
@media (min-width: 700px) { .ui-hornadas__lista { grid-template-columns: repeat(3, 1fr); } }
"""
ESQUEMA = {"type": "object", "properties": {
    "titulo": {"type": "string"}, "intro": {"type": "string"}, "fondo_alt": {"type": "boolean"},
    "elementos": {"type": "array", "minItems": 1, "items": {"type": "object", "properties": {
        "hora": {"type": "string"}, "pan": {"type": "string"}}, "required": ["hora", "pan"]}}}, "required": ["elementos"]}
EJEMPLO = {"titulo": "Hornadas", "elementos": [{"hora": "7:30", "pan": "Hogaza"}]}


class PruebasPropios(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())

    def crear(self, **kw):
        args = {"destino": str(self.base), "nombre": "hornadas", "descripcion": "Horario de hornadas", "esquema": ESQUEMA,
                "php": PHP, "css": CSS, "ejemplo": EJEMPLO}
        args.update(kw)
        return crear_componente(**args)

    def test_se_usa_en_la_web_y_sigue_al_estilo(self) -> None:
        self.crear()
        self.assertTrue(any(c["tipo"] == "hornadas" and c.get("propio") for c in listar_componentes(str(self.base))))
        res = generar_pagina({"sitio": "Lola", "descripcion": "Pan"},
                             [{"tipo": "cabecera"}, {"tipo": "hornadas", "titulo": "Hornadas de hoy",
                                                     "elementos": [{"hora": "7:30", "pan": "Hogaza <b>"}]}],
                             str(self.base), "oro", estilo="elegante")
        html = subprocess.run(["php", "public/index.php"], capture_output=True, text=True, cwd=self.base).stdout
        self.assertIn("Hornadas de hoy", html)
        self.assertIn("Hogaza &lt;b&gt;", html)
        enlaces = [l for l in html.splitlines() if "stylesheet" in l]
        orden = [next(i for i, l in enumerate(enlaces) if k in l) for k in ("base.css", "estilos/elegante", "propios/hornadas", "gamas/oro")]
        self.assertEqual(orden, sorted(orden))
        esquema = json.loads((self.base / "config/sitio.schema.json").read_text())
        self.assertIn("hornadas", esquema["properties"]["paginas"]["additionalProperties"]["properties"]["secciones"]["items"]["properties"]["tipo"]["enum"])
        self.assertTrue(res["pagina"])

    def test_sin_crear_no_se_puede_usar(self) -> None:
        with self.assertRaises(ErrorPagina):
            generar_pagina({"sitio": "x", "descripcion": "y"}, [{"tipo": "hornadas", "elementos": []}], str(self.base))

    def test_reglas_de_estilo_y_seguridad(self) -> None:
        malos = {
            "color fijo": dict(css=CSS.replace("var(--c-superficie)", "#ffeecc")),
            "rgb": dict(css=CSS + ".ui-hornadas { color: rgb(0 0 0); }"),
            "nombre de color": dict(css=CSS + ".ui-hornadas { background: white; }"),
            "fuente fija": dict(css=CSS.replace("var(--f-texto)", "Arial, sans-serif")),
            "selector global": dict(css=CSS + "h2 { margin: 0; }"),
            "important": dict(css=CSS.replace("gap: var(--e3); }", "gap: var(--e3) !important; }")),
            "style en línea": dict(php=PHP.replace('<ol class="ui-hornadas__lista">', '<ol class="ui-hornadas__lista" style="gap:4px">')),
            "script": dict(php=PHP + "<script>alert(1)</script>"),
            "sin escapar": dict(php=PHP.replace("<?= e(txt($h, 'pan')) ?>", "<?= $h['pan'] ?>")),
            "lee la petición": dict(php=PHP.replace("lista($d, 'elementos')", "$_GET['x'] ?? []")),
            "include": dict(php=PHP.replace("_seccion_cabeza.php", "../../config/sitio.json")),
            "nombre del catálogo": dict(nombre="galeria"),
            "ejemplo que no cumple": dict(ejemplo={"elementos": [{"hora": "7"}]}),
        }
        for motivo, cambio in malos.items():
            with self.assertRaises(ErrorPropio, msg=motivo):
                self.crear(**cambio)
        self.assertEqual(revisar_componente("hornadas", PHP, CSS, ESQUEMA), [])


if __name__ == "__main__":
    unittest.main()
