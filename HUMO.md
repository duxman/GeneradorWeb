# Prueba de humo (v0.9)

Hasta que esta lista esté en verde no se añaden funciones nuevas. Lo hace la persona en **su** ordenador, porque desde el entorno de desarrollo no se pueden probar Windows ni macOS, los clientes reales ni las APIs de imágenes de verdad.

Apunta en cada línea: ✅ bien, ❌ falla (con lo que salió) o ➖ no aplica.

## A. Automática (5 minutos)

En la carpeta de GeneradorWeb, después de instalarlo:

| Sistema | Comando |
|---|---|
| Windows | `py pruebas/humo.py --imagen` |
| macOS | `python3 pruebas/humo.py --imagen` |

- [ ] Termina con «TODO BIEN». Si no, comparte `humo-resultado.txt` (no lleva claves).
- [ ] Ha creado **una** imagen real. Antes ha preguntado y ha dicho el proveedor y el modelo.

Comprueba:
- la instalación y el registro en cada cliente;
- que cada cliente arranca de verdad el servidor MCP;
- PHP y mbstring, y que la web de ejemplo se ve;
- el formulario: el envío se guarda en `datos/`, `datos/` no se sirve desde el navegador y aguanta un archivo grande.

## B. Instalación limpia

- [ ] En una carpeta nueva, descarga el ZIP y ejecuta `instalar_global.py`. Contesta las preguntas.
- [ ] Ejecuta otra vez `instalar_global.py` (actualización). No da «Permission denied».
- [ ] Con un cliente abierto, el instalador avisa de que hay que cerrarlo y no se queda a medias.

## C. Un flujo real en cada cliente

En una carpeta vacía, escribe `/GeneradorWeb web para una floristería de Teruel` (en Codex, `$generadorweb …`).

| Qué tiene que pasar | Claude Code | Copilot (VS Code) | Codex |
|---|---|---|---|
| Crea `encargo.json` y `editor-encargo.html`, y te da los pasos | | | |
| El editor se abre con doble clic y «Guardar encargo.json» guarda en la carpeta | | | |
| «/GeneradorWeb revisa el encargo» dice lo que falta, sin soltar la lista si está en blanco | | | |
| Con el encargo completo, crea la web | | | |
| Pide visto bueno con el número de imágenes antes de crearlas | | | |

## D. Ver la web y desplegar

- [ ] Windows: doble clic en `ver-web.cmd`. Se abre el navegador con la web.
- [ ] macOS: doble clic en `ver-web.command` (la primera vez: clic derecho › Abrir).
- [ ] La página de contacto **no** carga el mapa al entrar; al pulsar «Ver mapa» sí.
- [ ] «Prepara el despliegue» con protocolo `carpeta` hacia una carpeta de prueba, y doble clic en `desplegar.cmd`. Sube y la segunda vez solo lo cambiado.
- [ ] Pedir FTP sin cifrar lo rechaza, salvo que lo permitas a propósito.
