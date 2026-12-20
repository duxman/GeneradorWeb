#!/bin/sh
# Ver la web en este ordenador (http://localhost:8000). Para pararla, pulsa Ctrl+C o cierra la ventana.
cd "$(dirname "$0")" || exit 1
if ! command -v php >/dev/null 2>&1; then
  echo "No encuentro PHP. Instálalo como dice el apartado «Ver tu web en el ordenador» del README de GeneradorWeb."
  exit 1
fi
if ! php -r 'exit(extension_loaded("mbstring") ? 0 : 1);'; then
  echo "PHP está instalado, pero le falta la extensión mbstring (en Linux: sudo apt install php-mbstring)."
  exit 1
fi
echo
echo "  La web se ve en http://localhost:8000"
echo "  Para pararla, pulsa Ctrl+C o cierra la ventana."
echo
(sleep 2; open http://localhost:8000 2>/dev/null || xdg-open http://localhost:8000 2>/dev/null) &
exec php -S localhost:8000 -t public
