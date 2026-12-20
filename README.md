# GeneradorWeb

GeneradorWeb crea páginas web para negocios (una panadería, un despacho de abogados, un taller…) hablando con un asistente de inteligencia artificial. Tú le cuentas de qué va tu negocio, eliges el aspecto y las secciones, y él escribe la web completa, lista para subir a tu hosting.

No hace falta saber programar. Esta guía explica todo paso a paso.

> ¿Eres programador? La documentación técnica está en [TECNICO.md](TECNICO.md).

---

## 1. Qué necesitas antes de empezar

1. **Un asistente de IA para programar**, uno de estos tres (basta con uno):
   - **Claude Code** (de Anthropic).
   - **Visual Studio Code con GitHub Copilot**.
   - **Codex** (de OpenAI).
2. **Python 3.10 o más nuevo.** Es un programa gratuito que necesita el instalador.
   - **Windows:** descárgalo de [python.org/downloads](https://www.python.org/downloads/). Al instalarlo, **marca la casilla «Add python.exe to PATH»** antes de pulsar «Install Now».
   - **Mac:** descárgalo de la misma página e instálalo como cualquier programa.
3. **Opcional:** una cuenta de [OpenRouter](https://openrouter.ai) si quieres que la IA cree las fotos de la web. Cada foto cuesta unos céntimos. Sin ella, la web sale con imágenes de ejemplo.

---

## 2. Instalar GeneradorWeb

Solo se hace una vez.

1. **Descarga GeneradorWeb.** En [github.com/duxman/GeneradorWeb](https://github.com/duxman/GeneradorWeb), pulsa el botón verde **«Code»** y después **«Download ZIP»**.
2. **Descomprime el ZIP** en una carpeta fácil de encontrar, por ejemplo `Documentos\GeneradorWeb`.
3. **Abre una ventana de comandos dentro de esa carpeta:**
   - **Windows:** abre la carpeta en el Explorador, haz clic en la barra de la dirección (arriba), escribe `cmd` y pulsa Intro.
   - **Mac:** abre la app Terminal, escribe `cd ` (con un espacio al final), arrastra la carpeta a la ventana y pulsa Intro.
4. **Escribe esto y pulsa Intro:**
   - **Windows:** `py instalar_global.py`
   - **Mac:** `python3 instalar_global.py`
5. **Contesta las preguntas.** El instalador te pregunta, paso a paso, si quieres fotos con IA. Si dices que sí:
   - elige el proveedor (se recomienda OpenRouter);
   - pega tu clave. No se verá en pantalla al pegarla, es normal;
   - elige el modelo (te dice lo que cuesta cada foto);
   - si quieres, haz una prueba creando una foto.

   Si no tienes clave todavía, di que no. Podrás activarlo más tarde (mira el apartado 8).
6. **Cierra y vuelve a abrir** tu asistente (Claude Code, VS Code o Codex) para que vea GeneradorWeb.

---

## 3. Crear tu primera web

1. Crea una carpeta vacía para tu web, por ejemplo `Documentos\Web-Panaderia`.
2. Abre esa carpeta en tu asistente.
3. Escribe el comando con una frase sobre tu negocio:
   - **Claude Code y VS Code:** `/GeneradorWeb web para mi panadería artesana de Huesca`
   - **Codex:** `$generadorweb web para mi panadería artesana de Huesca`

**La primera vez**, el asistente deja en tu carpeta dos archivos y te dice dónde están:

- **`encargo.json`**: la ficha de tu web, de momento en blanco. Ahí se apunta todo lo que tendrá la web.
- **`editor-encargo.html`**: una página para rellenar esa ficha con clics.

A partir de ahí puedes seguir de dos formas.

### Forma A: rellenar el encargo con el editor

1. Abre **`editor-encargo.html`** con doble clic. Se abre en tu navegador, ya cargado con tu encargo, y no necesita internet.
2. Rellénalo con clics:
   - los datos del negocio y del contacto;
   - el estilo y los colores, viendo cómo queda cada uno;
   - las páginas y sus secciones, que se añaden desde una paleta.

   Un contador te dice en todo momento lo que falta. Lo que escribes se va guardando en tu navegador, así que puedes cerrarlo y seguir otro día.
3. ¿Usas IA? En cada sección hay un botón **«Generar con IA desde una descripción»**. Escribes una sola frase, por ejemplo «portada con el obrador al amanecer», y la IA hace el resto.
4. ¿Quieres verlo ya? El botón **«Rellenar lo que falta con ejemplos»** pone textos de relleno para ver el formato.
5. Pulsa **«Guardar encargo.json»** y guárdalo **en la carpeta de tu web, sustituyendo el que hay**.
   - En **Chrome** y **Edge** se abre una ventana para elegir dónde guardarlo. Las siguientes veces se guarda solo en el mismo sitio.
   - En otros navegadores se descarga en la carpeta **Descargas**: muévelo tú a la carpeta de tu web.
6. Vuelve al asistente y escribe: `/GeneradorWeb revisa el encargo`. Si falta algo, te dice exactamente qué y qué fotos tienes que darle. Si está completo, crea la web.

**Para cambiar el encargo más adelante**, repite los pasos 1, 5 y 6: abre el editor, cambia lo que quieras, guarda `encargo.json` y pide que lo revise. Si es el asistente quien cambia `encargo.json`, pídele «actualiza el editor del encargo» para que el editor se abra con esos cambios.

Es la forma más cómoda si un diseñador o un cliente prepara la web.

### Forma B: hablando con el asistente

Si no quieres usar el editor, díselo al asistente y sigue hablando con él:

1. Te enseña los estilos, los colores y las secciones posibles, y **te pregunta qué prefieres**. No crea nada hasta que elijas.
2. Contesta a lo que te pregunte (teléfono, dirección, horario…). Lo que no sepas, déjalo: se puede cambiar después.

---

## 4. Las fotos con IA

Si activaste la IA, el asistente **siempre te dice antes cuántas fotos va a crear y qué saldrá en cada una**, porque cuestan dinero. No crea ninguna hasta que le digas que sí. Puedes cambiar el texto de una foto o quitarla de la lista.

También puede **retocar una foto tuya**: dile, por ejemplo, «retoca la foto del local para que tenga luz de mañana».

---

## 5. Ver tu web en el ordenador

Las webs que crea GeneradorWeb usan PHP, el lenguaje que tienen casi todos los hostings. Para verla en tu ordenador antes de subirla:

- **Lo más fácil:** pídeselo al asistente: «arranca la web para verla». Después abre en tu navegador la dirección que te dé, normalmente http://localhost:8000.
- Si te dice que falta PHP:
  - **Windows:** instala [XAMPP](https://www.apachefriends.org), que trae PHP, y vuelve a pedírselo.
  - **Mac:** pídele al asistente que te ayude a instalar PHP.

Para ver ejemplos ya hechos, abre la carpeta `ejemplos`. Hay cinco webs de prueba: panadería, abogados, electricistas, juguetería y taller. El archivo [ejemplos/LEEME.md](ejemplos/LEEME.md) explica cómo abrirlas.

---

## 6. Cambiar la web después

Toda la web se guarda en **un solo archivo: `config/sitio.json`**, dentro de la carpeta de tu web. Ahí están los textos, el teléfono, el horario, las fotos, el estilo y los colores.

- **Lo más fácil:** pídeselo al asistente, por ejemplo «cambia el horario: los sábados abrimos de 9 a 14» o «pon los colores en verde».
- **Las fotos** van en la carpeta `public/assets/img/`, ordenadas en subcarpetas (logo, portada, galeria, noticias, productos, equipo). Copia la foto allí y dile al asistente cuál es y dónde va.

Para añadir **artículos, noticias o fotos a la galería**, usa el segundo comando:
- **Claude Code y VS Code:** `/GeneradorWebContenido`
- **Codex:** `$generadorweb-contenido`

Te pide el texto o la foto, te dice dónde dejarla y la añade a la web.

---

## 7. Subir la web a tu hosting

1. Pídele al asistente: «prepara el despliegue». Te preguntará los datos de tu hosting: servidor, usuario y tipo de conexión. **No te pedirá la contraseña**, nunca se guarda.
2. En la carpeta de tu web aparecerán unos archivos nuevos. El asistente **no sube nada**: lo haces tú cuando quieras.
3. Para subirla:
   - **Windows:** doble clic en **`desplegar.cmd`**.
   - **Mac:** abre la Terminal en la carpeta de la web y escribe `./desplegar.sh`.

   Te pedirá la contraseña del hosting en ese momento.
4. La siguiente vez, solo se suben los archivos que hayan cambiado.

**Antes de subirla**, cambia las imágenes de ejemplo por las tuyas. El asistente te avisa si quedan.

---

## 8. Actualizar, activar la IA o desinstalar

- **Actualizar a una versión nueva:** descarga el ZIP otra vez (apartado 2), descomprímelo encima del anterior y repite el paso 4. Tus claves se conservan. **Antes, cierra tu asistente** (Claude Code, VS Code, Codex).
- **Activar o cambiar las fotos con IA:** en la carpeta de GeneradorWeb, escribe
  - **Windows:** `py instalar_global.py --configurar-ia`
  - **Mac:** `python3 instalar_global.py --configurar-ia`
- **Desinstalar:** `py desinstalar_global.py` (Windows) o `python3 desinstalar_global.py` (Mac). Solo borra lo que puso GeneradorWeb.

---

## 9. Si algo falla

| Qué ves | Qué hacer |
|---|---|
| «py no se reconoce» o «python no se reconoce» | Python no está instalado o falta la casilla «Add python.exe to PATH». Vuelve a instalar Python y márcala. |
| «Permission denied» o «está siendo usado por otro proceso» al actualizar | Cierra Claude Code, VS Code y Codex y vuelve a ejecutar el instalador. |
| Abro el editor y no salen mis datos | Comprueba que guardaste `encargo.json` en la carpeta de la web y pide al asistente «actualiza el editor del encargo». |
| El asistente no conoce `/GeneradorWeb` | Cierra el asistente del todo y vuelve a abrirlo. Si sigue igual, repite la instalación. |
| Las fotos salen de ejemplo aunque pedí IA | Falta la clave. Activa la IA (apartado 8) y reinicia el asistente. |
| La web no se ve en el navegador | Falta PHP (apartado 5). |
| Algo de la web no te gusta | Díselo al asistente con tus palabras: «la portada es muy sosa», «quiero el menú centrado»… |

---

## 10. Palabras que pueden salir

- **Asistente:** el programa de IA con el que hablas (Claude Code, Copilot o Codex).
- **Encargo:** la ficha con todo lo que tendrá la web (el archivo `encargo.json`). Se rellena con `editor-encargo.html`.
- **Estilo:** la forma de la web: letras, bordes, espaciado. Hay 12.
- **Gama:** los colores de la web. Hay 12, cada una con modo claro y oscuro.
- **Componente o sección:** cada bloque de la página: portada, noticias, galería, preguntas frecuentes, contacto con mapa…
- **Hosting:** la empresa donde se aloja tu web para que se vea en internet.
- **Clave (API key):** la contraseña que te da OpenRouter para crear fotos con IA. Es personal: no la compartas ni la pegues en el chat.
