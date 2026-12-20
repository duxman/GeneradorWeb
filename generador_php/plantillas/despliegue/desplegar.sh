#!/bin/sh
# Sube la web al hosting. Opciones: --simular (no sube nada), --si (sin preguntar)
exec python3 "$(dirname "$0")/desplegar.py" "$@"
