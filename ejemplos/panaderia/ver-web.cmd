@echo off
rem Ver la web en este ordenador (http://localhost:8000). Para pararla, cierra esta ventana.
rem Busca PHP en el PATH (winget, instalacion manual) y en C:\xampp\php. Si falta mbstring, la activa al arrancar.
cd /d "%~dp0"
set "PHP="
for /f "delims=" %%i in ('where php 2^>nul') do if not defined PHP set "PHP=%%i"
if not defined PHP if exist "C:\xampp\php\php.exe" set "PHP=C:\xampp\php\php.exe"
if not defined PHP goto sinphp
for %%i in ("%PHP%") do set "PHPDIR=%%~dpi"
set EXTRA=
"%PHP%" -r "exit(extension_loaded('mbstring')?0:1);" >nul 2>nul
if errorlevel 1 set EXTRA=-d "extension_dir=%PHPDIR%ext" -d extension=mbstring
"%PHP%" %EXTRA% -r "exit(extension_loaded('mbstring')?0:1);" >nul 2>nul
if errorlevel 1 goto sinmb
echo.
echo   La web se ve en http://localhost:8000
echo   Para pararla, cierra esta ventana.
echo.
start "" /min powershell -NoProfile -Command "Start-Sleep 2; Start-Process 'http://localhost:8000'"
"%PHP%" %EXTRA% -S localhost:8000 -t public
pause
exit /b
:sinphp
echo No encuentro PHP en este ordenador.
echo Instalalo como dice el apartado "Ver tu web en el ordenador" del README de GeneradorWeb.
pause
exit /b 1
:sinmb
echo PHP esta instalado, pero le falta la extension mbstring.
echo Mira el apartado "Ver tu web en el ordenador" del README de GeneradorWeb.
pause
exit /b 1
