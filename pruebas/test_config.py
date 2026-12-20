"""La web se cambia solo con config/sitio.json: pruebas de punta a punta con php-cli y php -S."""

import http.cookiejar
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from generador_php.config import ErrorConfig, esquema_json, validar_config  # noqa: E402
from generador_php.generador import ErrorPagina, generar_pagina  # noqa: E402
from generador_php.propuestas import propuesta  # noqa: E402

CTX = {"sitio": "Panadería Lola", "descripcion": "Pan de masa madre en Huesca"}
DATOS = {
    "contacto": {"telefono": "+34 600 111 222", "correo": "hola@lola.es", "direccion": "C/ Mayor 1, Huesca",
                 "horario": [{"dias": "Lunes a sábado", "horas": "7:30 a 14:00"}]},
    "redes": [{"texto": "Instagram", "url": "https://instagram.com/lola"}],
    "menu": [{"texto": "Inicio", "url": "./"}, {"texto": "Contacto", "url": "contacto.php"}],
    "noticias": [{"titulo": f"Noticia {i}", "fecha": "2026-12-20"} for i in range(1, 6)],
}
SECCIONES = [{"tipo": "cabecera"}, {"tipo": "portada"}, {"tipo": "noticias", "max": 2},
             {"tipo": "galeria", "imagenes": [{"alt": "Hogaza"}, {"alt": "Obrador"}]}, {"tipo": "contacto"}, {"tipo": "pie"}]


def pintar(base: Path, pagina: str = "index") -> subprocess.CompletedProcess:
    return subprocess.run(["php", f"public/{pagina}.php"], capture_output=True, text=True, cwd=base)


class PruebasConfig(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())
        self.res = generar_pagina(CTX, SECCIONES, str(self.base), "terracota", estilo="amable", datos=DATOS)
        self.ruta = self.base / "config/sitio.json"

    def cfg(self) -> dict:
        return json.loads(self.ruta.read_text(encoding="utf-8"))

    def guardar(self, cfg: dict) -> None:
        self.ruta.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")

    def test_estructura_y_datos_generales_arriba(self) -> None:
        cfg = self.cfg()
        self.assertEqual(Path(self.res["pagina"]).name, "index.php")
        self.assertLess(len(Path(self.res["pagina"]).read_text().splitlines()), 12)
        self.assertEqual(cfg["contacto"]["telefono"], "+34 600 111 222")
        self.assertEqual(len(cfg["galeria"]), 2)  # las fotos de la sección suben a la lista general
        self.assertTrue(all(f["src"].startswith("assets/img/ejemplo-terracota-") for f in cfg["galeria"]))
        self.assertNotIn("imagenes", cfg["paginas"]["index"]["secciones"][3])
        for privada in ("config", "src", "datos"):
            self.assertIn("Require all denied", (self.base / privada / ".htaccess").read_text())
        self.assertTrue((self.base / "config/LEEME.md").exists())
        try:
            import jsonschema
        except ImportError:
            self.skipTest("sin jsonschema")
        jsonschema.validate(cfg, json.loads((self.base / "config/sitio.schema.json").read_text()))

    def test_editar_el_json_cambia_la_web(self) -> None:
        html = pintar(self.base).stdout
        self.assertIn("+34 600 111 222", html)
        self.assertIn("Noticia 2", html)
        self.assertNotIn("Noticia 3", html)  # max 2
        self.assertIn("gamas/terracota.css", html)
        self.assertIn("Lunes a sábado", html)
        cfg = self.cfg()
        cfg["contacto"]["telefono"] = "+34 999 000 000"
        cfg["apariencia"] = {"estilo": "tech", "gama": "pizarra", "modo": "oscuro"}
        cfg["noticias"].insert(0, {"titulo": "Abrimos los domingos"})
        cfg["sitio"]["titulo"] = "Pan de verdad"
        self.guardar(cfg)
        html = pintar(self.base).stdout
        self.assertIn("+34 999 000 000", html)
        self.assertIn("Abrimos los domingos", html)
        self.assertIn("gamas/pizarra.css", html)
        self.assertIn("estilos/tech.css", html)
        self.assertIn('data-modo="oscuro"', html)
        self.assertIn("<h1>Pan de verdad</h1>", html)

    def test_apariencia_no_permite_rutas(self) -> None:
        cfg = self.cfg()
        cfg["apariencia"] = {"estilo": "../../config/sitio", "gama": "x/../y"}
        self.guardar(cfg)
        html = pintar(self.base).stdout
        self.assertNotIn("../", html)
        self.assertIn("gamas/marino.css", html)

    def test_json_roto_da_error_claro(self) -> None:
        self.ruta.write_text('{"sitio": ', encoding="utf-8")
        salida = pintar(self.base)
        self.assertIn("no es un JSON válido", salida.stdout)
        with self.assertRaises(ErrorPagina):
            generar_pagina(CTX, SECCIONES, str(self.base), nombre="otra")

    def test_otra_pagina_se_anade_al_mismo_json(self) -> None:
        generar_pagina({"sitio": "Otro", "descripcion": "x"}, [{"tipo": "cabecera"}, {"tipo": "contacto"}, {"tipo": "pie"}],
                       str(self.base), "oro", nombre="contacto")
        cfg = self.cfg()
        self.assertEqual(set(cfg["paginas"]), {"index", "contacto"})
        self.assertEqual(cfg["sitio"]["nombre"], "Panadería Lola")
        self.assertEqual(cfg["apariencia"]["gama"], "terracota")
        self.assertIn("hola@lola.es", pintar(self.base, "contacto").stdout)
        with self.assertRaises(ErrorPagina):
            generar_pagina(CTX, [{"tipo": "pie"}], str(self.base), nombre="contacto")

    def test_validar_config(self) -> None:
        validar_config(self.cfg())
        malos = [
            lambda c: c.pop("sitio"),
            lambda c: c["sitio"].pop("nombre"),
            lambda c: c["apariencia"].update(gama="arcoiris"),
            lambda c: c["paginas"]["index"]["secciones"].append({"tipo": "carrusel"}),
            lambda c: c.update(noticias=[]),  # la sección noticias se queda sin nada
            lambda c: c["paginas"].update({"Mal Nombre": {"secciones": [{"tipo": "pie"}]}}),
            lambda c: c.update(sobra=1),
            lambda c: c["contacto"].update(fax="1"),
        ]
        for cambio in malos:
            cfg = self.cfg()
            cambio(cfg)
            with self.assertRaises(ErrorConfig, msg=cambio):
                validar_config(cfg)
        self.assertIn("paginas", esquema_json()["properties"])


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class PruebaFormularioDesdeJson(unittest.TestCase):
    """El presupuesto se define en el JSON y el servidor recalcula el total con esos precios."""

    def test_presupuesto(self) -> None:
        p = propuesta("presupuesto-web")
        base = Path(tempfile.mkdtemp())
        generar_pagina(p["contexto"], p["componentes"], str(base), p["gama"], estilo=p["estilo"])
        cfg = json.loads((base / "config/sitio.json").read_text())
        pres = next(s for s in cfg["paginas"]["index"]["secciones"] if s["tipo"] == "presupuesto")
        opcion = next(o for o in pres["opciones"] if o.get("tipo", "casilla") == "casilla")
        obligatorios = {c["nombre"]: ("a@b.es" if c.get("tipo") == "email" else "600000000" if c.get("tipo") == "tel"
                                      else (c.get("opciones") or ["Ana"])[0]) for c in pres.get("campos", []) if c.get("obligatorio")}
        puerto = puerto_libre()
        srv = subprocess.Popen(["php", "-S", f"127.0.0.1:{puerto}", "-t", str(base / "public")],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            url = f"http://127.0.0.1:{puerto}/index.php"
            abre = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            for _ in range(50):
                try:
                    html = abre.open(url).read().decode()
                    break
                except OSError:
                    time.sleep(0.1)
            token = re.search(r'name="_csrf" value="([0-9a-f]+)"', html).group(1)
            fid = re.findall(r'name="_formulario" value="([^"]+)"', html)[-1]
            cuerpo = {"_csrf": token, "_formulario": fid, opcion["campo"]: "1", "_total": "0.01", **obligatorios}
            r = abre.open(url, urllib.parse.urlencode(cuerpo).encode()).read().decode()
            self.assertNotIn("ui-aviso--error", r)
            linea = json.loads((base / f"datos/index-{fid}.jsonl").read_text().splitlines()[-1])
            self.assertEqual(float(linea["valores"]["_total_sin_iva"]), float(opcion["precio"]))
        finally:
            srv.terminate()
            srv.wait()



@unittest.skipUnless(shutil.which("php"), "sin php")
class AlmacenDeEnvios(unittest.TestCase):
    """Los formularios guardan a través de AlmacenEnvios: JSONL (por defecto) o SQLite."""

    def setUp(self) -> None:
        self.t = tempfile.TemporaryDirectory()
        self.base = Path(self.t.name)
        (self.base / "src").mkdir()
        shutil.copyfile(RAIZ / "generador_php/plantillas/ayudas.php", self.base / "src/ayudas.php")

    def tearDown(self) -> None:
        self.t.cleanup()

    def guardar(self, almacen: str, n: int = 1) -> subprocess.Popen:
        codigo = ("require 'src/ayudas.php';"
                  f"for ($i = 0; $i < {n}; $i++) {{ guardar_envio('index', 'contacto', ['nombre' => 'Ana ñ', 'n' => (string) $i], '{almacen}'); }}")
        return subprocess.Popen(["php", "-r", codigo], cwd=self.base, stderr=subprocess.PIPE)

    def test_jsonl_con_escrituras_a_la_vez(self) -> None:
        procesos = [self.guardar("jsonl", 50) for _ in range(8)]  # 8 procesos a la vez, 50 envíos cada uno
        for p in procesos:
            self.assertEqual(p.wait(), 0, p.stderr.read())
        lineas = (self.base / "datos/index-contacto.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lineas), 400)
        self.assertTrue(all(json.loads(x)["valores"]["nombre"] == "Ana ñ" for x in lineas))

    def test_sqlite(self) -> None:
        if subprocess.run(["php", "-r", "exit(extension_loaded('pdo_sqlite') ? 0 : 1);"]).returncode:
            self.skipTest("sin pdo_sqlite")
        for p in [self.guardar("sqlite", 25) for _ in range(4)]:
            self.assertEqual(p.wait(), 0, p.stderr.read())
        import sqlite3
        with sqlite3.connect(self.base / "datos/envios.sqlite") as bd:
            filas = bd.execute("SELECT pagina, formulario, valores FROM envios").fetchall()
        self.assertEqual(len(filas), 100)
        self.assertEqual(json.loads(filas[0][2])["nombre"], "Ana ñ")
        self.assertFalse((self.base / "datos/index-contacto.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
