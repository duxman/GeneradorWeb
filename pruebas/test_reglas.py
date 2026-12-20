"""Fuente única de reglas: reglas.json al día y los tres intérpretes (Python, PHP del sitio y JS del editor) iguales."""

import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from generador_php.reglas import ARCHIVO, REGLAS, aplicar, texto_reglas  # noqa: E402

PLANTILLAS = RAIZ / "generador_php/plantillas"

COMPLETO = {
    "sitio": {"nombre": "Panadería Lola", "titulo": "Pan de Huesca", "descripcion": "Masa madre", "logo": "assets/img/logo.svg",
              "alcance": {"nivel": "local", "zona": " Huesca ", "zonas": ["Jaca", "", "  Barbastro"], "latitud": 42.14, "longitud": "-0.41"}},
    "contacto": {"telefono": "974 000 000", "whatsapp": "600 000 000", "correo": "a@b.es", "direccion": "C/ Mayor 1",
                 "localidad": "Huesca", "horario": [{"dias": "L-V", "horas": "9-14"}], "imagen": ""},
    "menu": [{"texto": "Inicio", "url": "./"}],
    "redes": [{"texto": "Instagram", "url": "https://instagram.com/x"}],
    "apariencia": {"selector_modo": True},
    "noticias": [{"titulo": f"N{i}"} for i in range(5)],
    "galeria": [{"src": f"g{i}.jpg"} for i in range(3)],
}
CASOS = [
    ("completo", COMPLETO),
    ("vacio", {}),
    ("sin_zona", {"sitio": {"nombre": "X", "alcance": {"latitud": "42,1", "longitud": 1}}, "contacto": {"localidad": "Teruel"},
                  "apariencia": {"selector_modo": False}}),
    ("solo_titulo", {"sitio": {"titulo": "Solo título", "alcance": {"zonas": "no es lista"}}}),
]
SECCIONES = [
    ("cabecera", {}), ("cabecera", {"selector_modo": False, "sitio": "Propio"}),
    ("portada", {}), ("portada", {"titulo": "Mío"}),
    ("noticias", {}), ("noticias", {"max": 2}), ("noticias", {"max": 0}), ("noticias", {"elementos": []}),
    ("galeria", {"max": 10}),
    ("contacto", {}), ("contacto", {"latitud": 1.5}), ("contacto", {"telefono": "otro"}),
    ("zonas", {}), ("zonas", {"elementos": [{"nombre": "Mía"}]}),
    ("pie", {}), ("pie", {"texto": "Mío"}),
    ("texto", {"texto": "sin reglas"}),
]


def _python() -> list:
    return [aplicar(t, d, cfg) for _, cfg in CASOS for t, d in SECCIONES]


def _entrada() -> str:
    return json.dumps({"casos": [cfg for _, cfg in CASOS], "secciones": SECCIONES}, ensure_ascii=False)


class Reglas(unittest.TestCase):
    def test_archivo_al_dia(self):
        self.assertEqual(ARCHIVO.read_text(encoding="utf-8"), texto_reglas(),
                         "regenera plantillas/reglas.json con: python -m generador_php.reglas")

    def test_sin_copias_a_mano(self):
        web = (PLANTILLAS / "web.php").read_text(encoding="utf-8")
        editor = (PLANTILLAS / "encargo/editor.html").read_text(encoding="utf-8")
        for viejo in ("CON_FONDO_ALTERNO", "SEPARADOR_DEL_ESTILO"):
            self.assertNotIn(viejo, web)
        self.assertNotIn("SEP_ESTILO", editor)
        for estilo, sep in REGLAS["apariencia"]["separador_por_estilo"].items():
            self.assertNotIn(f"'{estilo}' => '{sep}'", web)

    def test_python_basico(self):
        r = aplicar("contacto", {}, COMPLETO)
        self.assertEqual((r["latitud"], r["longitud"]), (42.14, "-0.41"))
        self.assertEqual(aplicar("zonas", {}, COMPLETO)["elementos"],
                         [{"nombre": "Huesca"}, {"nombre": "Jaca"}, {"nombre": "Barbastro"}])
        self.assertEqual(aplicar("pie", {}, COMPLETO, año=2027)["texto"], "© 2027 Panadería Lola")
        self.assertEqual(set(aplicar("pie", {}, COMPLETO)["contacto"]), {"telefono", "whatsapp", "correo", "direccion"})
        self.assertNotIn("selector_modo", aplicar("cabecera", {}, {"apariencia": {"selector_modo": False}}))
        self.assertNotIn("latitud", aplicar("contacto", {}, {"sitio": {"alcance": {"latitud": "42,1", "longitud": 1}}}))

    @unittest.skipUnless(shutil.which("php"), "sin php")
    def test_php_igual_que_python(self):
        codigo = (
            "require '" + str(PLANTILLAS / "web.php") + "';"
            "$e = json_decode(stream_get_contents(STDIN), true);$out = [];"
            "foreach ($e['casos'] as $cfg) { foreach ($e['secciones'] as [$t, $d]) { $out[] = con_datos_del_sitio($t, $d, $cfg); } }"
            "echo json_encode($out, JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION);"
        )
        r = subprocess.run(["php", "-r", codigo], input=_entrada(), capture_output=True, text=True, check=True)
        php = json.loads(r.stdout)
        # PHP no distingue {} de []: se comparan normalizados
        norm = lambda v: json.loads(json.dumps(v).replace("{}", "[]"))  # noqa: E731
        self.assertEqual(norm(php), norm(_python()))

    @unittest.skipUnless(shutil.which("node"), "sin node")
    def test_editor_igual_que_python(self):
        html = (PLANTILLAS / "encargo/editor.html").read_text(encoding="utf-8")
        js = html.split("<script>", 1)[1].split("</script>", 1)[0]
        funciones = "\n".join(re.search(rf"^function {n}\(.*?(?=^\S)", js, re.S | re.M).group(0)
                              for n in ("vacioV", "valorEn", "esNumero", "datosConDefectos"))
        codigo = (
            f"const D={{reglas:{json.dumps(REGLAS, ensure_ascii=False)}}};let E;\n{funciones}\n"
            "const e=JSON.parse(require('fs').readFileSync(0,'utf8'));const out=[];"
            "for(const c of e.casos){E={sitio:{},contacto:{},menu:[],noticias:[],galeria:[],redes:[],apariencia:{},...c};"
            "for(const[t,d]of e.secciones)out.push(datosConDefectos(t,d));}"
            "process.stdout.write(JSON.stringify(out));"
        )
        r = subprocess.run(["node", "-e", codigo], input=_entrada(), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), _python())


if __name__ == "__main__":
    unittest.main()
