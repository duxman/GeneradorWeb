"""Pruebas del instalador global en una carpeta personal falsa (--home)."""

import json
import os
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import desinstalar_global  # noqa: E402
import instalar_global  # noqa: E402


class PruebasInstalador(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp())
        (self.home / ".codex").mkdir()
        (self.home / ".codex/config.toml").write_text('model = "x"\n\n[mcp_servers.otro]\ncommand = "z"\n')
        (self.home / ".claude.json").write_text('{"mcpServers": {"otro": {"command": "z"}}, "tema": 1}')
        (self.home / ".config/Code/User").mkdir(parents=True)

    def instalar(self, *extra: str) -> None:
        instalar_global.main(["--home", str(self.home), "--sin-venv", *extra])

    def test_instala_en_los_tres_clientes(self) -> None:
        self.instalar()
        self.instalar()  # repetir no duplica nada
        h = self.home
        claude = json.loads((h / ".claude.json").read_text())
        self.assertEqual(set(claude["mcpServers"]), {"otro", "GeneradorWeb"})
        self.assertEqual(claude["tema"], 1)
        self.assertIn("GeneradorWeb", json.loads((h / ".copilot/mcp-config.json").read_text())["mcpServers"])
        self.assertIn("GeneradorWeb", json.loads((h / ".config/Code/User/mcp.json").read_text())["servers"])
        toml = (h / ".codex/config.toml").read_text()
        self.assertEqual(toml.count("[mcp_servers.GeneradorWeb]"), 1)
        self.assertEqual(set(tomllib.loads(toml)["mcp_servers"]), {"otro", "GeneradorWeb"})
        for f in (".claude/commands/GeneradorWeb.md", ".claude/skills/generadorweb/SKILL.md",
                  ".copilot/skills/generadorweb/SKILL.md", ".agents/skills/generadorweb/SKILL.md",
                  ".config/Code/User/prompts/GeneradorWeb.prompt.md", ".codex/prompts/GeneradorWeb.md",
                  ".claude/commands/GeneradorWebContenido.md", ".agents/skills/generadorweb-contenido/SKILL.md",
                  ".config/Code/User/prompts/GeneradorWebContenido.prompt.md"):
            texto = (h / f).read_text()
            self.assertTrue(texto.startswith("---\n"), f)
            self.assertIn("generar_pagina" if "ontenido" not in f else "crear_articulo", texto)
        self.assertIn("$ARGUMENTS", (h / ".claude/commands/GeneradorWeb.md").read_text())
        self.assertIn("name: generadorweb", (h / ".claude/skills/generadorweb/SKILL.md").read_text())
        self.assertTrue((h / ".generadorweb/codigo/generador_php/plantillas/css/estilos/tech.css").exists())

    def test_claves_ia_solo_si_se_pide(self) -> None:
        from unittest import mock
        with mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "sk-or-prueba"}):
            self.instalar()
            self.assertNotIn("OPENROUTER_API_KEY", (self.home / ".claude.json").read_text())
            self.instalar("--claves-ia")
        env = json.loads((self.home / ".claude.json").read_text())["mcpServers"]["GeneradorWeb"]["env"]
        self.assertEqual(env["OPENROUTER_API_KEY"], "sk-or-prueba")
        self.assertIn("PYTHONPATH", env)
        toml = tomllib.loads((self.home / ".codex/config.toml").read_text())
        self.assertEqual(toml["mcp_servers"]["GeneradorWeb"]["env"]["OPENROUTER_API_KEY"], "sk-or-prueba")

    def test_asistente_ia_guiado(self) -> None:
        from unittest import mock
        # sí · OpenRouter · clave vacía y luego rara → usarla · otro modelo · en la configuración · no probar
        respuestas = iter(["1", "1", "2", "5", "mi/modelo", "1", "2"])
        claves = iter(["", "clave-rara"])
        ins = instalar_global.Instalador(self.home, False, False)
        with mock.patch("builtins.print"):
            env = instalar_global.asistente_ia(ins, preguntar=lambda _: next(respuestas), secreto=lambda _: next(claves))
        self.assertEqual(env, {"OPENROUTER_API_KEY": "clave-rara", "GENERADORWEB_IMAGENES": "openrouter",
                               "GENERADORWEB_MODELO_IMAGEN": "mi/modelo"})
        # instala con lo elegido y una reinstalación normal no lo pierde
        with mock.patch.object(instalar_global, "asistente_ia", return_value=env), mock.patch("builtins.print"):
            self.instalar("--configurar-ia")
        with mock.patch("builtins.print"):
            self.instalar()
        guardado = json.loads((self.home / ".claude.json").read_text())["mcpServers"]["GeneradorWeb"]["env"]
        self.assertEqual(guardado["OPENROUTER_API_KEY"], "clave-rara")
        # «dejar la que tengo» devuelve None; «no» la quita
        for eleccion, esperado in (("3", None), ("2", {})):
            with mock.patch("builtins.print"):
                self.assertEqual(instalar_global.asistente_ia(ins, preguntar=lambda _: eleccion, secreto=lambda _: ""), esperado)

    def test_clave_en_el_gestor_de_claves(self) -> None:
        from unittest import mock
        # sí · OpenRouter · clave · primer modelo · en el gestor de claves · no probar
        respuestas = iter(["1", "1", "1", "2", "2"])
        ins = instalar_global.Instalador(self.home, False, False)
        with mock.patch("builtins.print"):
            env = instalar_global.asistente_ia(ins, preguntar=lambda _: next(respuestas), secreto=lambda _: "sk-or-secreta")
        self.assertNotIn("OPENROUTER_API_KEY", env)
        self.assertEqual(env["GENERADORWEB_CLAVE_EN"], "keyring")
        self.assertEqual(env[instalar_global.KEYRING], ("OPENROUTER_API_KEY", "sk-or-secreta"))
        guardadas = []
        with mock.patch.object(instalar_global, "asistente_ia", return_value=dict(env)), \
                mock.patch.object(instalar_global, "guardar_en_keyring", side_effect=lambda i, py, v, c: guardadas.append((v, c)) or True), \
                mock.patch("builtins.print"):
            self.instalar("--configurar-ia")
        self.assertEqual(guardadas, [("OPENROUTER_API_KEY", "sk-or-secreta")])
        texto = (self.home / ".claude.json").read_text()
        self.assertNotIn("sk-or-secreta", texto)  # la clave no queda en ningún archivo de configuración
        self.assertEqual(json.loads(texto)["mcpServers"]["GeneradorWeb"]["env"]["GENERADORWEB_CLAVE_EN"], "keyring")
        # si el gestor falla, vuelve a la configuración como antes
        with mock.patch.object(instalar_global, "asistente_ia", return_value=dict(env)), \
                mock.patch.object(instalar_global, "guardar_en_keyring", return_value=False), mock.patch("builtins.print"):
            self.instalar("--configurar-ia")
        guardado = json.loads((self.home / ".claude.json").read_text())["mcpServers"]["GeneradorWeb"]["env"]
        self.assertEqual(guardado["OPENROUTER_API_KEY"], "sk-or-secreta")
        self.assertNotIn("GENERADORWEB_CLAVE_EN", guardado)

    def test_ia_lee_la_clave_del_gestor(self) -> None:
        import types
        from unittest import mock
        from generador_php import ia
        falso = types.SimpleNamespace(get_password=lambda servicio, v: "sk-del-gestor" if (servicio, v) == ("generadorweb", "OPENROUTER_API_KEY") else None)
        with mock.patch.dict(sys.modules, {"keyring": falso}), mock.patch.dict(os.environ, {"GENERADORWEB_CLAVE_EN": "keyring"}, clear=True):
            self.assertEqual(ia.proveedor()["clave"], "sk-del-gestor")
        with mock.patch.dict(sys.modules, {"keyring": falso}), mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(ia.proveedor())  # sin GENERADORWEB_CLAVE_EN=keyring no se consulta el gestor

    def test_complementos_de_diseno(self) -> None:
        from unittest import mock
        hechos = []
        ins = instalar_global.Instalador(self.home, False, False)
        resp = iter(["", "n"])
        with mock.patch("builtins.print"), mock.patch.object(instalar_global.shutil, "which", return_value="/usr/bin/npx"):
            r = instalar_global.asistente_complementos(
                ins, ["claude", "codex", "vscode"], preguntar=lambda _: next(resp),
                ejecutar=lambda cmd, env=None: hechos.append(cmd) or mock.Mock(returncode=0))
        self.assertEqual(r, ["frontend-design"])
        self.assertEqual(len(hechos), 1)
        self.assertIn("anthropics/claude-plugins-official", hechos[0])
        self.assertEqual(hechos[0][hechos[0].index("--agent") + 1], "claude-code,codex,github-copilot")
        with mock.patch("builtins.print"), mock.patch.object(instalar_global.shutil, "which", return_value=None):
            self.assertEqual(instalar_global.asistente_complementos(ins, ["claude"], preguntar=lambda _: "s"), [])

    def test_reinstalar_reutiliza_el_entorno(self) -> None:
        import os
        import subprocess
        from unittest import mock

        ins = instalar_global.Instalador(self.home, False, False)
        python = ins.base / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        python.parent.mkdir(parents=True)
        python.write_text("")
        with mock.patch.object(instalar_global.subprocess, "run") as run:
            self.assertEqual(instalar_global.instalar_codigo(ins, False)[0], str(python))
        self.assertEqual(len(run.call_args_list), 1)  # solo pip, sin recrear el venv
        self.assertIn("pip", run.call_args.args[0])
        fallo = subprocess.CalledProcessError(1, ["pip"])
        with mock.patch.object(instalar_global.subprocess, "run", side_effect=fallo), self.assertRaises(SystemExit) as e:
            instalar_global.instalar_codigo(ins, False)
        self.assertIn("Cierra esos programas", str(e.exception))

    def test_desinstala_y_deja_lo_ajeno(self) -> None:
        self.instalar()
        desinstalar_global.main(["--home", str(self.home)])
        h = self.home
        self.assertEqual(set(json.loads((h / ".claude.json").read_text())["mcpServers"]), {"otro"})
        self.assertEqual(set(tomllib.loads((h / ".codex/config.toml").read_text())["mcp_servers"]), {"otro"})
        self.assertFalse((h / ".claude/commands/GeneradorWeb.md").exists())
        self.assertFalse((h / ".agents/skills/generadorweb").exists())
        self.assertFalse((h / ".generadorweb").exists())

    def test_no_pisa_un_comando_ajeno(self) -> None:
        ajeno = self.home / ".claude/commands/GeneradorWeb.md"
        ajeno.parent.mkdir(parents=True)
        ajeno.write_text("mío")
        self.instalar("--clientes", "claude")
        self.assertEqual(ajeno.read_text(), "mío")
        self.instalar("--clientes", "claude", "--forzar")
        self.assertIn("generar_pagina", ajeno.read_text())
        self.assertEqual((ajeno.parent / "GeneradorWeb.md.antes-generadorweb").read_text(), "mío")

    def test_simular_no_escribe(self) -> None:
        antes = sorted(p for p in self.home.rglob("*"))
        self.instalar("--simular")
        self.assertEqual(sorted(p for p in self.home.rglob("*")), antes)


if __name__ == "__main__":
    unittest.main()
