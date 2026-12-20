"""SEO en todas las páginas, carpetas de contenido y despliegue al hosting (simulado con una carpeta)."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "pruebas"))

from generador_php.despliegue import ErrorDespliegue, preparar_despliegue  # noqa: E402
from generador_php.generador import generar_pagina  # noqa: E402
from generador_php.seo import revisar_seo  # noqa: E402
from test_config import puerto_libre  # noqa: E402

CTX = {"sitio": "Panadería Lola", "descripcion": "Panadería en Huesca: pan de masa madre, bollería artesana y tartas por encargo en el centro.",
       "palabra_clave": "panadería en Huesca"}
DATOS = {
    "sitio": {"url": "https://panaderialola.es", "tipo": "Bakery", "titulo": "Panadería en Huesca", "logo": "assets/img/logo/logo.svg"},
    "contacto": {"telefono": "+34 974 000 000", "direccion": "C/ Mayor 1", "localidad": "Huesca", "codigo_postal": "22001",
                 "horario": [{"dias": "Lunes a sábado", "horas": "7:30 a 14:00", "schema": "Mo-Sa 07:30-14:00"}]},
    "redes": [{"texto": "Instagram", "url": "https://instagram.com/lola"}],
}
SECCIONES = [
    {"tipo": "cabecera"},
    {"tipo": "portada", "titulo": "Panadería en Huesca con masa madre"},
    {"tipo": "faq", "titulo": "Preguntas", "elementos": [{"pregunta": "¿Hacéis pan sin gluten? </script>", "respuesta": "Sí, por encargo."}]},
    {"tipo": "pie"},
]


def php(base: Path, archivo: str) -> str:
    r = subprocess.run(["php", f"public/{archivo}"], capture_output=True, text=True, cwd=base)
    assert r.returncode == 0, r.stderr
    return r.stdout


def ld(html: str) -> list:
    bloques = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    assert len(bloques) == 1, bloques
    return json.loads(bloques[0])["@graph"]


class PruebasSeo(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())
        self.res = generar_pagina(CTX, SECCIONES, str(self.base), "terracota", estilo="amable", datos=DATOS)

    def test_cabecera_seo_completa(self) -> None:
        html = php(self.base, "index.php")
        self.assertIn('<link rel="canonical" href="https://panaderialola.es/">', html)
        self.assertIn('<meta property="og:title" content="Panadería en Huesca">', html)
        self.assertIn('<meta property="og:image" content="https://panaderialola.es/assets/img/logo/logo.svg">', html)
        self.assertIn('<meta name="robots" content="index, follow', html)
        self.assertIn('<meta property="og:locale" content="es_ES">', html)
        self.assertEqual(html.count("<h1"), 1)
        grafo = ld(html)
        negocio = grafo[0]
        self.assertEqual(negocio["@type"], "Bakery")
        self.assertEqual(negocio["address"]["postalCode"], "22001")
        self.assertEqual(negocio["openingHours"], ["Mo-Sa 07:30-14:00"])
        self.assertEqual(negocio["sameAs"], ["https://instagram.com/lola"])
        self.assertIn("FAQPage", [g["@type"] for g in grafo])
        self.assertNotIn("</script>", re.search(r'ld\+json">(.*?)</script>', html, re.S).group(1))

    def test_pagina_sin_portada_tiene_h1_y_noindex(self) -> None:
        generar_pagina({"sitio": "x", "descripcion": "Aviso legal"}, [{"tipo": "texto", "parrafos": ["Texto legal."]}],
                       str(self.base), nombre="aviso-legal", titulo="Aviso legal")
        cfg = json.loads((self.base / "config/sitio.json").read_text())
        cfg["paginas"]["aviso-legal"]["indexar"] = False
        (self.base / "config/sitio.json").write_text(json.dumps(cfg, ensure_ascii=False))
        html = php(self.base, "aviso-legal.php")
        self.assertIn('<h1 class="ui-oculto">Aviso legal</h1>', html)
        self.assertIn('content="noindex, follow"', html)
        self.assertIn("https://panaderialola.es/aviso-legal.php", html)
        mapa = php(self.base, "sitemap.php")
        self.assertIn("<loc>https://panaderialola.es/</loc>", mapa)
        self.assertNotIn("aviso-legal", mapa)
        self.assertIn("Sitemap: https://panaderialola.es/sitemap.xml", php(self.base, "robots.php"))

    def test_revision_de_posicionamiento(self) -> None:
        avisos = " ".join(self.res["seo"])
        self.assertNotIn("sitio.url", avisos)
        self.assertNotIn("palabra clave «panadería en Huesca» no aparece en", avisos)
        sin_nada = generar_pagina({"sitio": "Lola", "descripcion": "Pan"}, [{"tipo": "portada"}], tempfile.mkdtemp())["seo"]
        texto = " ".join(sin_nada)
        for esperado in ("sitio.url", "palabra_clave", "descripcion: tiene", "poco texto", "redes"):
            self.assertIn(esperado, texto)

    def test_relieve_y_separador(self) -> None:
        html = php(self.base, "index.php")
        self.assertIn('<body class="ui-relieve--suave ui-sep--ninguno ui-mov--suave">', html)
        cfg = json.loads((self.base / "config/sitio.json").read_text())
        pag = cfg["paginas"]["index"]["secciones"]
        pag[2:2] = [{"tipo": "texto", "parrafos": ["Uno."]}, {"tipo": "texto", "parrafos": ["Dos."]}]
        cfg["apariencia"].update({"separador": "onda"})
        (self.base / "config/sitio.json").write_text(json.dumps(cfg, ensure_ascii=False))
        html = php(self.base, "index.php")
        self.assertIn('class="ui-relieve--suave ui-sep--onda ui-mov--suave"', html)
        self.assertEqual(html.count("ui-seccion--alt"), 1)  # texto, texto (alterno), faq
        cfg["apariencia"]["relieve"] = "plano"
        (self.base / "config/sitio.json").write_text(json.dumps(cfg, ensure_ascii=False))
        html = php(self.base, "index.php")
        self.assertIn('class="ui-relieve--plano ui-sep--ninguno ui-mov--suave"', html)
        self.assertNotIn("ui-seccion--alt", html)

    def test_cache_de_la_configuracion(self) -> None:
        cache = list((self.base / "datos/cache").glob("config-*.php")) if (self.base / "datos/cache").exists() else []
        for f in cache:
            f.unlink()
        html = php(self.base, "index.php")
        cache = list((self.base / "datos/cache").glob("config-*.php"))
        self.assertEqual(len(cache), 1)
        self.assertIn("return array", cache[0].read_text(encoding="utf-8"))
        self.assertEqual(php(self.base, "index.php"), html)  # desde la caché, igual
        cfg = json.loads((self.base / "config/sitio.json").read_text(encoding="utf-8"))
        cfg["sitio"]["nombre"] = "Nombre cambiado"
        ruta = self.base / "config/sitio.json"
        ruta.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        os.utime(ruta, (os.path.getmtime(ruta) + 5, os.path.getmtime(ruta) + 5))
        self.assertIn("Nombre cambiado", php(self.base, "index.php"))  # el JSON manda: la caché se rehace
        # una caché rota o de otra versión no se usa
        cache[0].write_text("<?php return 'basura';", encoding="utf-8")
        self.assertIn("Nombre cambiado", php(self.base, "index.php"))
        # si no se puede crear la caché (aquí, un archivo ocupa el nombre de la carpeta), se lee el JSON como antes
        shutil.rmtree(self.base / "datos/cache")
        (self.base / "datos/cache").write_text("no soy una carpeta", encoding="utf-8")
        try:
            self.assertIn("Nombre cambiado", php(self.base, "index.php"))
        finally:
            (self.base / "datos/cache").unlink()

    def test_mapa_en_contacto(self) -> None:
        generar_pagina(CTX, [{"tipo": "contacto"}], str(self.base), nombre="contacto", titulo="Contacto")
        html = php(self.base, "contacto.php")
        # RGPD: no se carga nada del mapa al abrir la página, solo al pulsar «Ver mapa»
        self.assertNotIn("<iframe", html)
        self.assertIn('data-mapa="https://maps.google.com/maps?q=C%2F+Mayor+1%2C+Huesca&amp;z=16&amp;output=embed"', html)
        self.assertIn("data-ver-mapa hidden", html)
        self.assertIn("assets/js/mapa.js", html)
        self.assertIn("Cómo llegar", html)
        cfg = json.loads((self.base / "config/sitio.json").read_text())
        cfg["sitio"]["alcance"] = {"nivel": "local", "latitud": 42.14, "longitud": -0.41}
        (self.base / "config/sitio.json").write_text(json.dumps(cfg, ensure_ascii=False))
        html = php(self.base, "contacto.php")
        self.assertIn("https://www.openstreetmap.org/export/embed.html?", html)
        self.assertIn("marker=42.14000%2C-0.41000", html)
        cfg["paginas"]["contacto"]["secciones"][0]["mapa"] = False
        (self.base / "config/sitio.json").write_text(json.dumps(cfg, ensure_ascii=False))
        self.assertNotIn("data-mapa", php(self.base, "contacto.php"))

    def test_componentes_nuevos(self) -> None:
        cfg = json.loads((self.base / "config/sitio.json").read_text())
        cfg["sitio"]["alcance"] = {"nivel": "comarcal", "zona": "Huesca", "zonas": ["Jaca"]}
        cfg["contacto"]["whatsapp"] = "+34 600 111 222"
        cfg["apariencia"]["selector_modo"] = True
        cfg["paginas"]["index"]["secciones"] = [
            {"tipo": "cabecera"},
            {"tipo": "portada", "variante": "partida", "titulo": "Pan de verdad en Huesca", "destacado": "verdad",
             "insignia": "Abierto hoy", "imagen": "assets/img/logo/logo.svg",
             "botones": [{"texto": "Escríbenos", "url": "https://wa.me/34600111222"}]},
            {"tipo": "ventajas", "elementos": [{"icono": "reloj", "titulo": "Cada mañana"}]},
            {"tipo": "tarjetas", "variante": "mosaico", "antetitulo": "Lo nuestro",
             "elementos": [{"titulo": "Pan", "url": "#"}, {"titulo": "Bollos"}]},
            {"tipo": "zonas"},
            {"tipo": "llamada", "variante": "oscura", "titulo": "¿Hablamos?", "boton": {"texto": "Llamar", "url": "tel:+34974000000"}},
            {"tipo": "pie", "flotante": True}]
        (self.base / "config/sitio.json").write_text(json.dumps(cfg, ensure_ascii=False))
        html = php(self.base, "index.php")
        self.assertIn('<em class="ui-destacado">verdad</em>', html)
        self.assertIn('<script src="assets/js/modo.js"></script>', html)
        self.assertIn("data-cambiar-modo", html)
        self.assertIn("ui-portada--partida", html)
        self.assertIn('class="ui-ventajas"', html)
        self.assertIn("ui-rejilla--mosaico", html)
        self.assertIn('<p class="ui-antetitulo">Lo nuestro</p>', html)
        self.assertEqual(re.findall(r"<span>(Huesca|Jaca)</span>", html), ["Huesca", "Jaca"])
        self.assertIn('class="ui-llamada ui-llamada--oscura"', html)
        self.assertIn('<a class="ui-flotante" href="https://wa.me/34600111222"', html)
        self.assertIn("M4 20l1.3-3.9", html)  # icono de WhatsApp en el botón de la portada
        self.assertTrue((self.base / "public/assets/js/modo.js").is_file())
        for v, clase in (("lateral", "ui-noticias-lateral"), ("fondo", "ui-noticias-fondo"), ("deslizante", "ui-noticias-deslizante")):
            cfg["paginas"]["index"]["secciones"] = [{"tipo": "noticias", "variante": v,
                                                     "elementos": [{"titulo": "Una", "imagen": "assets/img/logo/logo.svg"}]}]
            (self.base / "config/sitio.json").write_text(json.dumps(cfg, ensure_ascii=False))
            html = php(self.base, "index.php")
            self.assertIn(clase, html)
            self.assertEqual("assets/js/carrusel.js" in html, v == "deslizante")
        self.assertTrue((self.base / "public/assets/js/carrusel.js").is_file())

    def test_alcance_geografico(self) -> None:
        cfg = json.loads((self.base / "config/sitio.json").read_text())
        self.assertIn("sitio.alcance.nivel", " ".join(revisar_seo(cfg)))
        cfg["sitio"]["alcance"] = {"nivel": "provincial", "zona": "Huesca", "zonas": ["Jaca", "Barbastro"],
                                   "codigo_region": "ES-HU", "latitud": 42.14, "longitud": -0.41}
        (self.base / "config/sitio.json").write_text(json.dumps(cfg, ensure_ascii=False))
        avisos = " ".join(revisar_seo(cfg))
        self.assertNotIn("sitio.alcance", avisos)
        html = php(self.base, "index.php")
        self.assertIn('<meta name="geo.region" content="ES-HU">', html)
        self.assertIn('<meta name="geo.placename" content="Huesca">', html)
        self.assertIn('<meta name="ICBM" content="42.14, -0.41">', html)
        negocio = ld(html)[0]
        self.assertEqual(negocio["areaServed"][0], {"@type": "AdministrativeArea", "name": "Huesca"})
        self.assertEqual([z["name"] for z in negocio["areaServed"]], ["Huesca", "Jaca", "Barbastro"])
        cfg["sitio"]["alcance"] = {"nivel": "nacional"}
        (self.base / "config/sitio.json").write_text(json.dumps(cfg, ensure_ascii=False))
        html = php(self.base, "index.php")
        self.assertNotIn("geo.region", html)
        self.assertIn("articulos: a nivel nacional", " ".join(revisar_seo(cfg)))
        cfg["sitio"]["alcance"] = {"nivel": "local"}
        cfg["contacto"].pop("localidad")  # sin zona ni localidad
        self.assertIn("sitio.alcance.zona", " ".join(revisar_seo(cfg)))

    def test_carpetas_de_contenido(self) -> None:
        for c in ("logo", "portada", "galeria", "noticias", "productos"):
            self.assertTrue((self.base / f"public/assets/img/{c}").is_dir(), c)
        self.assertIn("public/assets/img/galeria/", self.res["carpetas_de_contenido"])

    def test_lanzadores_para_ver_la_web(self) -> None:
        cmd = (self.base / "ver-web.cmd").read_bytes()
        self.assertIn(b"\r\n", cmd)  # el .cmd con saltos de línea de Windows
        self.assertIn(b"-S localhost:8000 -t public", cmd)
        self.assertIn(b"C:\\xampp\\php\\php.exe", cmd)
        mac = self.base / "ver-web.command"
        self.assertTrue(os.access(mac, os.X_OK))
        self.assertNotIn(b"\r", mac.read_bytes())


class PruebasDespliegue(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())
        generar_pagina(CTX, SECCIONES + [{"tipo": "formulario", "campos": [{"nombre": "nombre", "etiqueta": "Nombre"}]}],
                       str(self.base), "terracota", datos=DATOS)
        (self.base / "datos/index-formulario-1.jsonl").write_text('{"privado": 1}\n')
        self.hosting = Path(tempfile.mkdtemp())

    def desplegar(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "desplegar.py", *args], capture_output=True, text=True, cwd=self.base)

    def servir(self, publica: Path) -> str:
        puerto = puerto_libre()
        srv = subprocess.Popen(["php", "-S", f"127.0.0.1:{puerto}", "-t", str(publica)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    return urllib.request.urlopen(f"http://127.0.0.1:{puerto}/index.php").read().decode()
                except OSError:
                    import time
                    time.sleep(0.1)
            raise AssertionError("php -S no responde")
        finally:
            srv.terminate()
            srv.wait()

    def test_no_prepara_sin_datos_o_con_json_roto(self) -> None:
        with self.assertRaises(ErrorDespliegue):
            preparar_despliegue(str(self.base), "ftp.x.es", "")
        with self.assertRaises(ErrorDespliegue):
            preparar_despliegue(str(self.base), "ftp.x.es\nmal", "u")
        (self.base / "config/sitio.json").write_text("{")
        with self.assertRaises(ErrorDespliegue):
            preparar_despliegue(str(self.base), "ftp.x.es", "u")

    def test_ftp_sin_cifrar_solo_a_proposito(self) -> None:
        with self.assertRaisesRegex(ErrorDespliegue, "permitir_ftp_inseguro"):
            preparar_despliegue(str(self.base), "ftp.x.es", "u", protocolo="ftp")
        res = preparar_despliegue(str(self.base), "ftp.x.es", "u", protocolo="ftp", permitir_ftp_inseguro=True)
        self.assertIn("ATENCIÓN", " ".join(res["avisos"]))
        self.assertIn("permitir_ftp_inseguro = si", (self.base / "despliegue.ini").read_text(encoding="utf-8"))
        ini = (self.base / "despliegue.ini").read_text(encoding="utf-8").replace("permitir_ftp_inseguro = si", "")
        (self.base / "despliegue.ini").write_text(ini, encoding="utf-8")
        r = self.desplegar("--simular")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("FTP sin cifrar está desactivado", r.stderr)

    def test_modo_fuera(self) -> None:
        res = preparar_despliegue(str(self.base), str(self.hosting), protocolo="carpeta")
        for f in ("desplegar.py", "desplegar.cmd", "desplegar.sh", "despliegue.ini"):
            self.assertTrue((self.base / f).exists(), f)
        self.assertIn("despliegue.ini", (self.base / ".gitignore").read_text())
        self.assertIn("No se ha subido nada", res["nota"])
        sim = self.desplegar("--simular")
        self.assertEqual(sim.returncode, 0, sim.stderr)
        self.assertIn("public/index.php -> public_html/index.php", sim.stdout)
        self.assertIn("config/sitio.json -> config/sitio.json", sim.stdout)
        self.assertFalse((self.hosting / "public_html").exists())
        r = self.desplegar("--si")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.hosting / "config/sitio.json").exists())
        self.assertFalse((self.hosting / "public_html/config").exists())
        self.assertFalse((self.hosting / "datos/index-formulario-1.jsonl").exists())
        self.assertTrue((self.hosting / "datos/.htaccess").exists())
        self.assertIn("Panadería en Huesca con masa madre", self.servir(self.hosting / "public_html"))

    def test_solo_sube_lo_cambiado(self) -> None:
        preparar_despliegue(str(self.base), str(self.hosting), protocolo="carpeta")
        self.assertIn(".despliegue/", (self.base / ".gitignore").read_text())
        self.assertEqual(self.desplegar("--si").returncode, 0)
        r = self.desplegar("--si")
        self.assertIn("No hay nada que subir", r.stdout)
        comp = self.base / "src/componentes/tarjetas.php"
        comp.write_text(comp.read_text() + "\n<?php // retoque ?>\n")
        (self.base / "public/assets/img/galeria/horno.jpg").write_bytes(b"jpg")
        (self.base / "public/sitemap.php").unlink()
        sim = self.desplegar("--simular")
        self.assertIn("Modificados (1):\n  src/componentes/tarjetas.php -> src/componentes/tarjetas.php", sim.stdout)
        self.assertIn("Nuevos (1):\n  public/assets/img/galeria/horno.jpg", sim.stdout)
        self.assertIn("A subir: 2.", sim.stdout)
        self.assertIn("no existen en local", sim.stdout)
        r = self.desplegar("--si")
        self.assertIn("Hecho: 2 archivos subidos", r.stdout)
        self.assertIn("retoque", (self.hosting / "src/componentes/tarjetas.php").read_text())
        self.assertTrue((self.hosting / "public_html/sitemap.php").exists())  # nunca se borra en el hosting
        self.assertIn("Sin cambios desde la última subida: 0.", self.desplegar("--simular", "--todo").stdout)

    def test_modo_dentro(self) -> None:
        preparar_despliegue(str(self.base), str(self.hosting), protocolo="carpeta", carpeta_publica="www", modo="dentro")
        r = self.desplegar("--si")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.hosting / "www/_privado/config/sitio.json").exists())
        self.assertIn("Require all denied", (self.hosting / "www/_privado/.htaccess").read_text())
        self.assertIn("Panadería en Huesca con masa madre", self.servir(self.hosting / "www"))


if __name__ == "__main__":
    unittest.main()
