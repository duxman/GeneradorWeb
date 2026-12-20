"""Editor visual del encargo y lectura de encargo.json."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from generador_php.encargo import ErrorEncargo, generar_desde_encargo, revisar_encargo  # noqa: E402
from generador_php.encargo_visual import crear_editor, datos_editor, editor_html, iniciar_encargo  # noqa: E402
from generador_php.recetas import ESTILOS, GAMAS  # noqa: E402

EJEMPLO = RAIZ / "ejemplos/encargo-panaderia.json"


class Editor(unittest.TestCase):
    def test_datos_incrustados(self):
        d = datos_editor()
        self.assertEqual(set(d["estilos"]), set(ESTILOS))
        self.assertEqual(set(d["gamas"]), set(GAMAS))
        for g in d["gamas"].values():
            self.assertRegex(g["colores"]["primario"], r"^#[0-9a-f]{6}$")
        html = editor_html()
        self.assertNotIn("/*__DATOS__*/", html)
        self.assertNotIn("</script><", html.split("const D =", 1)[1].split("\n", 1)[0])

    def test_muestra_real_autonoma(self):
        d = datos_editor()
        self.assertIn("ui-cabecera", d["muestra"])
        self.assertNotIn("assets/", d["muestra"])
        self.assertNotIn("<script", d["muestra"])
        self.assertEqual(set(d["css"]["estilos"]), set(ESTILOS))
        for g in d["gamas"].values():
            self.assertEqual(len(g["imagenes"]), 6)
            self.assertTrue(all(i.startswith("data:image/svg+xml,") for i in g["imagenes"]))

    def test_copia_del_repo_al_dia(self):
        self.assertEqual((RAIZ / "editor-encargo.html").read_text(encoding="utf-8"), editor_html(),
                         "regenera editor-encargo.html con encargo_visual.editor_html()")

    def test_crear_editor_fuera_de_public(self):
        with tempfile.TemporaryDirectory() as t:
            r = crear_editor(t)
            self.assertEqual(Path(r["editor"]), Path(t) / "editor-encargo.html")
            self.assertFalse((Path(t) / "public").exists())

    def test_primera_vez_crea_encargo_vacio_y_editor(self):
        with tempfile.TemporaryDirectory() as t:
            r = iniciar_encargo(t)
            self.assertTrue(r["encargo_nuevo"])
            enc = json.loads((Path(t) / "encargo.json").read_text(encoding="utf-8"))
            self.assertEqual(enc["version"], 1)
            html = (Path(t) / "editor-encargo.html").read_text(encoding="utf-8")
            self.assertNotIn("/*__ENCARGO__*/null", html)
            self.assertIn(json.dumps(t)[1:-1], html)  # el borrador del navegador va por proyecto
            self.assertGreaterEqual(len(r["como_actualizarlo"]), 4)
            rev = revisar_encargo(enc, t)
            self.assertTrue(rev["vacio"])
            self.assertFalse(rev["listo"])
            # Nunca pisa un encargo que ya exista
            (Path(t) / "encargo.json").write_text(EJEMPLO.read_text(encoding="utf-8"), encoding="utf-8")
            self.assertFalse(iniciar_encargo(t)["encargo_nuevo"])
            self.assertEqual((Path(t) / "encargo.json").read_text(encoding="utf-8"), EJEMPLO.read_text(encoding="utf-8"))
            self.assertIn("Panader", (Path(t) / "editor-encargo.html").read_text(encoding="utf-8").split("const INICIAL", 1)[1][:3000])
        self.assertFalse(revisar_encargo(EJEMPLO.read_text(encoding="utf-8"))["vacio"])

    def test_el_chat_escribe_en_el_mismo_encargo(self):
        from generador_php.encargo_edicion import actualizar_encargo
        with tempfile.TemporaryDirectory() as t:
            r = actualizar_encargo(t, {"sitio": {"nombre": "Floristería Rosa", "descripcion": "Flores en Teruel"},
                                       "apariencia": {"estilo": "calido", "gama": "terracota"}})
            self.assertTrue(Path(r["editor"]).is_file())
            enc = json.loads((Path(t) / "encargo.json").read_text(encoding="utf-8"))
            self.assertEqual(enc["sitio"]["nombre"], "Floristería Rosa")
            self.assertEqual([c["tipo"] for c in enc["paginas"][0]["componentes"]], ["cabecera", "portada", "pie"])
            self.assertIn("Floristería Rosa", (Path(t) / "editor-encargo.html").read_text(encoding="utf-8"))
            self.assertTrue(r["revision"]["listo"], r["revision"]["faltan"])
            # mezcla clave a clave, null borra, la página se sustituye por nombre y se añade otra
            r = actualizar_encargo(t, {"sitio": {"titulo": "Flores", "descripcion": None},
                                       "paginas": [{"nombre": "index", "componentes": [
                                           {"tipo": "cabecera"}, {"tipo": "portada", "generar": "Escaparate con rosas"},
                                           {"tipo": "pie"}]}, {"nombre": "contacto", "componentes": [{"tipo": "contacto"}]}]})
            enc = json.loads((Path(t) / "encargo.json").read_text(encoding="utf-8"))
            self.assertEqual(enc["sitio"], {"nombre": "Floristería Rosa", "titulo": "Flores"})
            self.assertEqual([p["nombre"] for p in enc["paginas"]], ["index", "contacto"])
            self.assertFalse(r["revision"]["listo"])  # sin descripción
            actualizar_encargo(t, {"paginas": [{"nombre": "contacto", "borrar": True}],
                                   "sitio": {"descripcion": "Flores en Teruel"}})
            enc = json.loads((Path(t) / "encargo.json").read_text(encoding="utf-8"))
            self.assertEqual([p["nombre"] for p in enc["paginas"]], ["index"])
            # nada a medias: con un error no se guarda
            antes = (Path(t) / "encargo.json").read_text(encoding="utf-8")
            for malo in ({"paginas": [{"nombre": "index", "componentes": [{"tipo": "carrusel"}]}]}, {"otra": 1}, {"menu": "x"}):
                with self.assertRaises(ErrorEncargo):
                    actualizar_encargo(t, malo)
            self.assertEqual((Path(t) / "encargo.json").read_text(encoding="utf-8"), antes)
            generar_desde_encargo(t, rellenar_ejemplos=True)
            self.assertTrue((Path(t) / "config/sitio.json").is_file())

    def test_encargo_md_obsoleto_se_convierte(self):
        from generador_php.encargo_edicion import actualizar_encargo, convertir_encargo
        with tempfile.TemporaryDirectory() as t:
            shutil.copyfile(RAIZ / "ejemplos/ENCARGO-panaderia.md", Path(t) / "ENCARGO.md")
            self.assertIn("obsoleto", " ".join(revisar_encargo((Path(t) / "ENCARGO.md").read_text(encoding="utf-8"))["conviene"]))
            with self.assertRaisesRegex(ErrorEncargo, "convertir_encargo"):
                actualizar_encargo(t, {"sitio": {"nombre": "x"}})
            md = revisar_encargo((Path(t) / "ENCARGO.md").read_text(encoding="utf-8"))
            r = convertir_encargo(t)
            self.assertEqual(r["revision"]["listo"], md["listo"])
            self.assertEqual(r["revision"]["resumen"], md["resumen"])
            self.assertTrue((Path(t) / "ENCARGO.md").is_file())
            with self.assertRaises(ErrorEncargo):
                convertir_encargo(t)

    @unittest.skipUnless(shutil.which("node"), "sin node")
    def test_javascript_valido(self):
        js = editor_html().split("<script>", 1)[1].split("</script>", 1)[0]
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
            f.write(js)
        r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


class EncargoJson(unittest.TestCase):
    def test_ejemplo_listo_y_genera(self):
        self.assertTrue(revisar_encargo(EJEMPLO.read_text(encoding="utf-8"))["listo"])
        with tempfile.TemporaryDirectory() as t:
            shutil.copy(EJEMPLO, Path(t) / "encargo.json")
            r = generar_desde_encargo(t)
            self.assertEqual([Path(p).name for p in r["paginas"]], ["index.php", "contacto.php"])
            cfg = json.loads((Path(t) / "config/sitio.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg["sitio"]["nombre"], json.loads(EJEMPLO.read_text(encoding="utf-8"))["sitio"]["nombre"])

    def test_huecos_vacios_del_editor_no_cuentan(self):
        e = json.loads(EJEMPLO.read_text(encoding="utf-8"))
        e["paginas"][0]["componentes"].insert(1, {"tipo": "tarjetas", "ver_todo": {}, "elementos": [
            {"titulo": "Pan", "boton": {}, "ventajas": []}]})
        self.assertTrue(revisar_encargo(e)["listo"])

    def test_dice_lo_que_falta(self):
        r = revisar_encargo({"version": 1, "sitio": {"nombre": ""}, "paginas": [
            {"nombre": "inicio", "componentes": [{"tipo": "tarjetas"}, {"tipo": "inventado"}]}]})
        self.assertFalse(r["listo"])
        texto = "\n".join(r["faltan"])
        for trozo in ("nombre", "descripcion", "estilo", "gama", "index", "inventado"):
            self.assertIn(trozo, texto)

    def test_rellenar_con_ejemplos(self):
        todos = ["cabecera", "portada", "tarjetas", "noticias", "cifras", "faq", "formulario", "tabla", "presupuesto",
                 "productos", "pasos", "testimonios", "galeria", "logos", "categorias", "texto", "articulo", "llamada",
                 "banner", "contacto", "pie"]
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "encargo.json").write_text(json.dumps({"version": 1, "sitio": {}, "paginas": [
                {"nombre": "index", "componentes": [{"tipo": x} for x in todos]}]}), encoding="utf-8")
            with self.assertRaises(ErrorEncargo) as err:
                generar_desde_encargo(t)
            self.assertIn("rellenar_ejemplos", str(err.exception))
            r = generar_desde_encargo(t, rellenar_ejemplos=True)
            self.assertIn("Negocio › nombre", r["de_ejemplo"])
            self.assertTrue(any("tarjetas › elementos" in x for x in r["de_ejemplo"]))
            php = subprocess.run(["php", "index.php"], cwd=f"{t}/public", capture_output=True, text=True)
            self.assertEqual(php.returncode, 0, php.stderr)
            self.assertIn("Lorem Ipsum", php.stdout)

    def test_no_pisa_lo_del_disenador(self):
        e = json.loads(EJEMPLO.read_text(encoding="utf-8"))
        from generador_php.ejemplos import rellenar_encargo
        from generador_php.encargo import leer_encargo_json
        leido = leer_encargo_json(e)
        antes = json.dumps(leido, sort_keys=True)
        self.assertEqual(rellenar_encargo(leido), [])
        self.assertEqual(json.dumps(leido, sort_keys=True), antes)

    def test_json_roto(self):
        self.assertIn("no es JSON válido", revisar_encargo("{ roto")["faltan"][0])

    def test_no_genera_si_falta(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "encargo.json").write_text('{"version": 1, "paginas": []}', encoding="utf-8")
            with self.assertRaises(ErrorEncargo):
                generar_desde_encargo(t)
            self.assertFalse((Path(t) / "config").exists())


if __name__ == "__main__":
    unittest.main()


def _hay_playwright() -> bool:
    if not shutil.which("node"):
        return False
    return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


class EditorEnNavegador(unittest.TestCase):
    @unittest.skipUnless(_hay_playwright(), "sin node o playwright")
    def test_falta_lo_mismo_que_en_python(self):
        """El editor y revisar_encargo cuentan lo mismo como «falta» (los textos pueden ser distintos)."""
        import copy
        from generador_php.encargo_visual import ENCARGO_VACIO
        casos = {n: json.loads((RAIZ / f"ejemplos/{n}/encargo.json").read_text(encoding="utf-8"))
                 for n in ("panaderia", "abogados", "electricistas", "jugueteria", "taller")}
        casos["vacio"] = ENCARGO_VACIO
        e = copy.deepcopy(casos["panaderia"])
        e["sitio"].pop("nombre")
        e["apariencia"].pop("gama")
        casos["sin_nombre_ni_gama"] = e
        e = copy.deepcopy(casos["abogados"])
        e["contacto"], e["noticias"] = {}, []
        casos["sin_contacto_ni_noticias"] = e
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "casos.json").write_text(json.dumps(casos, ensure_ascii=False), encoding="utf-8")
            codigo = (
                "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
                f"await p.goto({json.dumps((RAIZ / 'editor-encargo.html').as_uri())});"
                f"const c=JSON.parse(require('fs').readFileSync({json.dumps(str(Path(t) / 'casos.json'))},'utf8'));const out={{}};"
                "for(const k in c){out[k]=await p.evaluate(x=>{E=desdeEncargo(x);return revisar().faltan.map(f=>f[1]);},c[k]);}"
                "console.log(JSON.stringify(out));await b.close();})();")
            r = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, cwd=RAIZ)
        self.assertEqual(r.returncode, 0, r.stderr)
        js = json.loads(r.stdout)
        for nombre, enc in casos.items():
            with self.subTest(nombre):
                py = revisar_encargo(enc)["faltan"]
                self.assertEqual(len(js[nombre]), len(py), f"editor: {js[nombre]}\nPython: {py}")

    @unittest.skipUnless(_hay_playwright(), "sin node o playwright")
    def test_modos_de_imagen_y_articulos(self):
        with tempfile.TemporaryDirectory() as t:
            crear_editor(t)
            salida = Path(t) / "r.json"
            r = subprocess.run(["node", str(RAIZ / "pruebas/editor_ia.js"), str(Path(t) / "editor-encargo.html"),
                                str(RAIZ / "ejemplos/panaderia/encargo.json"), str(salida)],
                               capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            x = json.loads(salida.read_text(encoding="utf-8"))
        self.assertEqual(x["errs"], [])
        self.assertTrue(x["sinTexto"])
        self.assertTrue(x["sinFoto"])
        self.assertEqual(x["faltan"], [])
        e = x["encargo"]
        self.assertEqual(e["ia"], {"imagenes": "generar"})
        self.assertEqual(e["articulos"][0]["titulo"], "Masa madre")
        rev = revisar_encargo(e)
        self.assertTrue(rev["listo"], rev["faltan"])
        self.assertEqual(rev["contenido_con_ia"]["imagenes_con_ia"], 2)
        self.assertEqual(rev["contenido_con_ia"]["articulos_a_escribir"], 1)
        self.assertTrue(x["sinDescripcion"])
        self.assertEqual(rev["contenido_con_ia"]["secciones_a_escribir"], 2)  # la faq y la noticia
        faq = next(c for c in e["paginas"][0]["componentes"] if c["tipo"] == "faq")
        self.assertEqual(set(faq) - {"variante"}, {"tipo", "generar"})
        self.assertEqual(e["noticias"][-1], {"generar": "Roscón de Reyes sin gluten"})
