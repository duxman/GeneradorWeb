@echo off
rem Sube la web al hosting. Opciones: --simular (no sube nada), --si (sin preguntar)
where py >nul 2>nul
if %errorlevel%==0 (py -3 "%~dp0desplegar.py" %*) else (python "%~dp0desplegar.py" %*)
if errorlevel 1 pause
