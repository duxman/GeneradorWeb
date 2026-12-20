"""Imágenes con IA y artículos desde el encargo, con un proveedor simulado (no se llama a ninguna API real)."""

import base64
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from generador_php.contenido_ia import PENDIENTE, editar_imagen, generar_imagenes, plan  # noqa: E402
from generador_php.encargo import ErrorEncargo, generar_desde_encargo, revisar_encargo  # noqa: E402
from generador_php.ia import ErrorIA, estado  # noqa: E402

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 64 + b"\xff\xd9"
PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")
FOTO = "data:image/png;base64," + base64.b64encode(PNG).decode()
PETICIONES: list[dict] = []


class Simulado(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        cuerpo = self.rfile.read(int(self.headers["Content-Length"]))
        PETICIONES.append({"ruta": self.path, "cabeceras": dict(self.headers), "cuerpo": cuerpo})
        if "generateContent" in self.path:
            r = {"candidates": [{"content": {"parts": [{"text": "aquí está"},
                 {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(PNG).decode()}}]}}]}
        elif self.path == "/api/v1/images":
            r = {"created": 1, "data": [{"b64_json": base64.b64encode(PNG).decode(), "media_type": "image/png"}],
                 "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "cost": 0.03}}
        else:
            r = {"data": [{"b64_json": base64.b64encode(JPEG).decode()}]}
        datos = json.dumps(r).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def log_message(self, *a):
        pass


def encargo() -> dict:
    e = json.loads((RAIZ / "ejemplos/panaderia/encargo.json").read_text(encoding="utf-8"))
    e["ia"] = {"imagenes": "generar", "estilo": "fotografía cálida"}
    portada = next(c for c in e["paginas"][0]["componentes"] if c["tipo"] == "portada")
    portada["ia"] = {"imagen": {"modo": "generar", "texto": "Mostrador con hogazas al amanecer"}}
    e["galeria"][0]["ia"] = {"src": {"modo": "archivo", "foto": FOTO, "nombre": "hogaza.png"}}
    e["galeria"][1]["ia"] = {"src": {"modo": "editar", "foto": FOTO, "texto": "Más luz y quita la caja del fondo"}}
    e["articulos"] = [{"titulo": "Cómo conservar el pan", "idea": "Trucos para que dure: trapo, congelar en rebanadas.",
                       "palabra_clave": "conservar el pan", "portada": True}]
    return e


class ContenidoIA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Simulado)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        PETICIONES.clear()
        self.base = Path(tempfile.mkdtemp())
        (self.base / "encargo.json").write_text(json.dumps(encargo(), ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def entorno(self, **kw):
        limpio = {k: v for k, v in os.environ.items() if k not in ("OPENAI_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "GENERADORWEB_IMAGENES")}
        return mock.patch.dict(os.environ, {**limpio, "GENERADORWEB_IA_URL": self.url, **kw}, clear=True)

    def test_revision_y_falta_texto(self):
        e = encargo()
        r = revisar_encargo(e)
        self.assertTrue(r["listo"], r["faltan"])
        self.assertEqual(r["contenido_con_ia"]["imagenes_con_ia"], 2)
        self.assertEqual(r["contenido_con_ia"]["articulos_a_escribir"], 1)
        e["galeria"][1]["ia"]["src"]["texto"] = ""
        e["galeria"][0]["ia"]["src"]["foto"] = "data:text/html;base64,PGgxPg=="
        r = revisar_encargo(e)
        self.assertFalse(r["listo"])
        self.assertTrue(any("describe" in f for f in r["faltan"]))
        self.assertTrue(any("no es una imagen" in f for f in r["faltan"]))

    def test_flujo_completo_con_openai_simulado(self):
        with self.entorno(OPENAI_API_KEY="sk-prueba"):
            r = generar_desde_encargo(str(self.base))
            self.assertGreater(r["contenido_pendiente"]["imagenes_pendientes"], 3)
            cfg = json.loads((self.base / "config/sitio.json").read_text(encoding="utf-8"))
            subida = cfg["galeria"][0]["src"]
            self.assertTrue(subida.startswith("assets/img/galeria/hogaza") and subida.endswith(".png"))
            self.assertEqual((self.base / "public" / subida).read_bytes(), PNG)
            self.assertTrue(list((self.base / "originales").glob("*.png")))
            p = plan(str(self.base))
            self.assertEqual(p["articulos"][0]["slug"], "como-conservar-el-pan")
            self.assertIn("conservar el pan", p["articulos"][0]["encargo"])
            provisional = p["articulos"][0]["imagen"]
            self.assertTrue(provisional.endswith(".svg"))
            # el asistente escribe el artículo con la imagen provisional
            from generador_php.contenido import crear_articulo
            crear_articulo(str(self.base), "como-conservar-el-pan", {
                "titulo": "Cómo conservar el pan", "resumen": "Trucos sencillos para que el pan de masa madre dure tierno varios días en casa.",
                "fecha": "2026-12-20", "imagen": provisional, "alt": "Pan envuelto en un trapo", "portada": "si"},
                "<p>Envuélvelo en un trapo de algodón.</p><h2>Congelar</h2><p>En rebanadas.</p>")
            g = generar_imagenes(str(self.base))
            self.assertEqual(g["errores"], [])
            self.assertEqual(g["quedan"], 0)
        texto = (self.base / "config/sitio.json").read_text(encoding="utf-8") + \
            (self.base / "contenido/articulos/como-conservar-el-pan.html").read_text(encoding="utf-8")
        self.assertNotIn(".svg", "".join(l for l in texto.splitlines() if "assets/img/" in l and "ejemplo-" not in l))
        rutas = [x["ruta"] for x in PETICIONES]
        self.assertIn("/v1/images/edits", rutas)
        self.assertIn("/v1/images/generations", rutas)
        gen = next(json.loads(x["cuerpo"]) for x in PETICIONES if x["ruta"] == "/v1/images/generations"
                   and b"Mostrador" in x["cuerpo"])
        self.assertEqual(gen["size"], "1536x1024")
        self.assertEqual(PETICIONES[0]["cabeceras"]["Authorization"], "Bearer sk-prueba")
        self.assertNotIn("sk-prueba", (self.base / PENDIENTE).read_text(encoding="utf-8"))
        self.assertEqual(plan(str(self.base))["articulos"], [])

    def test_articulos_con_foto_subida_o_ruta(self):
        e = encargo()
        e["articulos"] = [
            {"titulo": "Foto subida", "idea": "x", "portada": False, "ia": {"imagen": {"modo": "archivo", "foto": FOTO}}},
            {"titulo": "Con ruta", "idea": "y", "imagen": "assets/img/noticias/mia.jpg"}]
        (self.base / "encargo.json").write_text(json.dumps(e, ensure_ascii=False), encoding="utf-8")
        with self.entorno():
            generar_desde_encargo(str(self.base))
        arts = json.loads((self.base / PENDIENTE).read_text(encoding="utf-8"))["articulos"]
        self.assertEqual(arts[0]["imagen"], "assets/img/noticias/foto-subida.png")
        self.assertIs(arts[0]["portada"], False)
        self.assertNotIn("_foto", arts[0])
        self.assertEqual((self.base / "public" / arts[0]["imagen"]).read_bytes(), PNG)
        self.assertEqual(arts[1]["imagen"], "assets/img/noticias/mia.jpg")  # con ruta propia no se genera

    def test_gemini_y_editar_una_imagen(self):
        with self.entorno(GEMINI_API_KEY="g-prueba"):
            generar_desde_encargo(str(self.base))
            r = generar_imagenes(str(self.base), ids=[1], textos={1: "Otra descripción"})
            self.assertEqual(len(r["hechas"]), 1)
            self.assertTrue(r["hechas"][0]["imagen"].endswith(".png"))
            cuerpo = json.loads(PETICIONES[-1]["cuerpo"])
            self.assertEqual(cuerpo["contents"][0]["parts"][-1]["text"], "Otra descripción")
            self.assertEqual(PETICIONES[-1]["cabeceras"]["X-Goog-Api-Key"], "g-prueba")
            e = editar_imagen(str(self.base), r["hechas"][0]["imagen"], "Hazla en blanco y negro")
            self.assertIn("-ia", e["imagen"])
            self.assertIn("inline_data", json.loads(PETICIONES[-1]["cuerpo"])["contents"][0]["parts"][0])
            self.assertIn(e["imagen"], (self.base / "config/sitio.json").read_text(encoding="utf-8"))

    def test_openrouter(self):
        with self.entorno(OPENROUTER_API_KEY="or-prueba"):
            self.assertEqual(estado()["proveedor"], "openrouter")
            generar_desde_encargo(str(self.base))
            r = generar_imagenes(str(self.base), ids=[1])
            self.assertEqual(r["errores"], [])
            self.assertTrue(r["hechas"][0]["imagen"].endswith(".png"))
            pet = PETICIONES[-1]
            self.assertEqual(pet["ruta"], "/api/v1/images")
            self.assertEqual(pet["cabeceras"]["Authorization"], "Bearer or-prueba")
            cuerpo = json.loads(pet["cuerpo"])
            self.assertEqual(cuerpo["model"], "openai/gpt-image-2")
            self.assertIn(cuerpo["aspect_ratio"], ("16:9", "3:2", "1:1"))
            e = editar_imagen(str(self.base), r["hechas"][0]["imagen"], "Más luz")
            ref = json.loads(PETICIONES[-1]["cuerpo"])["input_references"][0]
            self.assertTrue(ref["image_url"]["url"].startswith("data:image/png;base64,"))
            self.assertIn("-ia", e["imagen"])
        with self.entorno(OPENROUTER_API_KEY="or", OPENAI_API_KEY="sk", GENERADORWEB_IMAGENES="openrouter",
                          GENERADORWEB_MODELO_IMAGEN="sourceful/riverflow-v2.5-pro"):
            self.assertEqual(estado(), {"disponible": True, "proveedor": "openrouter", "modelo": "sourceful/riverflow-v2.5-pro"})

    def test_sin_clave_no_rompe(self):
        with self.entorno():
            self.assertFalse(estado()["disponible"])
            r = generar_desde_encargo(str(self.base))
            self.assertTrue(r["siguiente"])
            g = generar_imagenes(str(self.base))
            self.assertEqual(g["hechas"], [])
            self.assertIn("--configurar-ia", g["errores"][0]["error"])
            with self.assertRaises(ErrorIA):
                editar_imagen(str(self.base), "assets/img/galeria/" + next(
                    (self.base / "public/assets/img/galeria").glob("hogaza*")).name, "x")

    def test_editar_fuera_de_assets(self):
        from generador_php.contenido_ia import ErrorContenidoIA
        with self.assertRaises(ErrorContenidoIA):
            editar_imagen(str(self.base), "../config/sitio.json", "x")


if __name__ == "__main__":
    unittest.main()
