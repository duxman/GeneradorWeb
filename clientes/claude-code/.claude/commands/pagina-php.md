---
description: Genera una página PHP (LAMP) con el servidor MCP generador-php
argument-hint: <de qué va la página y qué componentes quieres>
---

Genera una página PHP para este proyecto con las herramientas del servidor MCP `generador-php`.

Petición: $ARGUMENTS

1. Saca de la petición el contexto: sitio, descripción, público y tono. Si falta el nombre del sitio, pregúntalo.
2. Llama a `proponer_pagina` con ese contexto. Los componentes que pida el usuario mandan sobre la propuesta.
3. Llama a `listar_componentes` y rellena los datos de cada componente con textos acordes al contexto. Sin imágenes reales, omítelas.
4. Llama a `generar_pagina` con `destino` = la raíz de este proyecto (ruta absoluta). No uses `sobrescribir` sin preguntar.
5. Di qué archivos se escribieron, qué gama usaste y cómo probarla (`php -S localhost:8000 -t public`).
